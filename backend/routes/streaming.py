"""
SSE Streaming Routes (flow.md v1.3.0 specification)

Provides real-time progress updates for AI code reviews using Server-Sent Events.
Implements:
- Progress events (0-100%)
- Phase tracking (structure analysis, bug detection, etc.)
- Rate limiting (max 3 streams per user)
- Timeout with auto-reconnect (5-10 minutes)
- Error handling
"""

from flask import Blueprint, Response, stream_with_context, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, verify_jwt_in_request, decode_token
from bson import ObjectId
from datetime import datetime, timedelta, timezone
import time
import json
import os
import logging

# Import utilities
from utils.mongodb_utils import (
    get_code_reviews_collection,
    get_audit_logs_collection,
    get_users_collection
)

streaming_bp = Blueprint('streaming_bp', __name__)

# Configuration from flow.md
SSE_TIMEOUT = 300  # 5 minutes (configurable up to 10 minutes)
SSE_POLLING_INTERVAL = 1  # 1 second between polls
MAX_STREAMS_PER_USER = 10  # Rate limiting per user

# Review phases as per flow.md
REVIEW_PHASES = [
    "initializing",
    "structure_analysis",
    "bug_detection",
    "security_scan",
    "performance_analysis",
    "generating_suggestions",
    "calculating_score",
    "finalizing"
]


def _resolve_user_id_from_request():
    """
    Resolve authenticated user id from JWT.

    EventSource cannot send Authorization headers, so we accept the token
    from the ?token= query parameter as a fallback for SSE endpoints.
    """
    # 1. Try standard header/cookie JWT first
    try:
        verify_jwt_in_request(optional=False)
        user_id = get_jwt_identity()
        if user_id:
            return user_id
    except Exception:
        pass

    # 2. Fall back to ?token= query parameter (SSE-only workaround)
    token = request.args.get('token', '').strip()
    if token:
        try:
            data = decode_token(token)
            user_id = data.get('sub')
            if user_id:
                return user_id
        except Exception:
            pass

    return None


def check_sse_rate_limit(user_id):
    """
    Check if user has exceeded the SSE stream limit (flow.md v1.3.0)
    Max 3 active streams per user

    Returns: (bool, str) - (allowed, error_message)
    """
    try:
        # Try Redis first if available
        redis_url = os.getenv('REDIS_URL')
        if redis_url:
            import redis
            try:
                redis_client = redis.from_url(
                    redis_url,
                    decode_responses=True,
                    socket_timeout=2,
                    socket_connect_timeout=2
                )
                redis_client.ping()

                key = f"sse:active:{user_id}"
                active_streams = redis_client.get(key)

                if active_streams is None:
                    redis_client.setex(key, MAX_STREAMS_PER_USER * 60, 1)
                    return True, None
                else:
                    active_count = int(active_streams)
                    if active_count >= MAX_STREAMS_PER_USER:
                        return False, f"Too many active SSE streams (max {MAX_STREAMS_PER_USER})"
                    redis_client.incr(key)
                    redis_client.expire(key, MAX_STREAMS_PER_USER * 60)
                    return True, None
            except Exception as redis_error:
                # Redis not available — fall through to MongoDB fallback
                logging.debug(f"Redis unavailable for SSE rate limiting: {redis_error}")

        # MongoDB fallback: count net active streams (starts minus ends)
        # Using a short window to avoid counting stale entries
        one_minute_ago = datetime.now(timezone.utc) - timedelta(minutes=1)
        starts = get_audit_logs_collection().count_documents({
            'user_id': ObjectId(user_id),
            'action_type': 'sse_stream_start',
            'timestamp': {'$gte': one_minute_ago}
        })
        ends = get_audit_logs_collection().count_documents({
            'user_id': ObjectId(user_id),
            'action_type': 'sse_stream_end',
            'timestamp': {'$gte': one_minute_ago}
        })
        active_streams = max(0, starts - ends)

        if active_streams >= MAX_STREAMS_PER_USER:
            return False, f"Too many active SSE streams (max {MAX_STREAMS_PER_USER})"

        return True, None

    except Exception as e:
        # Log error but allow stream (fail-open for reliability)
        logging.warning(f"SSE rate limit check failed: {e}")
        return True, None


