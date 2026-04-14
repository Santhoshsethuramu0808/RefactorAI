"""
Security Middleware - Enhanced security for flow.md Phase 8
Implements security headers, CSRF protection, and additional security measures
"""
from flask import request, jsonify, g
from functools import wraps
import secrets
import re
from urllib.parse import urlparse
from datetime import datetime, timezone, timedelta
from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity  # verify_jwt_in_request used in _resolve helpers


# ============================================
# Security Headers Middleware
# ============================================

def add_security_headers(response):
    """
    Add comprehensive security headers to HTTP response
    Called in app.py after_request hook

    Args:
        response: Flask response object

    Returns:
        Response with security headers added
    """
    # Prevent clickjacking
    response.headers['X-Frame-Options'] = 'SAMEORIGIN'

    # Prevent MIME type sniffing
    response.headers['X-Content-Type-Options'] = 'nosniff'

    # Enable XSS filter
    response.headers['X-XSS-Protection'] = '1; mode=block'

    # Referrer policy
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'

    # Permissions-Policy (formerly Feature-Policy)
    response.headers['Permissions-Policy'] = (
        'geolocation=(self "https://api.groq.com"), '
        'microphone=(), '
        'camera=()'
    )

    # Content Security Policy
    # Allow scripts and styles from same origin and inline for development
    csp_directives = [
        "default-src 'self'",
        "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://api.groq.com",
        "style-src 'self' 'unsafe-inline'",
        "img-src 'self' data: https: blob:",
        "font-src 'self' data:",
        "connect-src 'self' https://api.groq.com https://oauth.googleapis.com https://github.com",
        "frame-src 'none'",
        "object-src 'none'",
        "base-uri 'self'",
        "form-action 'self'",
        "frame-ancestors 'self'",
        "upgrade-insecure-requests"
    ]

    response.headers['Content-Security-Policy'] = '; '.join(csp_directives)

    # Strict-Transport-Security (only add if using HTTPS)
    if request.is_secure:
        response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'

    return response


# ============================================
# CSRF Protection
# ============================================

class CSRFProtection:
    """CSRF token generation and validation"""
    COOKIE_NAME = 'csrf_token'
    HEADER_NAME = 'X-CSRF-Token'

    @staticmethod
    def generate_token():
        """Generate a secure CSRF token"""
        return secrets.token_urlsafe(32)

    @staticmethod
    def validate_token(token):
        """
        Validate CSRF token format
        Note: In production, tokens should be stored and verified against stored values

        Args:
            token: The token to validate

        Returns:
            True if token format is valid
        """
        if not token:
            return False

        # Basic format validation (32+ characters, URL-safe base64)
        if len(token) < 32:
            return False

        # Check for valid characters
        valid_pattern = re.compile(r'^[A-Za-z0-9_-]+$')
        return bool(valid_pattern.match(token))

    @staticmethod
    def set_token_cookie(response, token):
        """Set CSRF token cookie for double-submit protection."""
        response.set_cookie(
            CSRFProtection.COOKIE_NAME,
            token,
            httponly=False,
            secure=request.is_secure,
            samesite='Lax',
            max_age=60 * 60 * 24  # 24 hours
        )
        return response

    @staticmethod
    def get_cookie_token():
        return request.cookies.get(CSRFProtection.COOKIE_NAME)

    @staticmethod
    def validate_double_submit(header_token, cookie_token):
        return (
            CSRFProtection.validate_token(header_token)
            and CSRFProtection.validate_token(cookie_token)
            and header_token == cookie_token
        )


