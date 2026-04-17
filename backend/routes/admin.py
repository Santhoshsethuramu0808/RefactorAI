from flask import Blueprint, request, jsonify, Response
from flask_jwt_extended import jwt_required, get_jwt_identity, verify_jwt_in_request, decode_token
from datetime import datetime, timedelta
import queue
import json

from services.factory import ServiceFactory
from exceptions.service_exceptions import (
    ValidationError as ServiceValidationError,
    NotFoundError,
    ForbiddenError
)
from exceptions.validation_exceptions import (
    ValidationError,
    InvalidInputError,
    InvalidFormatError,
    LengthValidationError
)
from exceptions.base_exception import BaseAIReviewerException
from utils.cache import get_cache_manager, CacheTTL, CacheKeys
from middleware.security import csrf_protected
from middleware.rbac import role_required

admin_bp = Blueprint('admin_bp', __name__)

# Get service instance
admin_service = ServiceFactory.get_service('admin')


def _resolve_user_id_from_request():
    """Resolve user id from standard JWT or token query param (SSE compatibility)."""
    try:
        verify_jwt_in_request(optional=True)
        identity = get_jwt_identity()
        if identity:
            return identity
    except Exception:
        pass

    token = request.args.get('token')
    if not token:
        return None

    try:
        decoded = decode_token(token)
        return decoded.get('sub')
    except Exception:
        return None

@admin_bp.route('/users', methods=['GET'])
@jwt_required()
@role_required('admin')
def get_all_users():
    """
    Get all users (admin only)
    GET /api/admin/users?page=1&per_page=10&search=

    Logs admin access to audit_logs (flow.md v1.3.0 requirement)
    """
    try:
        current_user_id = get_jwt_identity()

        # Validate pagination bounds
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        search = request.args.get('search', '')

        # Enforce maximum per_page to prevent DoS
        if per_page > 100:
            per_page = 100
        if page < 1:
            page = 1

        # Calculate skip for pagination
        skip = (page - 1) * per_page

        # Use service layer to get users (with admin validation)
        users = admin_service.get_all_users(limit=per_page, skip=skip, requester_id=current_user_id)

        # Log admin access to user data (flow.md v1.3.0)
        from utils.audit_logger import log_admin_action
        log_admin_action(
            current_user_id,
            'view_users',
            metadata={
                'page': page,
                'per_page': per_page,
                'search': search
            }
        )

        # Format response
        users_response = []
        for user in users:
            created_at = user.get('created_at')
            last_login_at = user.get('last_login_at')

            users_response.append({
                'id': user.get('id'),
                'email': user.get('email'),
                'first_name': user.get('first_name'),
                'last_name': user.get('last_name'),
                'role': user.get('role', 'user'),
                'is_active': user.get('is_active', True),
                'created_at': created_at.isoformat() if created_at and hasattr(created_at, 'isoformat') else str(created_at) if created_at else None,
                'last_login_at': last_login_at.isoformat() if last_login_at and hasattr(last_login_at, 'isoformat') else None
            })

        # Get total count (would need a separate method or refactor)
        # For now, we'll return the count of users returned
        total = len(users)

        return jsonify({
            'users': users_response,
            'total': total,
            'pages': (total + per_page - 1) // per_page,
            'current_page': page
        }), 200

    except ForbiddenError as e:
        return jsonify({'error': str(e)}), 403
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'An unexpected error occurred'}), 500

@admin_bp.route('/users/<user_id>', methods=['PUT'])
@jwt_required()
@role_required('admin')
@csrf_protected
def update_user(user_id):
    """
    Update user information (admin only)
    PUT /api/admin/users/<user_id>
    Body: { role?, is_active? }
    Invalidates analytics cache on user update (Phase 9)
    """
    try:
        current_user_id = get_jwt_identity()

        data = request.get_json()

        # Build update data
        update_data = {}
        if 'role' in data:
            update_data['role'] = data['role']
        if 'is_active' in data:
            update_data['is_active'] = data['is_active']

        # Use service layer to update user
        result = admin_service.update_user(user_id, update_data)

        # Invalidate analytics cache (Phase 9)
        cache_mgr = get_cache_manager()
        cache_mgr.delete(f"{CacheKeys.SYSTEM_STATS}:admin_analytics")

        return jsonify({
            'message': 'User updated successfully',
            'user': result['data']
        }), 200

    except ForbiddenError as e:
        return jsonify({'error': str(e)}), 403
    except NotFoundError as e:
        return jsonify({'error': str(e)}), 404
    except (ValidationError, InvalidInputError, InvalidFormatError, LengthValidationError, ServiceValidationError) as e:
        return jsonify({'error': str(e)}), 400
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'An unexpected error occurred'}), 500


