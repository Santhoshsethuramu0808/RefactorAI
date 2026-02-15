"""
Base controller for the AI Code Reviewer application
Provides common controller functionality with proper error handling
"""

from abc import ABC, abstractmethod
from flask import Blueprint, request, jsonify
from typing import Dict, Any, Optional, List
import json

from exceptions.base_exception import BaseAIReviewerException
from exceptions.controller_exceptions import RequestValidationError, ResponseFormattingError
from exceptions.service_exceptions import ServiceError


class BaseController(ABC):
    """Abstract base controller for all controllers"""

    def __init__(self, blueprint_name: str, url_prefix: str = ''):
        """
        Initialize controller

        Args:
            blueprint_name: Name of the Flask blueprint
            url_prefix: URL prefix for routes
        """
        self.blueprint = Blueprint(blueprint_name, __name__)
        self.url_prefix = url_prefix
        self._register_routes()

    @abstractmethod
    def _register_routes(self):
        """
        Register all routes for this controller
        Must be implemented by subclasses
        """
        pass

    def _get_request_data(self) -> Dict[str, Any]:
        """
        Get request data with proper content type handling

        Returns:
            Request data as dictionary
        """
        content_type = request.content_type or request.mimetype

        if content_type == 'application/json':
            try:
                return request.get_json() or {}
            except json.JSONDecodeError:
                raise RequestValidationError("Invalid JSON in request body")
        elif content_type.startswith('multipart/form-data'):
            # Handle form data
            data = {}
            for key in request.form:
                data[key] = request.form[key]
            return data
        else:
            # Default to JSON
            try:
                return request.get_json(silent=True) or {}
            except:
                return {}

    def _validate_required_fields(self, data: Dict[str, Any], required_fields: List[str]) -> None:
        """
        Validate required fields in request data

        Args:
            data: Request data to validate
            required_fields: List of required field names

        Raises:
            RequestValidationError: If required fields are missing
        """
        missing_fields = []
        for field in required_fields:
            if field not in data or not data[field] or str(data[field]).strip() == '':
                missing_fields.append(field)

        if missing_fields:
            raise RequestValidationError(f"Required fields are missing: {', '.join(missing_fields)}")

    def _validate_pagination_params(self, data: Dict[str, Any]) -> Dict[str, int]:
        """
        Validate pagination parameters

        Args:
            data: Request data containing pagination parameters

        Returns:
            Validated pagination parameters

        Raises:
            RequestValidationError: If pagination parameters are invalid
        """
        limit = data.get('limit')
        skip = data.get('skip')

        if limit is not None:
            try:
                limit = int(limit)
                if limit <= 0:
                    raise RequestValidationError("Limit must be a positive integer")
                if limit > 1000:  # Maximum limit
                    limit = 1000
            except ValueError:
                raise RequestValidationError("Limit must be a valid integer")

        if skip is not None:
            try:
                skip = int(skip)
                if skip < 0:
                    raise RequestValidationError("Skip must be a non-negative integer")
            except ValueError:
                raise RequestValidationError("Skip must be a valid integer")

        return {'limit': limit, 'skip': skip}

    def _success_response(self, data: Any = None, message: str = "Operation completed successfully") -> Dict[str, Any]:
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
        if data is not None:
            response['data'] = data
        return response

    def _error_response(self, error: Exception, message: str = "Operation failed") -> Dict[str, Any]:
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
        elif isinstance(error, ServiceError):
            response['error_type'] = error.__class__.__name__
            response['error_details'] = error.details if hasattr(error, 'details') else {}
        else:
            response['error_type'] = error.__class__.__name__
            response['error_message'] = str(error)

        # Don't expose stack traces in production
        if hasattr(error, 'stack_trace'):
            response['stack_trace'] = error.stack_trace

        return response

    def _handle_request(self, handler):
        """
        Handle request with proper error handling

        Args:
            handler: Request handler function

        Returns:
            JSON response
        """
        try:
            result = handler()
            if isinstance(result, tuple):
                # Response with status code
                data, status_code = result
                return jsonify(data), status_code
            else:
                # Response with default status code
                return jsonify(result), 200

        except BaseAIReviewerException as e:
            return jsonify(self._error_response(e, e.message)), 400
        except RequestValidationError as e:
            return jsonify(self._error_response(e, e.message)), 400
        except Exception as e:
            # Log unexpected errors
            self._log_error(e)
            return jsonify(self._error_response(e, "Internal server error")), 500

    def _log_error(self, error: Exception) -> None:
        """
        Log error (to be overridden by specific controllers)

        Args:
            error: Exception that occurred
        """
        # Basic error logging - to be overridden by specific controllers
        pass

    def _get_timestamp(self) -> str:
        """
        Get current timestamp

        Returns:
            Current timestamp in ISO format
        """
        from datetime import datetime
        return datetime.utcnow().isoformat()

    def _sanitize_response_data(self, data: Any) -> Any:
        """
        Sanitize response data (to be overridden by specific controllers)

        Args:
            data: Response data to sanitize

        Returns:
            Sanitized response data
        """
        # Basic data sanitization - to be overridden by specific controllers
        return data

    def _handle_file_upload(self, request) -> Dict[str, Any]:
        """
        Handle file uploads

        Args:
            request: Flask request object

        Returns:
            File information

        Raises:
            RequestValidationError: If file upload fails
        """
        if 'file' not in request.files:
            raise RequestValidationError("No file provided")

        file = request.files['file']
        if file.filename == '':
            raise RequestValidationError("No file selected")

        # Check file size
        file.seek(0, 2)  # Seek to end
        file_size = file.tell()
        file.seek(0)  # Reset to beginning

        max_size = 16 * 1024 * 1024  # 16MB
        if file_size > max_size:
            raise RequestValidationError(f"File size exceeds maximum limit of {max_size} bytes")

        return {
            'filename': file.filename,
            'content_type': file.content_type,
            'size': file_size
        }

    def _get_user_id_from_request(self) -> Optional[str]:
        """
        Get user ID from request (to be overridden by specific controllers)

        Returns:
            User ID if available, None otherwise
        """
        # Basic implementation - to be overridden by specific controllers
        return None

    def _check_authorization(self, user_id: str, action: str, resource_id: str = None) -> bool:
        """
        Check authorization for user action (to be overridden by specific controllers)

        Args:
            user_id: User ID to check
            action: Action to perform
            resource_id: Resource ID (optional)

        Returns:
            True if authorized, False otherwise

        Raises:
            RequestValidationError: If not authorized
        """
        # Basic authorization check - to be overridden by specific controllers
        return True