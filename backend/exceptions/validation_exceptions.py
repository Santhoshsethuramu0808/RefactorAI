"""
Validation-related exceptions for the AI Code Reviewer application
"""

from .base_exception import AIReviewerException


class ValidationError(AIReviewerException):
    """Base validation exception"""
    pass


class InvalidInputError(ValidationError):
    """Invalid input data"""
    pass


class MissingFieldError(ValidationError):
    """Missing required fields"""
    pass


class InvalidFormatError(ValidationError):
    """Invalid data format"""
    pass


class LengthValidationError(ValidationError):
    """Length validation errors"""
    pass


class RangeValidationError(ValidationError):
    """Range validation errors"""
    pass


class PatternValidationError(ValidationError):
    """Pattern validation errors (e.g., regex)"""
    pass