# New endpoints for Phase 7 - Admin Dashboard Enhancements

@admin_bp.route('/users/<user_id>/role', methods=['PUT'])
@jwt_required()
@role_required('admin')
@csrf_protected
def change_user_role(user_id):
    """
    Change user role (admin only) - Phase 7
    PUT /api/admin/users/<user_id>/role
    Body: { role }

    Logs admin access to audit_logs (flow.md v1.3.0 requirement)
    """
    try:
        current_user_id = get_jwt_identity()

        data = request.get_json()
        new_role = data.get('role')

        if not new_role:
            return jsonify({'error': 'Role is required'}), 400

        # Use service layer to change role
        result = admin_service.change_user_role(user_id, new_role)

        # Log admin role change (flow.md v1.3.0)
        from utils.audit_logger import log_admin_action
        log_admin_action(
            current_user_id,
            'change_role',
            target_id=user_id,
            target_type='user',
            metadata={
                'new_role': new_role,
                'previous_role': result.get('previous_role')
            }
        )

        return jsonify(result), 200

    except ForbiddenError as e:
        return jsonify({'error': str(e)}), 403
    except NotFoundError as e:
        return jsonify({'error': str(e)}), 404
    except (ValidationError, InvalidInputError, InvalidFormatError, LengthValidationError, ServiceValidationError) as e:
        return jsonify({'error': str(e)}), 400
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'An unexpected error occurred'}), 500


@admin_bp.route('/audit-logs', methods=['GET'])
@jwt_required()
@role_required('admin')
def get_audit_logs():
    """
    Get audit logs with filtering (admin only) - Phase 7
    GET /api/admin/audit-logs?page=1&per_page=100&action_type=&user_id=&start_date=&end_date=
    """
    try:
        current_user_id = get_jwt_identity()

        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 100, type=int)
        action_type = request.args.get('action_type')
        user_id = request.args.get('user_id')
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')

        # Validate pagination
        if page < 1:
            page = 1
        if per_page < 1 or per_page > 100:
            per_page = 100

        # Use service layer to get audit logs
        result = admin_service.get_audit_logs(
            page=page,
            per_page=per_page,
            action_type=action_type,
            user_id=user_id,
            start_date=start_date,
            end_date=end_date
        )

        return jsonify(result), 200

    except ForbiddenError as e:
        return jsonify({'error': str(e)}), 403
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'Failed to fetch audit logs'}), 500


@admin_bp.route('/bulk-action', methods=['POST'])
@jwt_required()
@role_required('admin')
def bulk_user_action():
    """
    Perform bulk action on users (admin only) - Phase 7
    POST /api/admin/bulk-action
    Body: { user_ids: [], action: "activate|deactivate|delete|change_role|reset_quota", params? }
    """
    try:
        current_user_id = get_jwt_identity()

        data = request.get_json()
        user_ids = data.get('user_ids', [])
        action = data.get('action')
        params = data.get('params')

        if not user_ids:
            return jsonify({'error': 'user_ids is required'}), 400
        if not action:
            return jsonify({'error': 'action is required'}), 400

        # Use service layer to perform bulk action
        result = admin_service.bulk_user_action(user_ids, action, params)

        return jsonify(result), 200

    except ForbiddenError as e:
        return jsonify({'error': str(e)}), 403
    except (ValidationError, InvalidInputError, InvalidFormatError, LengthValidationError, ServiceValidationError) as e:
        return jsonify({'error': str(e)}), 400
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'Bulk action failed'}), 500