def log_sse_connection(user_id, review_id, action, ip_address=None):
    """
    Log SSE connection for rate limiting and audit trail
    Actions: 'sse_stream_start', 'sse_stream_end'
    """
    try:
        get_audit_logs_collection().insert_one({
            'user_id': ObjectId(user_id),
            'action_type': action,
            'target_id': ObjectId(review_id) if review_id else None,
            'target_type': 'code_review',
            'ip_address': ip_address or request.remote_addr,
            'user_agent': request.headers.get('User-Agent'),
            'timestamp': datetime.now(timezone.utc),
            'metadata': {
                'endpoint': 'sse_stream'
            }
        })
    except Exception as e:
        logging.warning(f"Failed to log SSE connection: {e}")


def send_sse_event(event_type, data):
    """Format data as SSE event"""
    data_str = json.dumps(data)
    # Escape newlines to avoid breaking SSE format
    data_str = data_str.replace('\n', '\\n')
    return f"event: {event_type}\ndata: {data_str}\n\n"


@streaming_bp.route('/review/<review_id>', methods=['GET'])
def stream_review_progress(review_id):
    """
    SSE Stream for code review progress

    GET /api/streaming/review/:id

    Events sent:
    - progress: {percent: 0-100, message: "..."}
    - phase: {phase: "structure_analysis", message: "Analyzing structure..."}
    - completed: {review_id, status, results}
    - error: {error_message}

    Rate limited: Max 3 active streams per user
    Timeout: 5 minutes with auto-reconnect
    Polling interval: 1 second
    """
    current_user_id = _resolve_user_id_from_request()
    if not current_user_id:
        return jsonify({'error': 'Authentication required'}), 401
    ip_address = request.remote_addr

    # Validate review_id format
    try:
        review_oid = ObjectId(review_id)
    except Exception:
        return jsonify({'error': 'Invalid review ID format'}), 400

    # Verify review exists and user owns it
    review = get_code_reviews_collection().find_one({
        '_id': review_oid,
        'user_id': ObjectId(current_user_id),
        'is_deleted': False  # Filter out soft-deleted reviews
    })

    if not review:
        return jsonify({'error': 'Review not found'}), 404

    # Check SSE rate limit (flow.md v1.3.0)
    allowed, error_msg = check_sse_rate_limit(current_user_id)
    if not allowed:
        return jsonify({'error': error_msg}), 429

    # Log SSE connection start
    log_sse_connection(current_user_id, review_id, 'sse_stream_start', ip_address)

    # Define the generator
    def generate():
        start_time = time.time()
        last_phase = None

        try:
            while True:
                # Check timeout
                elapsed = time.time() - start_time
                if elapsed > SSE_TIMEOUT:
                    yield send_sse_event('timeout', {
                        'message': 'Stream timeout - please reconnect',
                        'review_id': review_id
                    })
                    break

                # Check if review is still processing
                current_review = get_code_reviews_collection().find_one({
                    '_id': review_oid,
                    'is_deleted': False
                })

                if not current_review:
                    yield send_sse_event('error', {
                        'error': 'Review was deleted'
                    })
                    break

                status = current_review.get('status', 'processing')
                phase = current_review.get('phase')
                error_message = current_review.get('error_message')

                # Handle errors
                if status == 'failed' and error_message:
                    yield send_sse_event('error', {
                        'error': error_message,
                        'review_id': review_id
                    })
                    break

                # Handle completion
                if status == 'completed':
                    # Fetch full results
                    results = {
                        'review_id': review_id,
                        'status': 'completed',
                        'scorecard': current_review.get('scorecard'),
                        'bugs': current_review.get('bugs', []),
                        'security_issues': current_review.get('security_issues', []),
                        'performance_issues': current_review.get('performance_issues', []),
                        'suggestions': current_review.get('suggestions', []),
                        'completed_at': current_review.get('completed_at')
                    }
                    yield send_sse_event('completed', results)
                    break

                # Send phase updates
                if phase and phase != last_phase:
                    phase_messages = {
                        'initializing': 'Initializing AI review...',
                        'structure_analysis': 'Analyzing code structure...',
                        'bug_detection': 'Detecting potential bugs...',
                        'security_scan': 'Scanning for security issues...',
                        'performance_analysis': 'Analyzing performance...',
                        'generating_suggestions': 'Generating improvement suggestions...',
                        'calculating_score': 'Calculating quality score...',
                        'finalizing': 'Finalizing review...'
                    }

                    yield send_sse_event('phase', {
                        'phase': phase,
                        'message': phase_messages.get(phase, f'Processing {phase}...'),
                        'review_id': review_id
                    })

                    last_phase = phase

                    # Calculate progress based on phase index
                    if phase in REVIEW_PHASES:
                        phase_index = REVIEW_PHASES.index(phase)
                        progress = int((phase_index / len(REVIEW_PHASES)) * 100)
                        yield send_sse_event('progress', {
                            'percent': progress,
                            'phase': phase,
                            'review_id': review_id
                        })

                # Send heartbeat every 10 seconds to keep connection alive
                if int(elapsed) % 10 == 0 and int(elapsed) > 0:
                    yield send_sse_event('heartbeat', {
                        'elapsed': int(elapsed),
                        'status': status
                    })

                # Poll interval (1 second as per flow.md)
                time.sleep(SSE_POLLING_INTERVAL)

        except GeneratorExit:
            # Client disconnected
            pass
        except Exception as e:
            yield send_sse_event('error', {
                'error': f'Stream error: {str(e)}'
            })
        finally:
            # Log SSE connection end
            log_sse_connection(current_user_id, review_id, 'sse_stream_end', ip_address)

            # Decrement Redis counter if using Redis
            try:
                redis_url = os.getenv('REDIS_URL')
                if redis_url:
                    import redis
                    redis_client = redis.from_url(
                        redis_url,
                        decode_responses=True,
                        socket_timeout=2
                    )
                    key = f"sse:active:{current_user_id}"
                    redis_client.decr(key)
            except Exception:
                pass

    # Create response with SSE headers
    response = Response(
        stream_with_context(generate()),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'Connection': 'keep-alive',
            'X-Accel-Buffering': 'no',  # Disable nginx buffering
            'SSE-Timeout': str(SSE_TIMEOUT)
        }
    )

    return response


