"""
Validation Decorator - Easy validation for Flask routes
Provides a decorator to validate request data against Pydantic schemas
"""
from functools import wraps
from flask import request, jsonify
from typing import Type, Optional, Any
from pydantic import ValidationError
import json


def validate_request_json(schema_class: Type, error_code: int = 400):
    """
    Decorator to validate JSON request body against a Pydantic schema

    Args:
        schema_class: The Pydantic schema class to validate against
        error_code: HTTP status code for validation errors (default: 400)

    Usage:
        @validate_request_json(CreateProjectSchema)
        @bp.route('/projects', methods=['POST'])
        def create_project():
            # Validated data is available in g.validated_data
            data = g.validated_data
            ...

    Example schema class:
        class CreateProjectSchema(BaseModel):
            name: str = Field(..., min_length=1, max_length=100)
            description: Optional[str] = Field(None, max_length=1000)
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Import g here to avoid circular imports
            from flask import g

            # Get JSON data
            if not request.is_json:
                return jsonify({
                    'error': 'Invalid request',
                    'message': 'Request must be JSON'
                }), error_code

            data = request.get_json()

            # Validate against schema
            try:
                validated = schema_class(**data)
                # Store validated data in Flask g object
                g.validated_data = validated.model_dump()
                g.validated_object = validated
            except ValidationError as e:
                # Format validation errors
                errors = []
                for field, error_info in e.errors():
                    field_path = '.'.join(str(loc) for loc in error_info['loc'])
                    message = error_info['msg']
                    errors.append({
                        'field': field_path,
                        'message': message
                    })

                return jsonify({
                    'error': 'Validation failed',
                    'details': errors
                }), error_code

            return f(*args, **kwargs)

        return decorated_function

    return decorator


def validate_request_query(schema_class: Type, error_code: int = 400):
    """
    Decorator to validate query parameters against a Pydantic schema

    Args:
        schema_class: The Pydantic schema class to validate against
        error_code: HTTP status code for validation errors (default: 400)

    Usage:
        @validate_request_query(FilterSchema)
        @bp.route('/projects', methods=['GET'])
        def list_projects():
            # Validated query params are available in g.validated_query
            filters = g.validated_query
            ...
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            from flask import g

            # Get query parameters
            data = dict(request.args)

            # Convert lists for multi-value params
            for key, value in data.items():
                if ',' in value:
                    data[key] = value.split(',')

            # Validate against schema
            try:
                validated = schema_class(**data)
                g.validated_query = validated.model_dump()
                g.validated_query_object = validated
            except ValidationError as e:
                errors = []
                for field, error_info in e.errors():
                    field_path = '.'.join(str(loc) for loc in error_info['loc'])
                    message = error_info['msg']
                    errors.append({
                        'field': field_path,
                        'message': message
                    })

                return jsonify({
                    'error': 'Validation failed',
                    'details': errors
                }), error_code

            return f(*args, **kwargs)

        return decorated_function

    return decorator


def validate_request_params(*fields: str, required: bool = True):
    """
    Decorator to validate that specified request parameters exist

    Args:
        *fields: Parameter names to validate
        required: Whether parameters are required (default: True)

    Usage:
        @validate_request_params('project_id', 'review_id')
        @bp.route('/projects/<project_id>/reviews/<review_id>', methods=['GET'])
        def get_review(project_id, review_id):
            # Parameters are guaranteed to exist
            ...

    For optional parameters:
        @validate_request_params('filter', 'sort', required=False)
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if required:
                # Check both JSON body and query params
                missing_fields = []

                if request.is_json:
                    data = request.get_json() or {}
                else:
                    data = {}

                # Also check query params
                query_data = dict(request.args)
                data.update(query_data)

                for field in fields:
                    if field not in data or not data[field]:
                        missing_fields.append(field)

                if missing_fields:
                    return jsonify({
                        'error': 'Validation failed',
                        'message': f'Missing required fields: {", ".join(missing_fields)}'
                    }), 400

            return f(*args, **kwargs)

        return decorated_function

    return decorator


def sanitize_input(*fields: str):
    """
    Decorator to sanitize input fields (remove HTML, null bytes, etc.)

    Args:
        *fields: Field names to sanitize

    Usage:
        @sanitize_input('title', 'description')
        @bp.route('/projects', methods=['POST'])
        def create_project():
            # Title and description will be sanitized
            ...
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            from flask import g, request

            if request.is_json:
                data = request.get_json()
                if data:
                    sanitized = {}
                    for key, value in data.items():
                        if key in fields and isinstance(value, str):
                            # Sanitize string value
                            value = value.strip()
                            # Remove null bytes
                            value = value.replace('\x00', '')
                            # Remove HTML tags (basic)
                            value = value.replace('<', '&lt;').replace('>', '&gt;')
                            sanitized[key] = value
                        else:
                            sanitized[key] = value

                    g.sanitized_data = sanitized

            return f(*args, **kwargs)

        return decorated_function

    return decorator


