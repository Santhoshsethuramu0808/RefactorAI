"""
Base exception class for the AI Code Reviewer application
All custom exceptions inherit from this class
"""

class AIReviewerException(Exception):
    """Base exception for AI Code Reviewer application"""

    def __init__(self, message: str, details: dict = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}
        self.timestamp = self._get_timestamp()

    def _get_timestamp(self):
        """Get current timestamp"""
        from datetime import datetime
        return datetime.utcnow().isoformat()

    def to_dict(self) -> dict:
        """Convert exception to dictionary for JSON serialization"""
        return {
            'error': self.__class__.__name__,
            'message': self.message,
            'details': self.details,
            'timestamp': self.timestamp
        }


class BaseAIReviewerException(AIReviewerException):
    """Exception for base operations"""
    pass