def csrf_protected(f):
    """
    Decorator to require CSRF token for state-changing operations

    Usage:
        @csrf_protected
        @app.route('/api/resource', methods=['POST', 'PUT', 'DELETE'])
        def update_resource():
            ...
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Only apply to state-changing methods
        if request.method not in ['POST', 'PUT', 'DELETE', 'PATCH']:
            return f(*args, **kwargs)

        # Get CSRF token from header
        csrf_token = request.headers.get(CSRFProtection.HEADER_NAME)
        cookie_token = CSRFProtection.get_cookie_token()

        if not csrf_token:
            return jsonify({
                'error': 'CSRF token missing',
                'message': f'CSRF token is required for this operation. Include {CSRFProtection.HEADER_NAME} header.'
            }), 403

        # Validate double-submit token pair
        if not CSRFProtection.validate_double_submit(csrf_token, cookie_token):
            return jsonify({
                'error': 'Invalid CSRF token',
                'message': 'CSRF token mismatch or invalid token.'
            }), 403

        return f(*args, **kwargs)
    return decorated_function



# ============================================
# Input Sanitization
# ============================================

class InputSanitizer:
    """Input sanitization utilities"""

    @staticmethod
    def sanitize_email(email: str) -> str:
        """Sanitize email input"""
        if not email:
            return ""
        return email.strip().lower()

    @staticmethod
    def sanitize_string(text: str, max_length: int = None, allow_html: bool = False) -> str:
        """
        Sanitize string input

        Args:
            text: Input text to sanitize
            max_length: Maximum allowed length
            allow_html: Whether to allow HTML tags

        Returns:
            Sanitized string
        """
        if not text:
            return ""

        text = text.strip()

        # Remove HTML unless explicitly allowed
        if not allow_html:
            # Remove all HTML tags
            text = re.sub(r'<[^>]+>', '', text)

        # Remove potentially dangerous characters
        dangerous_chars = ['\x00', '\n', '\r']
        for char in dangerous_chars:
            text = text.replace(char, '')

        # Truncate if needed
        if max_length and len(text) > max_length:
            text = text[:max_length]

        return text

    @staticmethod
    def sanitize_code(code: str, max_length: int = 50000) -> str:
        """
        Sanitize code input (preserve code formatting but limit length)

        Args:
            code: Code input to sanitize
            max_length: Maximum allowed length

        Returns:
            Sanitized code
        """
        if not code:
            return ""

        # Remove null bytes
        code = code.replace('\x00', '')

        # Truncate if needed
        if max_length and len(code) > max_length:
            code = code[:max_length]

        return code

    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """
        Sanitize filename to prevent path traversal

        Args:
            filename: The filename to sanitize

        Returns:
            Safe filename
        """
        if not filename:
            return "file"

        # Remove path components
        filename = filename.replace('\\', '/').split('/')[-1]

        # Remove null bytes
        filename = filename.replace('\x00', '')

        # Remove potentially dangerous characters
        dangerous_chars = ['..', '~', '|']
        for char in dangerous_chars:
            filename = filename.replace(char, '')

        # Limit length
        if len(filename) > 255:
            filename = filename[:255]

        return filename


# ============================================
# NoSQL Injection Prevention
# ============================================

class NoSQLInjectionGuard:
    """Guard against NoSQL injection attacks"""

    # Patterns that indicate NoSQL injection attempts
    INJECTION_PATTERNS = [
        r'\$where',
        r'\$ne',
        r'\$gt',
        r'\$lt',
        r'\$gte',
        r'\$lte',
        r'\$in',
        r'\$nin',
        r'\$exists',
        r'\$regex',
        r'\{.*\$.*\}',  # Objects with operators
        r'\[.*\$.*\]',  # Arrays with operators
    ]

    @classmethod
    def detect_injection(cls, value: str) -> bool:
        """
        Detect potential NoSQL injection in input

        Args:
            value: The input value to check

        Returns:
            True if injection detected
        """
        if not isinstance(value, str):
            return False

        value_lower = value.lower()

        for pattern in cls.INJECTION_PATTERNS:
            if re.search(pattern, value_lower, re.IGNORECASE):
                return True

        return False

    @staticmethod
    def is_safe_query(query: dict) -> bool:
        """
        Validate that a query dict is safe

        Args:
            query: The MongoDB query to validate

        Returns:
            True if query appears safe
        """
        if not isinstance(query, dict):
            return False

        for key, value in query.items():
            # Check key for operators
            if key.startswith('$'):
                return False

            # Recursively check nested values
            if isinstance(value, dict):
                if not NoSQLInjectionGuard.is_safe_query(value):
                    return False
            elif isinstance(value, list):
                for item in value:
                    if isinstance(item, dict):
                        if not NoSQLInjectionGuard.is_safe_query(item):
                            return False

        return True


# ============================================
# Request Validation Decorator
# ============================================

def validate_request(*args, schema_class=None):
    """
    Decorator to validate request data against a schema

    Args:
        *args: Request field names to validate
        schema_class: Pydantic schema class to use for validation

    Example:
        @validate_request('email', 'password', schema_class=LoginSchema)
        def login():
            ...
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if request.is_json:
                data = request.get_json()
            else:
                data = request.form.to_dict()

            # Validate using schema if provided
            if schema_class:
                try:
                    validated = schema_class(**data)
                    # Store validated data in Flask g object
                    g.validated_data = validated.model_dump()
                except Exception as e:
                    return jsonify({
                        'error': 'Validation failed',
                        'details': str(e)
                    }), 400
            else:
                # Basic field validation
                for field in args:
                    if field not in data:
                        return jsonify({
                            'error': f'Missing required field: {field}'
                        }), 400

                # Check for NoSQL injection attempts
                for field, value in data.items():
                    if isinstance(value, str) and NoSQLInjectionGuard.detect_injection(value):
                        return jsonify({
                            'error': 'Invalid input detected'
                        }), 400

            return f(*args, **kwargs)
        return decorated_function
    return decorator