def validate_content_type(*allowed_types: str):
    """
    Decorator to validate request Content-Type header

    Args:
        *allowed_types: Allowed content types (e.g., 'application/json')

    Usage:
        @validate_content_type('application/json')
        @bp.route('/projects', methods=['POST'])
        def create_project():
            # Only JSON requests will pass
            ...
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            content_type = request.content_type

            if not content_type:
                # Try to determine from request data
                if request.is_json:
                    content_type = 'application/json'
                else:
                    return jsonify({
                        'error': 'Invalid request',
                        'message': 'Content-Type header is required'
                    }), 415

            # Check if content type is allowed
            content_type_base = content_type.split(';')[0].strip()
            if content_type_base not in allowed_types:
                return jsonify({
                    'error': 'Unsupported Media Type',
                    'message': f'Content-Type must be one of: {", ".join(allowed_types)}'
                }), 415

            return f(*args, **kwargs)

        return decorated_function

    return decorator


def validate_file_upload(max_size_mb: int = 10, allowed_extensions: list = None):
    """
    Decorator to validate file uploads

    Args:
        max_size_mb: Maximum file size in MB
        allowed_extensions: List of allowed file extensions (e.g., ['png', 'jpg'])

    Usage:
        @validate_file_upload(max_size_mb=5, allowed_extensions=['png', 'jpg'])
        @bp.route('/upload', methods=['POST'])
        def upload_file():
            # File will be validated
            ...
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'file' not in request.files:
                return jsonify({
                    'error': 'Validation failed',
                    'message': 'No file provided'
                }), 400

            file = request.files['file']

            if file.filename == '':
                return jsonify({
                    'error': 'Validation failed',
                    'message': 'No file selected'
                }), 400

            # Check file size
            file.seek(0, os.SEEK_END)
            file_size = file.tell()
            file.seek(0)

            max_size_bytes = max_size_mb * 1024 * 1024
            if file_size > max_size_bytes:
                return jsonify({
                    'error': 'Validation failed',
                    'message': f'File size exceeds {max_size_mb}MB limit'
                }), 400

            # Check file extension
            if allowed_extensions:
                import os
                filename = file.filename
                file_ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''

                if file_ext not in allowed_extensions:
                    return jsonify({
                        'error': 'Validation failed',
                        'message': f'File type not allowed. Allowed: {", ".join(allowed_extensions)}'
                    }), 400

            return f(*args, **kwargs)

        return decorated_function

    return decorator


# ============================================
# Helper Functions
# ============================================

def get_validation_error_response(error: ValidationError) -> dict:
    """
    Format a Pydantic ValidationError into a response dictionary

    Args:
        error: The ValidationError to format

    Returns:
        Dictionary with error details
    """
    errors = []
    for field_error in error.errors():
        field_path = '.'.join(str(loc) for loc in field_error['loc'])
        errors.append({
            'field': field_path,
            'message': field_error['msg'],
            'type': field_error['type']
        })

    return {
        'error': 'Validation failed',
        'details': errors
    }


def get_validated_data_or_default(schema_class: Type, data: dict, default: Any = None) -> Any:
    """
    Validate data against a schema, returning default if validation fails

    Args:
        schema_class: The Pydantic schema class
        data: The data to validate
        default: Default value if validation fails

    Returns:
        Validated data dictionary or default value
    """
    try:
        validated = schema_class(**data)
        return validated.model_dump()
    except ValidationError:
        return default


# Import os here to avoid circular imports
import os
