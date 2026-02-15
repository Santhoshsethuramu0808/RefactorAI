"""
Exception classes for the AI Code Reviewer application
Provides structured error handling with proper inheritance
"""

from .base_exception import (
    AIReviewerException,
    BaseAIReviewerException
)
from .service_exceptions import (
    ServiceError,
    ValidationError,
    AuthenticationError,
    AuthorizationError,
    NotFoundError,
    ConflictError,
    RateLimitError,
    ExternalServiceError,
    AIProcessingError,
    ForbiddenError,
    DatabaseError
)

__all__ = [
    'AIReviewerException',
    'BaseAIReviewerException',
    'ServiceError',
    'ValidationError',
    'AuthenticationError',
    'AuthorizationError',
    'NotFoundError',
    'ConflictError',
    'RateLimitError',
    'ExternalServiceError',
    'AIProcessingError',
    'ForbiddenError',
    'DatabaseError'
]