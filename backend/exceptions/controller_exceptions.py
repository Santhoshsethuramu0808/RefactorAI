"""
Controller-related exceptions for the AI Code Reviewer application
"""

from .base_exception import AIReviewerException


class ControllerError(AIReviewerException):
    """Base controller exception"""
    pass


class RequestValidationError(ControllerError):
    """Request validation errors"""
    pass


class ResponseFormattingError(ControllerError):
    """Response formatting errors"""
    pass


class MiddlewareError(ControllerError):
    """Middleware execution errors"""
    pass


class RoutingError(ControllerError):
    """Routing configuration errors"""
    pass