from flask import Blueprint, request, jsonify, Response, stream_with_context
from flask_jwt_extended import jwt_required, get_jwt_identity as _get_jwt_identity


def get_jwt_identity():
    """Normalise JWT identity to a plain string regardless of token format."""
    identity = _get_jwt_identity()
    return identity['id'] if isinstance(identity, dict) else identity
from werkzeug.utils import secure_filename
import os
import logging
from datetime import datetime

from services.factory import ServiceFactory
from utils.ai_review import perform_ai_code_review, get_groq_client
from utils.predictive_analytics import predictor
from utils.timezone_utils import get_current_ist_time
from utils.mongodb_utils import MongoCodeReview
from utils.review_schema import validate_review_result, ReviewResultSchema, normalize_legacy_review
from exceptions.service_exceptions import (
    ValidationError as ServiceValidationError,
    NotFoundError,
    AIProcessingError
)
from exceptions.validation_exceptions import (
    ValidationError,
    InvalidInputError,
    InvalidFormatError,
    LengthValidationError
)
from exceptions.base_exception import BaseAIReviewerException
# Use enhanced CSRF protection middleware
from middleware.csrf import csrf_protected

reviews_bp = Blueprint('reviews_bp', __name__)
logger = logging.getLogger("refactorai.reviews")


def _get_user_id_from_request():
    """
    Return the current user ID from either:
    1. JWT Bearer token (normal app flow), or
    2. X-API-Key header (programmatic / CI-CD access).
    Returns None if neither is present or valid.
    """
    from routes.api_keys import verify_api_key as _verify_api_key
    from flask_jwt_extended import verify_jwt_in_request

    api_key_header = request.headers.get('X-API-Key', '').strip()
    if api_key_header:
        return _verify_api_key(api_key_header)

    try:
        verify_jwt_in_request()
        return get_jwt_identity()  # uses the normalised wrapper defined above
    except Exception:
        return None

# Get service instance
review_service = ServiceFactory.get_service('review')

def allowed_file(filename):
    ALLOWED_EXTENSIONS = {'.py', '.js', '.ts', '.jsx', '.tsx', '.java', '.cpp', '.c', '.h', '.cs', '.php', '.html', '.css', '.sql', '.go', '.rb', '.json', '.yaml', '.yml', '.xml', '.md'}
    return '.' in filename and any(filename.lower().endswith(ext) for ext in ALLOWED_EXTENSIONS)

def allowed_content_type(content_type):
    """Validate content type for file uploads"""
    ALLOWED_TYPES = {
        'text/plain',
        'text/x-python',
        'text/x-java-source',
        'text/javascript',
        'application/javascript',
        'application/json',
        'text/html',
        'text/css',
        'text/x-c',
        'text/x-c++',
        'text/xml',
        'text/x-yaml',
        'text/yaml'
    }
    return content_type in ALLOWED_TYPES

def validate_file_size(file):
    """Validate file size - maximum 1MB"""
    MAX_FILE_SIZE = 1 * 1024 * 1024  # 1MB
    file.seek(0, os.SEEK_END)
    file_size = file.tell()
    file.seek(0)  # Reset file pointer
    return file_size <= MAX_FILE_SIZE


