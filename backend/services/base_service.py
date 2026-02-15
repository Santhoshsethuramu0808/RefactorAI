"""
Base service class for the AI Code Reviewer application
Provides common service operations with proper error handling and validation
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from datetime import datetime

from exceptions.base_exception import BaseAIReviewerException
from exceptions.service_exceptions import (
    ServiceError,
    ValidationError,
    NotFoundError,
    AuthorizationError,
    ExternalServiceError
)


class BaseService(ABC):
    """Abstract base service for all services"""

    def __init__(self, repository):
        """
        Initialize service with repository

        Args:
            repository: Repository instance for data operations
        """
        self.repository = repository

    @abstractmethod
    def create(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a new entity

        Args:
            data: Entity data to create

        Returns:
            Created entity
        """
        pass

    @abstractmethod
    def get_by_id(self, entity_id: str) -> Optional[Dict[str, Any]]:
        """
        Get entity by ID

        Args:
            entity_id: ID of the entity to retrieve

        Returns:
            Entity if found, None otherwise
        """
        pass

    @abstractmethod
    def get_all(self, filters: Optional[Dict[str, Any]] = None,
               limit: int = None, skip: int = None) -> List[Dict[str, Any]]:
        """
        Get all entities with optional filters

        Args:
            filters: Filter criteria
            limit: Maximum number of entities to return
            skip: Number of entities to skip

        Returns:
            List of entities
        """
        pass

    @abstractmethod
    def update(self, entity_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Update an entity

        Args:
            entity_id: ID of the entity to update
            data: Updated data

        Returns:
            Updated entity
        """
        pass

    @abstractmethod
    def delete(self, entity_id: str) -> bool:
        """
        Delete an entity

        Args:
            entity_id: ID of the entity to delete

        Returns:
            True if deleted successfully, False otherwise
        """
        pass

    def _validate_entity_id(self, entity_id: str) -> None:
        """
        Validate entity ID format

        Args:
            entity_id: ID to validate

        Raises:
            ValidationError: If ID is invalid
        """
        if not entity_id or not isinstance(entity_id, str) or len(entity_id.strip()) == 0:
            raise ValidationError("Entity ID is required")

    def _validate_required_fields(self, data: Dict[str, Any], required_fields: List[str]) -> None:
        """
        Validate required fields in data

        Args:
            data: Data to validate
            required_fields: List of required field names

        Raises:
            ValidationError: If required fields are missing
        """
        missing_fields = []
        for field in required_fields:
            if field not in data or not data[field] or str(data[field]).strip() == '':
                missing_fields.append(field)

        if missing_fields:
            raise ValidationError(f"Required fields are missing: {', '.join(missing_fields)}")

    def _validate_data_format(self, data: Dict[str, Any]) -> None:
        """
        Validate data format (to be overridden by specific services)

        Args:
            data: Data to validate

        Raises:
            ValidationError: If data format is invalid
        """
        pass

    def _sanitize_input(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Sanitize input data (to be overridden by specific services)

        Args:
            data: Input data to sanitize

        Returns:
            Sanitized data
        """
        sanitized_data = data.copy()

        # Remove common sensitive fields
        sensitive_fields = ['password', 'token', 'secret', 'key']
        for field in sensitive_fields:
            if field in sanitized_data:
                del sanitized_data[field]

        return sanitized_data

    def _check_authorization(self, user_id: str, action: str, entity_id: str = None) -> bool:
        """
        Check if user is authorized to perform action (to be overridden by specific services)

        Args:
            user_id: User ID to check
            action: Action to perform
            entity_id: Entity ID (optional)

        Returns:
            True if authorized, False otherwise

        Raises:
            AuthorizationError: If user is not authorized
        """
        # Basic authorization check - to be overridden by specific services
        return True

    def _log_action(self, action: str, user_id: str, entity_id: str = None,
                   details: Dict[str, Any] = None) -> None:
        """
        Log service action (to be overridden by specific services)

        Args:
            action: Action performed
            user_id: User ID who performed the action
            entity_id: Entity ID (optional)
            details: Additional details (optional)
        """
        # Basic logging - to be overridden by specific services
        pass

    def _handle_external_service_error(self, error: Exception,
                                     service_name: str = "External service") -> None:
        """
        Handle external service errors

        Args:
            error: Exception that occurred
            service_name: Name of the external service

        Raises:
            ExternalServiceError: Always raised with formatted message
        """
        error_message = f"Error communicating with {service_name}: {str(error)}"
        self._log_action("external_service_error", None, None, {"error": error_message})
        raise ExternalServiceError(error_message)

    def _validate_pagination(self, limit: int = None, skip: int = None) -> None:
        """
        Validate pagination parameters

        Args:
            limit: Maximum number of items
            skip: Number of items to skip

        Raises:
            ValidationError: If pagination parameters are invalid
        """
        if limit is not None and (not isinstance(limit, int) or limit <= 0):
            raise ValidationError("Limit must be a positive integer")
        if skip is not None and (not isinstance(skip, int) or skip < 0):
            raise ValidationError("Skip must be a non-negative integer")

    def _get_timestamp(self) -> str:
        """
        Get current timestamp in ISO format

        Returns:
            Current timestamp
        """
        return datetime.utcnow().isoformat()

    def _create_success_response(self, data: Dict[str, Any] = None,
                               message: str = "Operation completed successfully") -> Dict[str, Any]:
        """
        Create success response

        Args:
            data: Response data
            message: Success message

        Returns:
            Success response
        """
        response = {
            'success': True,
            'message': message,
            'timestamp': self._get_timestamp()
        }
        if data:
            response['data'] = data
        return response

    def _create_error_response(self, error: Exception,
                             message: str = "Operation failed") -> Dict[str, Any]:
        """
        Create error response

        Args:
            error: Exception that occurred
            message: Error message

        Returns:
            Error response
        """
        response = {
            'success': False,
            'message': message,
            'timestamp': self._get_timestamp()
        }
        if isinstance(error, BaseAIReviewerException):
            response['error_type'] = error.__class__.__name__
            response['error_details'] = error.details
        else:
            response['error_type'] = error.__class__.__name__
            response['error_message'] = str(error)
        return response