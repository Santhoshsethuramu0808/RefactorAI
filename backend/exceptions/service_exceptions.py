"""
Service-related exceptions for the AI Code Reviewer application
"""

from .base_exception import AIReviewerException


class ServiceError(AIReviewerException):
    """Base service exception"""
    pass


class ValidationError(ServiceError):
    """Validation-related errors"""

    def __init__(self, message: str, field_errors: dict = None):
        super().__init__(message, {'field_errors': field_errors or {}})


class AuthenticationError(ServiceError):
    """Authentication-related errors"""
    pass


class AuthorizationError(ServiceError):
    """Authorization-related errors"""
    pass


class NotFoundError(ServiceError):
    """Resource not found errors"""
    pass


class ConflictError(ServiceError):
    """Conflict errors (e.g., duplicate resource)"""
    pass


class RateLimitError(ServiceError):
    """Rate limiting errors"""
    pass


class ExternalServiceError(ServiceError):
    """External service integration errors"""
    pass


class AIProcessingError(ServiceError):
    """AI processing errors (e.g., Groq API failures)"""
    status_code = 500


class ForbiddenError(ServiceError):
    """Access forbidden errors"""
    status_code = 403


class DatabaseError(ServiceError):
    """Database operation errors"""
    status_code = 500