@reviews_bp.route('/submit', methods=['POST'])
def submit_code():
    """
    Submit code for review
    POST /api/reviews/submit
    Supports both JSON and multipart/form-data (file upload).
    Auth: Bearer JWT token OR X-API-Key header.
    """
    try:
        current_user_id = _get_user_id_from_request()
        if not current_user_id:
            return jsonify({'error': 'Authentication required. Provide a Bearer token or X-API-Key header.'}), 401

        # Check if request contains form data or JSON
        if request.is_json:
            data = request.get_json()
            code = data.get('code', '').strip()
            language = data.get('language', 'python')
            review_type = data.get('review_type', 'quick')
            filename = data.get('filename', f'code_{get_current_ist_time().strftime("%Y%m%d_%H%M%S")}.py')
            title = (data.get('title') or '').strip()
        else:
            # Handle file upload
            if 'file' not in request.files:
                code = request.form.get('code', '').strip()
                language = request.form.get('language', 'python')
                review_type = request.form.get('review_type', 'quick')
                filename = request.form.get('filename', f'code_{get_current_ist_time().strftime("%Y%m%d_%H%M%S")}.py')
                title = (request.form.get('title') or '').strip()
            else:
                file = request.files['file']
                if file.filename == '':
                    return jsonify({'error': 'No file selected'}), 400

                # Validate file size
                if not validate_file_size(file):
                    return jsonify({'error': 'File size exceeds maximum of 1MB'}), 400

                # Validate content type
                if not allowed_content_type(file.content_type):
                    return jsonify({'error': f'File content type {file.content_type} not allowed'}), 400

                if file and allowed_file(file.filename):
                    filename = secure_filename(file.filename)
                    code = file.read().decode('utf-8')
                    language = os.path.splitext(filename)[1][1:]  # Get extension without the dot
                    review_type = request.form.get('review_type', 'quick')
                    title = (request.form.get('title') or '').strip()
                else:
                    return jsonify({'error': 'File type not allowed'}), 400

        if not code:
            return jsonify({'error': 'No code provided'}), 400

        # Validate code length (max 50,000 chars as per flow.md)
        if len(code) > 50000:
            return jsonify({'error': 'Code exceeds maximum length of 50,000 characters'}), 400

        if len(code) < 10:
            return jsonify({'error': 'Code must be at least 10 characters'}), 400

        # ATOMIC quota checking (flow.md v1.3.0 - prevents race conditions)
        from utils.mongodb_utils import check_and_increment_quota_atomic, create_code_review_document

        quota_result = check_and_increment_quota_atomic(current_user_id)

        if not quota_result['success']:
            # Handle user-not-found safely (missing quota fields)
            if quota_result.get('error') == 'User not found':
                return jsonify({
                    'error': 'User account not found',
                    'message': 'Unable to find your account for quota verification. Please log out and log in again.'
                }), 404

            # Quota exceeded - return error with details
            return jsonify({
                'error': 'Monthly quota exceeded',
                'message': quota_result.get('error', 'You have used your monthly quota of reviews.'),
                'quota': quota_result.get('quota', 0),
                'reviews_this_month': quota_result.get('reviews_this_month', 0),
                'subscription_tier': quota_result.get('subscription_tier', 'free'),
                'resets_on': '1st of next month (UTC)'
            }), 429

        # Create code review document with v1.3.0 fields
        review_data = {
            'title': title or filename,
            'filename': filename,
            'code': code,
            'language': language,
            'review_type': review_type,
            'project_id': request.form.get('project_id') if not request.is_json else request.json.get('project_id')
        }

        review_doc = create_code_review_document(current_user_id, review_data)
        review_id = str(review_doc['_id'])

        # In-app quota warning at 80 % threshold (best-effort, non-blocking)
        try:
            _used = quota_result.get('reviews_this_month', 0)
            _limit = quota_result.get('quota', 1)
            if _limit and (_used / _limit) >= 0.8:
                from utils.notifications import store_user_notification
                from datetime import datetime, timezone, timedelta
                _now = datetime.now(timezone.utc)
                _reset = ((_now.replace(day=1) + timedelta(days=32)).replace(day=1)).strftime('%B 1')
                _pct = int((_used / _limit) * 100)
                store_user_notification(
                    user_id=str(current_user_id),
                    title="Review Quota Warning",
                    message=f"You've used {_used}/{_limit} reviews this month ({_pct}%). Quota resets on {_reset}.",
                    notification_type="quota_warning",
                )
        except Exception:
            pass

        # Start background worker for AI processing
        from services.review_worker_service import start_review_worker
        start_review_worker(review_id)

        # Check PR assignment rules and notify assignee (non-blocking)
        try:
            import fnmatch as _fnmatch
            from utils.mongodb_utils import get_pr_assignment_rules_collection, get_users_collection
            _rules = list(get_pr_assignment_rules_collection().find(
                {'is_active': True}
            ).sort('created_at', 1))
            _matched = next(
                (r for r in _rules if _fnmatch.fnmatch(filename, r['path_pattern'])),
                None
            )
            if _matched and _matched.get('assignee_email'):
                _assignee = get_users_collection().find_one(
                    {'email': _matched['assignee_email']}
                )
                if _assignee:
                    from utils.notifications import store_user_notification
                    store_user_notification(
                        user_id=str(_assignee['_id']),
                        title='Review Assigned to You',
                        message=(
                            f'A code review for "{filename}" has been assigned to you '
                            f'via rule "{_matched["name"]}" ({_matched["review_type"]} review).'
                        ),
                        notification_type='review_assigned',
                        related_id=review_id
                    )
        except Exception:
            pass  # Never block the submission on notification failure

        # Log action
        from utils.audit_logger import log_review_action, AuditAction
        log_review_action(current_user_id, AuditAction.REVIEW_SUBMIT, review_id, {
            'language': language,
            'review_type': review_type
        })

        return jsonify({
            'message': 'Code submitted successfully',
            'review_id': review_id,
            'status': 'processing',
            'subscription_tier': quota_result['subscription_tier'],
            'remaining_quota': quota_result['quota'] - quota_result['reviews_this_month']
        }), 201

    except (ValidationError, InvalidInputError, InvalidFormatError, LengthValidationError, ServiceValidationError) as e:
        return jsonify({'error': str(e)}), 400
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        logger.exception(f"Unexpected error in submit_code for user_id={get_jwt_identity()}: {str(e)}")
        return jsonify({'error': 'An unexpected error occurred'}), 500