@admin_bp.route('/health', methods=['GET'])
@jwt_required()
@role_required('admin')
def get_system_health():
    """
    Get system health status (admin only) - Phase 7
    GET /api/admin/health
    Cached for 1 minute to reduce database load (Phase 9)
    """
    try:
        current_user_id = get_jwt_identity()

        # Check cache first (Phase 9 optimization)
        cache_mgr = get_cache_manager()
        cache_key = "admin:system_health"
        cached_health = cache_mgr.get(cache_key)

        if cached_health:
            return jsonify(cached_health), 200

        # Use service layer to get health status
        result = admin_service.get_system_health()

        # Cache for 1 minute (Phase 9 optimization)
        cache_mgr.set(cache_key, result, CacheTTL.MINUTE)

        return jsonify(result), 200

    except ForbiddenError as e:
        return jsonify({'error': str(e)}), 403
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'Health check failed'}), 500


@admin_bp.route('/users/<user_id>/analytics', methods=['GET'])
@jwt_required()
@role_required('admin')
def get_user_analytics_dashboard(user_id):
    """
    Get analytics for a specific user (admin view) - Phase 7
    GET /api/admin/users/<user_id>/analytics
    """
    try:
        current_user_id = get_jwt_identity()

        # Use service layer to get user analytics
        result = admin_service.get_user_analytics(user_id)

        return jsonify(result), 200

    except ForbiddenError as e:
        return jsonify({'error': str(e)}), 403
    except NotFoundError as e:
        return jsonify({'error': str(e)}), 404
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'Failed to fetch user analytics'}), 500

@admin_bp.route('/users/<user_id>', methods=['DELETE'])
@jwt_required()
@role_required('admin')
@csrf_protected
def delete_user(user_id):
    """
    Delete user and associated data (admin only)
    DELETE /api/admin/users/<user_id>
    """
    try:
        current_user_id = get_jwt_identity()

        # Use service layer to delete user (will also delete associated reviews)
        admin_service.delete_user(user_id)

        return jsonify({'message': 'User deleted successfully'}), 200

    except ForbiddenError as e:
        return jsonify({'error': str(e)}), 403
    except NotFoundError as e:
        return jsonify({'error': str(e)}), 404
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'An unexpected error occurred'}), 500

@admin_bp.route('/analytics', methods=['GET'])
@jwt_required()
@role_required('admin')
def get_system_analytics():
    """
    Get system analytics (admin only)
    GET /api/admin/analytics
    Cached for 5 minutes to reduce database load

    Logs admin access to audit_logs (flow.md v1.3.0 requirement)
    """
    try:
        current_user_id = get_jwt_identity()

        # Log admin access to analytics (flow.md v1.3.0)
        from utils.audit_logger import log_admin_action
        log_admin_action(
            current_user_id,
            'view_analytics',
            metadata={
                'aggregated_only': True  # No personal data exposed
            }
        )

        # Check cache first (Phase 9 optimization)
        cache_mgr = get_cache_manager()
        cache_key = f"{CacheKeys.SYSTEM_STATS}:admin_analytics"
        cached_analytics = cache_mgr.get(cache_key)

        if cached_analytics:
            return jsonify(cached_analytics), 200

        # Use service layer to get analytics
        analytics = admin_service.get_system_analytics()

        # Cache for 5 minutes (Phase 9 optimization)
        cache_mgr.set(cache_key, analytics, CacheTTL.MEDIUM)

        return jsonify(analytics), 200

    except ForbiddenError as e:
        return jsonify({'error': str(e)}), 403
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'An unexpected error occurred'}), 500

@admin_bp.route('/reports/users/<user_id>', methods=['GET'])
@jwt_required()
@role_required('admin')
def get_user_report(user_id):
    current_user_id = get_jwt_identity()

    # Get user from MongoDB
    from utils.mongodb_utils import get_user_by_id
    target_user = get_user_by_id(user_id)
    if not target_user:
        return jsonify({'error': 'User not found'}), 404

    # Get reviews by this user from MongoDB
    from utils.mongodb_utils import get_code_reviews_collection
    from bson import ObjectId
    code_reviews_collection = get_code_reviews_collection()
    try:
        user_oid = ObjectId(user_id)
    except Exception:
        return jsonify({'error': 'Invalid user id'}), 400
    reviews = list(code_reviews_collection.find({'user_id': user_oid}))

    # Analyze user's review history
    review_stats = {
        'total_reviews': len(reviews),
        'completed_reviews': len([r for r in reviews if r.get('status') == 'completed']),
        'by_type': {},
        'by_language': {}
    }

    for review in reviews:
        # Count by review type
        review_type = review.get('review_type', 'unknown')
        if review_type not in review_stats['by_type']:
            review_stats['by_type'][review_type] = 0
        review_stats['by_type'][review_type] += 1

        # Count by language
        language = review.get('language', 'unknown')
        if language not in review_stats['by_language']:
            review_stats['by_language'][language] = 0
        review_stats['by_language'][language] += 1

    return jsonify({
        'user': {
            'id': str(target_user.id),
            'email': target_user.email,
            'first_name': target_user.first_name,
            'last_name': target_user.last_name,
            'role': target_user.role
        },
        'review_stats': review_stats
    }), 200

