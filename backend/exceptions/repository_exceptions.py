"""
Repository-related exceptions for the AI Code Reviewer application
"""

from .base_exception import AIReviewerException


class RepositoryError(AIReviewerException):
    """Base repository exception"""
    pass


class DatabaseConnectionError(RepositoryError):
    """Database connection errors"""
    pass


class QueryError(RepositoryError):
    """Query execution errors"""
    pass


class DataValidationError(RepositoryError):
    """Data validation errors in repository"""
    pass


class ConstraintViolationError(RepositoryError):
    """Database constraint violation errors"""
    pass