@reviews_bp.route('/review/<submission_id>', methods=['POST'])
@jwt_required()
@csrf_protected
def trigger_ai_review(submission_id):
    """
    Trigger AI code review for a submission
    POST /api/reviews/review/<submission_id>
    """
    try:
        current_user_id = get_jwt_identity()

        # Get the review first to verify ownership
        review = review_service.get_by_id(submission_id)

        # Check if user owns this review - use ObjectId comparison
        from bson import ObjectId
        try:
            review_user_id = review.get('user_id')
            # Handle both string and ObjectId user_ids
            if isinstance(review_user_id, ObjectId):
                review_user_id = str(review_user_id)
            if review_user_id != current_user_id:
                return jsonify({'error': 'Unauthorized'}), 403
        except Exception:
            return jsonify({'error': 'Unauthorized'}), 403

        # Check if review is already completed
        if review.get('status') in ['completed', 'processing']:
            return jsonify({'message': f'Review already {review.get("status")}'}), 200

        # Use service layer to trigger AI review
        result = review_service.trigger_ai_review(submission_id)

        return jsonify({
            'message': 'Code review completed successfully',
            'submission_id': submission_id,
            'status': result['data']['status'],
            'review_result': result['data'].get('result', {})
        }), 200

    except NotFoundError as e:
        return jsonify({'error': str(e)}), 404
    except AIProcessingError as e:
        return jsonify({'error': str(e)}), 500
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'An unexpected error occurred'}), 500
@reviews_bp.route('/review/<submission_id>/stream', methods=['GET'])
@jwt_required()
def stream_review(submission_id):
    current_user_id = get_jwt_identity()
    
    # Directly fetch the submission by ID from MongoDB
    from utils.mongodb_utils import code_reviews_collection
    from bson import ObjectId
    
    try:
        submission_doc = code_reviews_collection().find_one({
            '_id': ObjectId(submission_id),
            'user_id': ObjectId(current_user_id)
        })
    except Exception:
        return jsonify({'error': 'Invalid submission ID'}), 400
    
    if not submission_doc:
        return jsonify({'error': 'Review submission not found'}), 404
    
    if submission_doc.get('status') in ['completed', 'processing']:
        # If already done, we can't really stream the past. 
        # But we could return the result if completed.
        if submission_doc.get('status') == 'completed':
             return jsonify({'message': 'Review already completed', 'status': 'completed'}), 200
    
    # Update status to processing
    # We use a try/except block to handle DB updates safely
    try:
        MongoCodeReview.update_status(str(submission_doc['_id']), 'processing', started_at=get_current_ist_time())
    except Exception as e:
        return jsonify({'error': f'Database error: {str(e)}'}), 500

    def generate_review_stream():
        try:
            code = submission_doc.get('code', '')
            language = submission_doc.get('language', 'python')
            review_type = submission_doc.get('review_type', 'quick')
            
            # Start the streaming review
            # perform_ai_code_review returns a generator when stream=True
            stream_gen = perform_ai_code_review(code, language, review_type, stream=True)
            
            full_response = ""
            
            for chunk in stream_gen:
                if chunk:
                    full_response += chunk
                    # Send chunk as SSE
                    # Replace newlines to avoid breaking SSE format
                    safe_chunk = chunk.replace('\n', '\\n')
                    yield f"data: {safe_chunk}\n\n"
            
            # After streaming is done, parse the full response with the same
            # JSON-first logic used by the non-streaming path.
            from utils.ai_review import _build_result
            final_result = _build_result(full_response, code, language, review_type)
            
            # Save to database
            predictive_analytics = predictor.get_predictive_analytics(code)
            MongoCodeReview.update_with_results(str(submission_doc['_id']), final_result, predictive_analytics)
            
            # Send a specific event to signal completion
            import json
            yield f"event: done\ndata: {json.dumps({'status': 'completed', 'review_result': final_result})}\n\n"
            
        except Exception as e:
            # Handle errors during streaming
            MongoCodeReview.update_status(str(submission_doc['_id']), 'failed', completed_at=get_current_ist_time())
            yield f"event: error\ndata: {str(e)}\n\n"

    return Response(stream_with_context(generate_review_stream()), mimetype='text/event-stream')