# ============================================
# IP-based Rate Limiting for Auth Endpoints
# ============================================

_auth_attempts = {}  # {ip_address: [(timestamp, success), ...]}


def check_auth_rate_limit(ip_address: str, max_attempts: int = 10, window_minutes: int = 1):
    """
    Check auth endpoint rate limit per IP

    Args:
        ip_address: The client's IP address
        max_attempts: Max attempts allowed
        window_minutes: Time window in minutes

    Returns:
        dict: {allowed: bool, remaining: int, reset_time: datetime}
    """
    now = datetime.now(timezone.utc)
    window_start = now - timedelta(minutes=window_minutes)

    # Clean old attempts
    if ip_address in _auth_attempts:
        _auth_attempts[ip_address] = [
            (ts, success) for ts, success in _auth_attempts[ip_address]
            if ts > window_start
        ]

    # Get current attempts
    attempts = _auth_attempts.get(ip_address, [])

    # Check limit
    if len(attempts) >= max_attempts:
        # Find when the oldest attempt will expire
        if attempts:
            reset_time = attempts[0][0] + timedelta(minutes=window_minutes)
            return {
                'allowed': False,
                'remaining': 0,
                'reset_time': reset_time.isoformat()
            }

    return {
        'allowed': True,
        'remaining': max_attempts - len(attempts),
        'reset_time': (window_start + timedelta(minutes=window_minutes)).isoformat()
    }


def record_auth_attempt(ip_address: str, success: bool = True):
    """
    Record an auth attempt for rate limiting

    Args:
        ip_address: The client's IP address
        success: Whether the attempt was successful
    """
    if ip_address not in _auth_attempts:
        _auth_attempts[ip_address] = []

    _auth_attempts[ip_address].append((datetime.now(timezone.utc), success))


# ============================================
# Security Headers Configuration
# ============================================

SECURITY_HEADERS_CONFIG = {
    'X-Frame-Options': 'SAMEORIGIN',
    'X-Content-Type-Options': 'nosniff',
    'X-XSS-Protection': '1; mode=block',
    'Referrer-Policy': 'strict-origin-when-cross-origin',
    'Permissions-Policy': 'geolocation=(self), microphone=(), camera=()',
    'Content-Security-Policy': "default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval'; style-src 'self' 'unsafe-inline'",
    'Strict-Transport-Security': 'max-age=31536000; includeSubDomains'
}
