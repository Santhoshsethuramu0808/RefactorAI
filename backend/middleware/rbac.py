"""
Role-Based Access Control (RBAC) Middleware (Phase 6)
Centralized authorization for consistent permission checking.

Features:
- Centralized role validation
- Permission-based access control
- Ownership verification
- Audit logging for authorization failures
"""

from functools import wraps
from flask import jsonify, request, g

from flask_jwt_extended import jwt_required, get_jwt_identity, verify_jwt_in_request
from utils.logger import get_logger

logger = get_logger('rbac')


# Role hierarchy (higher index = higher privilege)
ROLE_HIERARCHY = ['user', 'developer', 'admin']

# Permission definitions
PERMISSIONS = {
    # User permissions
    'user:read': ['user', 'developer', 'admin'],
    'user:write': ['admin'],

    # Review permissions
    'review:create': ['user', 'developer', 'admin'],
    'review:read': ['user', 'developer', 'admin'],
    'review:update': ['user', 'developer', 'admin'],
    'review:delete': ['user', 'developer', 'admin'],

    # Admin permissions
    'admin:read': ['admin'],
    'admin:write': ['admin'],
    'logs:read': ['admin'],
    'settings:write': ['admin'],

    # Analytics permissions
    'analytics:read': ['user', 'developer', 'admin'],
    'analytics:export': ['developer', 'admin'],
}


class RBACError(Exception):
    """RBAC-specific error."""
    def __init__(self, message: str, status_code: int = 403):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def role_required(*allowed_roles):
    """
    Decorator to require specific role(s) for endpoint access.

    Verifies:
    - JWT authentication
    - User has one of the allowed roles

    Usage:
        @role_required('admin', 'developer')
        def admin_endpoint():
            ...

    Args:
        *allowed_roles: Roles that are allowed to access the endpoint

    Returns:
        Decorated function
    """
    def decorator(f):
        @wraps(f)
        @jwt_required()
        def wrapped(*args, **kwargs):
            try:
                user_id = get_jwt_identity()
            except Exception:
                return jsonify({
                    'error': 'Authentication required',
                    'message': 'Valid JWT token required'
                }), 401

            if not user_id:
                return jsonify({
                    'error': 'Authentication required',
                    'message': 'User ID not found in token'
                }), 401

            # Get user from database (assume this function exists)
            try:
                from utils.mongodb_utils import get_user_by_id
                user = get_user_by_id(user_id)
            except Exception as e:
                logger.error(
                    "rbac_user_lookup_failed",
                    user_id=user_id,
                    error=str(e)
                )
                return jsonify({
                    'error': 'Authorization failed',
                    'message': 'Failed to verify user role'
                }), 500

            if not user:
                return jsonify({
                    'error': 'User not found',
                    'message': 'User does not exist'
                }), 404

            user_role = getattr(user, 'role', None) or (user.get('role', 'user') if isinstance(user, dict) else 'user')

            # Check if user has required role using hierarchy:
            # an admin satisfies any lower-tier requirement (e.g., developer, user)
            user_rank = ROLE_HIERARCHY.index(user_role) if user_role in ROLE_HIERARCHY else -1
            min_required_rank = min(
                (ROLE_HIERARCHY.index(r) for r in allowed_roles if r in ROLE_HIERARCHY),
                default=len(ROLE_HIERARCHY)
            )
            if user_rank < min_required_rank:
                logger.warning(
                    "unauthorized_access_attempt",
                    user_id=user_id,
                    role=user_role,
                    required_roles=list(allowed_roles),
                    endpoint=request.path
                )
                return jsonify({
                    'error': 'Insufficient permissions',
                    'message': f'Role "{user_role}" is not authorized. Required: {", ".join(allowed_roles)}'
                }), 403

            # Set user context for logging
            g.current_user = user
            g.user_id = user_id

            return f(*args, **kwargs)

        return wrapped
    return decorator