@reviews_bp.route('/retry/<review_id>', methods=['POST'])
@jwt_required()
@csrf_protected
def retry_review(review_id):
    """
    Retry a failed review — no quota deduction (quota was rolled back on failure).
    POST /api/reviews/retry/<review_id>
    """
    try:
        current_user_id = get_jwt_identity()
        from bson import ObjectId
        from utils.mongodb_utils import get_code_reviews_collection, update_code_review_status

        try:
            oid = ObjectId(review_id)
        except Exception:
            return jsonify({'error': 'Invalid review ID'}), 400

        review = get_code_reviews_collection().find_one({'_id': oid})
        if not review:
            return jsonify({'error': 'Review not found'}), 404

        review_user_id = review.get('user_id')
        if isinstance(review_user_id, ObjectId):
            review_user_id = str(review_user_id)
        if review_user_id != current_user_id:
            return jsonify({'error': 'Unauthorized'}), 403

        if review.get('status') != 'failed':
            return jsonify({'error': f'Only failed reviews can be retried (current status: {review.get("status")})'}), 400

        # Reset to processing so the worker can pick it up
        update_code_review_status(review_id, 'processing')

        from services.review_worker_service import start_review_worker
        start_review_worker(review_id)

        return jsonify({
            'message': 'Review retry started',
            'review_id': review_id,
            'status': 'processing',
        }), 200

    except Exception as e:
        logger.exception(f"Unexpected error in retry_review: {e}")
        return jsonify({'error': 'An unexpected error occurred'}), 500


@reviews_bp.route('/submissions', methods=['GET'])
@jwt_required()
def get_submissions():
    """
    Get user's code review submissions with pagination (Optimized with $facet)
    GET /api/reviews/submissions?page=1&per_page=10

    Performance: Single $facet aggregation returns data + stats in one DB round-trip
    """
    try:
        current_user_id = get_jwt_identity()

        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)

        # Calculate skip value for pagination
        skip = (page - 1) * per_page

        # Use optimized $facet aggregation method (single DB query)
        result = review_service.get_user_reviews_with_stats(current_user_id, limit=per_page, skip=skip)

        submissions = result.get('submissions', [])
        total = result.get('total', 0)
        backend_stats = result.get('stats', {})

        # Format submissions for response
        formatted_submissions = []
        for review in submissions:
            created_at = review.get('created_at')
            completed_at = review.get('completed_at')

            # Include scorecard so the frontend can render quality trend / scores
            scorecard = review.get('scorecard') or {}
            formatted_submissions.append({
                'id': review.get('id'),
                'filename': review.get('filename') or review.get('title', ''),
                'language': review.get('language', 'python'),
                'review_type': review.get('review_type', 'quick'),
                'status': review.get('status', 'submitted'),
                'error_message': review.get('error_message') or None,
                'scorecard': scorecard,
                'overall_score': scorecard.get('overall_score', 0) if scorecard else 0,
                'created_at': created_at.strftime("%d %b %Y, %I:%M %p IST") if created_at and hasattr(created_at, 'strftime') else str(created_at) if created_at else None,
                'completed_at': completed_at.strftime("%d %b %Y, %I:%M %p IST") if completed_at and hasattr(completed_at, 'strftime') else str(completed_at) if completed_at else None
            })

        return jsonify({
            'submissions': formatted_submissions,
            'total': total,
            'pages': (total + per_page - 1) // per_page,
            'current_page': page,
            'stats': backend_stats
        }), 200

    except Exception as e:
        return jsonify({'error': f'Failed to retrieve submissions: {str(e)}'}), 500

