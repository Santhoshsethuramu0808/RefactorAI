"""
Audit Logger Utility - Comprehensive audit logging for all critical actions
As per flow.md specification
"""
from datetime import datetime, timezone
from bson import ObjectId
from flask import request
from utils.mongodb_utils import get_audit_logs_collection


def log_action(user_id, action_type, target_id=None, target_type=None, metadata=None):
    """
    Log an action to the audit logs collection

    Args:
        user_id: The ID of the user performing the action
        action_type: The type of action (e.g., 'login', 'logout', 'user_register', 'review_submit')
        target_id: Optional ID of the target resource
        target_type: Optional type of the target resource (e.g., 'user', 'review', 'subscription')
        metadata: Optional dictionary with additional context

    Returns:
        The ID of the created audit log entry
    """
    try:
        audit_log = {
            'user_id': ObjectId(user_id) if user_id and isinstance(user_id, str) else user_id,
            'action_type': action_type,
            'target_id': ObjectId(target_id) if target_id and isinstance(target_id, str) else target_id,
            'target_type': target_type,
            'metadata': metadata or {},
            'ip_address': get_client_ip(),
            'user_agent': get_user_agent(),
            'timestamp': datetime.now(timezone.utc)
        }

        result = get_audit_logs_collection().insert_one(audit_log)
        return str(result.inserted_id)
    except Exception as e:
        # Don't fail the request if logging fails
        print(f"Audit logging failed: {str(e)}")
        return None


def log_auth_action(user_id, action, success=True, metadata=None):
    """Log authentication-related actions"""
    meta = metadata or {}
    meta['success'] = success
    return log_action(user_id, f"auth_{action}", metadata=meta)


def log_user_action(user_id, action, target_user_id=None, metadata=None):
    """Log user-related actions"""
    return log_action(
        user_id,
        f"user_{action}",
        target_id=target_user_id,
        target_type='user',
        metadata=metadata
    )


def log_review_action(user_id, action, review_id=None, metadata=None):
    """Log review-related actions"""
    return log_action(
        user_id,
        f"review_{action}",
        target_id=review_id,
        target_type='review',
        metadata=metadata
    )


def log_subscription_action(user_id, action, subscription_id=None, metadata=None):
    """Log subscription-related actions"""
    return log_action(
        user_id,
        f"subscription_{action}",
        target_id=subscription_id,
        target_type='subscription',
        metadata=metadata
    )


def log_bug_action(user_id, action, bug_id=None, metadata=None):
    """Log bug-related actions"""
    return log_action(
        user_id,
        f"bug_{action}",
        target_id=bug_id,
        target_type='bug_report',
        metadata=metadata
    )


def log_admin_action(user_id, action, target_id=None, target_type=None, metadata=None):
    """Log admin-related actions"""
    meta = metadata or {}
    meta['is_admin_action'] = True
    return log_action(
        user_id,
        f"admin_{action}",
        target_id=target_id,
        target_type=target_type,
        metadata=meta
    )


def get_client_ip():
    """Get the client's IP address from the request"""
    if request:
        # Check for forwarded IP (behind proxy)
        if request.headers.get('X-Forwarded-For'):
            return request.headers.get('X-Forwarded-For').split(',')[0].strip()
        if request.headers.get('X-Real-IP'):
            return request.headers.get('X-Real-IP')
        return request.remote_addr
    return None


def get_user_agent():
    """Get the user agent from the request"""
    if request:
        return request.headers.get('User-Agent', '')
    return ''


def get_audit_logs(filter_query=None, page=1, per_page=100):
    """
    Get audit logs with optional filtering and pagination

    Args:
        filter_query: Optional MongoDB filter query
        page: Page number (default: 1)
        per_page: Items per page (default: 100)

    Returns:
        List of audit log documents
    """
    if filter_query is None:
        filter_query = {}

    collection = get_audit_logs_collection()
    skip = (page - 1) * per_page

    cursor = collection.find(filter_query).sort('timestamp', -1).skip(skip).limit(per_page)
    return list(cursor)


def get_audit_logs_for_user(user_id, page=1, per_page=100):
    """Get audit logs for a specific user"""
    return get_audit_logs(
        filter_query={'user_id': ObjectId(user_id) if isinstance(user_id, str) else user_id},
        page=page,
        per_page=per_page
    )


def get_audit_logs_by_action(action_type, page=1, per_page=100):
    """Get audit logs filtered by action type"""
    return get_audit_logs(
        filter_query={'action_type': action_type},
        page=page,
        per_page=per_page
    )


def get_audit_logs_by_date_range(start_date, end_date, page=1, per_page=100):
    """Get audit logs within a date range"""
    return get_audit_logs(
        filter_query={
            'timestamp': {
                '$gte': start_date,
                '$lte': end_date
            }
        },
        page=page,
        per_page=per_page
    )


# Action type constants for consistency
class AuditAction:
    # Authentication actions
    AUTH_LOGIN = 'auth_login'
    AUTH_LOGOUT = 'auth_logout'
    AUTH_REGISTER = 'auth_register'
    AUTH_PASSWORD_CHANGE = 'auth_password_change'
    AUTH_PASSWORD_RESET = 'auth_password_reset'
    AUTH_REFRESH_TOKEN = 'auth_refresh_token'

    # OAuth actions
    OAUTH_LOGIN = 'oauth_login'
    OAUTH_LINK = 'oauth_link'
    OAUTH_UNLINK = 'oauth_unlink'

    # User actions
    USER_CREATE = 'user_create'
    USER_UPDATE = 'user_update'
    USER_DELETE = 'user_delete'
    USER_ROLE_CHANGE = 'user_role_change'

    # Review actions
    REVIEW_SUBMIT = 'review_submit'
    REVIEW_COMPLETE = 'review_complete'
    REVIEW_DELETE = 'review_delete'

    # Subscription actions
    SUBSCRIPTION_CREATE = 'subscription_create'
    SUBSCRIPTION_UPGRADE = 'subscription_upgrade'
    SUBSCRIPTION_DOWNGRADE = 'subscription_downgrade'
    SUBSCRIPTION_CANCEL = 'subscription_cancel'

    # Bug actions
    BUG_CREATE = 'bug_create'
    BUG_UPDATE = 'bug_update'
    BUG_ASSIGN = 'bug_assign'
    BUG_RESOLVE = 'bug_resolve'

    # Admin actions
    ADMIN_VIEW_USERS = 'admin_view_users'
    ADMIN_VIEW_ANALYTICS = 'admin_view_analytics'
    ADMIN_EXPORT_DATA = 'admin_export_data'