# Global queue to store log events
log_queue = queue.Queue(maxsize=1000)  # Limit queue size to prevent memory issues

def log_generator():
    """Generator function that yields log events as they come in"""
    while True:
        try:
            # Get log event from queue with timeout
            log_event = log_queue.get(timeout=30)  # 30 second timeout
            yield f"data: {json.dumps(log_event)}\n\n"
        except queue.Empty:
            # Send a ping to keep the connection alive
            yield ": ping\n\n"

@admin_bp.route('/logs/stream', methods=['GET'])
def stream_logs():
    current_user_id = _resolve_user_id_from_request()
    if not current_user_id:
        return jsonify({'error': 'Authentication required'}), 401

    # Verify the user exists and is an admin (role-based, no email restriction)
    from utils.mongodb_utils import get_user_by_id
    user_doc = get_user_by_id(current_user_id)

    if not user_doc:
        return jsonify({'error': 'User not found'}), 404
    user_role = user_doc.role if hasattr(user_doc, 'role') else user_doc.get('role', 'user')
    if user_role != 'admin':
        return jsonify({'error': 'Admin access required'}), 403

    # Set up the response for SSE
    return Response(
        log_generator(),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'Connection': 'keep-alive',
            'X-Accel-Buffering': 'no'  # Disable buffering for nginx
        }
    )

@admin_bp.route('/api-keys', methods=['GET'])
@jwt_required()
@role_required('admin')
def admin_list_api_keys():
    """
    GET /api/admin/api-keys
    List ALL users' API keys with usage stats for admin oversight.
    Supports ?user_id=, ?status=active|expired|all, ?page=, ?per_page=
    """
    from utils.mongodb_utils import get_api_keys_collection, get_db
    from bson import ObjectId

    status_filter = request.args.get('status', 'all')   # active | expired | all
    user_filter   = request.args.get('user_id', '')
    page          = max(1, request.args.get('page', 1, type=int))
    per_page      = min(100, request.args.get('per_page', 25, type=int))

    now   = datetime.utcnow()
    query = {}

    if status_filter == 'active':
        query['is_active'] = True
        query['$or'] = [{'expires_at': None}, {'expires_at': {'$gt': now}}]
    elif status_filter == 'expired':
        query['$or'] = [
            {'is_active': False},
            {'expires_at': {'$lte': now}},
        ]

    if user_filter:
        try:
            query['user_id'] = ObjectId(user_filter)
        except Exception:
            return jsonify({'error': 'Invalid user_id'}), 400

    col   = get_api_keys_collection()
    total = col.count_documents(query)
    keys  = list(col.find(query, {'key_hash': 0})
                    .skip((page - 1) * per_page)
                    .limit(per_page)
                    .sort('created_at', -1))

    # Enrich with user email
    users_col = get_db().users
    user_cache = {}
    result = []
    for k in keys:
        uid = str(k['user_id'])
        if uid not in user_cache:
            u = users_col.find_one({'_id': k['user_id']}, {'email': 1})
            user_cache[uid] = u.get('email', uid) if u else uid
        expires_at = k.get('expires_at')
        is_expired = bool(expires_at and expires_at <= now)
        result.append({
            'id':           str(k['_id']),
            'user_id':      uid,
            'user_email':   user_cache[uid],
            'name':         k.get('name', ''),
            'key_prefix':   k.get('key_prefix', ''),
            'is_active':    k.get('is_active', True),
            'is_expired':   is_expired,
            'usage_count':  k.get('usage_count', 0),
            'last_used_at': k['last_used_at'].isoformat() if k.get('last_used_at') else None,
            'created_at':   k['created_at'].isoformat(),
            'expires_at':   expires_at.isoformat() if expires_at else None,
        })

    return jsonify({
        'api_keys': result,
        'total':    total,
        'page':     page,
        'per_page': per_page,
        'pages':    (total + per_page - 1) // per_page,
    }), 200