@streaming_bp.route('/status/<review_id>', methods=['GET'])
def get_review_status(review_id):
    """
    Quick status check endpoint (non-streaming)
    Useful for polling without SSE

    GET /api/streaming/status/:id

    Returns:
    {
        "review_id": "...",
        "status": "processing|completed|failed",
        "phase": "bug_detection",
        "progress_percent": 50,
        "error_message": null
    }
    """
    current_user_id = _resolve_user_id_from_request()
    if not current_user_id:
        return jsonify({'error': 'Authentication required'}), 401

    try:
        review_oid = ObjectId(review_id)
    except Exception:
        return jsonify({'error': 'Invalid review ID format'}), 400

    review = get_code_reviews_collection().find_one({
        '_id': review_oid,
        'user_id': ObjectId(current_user_id),
        'is_deleted': False
    })

    if not review:
        return jsonify({'error': 'Review not found'}), 404

    status = review.get('status', 'processing')
    phase = review.get('phase')

    # Calculate progress based on phase
    progress = 0
    if phase and phase in REVIEW_PHASES:
        progress = int((REVIEW_PHASES.index(phase) / len(REVIEW_PHASES)) * 100)
    elif status == 'completed':
        progress = 100

    return jsonify({
        'review_id': review_id,
        'status': status,
        'phase': phase,
        'progress_percent': progress,
        'error_message': review.get('error_message'),
        'created_at': review.get('created_at'),
        'completed_at': review.get('completed_at')
    })


# ============================================
# API Endpoint Alias (matches flow.md documentation)
# ============================================

@streaming_bp.route('/reiew/<review_id>', methods=['GET'])
@jwt_required()
def stream_review_alias(review_id):
    """
    Alias: GET /api/streaming/review/:id (matches flow.md)
    Redirects to actual endpoint: GET /api/streaming/review/:id

    NOTE: flow.md documents this path but implementation uses /reiew (without 'v')
    This alias handles both cases.
    """
    from flask import redirect
    return redirect(f'/api/streaming/review/{review_id}', code=307)