@reviews_bp.route('/submission/<submission_id>', methods=['GET'])
@jwt_required()
def get_submission(submission_id):
    """
    Get a specific submission by ID
    GET /api/reviews/submission/<submission_id>
    """
    try:
        current_user_id = get_jwt_identity()

        # Use service layer to get review
        review = review_service.get_by_id(submission_id)

        # Check if user owns this review
        from bson import ObjectId
        try:
            review_user_id = review.get('user_id')
            if isinstance(review_user_id, ObjectId):
                review_user_id = str(review_user_id)
            if str(review_user_id) != str(current_user_id):
                return jsonify({'error': 'Unauthorized'}), 403
        except Exception:
            return jsonify({'error': 'Unauthorized'}), 403

        # Support both canonical review_result and legacy review shapes.
        review_result = normalize_legacy_review(review)

        # Validate review_result structure (only enforce for completed reviews)
        if review.get('status') == 'completed':
            is_valid, errors = validate_review_result(review_result)
            if not is_valid:
                logger.warning(f"Review {submission_id} has invalid schema: {errors}")
                # Don't return 500 — still serve the data, frontend handles gracefully

        # Use top-level scorecard as the authoritative source when available.
        # The worker stores it directly via update_data.update(results) which skips
        # schema normalisation. This prevents _default_scorecard() (all zeros) from
        # replacing real scores that may have been lost in the from_dict() round-trip.
        if review.get('status') == 'completed':
            raw_scorecard = review.get('scorecard')
            if isinstance(raw_scorecard, dict) and raw_scorecard.get('overall_score', 0) > 0:
                review_result['scorecard'] = raw_scorecard
                review_result['overall_score'] = raw_scorecard.get('overall_score', review_result.get('overall_score', 0))
            # Log for diagnostics
            logger.info(
                f"[get_submission] id={submission_id} "
                f"raw_scorecard={raw_scorecard} "
                f"review_result_scorecard={review_result.get('scorecard')}"
            )

        # Prefer top-level predictive_analytics (written directly by the worker with
        # camelCase keys).  Fall back to what normalize_legacy_review embedded, then
        # to the zero-filled default.
        predictive_analytics = (
            review.get('predictive_analytics')
            or review_result.get('predictive_analytics')
            or ReviewResultSchema._default_predictive_analytics()
        )
        # Also propagate it into review_result so the frontend can read
        # it from d.review_result.predictive_analytics consistently.
        if predictive_analytics:
            review_result['predictive_analytics'] = predictive_analytics

        # Use top-level detailed_explanations if review_result has empty/default ones.
        # The worker spreads results (including detailed_explanations) to the top level.
        raw_de = review.get('detailed_explanations')
        if isinstance(raw_de, dict) and raw_de:
            # Check if it's non-trivial (at least one section has a real explanation)
            has_real_explanations = any(
                isinstance(v, dict) and v.get('explanation', '').lower()
                not in ('no analysis available', 'analysis not available', '')
                for v in raw_de.values()
            )
            if has_real_explanations:
                review_result['detailed_explanations'] = raw_de

        # Format dates
        created_at = review.get('created_at')
        completed_at = review.get('completed_at')

        return jsonify({
            'id': review.get('id'),
            'filename': review.get('filename') or review.get('title', ''),
            'language': review.get('language', 'python'),
            'review_type': review.get('review_type', 'quick'),
            'status': review.get('status', 'submitted'),
            'error_message': review.get('error_message') or None,
            'code': review.get('code', ''),
            'review_result': review_result,
            'predictive_analytics': predictive_analytics,
            'created_at': created_at.strftime("%d %b %Y, %I:%M %p IST") if created_at and hasattr(created_at, 'strftime') else str(created_at) if created_at else None,
            'completed_at': completed_at.strftime("%d %b %Y, %I:%M %p IST") if completed_at and hasattr(completed_at, 'strftime') else str(completed_at) if completed_at else None
        }), 200

    except NotFoundError as e:
        return jsonify({'error': str(e)}), 404
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'An unexpected error occurred'}), 500

@reviews_bp.route('/report/<submission_id>', methods=['GET'])
@jwt_required()
def download_report(submission_id):
    """
    Download review report (returns JSON data for now, PDF generation to be implemented)
    GET /api/reviews/report/<submission_id>
    """
    try:
        current_user_id = get_jwt_identity()

        # Use service layer to get review
        review = review_service.get_by_id(submission_id)

        # Check if user owns this review
        from bson import ObjectId
        try:
            review_user_id = review.get('user_id')
            if isinstance(review_user_id, ObjectId):
                review_user_id = str(review_user_id)
            if str(review_user_id) != str(current_user_id):
                return jsonify({'error': 'Unauthorized'}), 403
        except Exception:
            return jsonify({'error': 'Unauthorized'}), 403

        if review.get('status') != 'completed':
            return jsonify({'error': 'Review not completed yet'}), 400

        # Format dates
        created_at = review.get('created_at')
        completed_at = review.get('completed_at')

        # Support both canonical review_result and legacy review shapes.
        review_result = normalize_legacy_review(review)

        return jsonify({
            'submission_id': review.get('id'),
            'filename': review.get('filename') or review.get('title', ''),
            'language': review.get('language', 'python'),
            'review_type': review.get('review_type', 'quick'),
            'review_result': review_result,
            'predictive_analytics': review.get('predictive_analytics') or ReviewResultSchema._default_predictive_analytics(),
            'created_at': created_at.strftime("%d %b %Y, %I:%M %p IST") if created_at and hasattr(created_at, 'strftime') else str(created_at) if created_at else None,
            'completed_at': completed_at.strftime("%d %b %Y, %I:%M %p IST") if completed_at and hasattr(completed_at, 'strftime') else str(completed_at) if completed_at else None
        }), 200

    except NotFoundError as e:
        return jsonify({'error': str(e)}), 404
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'An unexpected error occurred'}), 500