def permission_required(*required_permissions):
    """
    Decorator to require specific permission(s) for endpoint access.

    Verifies:
    - JWT authentication
    - User has all required permissions

    Usage:
        @permission_required('review:delete', 'analytics:export')
        def analytics_export():
            ...

    Args:
        *required_permissions: Permissions required to access the endpoint

    Returns:
        Decorated function
    """
    def decorator(f):
        @wraps(f)
        @jwt_required()
        def wrapped(*args, **kwargs):
            try:
                user_id = get_jwt_identity()
            except Exception:
                return jsonify({
                    'error': 'Authentication required'
                }), 401

            # Get user
            try:
                from utils.mongodb_utils import get_user_by_id
                user = get_user_by_id(user_id)
            except Exception as e:
                logger.error(
                    "rbac_user_lookup_failed",
                    user_id=user_id,
                    error=str(e)
                )
                return jsonify({
                    'error': 'Authorization failed'
                }), 500

            if not user:
                return jsonify({'error': 'User not found'}), 404

            user_role = getattr(user, 'role', None) or (user.get('role', 'user') if isinstance(user, dict) else 'user')

            # Check all required permissions
            missing_permissions = []
            for permission in required_permissions:
                allowed_roles = PERMISSIONS.get(permission, [])
                user_rank = ROLE_HIERARCHY.index(user_role) if user_role in ROLE_HIERARCHY else -1
                min_req_rank = min(
                    (ROLE_HIERARCHY.index(r) for r in allowed_roles if r in ROLE_HIERARCHY),
                    default=len(ROLE_HIERARCHY)
                )
                if user_rank < min_req_rank:
                    missing_permissions.append(permission)

            if missing_permissions:
                logger.warning(
                    "permission_denied",
                    user_id=user_id,
                    role=user_role,
                    required_permissions=list(required_permissions),
                    missing_permissions=missing_permissions,
                    endpoint=request.path
                )
                return jsonify({
                    'error': 'Insufficient permissions',
                    'message': f'Missing permissions: {", ".join(missing_permissions)}'
                }), 403

            # Set user context
            g.current_user = user
            g.user_id = user_id

            return f(*args, **kwargs)

        return wrapped
    return decorator


def require_ownership(entity_getter, allow_admin_override: bool = True):
    """
    Decorator to require user ownership of an entity.

    Verifies:
    - JWT authentication
    - User owns the requested entity (or is admin)

    Usage:
        def get_review(review_id):
            # fetch review
            return review

        @require_ownership(get_review)
        def update_review(review_id):
            # only owner or admin can update

    Args:
        entity_getter: Function that retrieves the entity by ID
        allow_admin_override: Whether admin users can bypass ownership check

    Returns:
        Decorated function
    """
    def decorator(f):
        @wraps(f)
        @jwt_required()
        def wrapped(*args, **kwargs):
            try:
                user_id = get_jwt_identity()
            except Exception:
                return jsonify({'error': 'Authentication required'}), 401

            # Get current user
            try:
                from utils.mongodb_utils import get_user_by_id
                current_user = get_user_by_id(user_id)
            except Exception:
                return jsonify({'error': 'Authorization failed'}), 500

            if not current_user:
                return jsonify({'error': 'User not found'}), 404

            current_user_role = getattr(current_user, 'role', 'user')

            # Get entity ID from kwargs
            entity_id = kwargs.get('entity_id')
            if not entity_id:
                # Try to get from args
                if len(args) > 0:
                    entity_id = args[0]

            if not entity_id:
                return jsonify({'error': 'Entity ID required'}), 400

            # Get entity
            entity = entity_getter(entity_id)
            if not entity:
                return jsonify({'error': 'Entity not found'}), 404

            # Check ownership
            entity_user_id = entity.get('user_id')
            if entity_user_id:
                # Convert to string for comparison
                if isinstance(entity_user_id, str):
                    entity_user_id_str = entity_user_id
                else:
                    from bson import ObjectId
                    entity_user_id_str = str(entity_user_id)

                if entity_user_id_str != user_id:
                    # Admin override
                    if allow_admin_override and current_user_role == 'admin':
                        g.current_user = current_user
                        g.user_id = user_id
                        return f(*args, **kwargs)

                    logger.warning(
                        "ownership_denied",
                        current_user_id=user_id,
                        entity_user_id=entity_user_id_str,
                        endpoint=request.path
                    )
                    return jsonify({
                        'error': 'Unauthorized',
                        'message': 'You do not own this resource'
                    }), 403

            # Set user context
            g.current_user = current_user
            g.user_id = user_id

            return f(*args, **kwargs)

        return wrapped
    return decorator


def check_permission(user_role: str, permission: str) -> bool:
    """
    Check if a user role has a specific permission.

    Args:
        user_role: User's role
        permission: Permission to check

    Returns:
        True if user has permission, False otherwise
    """
    allowed_roles = PERMISSIONS.get(permission, [])
    return user_role in allowed_roles


def get_user_permissions(user_role: str) -> list:
    """
    Get all permissions for a user role.

    Args:
        user_role: User's role

    Returns:
        List of permission names
    """
    permissions = []
    for permission, allowed_roles in PERMISSIONS.items():
        if user_role in allowed_roles:
            permissions.append(permission)
    return permissions


def is_admin(user_role: str) -> bool:
    """Check if role is admin."""
    return user_role == 'admin'


def is_developer_or_admin(user_role: str) -> bool:
    """Check if role is developer or admin."""
    return user_role in ['developer', 'admin']