@admin_bp.route('/api-keys/<key_id>', methods=['DELETE'])
@jwt_required()
@role_required('admin')
def admin_revoke_api_key(key_id):
    """Force-revoke any user's API key (admin only)."""
    from utils.mongodb_utils import get_api_keys_collection
    from bson import ObjectId
    try:
        oid = ObjectId(key_id)
    except Exception:
        return jsonify({'error': 'Invalid key ID'}), 400

    res = get_api_keys_collection().update_one(
        {'_id': oid},
        {'$set': {'is_active': False}}
    )
    if res.matched_count == 0:
        return jsonify({'error': 'Key not found'}), 404
    return jsonify({'message': 'API key revoked by admin'}), 200


def add_log_event(event_type, message, user_id=None, details=None):
    """
    Add a log event to the queue for SSE streaming
    This can be called from anywhere in the application to log events
    """
    log_event = {
        'timestamp': datetime.utcnow().isoformat(),
        'event_type': event_type,
        'message': message,
        'user_id': user_id,
        'details': details or {}
    }

    # Add to queue, remove oldest if queue is full
    try:
        log_queue.put(log_event, block=False)
    except queue.Full:
        # Remove oldest item and add new one
        try:
            log_queue.get_nowait()  # Remove oldest
            log_queue.put(log_event, block=False)  # Add new
        except queue.Empty:
            # This shouldn't happen, but just in case
            log_queue.put(log_event, block=False)

# Example: Add some sample log events for testing
def add_sample_logs():
    """Add some sample logs for testing purposes"""
    add_log_event('info', 'System started', details={'version': '1.0.0'})
    add_log_event('user_action', 'User logged in', user_id='test_user_123', details={'email': 'admin@example.com'})
    add_log_event('review_submitted', 'Code review submitted', user_id='test_user_123', details={'language': 'javascript', 'file': 'app.js'})

# Removed the WhatsApp reporting endpoint since we're using frontend click-to-chat feature
# The frontend now opens WhatsApp directly with pre-filled messages


# Add sample logs for initial testing
add_sample_logs()


# ============================================
# Watchdog Endpoints (flow.md v1.3.0)
# ============================================

@admin_bp.route('/watchdog/check', methods=['POST'])
@jwt_required()
@role_required('admin')
@csrf_protected
def run_watchdog_check():
    """
    Manually trigger watchdog check for stuck reviews (admin only)
    POST /api/admin/watchdog/check?dry_run=false
    """
    try:
        current_user_id = get_jwt_identity()

        # Check for dry_run parameter
        dry_run = request.args.get('dry_run', 'false').lower() == 'true'

        # Run watchdog check
        from services.watchdog_service import run_watchdog_check
        results = run_watchdog_check(dry_run=dry_run)

        # Log admin access to audit_logs (flow.md requirement)
        from utils.mongodb_utils import create_audit_log
        create_audit_log(
            admin_id=current_user_id,
            action='watchdog_manual_check',
            target_type='code_review',
            metadata={
                'dry_run': dry_run,
                'stuck_count': results['stuck_count'],
                'reviews_failed': results.get('reviews_failed', 0)
            },
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )

        return jsonify(results), 200

    except Exception as e:
        return jsonify({'error': f'Watchdog check failed: {str(e)}'}), 500


@admin_bp.route('/watchdog/stats', methods=['GET'])
@jwt_required()
@role_required('admin')
def get_watchdog_stats():
    """
    Get watchdog statistics (admin only)
    GET /api/admin/watchdog/stats?hours=24
    """
    try:
        current_user_id = get_jwt_identity()
        hours = request.args.get('hours', 24, type=int)

        # Get watchdog stats
        from services.watchdog_service import watchdog_service
        stats = watchdog_service.get_watchdog_stats(hours=hours)

        return jsonify(stats), 200

    except Exception as e:
        return jsonify({'error': f'Failed to get watchdog stats: {str(e)}'}), 500