@reviews_bp.route('/share/<review_id>', methods=['POST'])
@jwt_required()
@csrf_protected
def create_share_link(review_id):
    """
    Generate a public read-only share token for a completed review.
    POST /api/reviews/share/<review_id>
    Returns: { share_url, share_token }
    """
    try:
        current_user_id = get_jwt_identity()
        import secrets as _secrets
        from bson import ObjectId
        from utils.mongodb_utils import get_code_reviews_collection
        from datetime import datetime, timezone

        try:
            oid = ObjectId(review_id)
        except Exception:
            return jsonify({'error': 'Invalid review ID'}), 400

        review = get_code_reviews_collection().find_one({'_id': oid})
        if not review:
            return jsonify({'error': 'Review not found'}), 404

        review_user_id = review.get('user_id')
        if isinstance(review_user_id, ObjectId):
            review_user_id = str(review_user_id)
        if review_user_id != current_user_id:
            return jsonify({'error': 'Unauthorized'}), 403

        if review.get('status') != 'completed':
            return jsonify({'error': 'Only completed reviews can be shared'}), 400

        # Reuse existing token or create a new one
        share_token = review.get('share_token') or _secrets.token_urlsafe(24)
        get_code_reviews_collection().update_one(
            {'_id': oid},
            {'$set': {'share_token': share_token, 'shared_at': datetime.now(timezone.utc)}}
        )

        frontend_url = os.getenv('FRONTEND_URL', 'http://localhost:3000')
        return jsonify({
            'share_token': share_token,
            'share_url': f"{frontend_url}/shared/{share_token}",
        }), 200

    except Exception as e:
        logger.exception(f"Unexpected error in create_share_link: {e}")
        return jsonify({'error': 'An unexpected error occurred'}), 500


@reviews_bp.route('/shared/<share_token>', methods=['GET'])
def get_shared_review(share_token):
    """
    Public endpoint — return a read-only view of a shared review (no auth required).
    GET /api/reviews/shared/<share_token>
    """
    try:
        from utils.mongodb_utils import get_code_reviews_collection
        from utils.review_schema import normalize_legacy_review

        review = get_code_reviews_collection().find_one({'share_token': share_token, 'status': 'completed'})
        if not review:
            return jsonify({'error': 'Shared review not found or not available'}), 404

        review_result = normalize_legacy_review(review)
        created_at = review.get('created_at')

        return jsonify({
            'filename': review.get('filename') or review.get('title', 'Shared Review'),
            'language': review.get('language', 'unknown'),
            'review_type': review.get('review_type', 'quick'),
            'review_result': review_result,
            'created_at': created_at.strftime("%d %b %Y") if created_at and hasattr(created_at, 'strftime') else str(created_at) if created_at else None,
        }), 200

    except Exception as e:
        logger.exception(f"Error in get_shared_review: {e}")
        return jsonify({'error': 'An unexpected error occurred'}), 500


