"""
Utility functions for logging events that can be streamed via SSE to admin users
"""
from routes.admin import add_log_event

def log_user_action(user_id, action, details=None):
    """
    Log a user action for admin monitoring
    """
    add_log_event(
        event_type='user_action',
        message=action,
        user_id=user_id,
        details=details or {}
    )

def log_review_action(user_id, action, details=None):
    """
    Log a code review action for admin monitoring
    """
    add_log_event(
        event_type='review_action',
        message=action,
        user_id=user_id,
        details=details or {}
    )

def log_system_event(event_type, message, details=None):
    """
    Log a system event for admin monitoring
    """
    add_log_event(
        event_type=event_type,
        message=message,
        details=details or {}
    )

def log_error(error_message, user_id=None, details=None):
    """
    Log an error for admin monitoring
    """
    add_log_event(
        event_type='error',
        message=error_message,
        user_id=user_id,
        details=details or {}
    )

def log_security_event(event_type, message, user_id=None, details=None):
    """
    Log a security-related event for admin monitoring
    """
    add_log_event(
        event_type=f'security_{event_type}',
        message=message,
        user_id=user_id,
        details=details or {}
    )