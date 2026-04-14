"""
CSRF Protection Middleware (Phase 2)
Enhanced CSRF protection with server-side token storage and validation.

Features:
- Per-session token generation and storage
- Server-side token validation
- Double-submit pattern enforcement
- Token expiration (1 hour TTL)
- Configurable TTL
"""

from flask import request, jsonify, g
from functools import wraps
import secrets
from utils.redis_store import get_csrf_token_store


# Configuration
CSRF_COOKIE_NAME = 'csrf_token'
CSRF_HEADER_NAME = 'X-CSRF-Token'
CSRF_DEFAULT_TTL = 3600  # 1 hour in seconds

# Methods that don't require CSRF protection
SAFE_METHODS = {'GET', 'HEAD', 'OPTIONS', 'TRACE'}


class CSRFProtection:
    """
    Enhanced CSRF protection with server-side token storage.
    """

    COOKIE_NAME = CSRF_COOKIE_NAME
    HEADER_NAME = CSRF_HEADER_NAME
    DEFAULT_TTL = CSRF_DEFAULT_TTL

    @staticmethod
    def generate_token(session_id: str, ttl: int = None) -> str:
        """
        Generate a new CSRF token for a session and store it server-side.

        Args:
            session_id: User's session ID (from JWT)
            ttl: Optional custom TTL in seconds

        Returns:
            Generated CSRF token
        """
        store = get_csrf_token_store()
        return store.generate_token(session_id, ttl or CSRFProtection.DEFAULT_TTL)

    @staticmethod
    def validate_token(session_id: str, token: str) -> bool:
        """
        Validate CSRF token against server-side storage.

        Args:
            session_id: User's session ID (from JWT)
            token: CSRF token to validate

        Returns:
            True if token is valid and not expired
        """
        store = get_csrf_token_store()
        return store.validate_token(session_id, token)

    @staticmethod
    def revoke_token(session_id: str) -> bool:
        """
        Revoke CSRF token for a session.

        Args:
            session_id: User's session ID

        Returns:
            True if token was revoked
        """
        store = get_csrf_token_store()
        return store.revoke_token(session_id)

    @staticmethod
    def get_cookie_token():
        """Get CSRF token from request cookie."""
        return request.cookies.get(CSRFProtection.COOKIE_NAME)

    @staticmethod
    def get_header_token():
        """Get CSRF token from request header."""
        return request.headers.get(CSRFProtection.HEADER_NAME)

    @staticmethod
    def validate_double_submit(header_token: str, cookie_token: str) -> bool:
        """
        Validate double-submit pattern (header must match cookie).

        Args:
            header_token: Token from request header
            cookie_token: Token from request cookie

        Returns:
            True if tokens match and both are valid
        """
        if not header_token or not cookie_token:
            return False

        return secrets.compare_digest(header_token, cookie_token)


def csrf_protected(f):
    """
    Decorator to require CSRF token for state-changing operations.

    Usage:
        @csrf_protected
        @app.route('/api/resource', methods=['POST', 'PUT', 'DELETE'])
        def update_resource():
            ...

    This decorator:
    1. Skips GET/HEAD/OPTIONS requests (safe methods)
    2. Validates JWT authentication
    3. Validates CSRF token against server-side storage
    4. Enforces double-submit pattern
    5. Returns 403 on any validation failure
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Only apply to state-changing methods
        if request.method in SAFE_METHODS:
            return f(*args, **kwargs)

        # Get session ID from JWT
        try:
            from flask_jwt_extended import get_jwt_identity
            session_id = get_jwt_identity()

            if not session_id:
                return jsonify({
                    'error': 'Authentication required',
                    'message': 'JWT token required for CSRF validation'
                }), 401
        except Exception:
            return jsonify({
                'error': 'Authentication required',
                'message': 'JWT token required for CSRF validation'
            }), 401

        # Get CSRF tokens
        header_token = CSRFProtection.get_header_token()
        cookie_token = CSRFProtection.get_cookie_token()

        # Validate header token exists
        if not header_token:
            return jsonify({
                'error': 'CSRF token missing',
                'message': f'CSRF token is required for this operation. Include {CSRFProtection.HEADER_NAME} header.'
            }), 403

        # Validate double-submit pattern (header matches cookie)
        if not CSRFProtection.validate_double_submit(header_token, cookie_token):
            return jsonify({
                'error': 'CSRF token mismatch',
                'message': 'CSRF token mismatch or invalid. Double-submit validation failed.'
            }), 403

        # Validate against server-side storage
        if not CSRFProtection.validate_token(session_id, header_token):
            return jsonify({
                'error': 'Invalid CSRF token',
                'message': 'CSRF token is invalid or expired. Please refresh and try again.'
            }), 403

        # All validations passed - proceed to the endpoint
        g.csrf_validated = True
        return f(*args, **kwargs)

    return decorated_function


def set_csrf_cookie(response, token: str):
    """
    Set CSRF token cookie for double-submit protection.

    Args:
        response: Flask response object
        token: CSRF token to set in cookie

    Returns:
        Modified response with CSRF cookie set
    """
    response.set_cookie(
        CSRFProtection.COOKIE_NAME,
        token,
        httponly=False,  # Must be readable by JavaScript for header inclusion
        secure=request.is_secure,
        samesite='Lax',
        max_age=CSRFProtection.DEFAULT_TTL
    )
    return response


def generate_csrf_token_response(session_id: str):
    """
    Generate response with fresh CSRF token.

    Args:
        session_id: User's session ID

    Returns:
        Flask response with new CSRF token in body and cookie
    """
    from flask import jsonify

    # Generate new token
    token = CSRFProtection.generate_token(session_id)

    # Create response
    response = jsonify({
        'csrf_token': token,
        'message': 'CSRF token generated successfully'
    })

    # Set cookie for double-submit pattern
    return set_csrf_cookie(response, token)


# Legacy compatibility - keep old validate_token for format validation only
def validate_token_format(token: str) -> bool:
    """
    Validate CSRF token format only (no server-side check).

    This is a fallback for backward compatibility.
    New code should use CSRFProtection.validate_token() instead.

    Args:
        token: The token to validate format

    Returns:
        True if token format is valid
    """
    if not token:
        return False

    # Basic format validation (32+ characters, URL-safe base64)
    if len(token) < 32:
        return False

    # Check for valid characters
    valid_pattern = r'^[A-Za-z0-9_-]+$'
    import re
    return bool(re.match(valid_pattern, token))