@reviews_bp.route('/chat', methods=['POST'])
@jwt_required()
@csrf_protected
def chat_with_ai():
    """Generic AI chat endpoint used by the frontend Chat component."""
    _current_user_id = get_jwt_identity()  # kept for future personalization/auditing

    data = request.get_json() or {}
    message = (data.get('message') or '').strip()
    code_context = (data.get('code_context') or '').strip()
    review_context = (data.get('review_context') or '').strip()[:2000]  # brief summary, capped

    if not message:
        return jsonify({'error': 'Message is required'}), 400

    # Input validation to prevent abuse
    if len(message) > 5000:
        return jsonify({'error': 'Message is too long (max 5000 characters)'}), 400
    if code_context and len(code_context) > 10000:
        return jsonify({'error': 'Code context is too long (max 10000 characters)'}), 400

    # Basic sanitization - remove potentially harmful HTML/JS patterns
    import re
    html_pattern = re.compile(r'<[^>]+>')
    if html_pattern.search(message):
        return jsonify({'error': 'Message contains invalid characters'}), 400

    client = get_groq_client()
    if not client:
        # Graceful fallback if GROQ_API_KEY is not configured
        fallback = (
            "AI chat is not configured on the server (missing GROQ_API_KEY). "
            "Please contact the administrator to enable AI chat."
        )
        return jsonify({'response': fallback}), 200

    # Build a prompt that includes optional code context
    prompt_parts = [
        "You are an experienced senior software engineer helping a developer.",
        "Answer clearly and precisely. When relevant, suggest concrete code changes.",
    ]

    if review_context:
        prompt_parts.append(
            "Here is a summary of the user's recent code reviews. "
            "Use this for context to give more relevant, personalised advice."
        )
        prompt_parts.append(f"Recent review history:\n{review_context}")

    if code_context:
        prompt_parts.append(
            "Here is some code context provided by the user. Use it when answering, "
            "but do not repeat it verbatim unless necessary."
        )
        prompt_parts.append(f"Code context:\n```\n{code_context}\n```")

    prompt_parts.append("User question:")
    prompt_parts.append(message)

    full_prompt = "\n\n".join(prompt_parts)

    try:
        chat_completion = client.chat.completions.create(
            messages=[
                {
                    "role": "user",
                    "content": full_prompt,
                }
            ],
            model="qwen/qwen3-32b",
            temperature=0.4,
            max_tokens=1024,
        )

        answer = chat_completion.choices[0].message.content
        return jsonify({'response': answer}), 200
    except Exception as e:
        # Log for debugging, but return a friendly message to the client
        logging.error(f"Error in /api/reviews/chat: {str(e)}")
        fallback = "Sorry, I couldn't process your request right now. Please try again later."
        return jsonify({'response': fallback}), 200


@reviews_bp.route('/export', methods=['GET'])
@jwt_required()
def export_reviews():
    """
    Export user's completed reviews as CSV.
    GET /api/reviews/export?format=csv&limit=100
    """
    import csv
    import io
    from flask import Response
    from bson import ObjectId
    from utils.mongodb_utils import get_code_reviews_collection

    current_user_id = get_jwt_identity()

    try:
        limit = min(request.args.get('limit', 100, type=int), 500)

        reviews = list(
            get_code_reviews_collection()
            .find({
                'user_id': ObjectId(current_user_id),
                'is_deleted': {'$ne': True},
                'status': 'completed'
            })
            .sort('created_at', -1)
            .limit(limit)
        )

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            'Review ID', 'Filename', 'Language', 'Review Type',
            'Overall Score', 'Code Quality', 'Security', 'Performance',
            'Maintainability', 'Created At', 'Completed At'
        ])

        for review in reviews:
            scorecard = review.get('scorecard') or {}
            writer.writerow([
                str(review['_id']),
                review.get('filename', ''),
                review.get('language', ''),
                review.get('review_type', ''),
                scorecard.get('overall_score', 0),
                scorecard.get('code_quality', 0),
                scorecard.get('security', 0),
                scorecard.get('performance', 0),
                scorecard.get('maintainability', 0),
                review.get('created_at', '').isoformat() if hasattr(review.get('created_at'), 'isoformat') else '',
                review.get('completed_at', '').isoformat() if hasattr(review.get('completed_at'), 'isoformat') else '',
            ])

        output.seek(0)
        return Response(
            output.getvalue(),
            mimetype='text/csv',
            headers={'Content-Disposition': 'attachment; filename=reviews_export.csv'}
        )

    except Exception as e:
        logger.exception(f"Unexpected error in export_reviews: {e}")
        return jsonify({'error': 'Failed to export reviews'}), 500


