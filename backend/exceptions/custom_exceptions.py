"""
Custom application exceptions for the AI Code Reviewer application
"""

from .base_exception import AIReviewerException


class CodeReviewError(AIReviewerException):
    """Code review specific errors"""
    pass


class AIProcessingError(CodeReviewError):
    """AI processing errors"""
    pass


class FileUploadError(CodeReviewError):
    """File upload errors"""
    pass


class GitHubIntegrationError(AIReviewerException):
    """GitHub integration errors"""
    pass


class TicketManagementError(AIReviewerException):
    """Ticket management errors"""
    pass


class NotificationError(AIReviewerException):
    """Notification system errors"""
    pass


class AnalyticsError(AIReviewerException):
    """Analytics processing errors"""
    pass


class PredictiveAnalysisError(AnalyticsError):
    """Predictive analysis errors"""
    pass