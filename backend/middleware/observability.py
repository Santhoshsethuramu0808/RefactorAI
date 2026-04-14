"""
Observability Middleware (Phase 4)
Provides correlation IDs, request metrics, and logging context.

Features:
- Correlation ID generation and propagation
- Request duration tracking
- Response metrics logging
- User context binding
- Error handling with context
"""

import time
import uuid
from flask import g, request, jsonify
from functools import wraps
import traceback as tb

from utils.logger import get_logger, get_metrics_logger

logger = get_logger('observability')
metrics_logger = get_metrics_logger()


def setup_observability(app):
    """
    Set up observability middleware for a Flask application.

    Registers before_request and after_request hooks for:
    - Correlation ID generation
    - Request timing
    - Metrics logging

    Args:
        app: Flask application instance
    """

    @app.before_request
    def add_correlation_id():
        """Add correlation ID to request context."""
        # Generate or retrieve correlation ID
        correlation_id = request.headers.get('X-Request-ID') or str(uuid.uuid4())

        # Store in Flask g object
        g.correlation_id = correlation_id
        g.request_id = correlation_id
        g.request_start = time.time()

        # Bind to all logs
        logger.info(
            "request_started",
            path=request.path,
            method=request.method,
            correlation_id=correlation_id
        )

    @app.after_request
    def log_request_metrics(response):
        """Log request metrics and add correlation ID to response."""
        # Calculate duration
        duration_ms = (time.time() - getattr(g, 'request_start', time.time())) * 1000

        # Get user ID if available
        user_id = getattr(g, 'user_id', None)

        # Log metrics
        metrics_logger.log_request(
            endpoint=request.path,
            method=request.method,
            status_code=response.status_code,
            duration_ms=duration_ms,
            user_id=user_id
        )

        # Log completion
        logger.info(
            "request_completed",
            path=request.path,
            method=request.method,
            status_code=response.status_code,
            duration_ms=duration_ms,
            user_id=user_id,
            correlation_id=getattr(g, 'correlation_id', None)
        )

        # Add correlation ID to response headers
        response.headers['X-Request-ID'] = getattr(g, 'correlation_id', '')
        response.headers['X-Correlation-ID'] = getattr(g, 'correlation_id', '')

        return response

    # Set up global error handler
    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        """Handle unexpected errors with full context."""
        duration_ms = (time.time() - getattr(g, 'request_start', time.time())) * 1000

        user_id = getattr(g, 'user_id', None)
        correlation_id = getattr(g, 'correlation_id', None)

        # Log error with full context
        logger.error(
            "unexpected_error",
            error=str(error),
            error_type=type(error).__name__,
            path=request.path,
            method=request.method,
            duration_ms=duration_ms,
            user_id=user_id,
            correlation_id=correlation_id,
            traceback=tb.format_exc()
        )

        # Return error response
        return jsonify({
            'error': 'Internal server error',
            'request_id': correlation_id
        }), 500

    return app


def log_function_call(operation_name: str):
    """
    Decorator to log function calls with timing.

    Usage:
        @log_function_call('database_query')
        def get_user(user_id):
            # query logic
    """
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            correlation_id = getattr(g, 'correlation_id', 'unknown')
            user_id = getattr(g, 'user_id', None)

            start_time = time.time()

            try:
                logger.info(
                    "function_call_started",
                    operation=operation_name,
                    correlation_id=correlation_id,
                    user_id=user_id
                )

                result = f(*args, **kwargs)

                duration_ms = (time.time() - start_time) * 1000

                logger.info(
                    "function_call_completed",
                    operation=operation_name,
                    duration_ms=duration_ms,
                    correlation_id=correlation_id,
                    user_id=user_id
                )

                return result

            except Exception as e:
                duration_ms = (time.time() - start_time) * 1000

                logger.error(
                    "function_call_failed",
                    operation=operation_name,
                    duration_ms=duration_ms,
                    error=str(e),
                    error_type=type(e).__name__,
                    correlation_id=correlation_id,
                    user_id=user_id,
                    traceback=tb.format_exc()
                )

                raise

        return wrapped
    return decorator


def bind_user_context(user_id: str = None):
    """
    Bind user context to logger for subsequent log calls.

    Args:
        user_id: User ID to bind
    """
    if user_id:
        g.user_id = user_id
        logger.bind(user_id=user_id)
        logger.info(
            "user_context_bound",
            user_id=user_id
        )
    else:
        g.user_id = None


def get_correlation_id() -> str:
    """
    Get the current request's correlation ID.

    Returns:
        Correlation ID string
    """
    return getattr(g, 'correlation_id', 'unknown')


def log_auth_event(event_type: str, success: bool = True, details: dict = None):
    """
    Log authentication-related events.

    Args:
        event_type: Type of auth event (login, logout, token_refresh, etc.)
        success: Whether the event was successful
        details: Additional event details
    """
    correlation_id = getattr(g, 'correlation_id', 'unknown')
    user_id = getattr(g, 'user_id', None)

    if success:
        logger.info(
            "auth_event",
            event_type=event_type,
            user_id=user_id,
            correlation_id=correlation_id,
            details=details or {}
        )
    else:
        logger.warning(
            "auth_event_failed",
            event_type=event_type,
            user_id=user_id,
            correlation_id=correlation_id,
            details=details or {}
        )