@reviews_bp.route('/insights', methods=['GET'])
@jwt_required()
def get_personal_insights():
    """
    GET /api/reviews/insights
    Returns personal analytics insights aggregated from the user's review history.
    """
    from collections import Counter
    from bson import ObjectId
    from utils.mongodb_utils import get_code_reviews_collection

    uid = get_jwt_identity()

    try:
        reviews = list(
            get_code_reviews_collection()
            .find({'user_id': ObjectId(uid), 'status': 'completed', 'is_deleted': {'$ne': True}})
            .sort('created_at', -1)
            .limit(50)
        )

        if not reviews:
            return jsonify({'insights': None}), 200

        # Most reviewed language / type
        langs = Counter(r.get('language', 'unknown') for r in reviews)
        types = Counter(r.get('review_type', 'quick') for r in reviews)
        top_lang = langs.most_common(1)[0]
        top_type = types.most_common(1)[0]

        # Score trend: last 5 vs prior 5
        def _avg(rs):
            scores = []
            for r in rs:
                sc = r.get('scorecard') or {}
                vals = [v for v in sc.values() if isinstance(v, (int, float)) and v > 0]
                if vals:
                    scores.append(sum(vals) / len(vals))
            return round(sum(scores) / len(scores)) if scores else 0

        scored = [r for r in reviews if r.get('scorecard')]
        recent_avg = _avg(scored[:5])
        prev_avg   = _avg(scored[5:10])

        # Most common suggestion type across last 20 reviews
        stype_counter = Counter()
        total_suggestions = 0
        for r in reviews[:20]:
            rr = r.get('review_result') or {}
            for s in rr.get('aiSuggestions', []):
                stype_counter[s.get('type') or s.get('severity') or 'general'] += 1
                total_suggestions += 1

        top_suggestion = stype_counter.most_common(1)[0] if stype_counter else ('general', 0)
        n_recent = min(len(reviews), 20)

        return jsonify({'insights': {
            'total_reviews':           len(reviews),
            'top_language':            top_lang[0],
            'top_language_count':      top_lang[1],
            'top_review_type':         top_type[0],
            'top_review_type_count':   top_type[1],
            'recent_avg_score':        recent_avg,
            'prev_avg_score':          prev_avg,
            'trend_delta':             recent_avg - prev_avg if scored[5:10] else 0,
            'top_suggestion_type':     top_suggestion[0],
            'top_suggestion_count':    top_suggestion[1],
            'avg_suggestions_per_review': round(total_suggestions / n_recent) if n_recent else 0,
        }}), 200

    except Exception as e:
        logger.exception(f"Error in get_personal_insights: {e}")
        return jsonify({'error': 'Failed to fetch insights'}), 500


@reviews_bp.route('/<review_id>', methods=['DELETE'])
@jwt_required()
@csrf_protected
def delete_review(review_id):
    """
    Soft delete a code review (flow.md v1.3.0 specification)
    DELETE /api/reviews/:id

    This performs a SOFT DELETE (sets is_deleted=true) instead of removing the document.
    This preserves:
    - Audit trail
    - Worker safety (background workers won't error on missing docs)
    - Compliance requirements
    - Recovery capability

    All review queries filter out is_deleted=true documents.
    """
    try:
        current_user_id = get_jwt_identity()

        # Verify review exists and user owns it
        from bson import ObjectId
        from utils.mongodb_utils import get_code_reviews_collection, soft_delete_code_review

        # Validate review_id format
        try:
            review_oid = ObjectId(review_id)
        except Exception:
            return jsonify({'error': 'Invalid review ID format'}), 400

        # Also validate current_user_id format
        try:
            ObjectId(current_user_id)
        except Exception:
            return jsonify({'error': 'Invalid user ID format'}), 400

        review = get_code_reviews_collection().find_one({
            '_id': review_oid,
            'user_id': ObjectId(current_user_id)
        })

        if not review:
            return jsonify({'error': 'Review not found'}), 404

        # Perform soft delete
        success = soft_delete_code_review(review_id)

        if success:
            # Log the deletion
            from utils.audit_logger import log_review_action, AuditAction
            log_review_action(current_user_id, AuditAction.REVIEW_DELETE, review_id)

            return jsonify({
                'message': 'Review deleted successfully',
                'review_id': review_id
            }), 200
        else:
            return jsonify({'error': 'Failed to delete review'}), 500

    except Exception as e:
        return jsonify({'error': f'Failed to delete review: {str(e)}'}), 500


# ============================================
# API Endpoint Aliases (matches flow.md documentation)
# ============================================

@reviews_bp.route('', methods=['POST'])
@jwt_required()
@csrf_protected
def submit_code_alias():
    """
    Alias: POST /api/reviews (matches flow.md)
    Redirects to actual endpoint: POST /api/reviews/submit
    """
    from flask import request as req, redirect

    # For demo: simply forward the request to the actual endpoint
    # This keeps documentation valid while implementation uses /submit suffix
    if req.is_json:
        data = req.get_json()
        return submit_code()
    else:
        return submit_code()


@reviews_bp.route('/<id>', methods=['GET'])
@jwt_required()
def get_review_alias(id):
    """
    Alias: GET /api/reviews/:id (matches flow.md)
    Redirects to actual endpoint: GET /api/reviews/submission/:id
    """
    from flask import redirect
    return redirect(f'/api/reviews/submission/{id}', code=307)


@reviews_bp.route('/<id>/results', methods=['GET'])
@jwt_required()
def get_review_results_alias(id):
    """
    Alias: GET /api/reviews/:id/results (matches flow.md)
    Redirects to actual endpoint: GET /api/reviews/report/:id
    """
    from flask import redirect
    return redirect(f'/api/reviews/report/{id}', code=307)
