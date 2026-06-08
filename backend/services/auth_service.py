"""
Authentication service for the AI Code Reviewer application
Handles user authentication, registration, and profile management
"""

from typing import Dict, Any, List, Optional
import re
import os
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

# Load environment variables to ensure RBAC config is available
load_dotenv(override=True)

from services.base_service import BaseService
from repositories.user_repository import UserRepository
from exceptions.service_exceptions import (
    ValidationError,
    AuthenticationError,
    AuthorizationError,
    NotFoundError,
    ConflictError
)
from exceptions.validation_exceptions import (
    InvalidInputError,
    InvalidFormatError,
    LengthValidationError
)
from utils.mongodb_utils import get_current_ist_time

# =============================================================================
# RBAC Configuration
# =============================================================================
ADMIN_EMAIL = os.getenv('ADMIN_EMAIL', '').lower().strip()
DEVELOPER_EMAILS = {
    e.strip().lower()
    for e in os.getenv('DEVELOPER_EMAILS', '').split(',')
    if e.strip()
}


class AuthService(BaseService):
    """Service for authentication and user management operations"""

    def __init__(self, user_repository: UserRepository):
        """Initialize authentication service"""
        super().__init__(user_repository)
        self.password_min_length = 12
        self.password_max_length = 128
        self.name_min_length = 2
        self.name_max_length = 50
        self.email_max_length = 255

    def _sanitize_input(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Sanitize input data - override to keep password for hashing

        Args:
            data: Input data to sanitize

        Returns:
            Sanitized data with password preserved
        """
        sanitized_data = data.copy()

        # Remove sensitive fields except password (we need it for hashing)
        sensitive_fields = ['token', 'secret', 'key']
        for field in sensitive_fields:
            if field in sanitized_data:
                del sanitized_data[field]

        # Keep password - it will be hashed before storage
        return sanitized_data

    def _validate_data_format(self, data: Dict[str, Any]) -> None:
        """Validate user data format"""
        super()._validate_data_format(data)

        if 'email' in data:
            self._validate_email(data['email'])

        if 'password' in data:
            self._validate_password(data['password'])

        if 'first_name' in data:
            self._validate_name(data['first_name'], 'First name')

        if 'last_name' in data:
            self._validate_name(data['last_name'], 'Last name')

        if 'role' in data and data['role'] not in ['user', 'developer', 'admin']:
            raise ValidationError("Role must be either 'user', 'developer', or 'admin'")

    def _validate_email(self, email: str) -> None:
        """Validate email format"""
        if not email or not isinstance(email, str):
            raise InvalidInputError("Email is required")

        email = email.strip()
        if len(email) > self.email_max_length:
            raise LengthValidationError(f"Email must be less than {self.email_max_length} characters")

        # Basic email format validation
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, email):
            raise InvalidFormatError("Invalid email format")

        # Check for common email issues
        if email.startswith('.') or email.endswith('.'):
            raise InvalidFormatError("Email cannot start or end with a dot")

        if '..' in email:
            raise InvalidFormatError("Email cannot contain consecutive dots")

    def _validate_password(self, password: str) -> None:
        """Validate password strength"""
        if not password or not isinstance(password, str):
            raise InvalidInputError("Password is required")

        password = password.strip()
        if len(password) < self.password_min_length:
            raise LengthValidationError(f"Password must be at least {self.password_min_length} characters long")

        if len(password) > self.password_max_length:
            raise LengthValidationError(f"Password must be less than {self.password_max_length} characters")

        # Check for password strength
        has_uppercase = any(c.isupper() for c in password)
        has_lowercase = any(c.islower() for c in password)
        has_digit = any(c.isdigit() for c in password)
        has_special = any(not c.isalnum() for c in password)

        strength_score = sum([has_uppercase, has_lowercase, has_digit, has_special])

        if strength_score < 2:
            raise ValidationError(
                "Password must contain at least 2 of the following: uppercase letters, "
                "lowercase letters, numbers, or special characters"
            )

        # Check for common weak passwords
        common_passwords = ['password', '123456', '12345678', '123456789', 'qwerty', 'abc123']
        if password.lower() in common_passwords:
            raise ValidationError("Password is too common")

    def _validate_name(self, name: str, field_name: str) -> None:
        """Validate name format"""
        if not name or not isinstance(name, str):
            raise InvalidInputError(f"{field_name} is required")

        name = name.strip()
        if len(name) < self.name_min_length:
            raise LengthValidationError(f"{field_name} must be at least {self.name_min_length} characters long")

        if len(name) > self.name_max_length:
            raise LengthValidationError(f"{field_name} must be less than {self.name_max_length} characters")

        # Check for invalid characters
        if not name.replace(' ', '').replace('-', '').replace("'", '').isalpha():
            raise InvalidFormatError(f"{field_name} can only contain letters, spaces, hyphens, and apostrophes")

    def create(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new user"""
        self._validate_required_fields(data, ['email', 'password', 'first_name', 'last_name'])
        self._validate_data_format(data)

        # Sanitize input
        sanitized_data = self._sanitize_input(data)
        sanitized_data['email'] = sanitized_data['email'].lower().strip()
        sanitized_data['first_name'] = sanitized_data['first_name'].strip()
        sanitized_data['last_name'] = sanitized_data['last_name'].strip()

        # Auto-assign role based on email (RBAC)
        email = sanitized_data['email']
        if email == ADMIN_EMAIL:
            sanitized_data['role'] = 'admin'
        elif email in DEVELOPER_EMAILS:
            sanitized_data['role'] = 'developer'
        else:
            sanitized_data['role'] = 'user'  # Default role for self-registration

        # Check if user already exists
        existing_user = self.repository.find_by_email(sanitized_data['email'])
        if existing_user:
            raise ConflictError("User with this email already exists")

        # Hash password
        sanitized_data['password_hash'] = generate_password_hash(sanitized_data['password'])
        # Remove plain password from data
        sanitized_data.pop('password', None)

        try:
            user_id = self.repository.create(sanitized_data)
            user = self.get_by_id(user_id)

            self._log_action("user_created", user['id'], None, {
                'email': user['email'],
                'role': user['role']
            })

            return self._create_success_response(
                user,
                "User created successfully"
            )
        except Exception as error:
            self._log_action("user_creation_failed", None, None, {
                'email': sanitized_data['email'],
                'error': str(error)
            })
            raise error

    def get_by_id(self, entity_id: str) -> Optional[Dict[str, Any]]:
        """Get user by ID"""
        self._validate_entity_id(entity_id)
        user = self.repository.find_by_id(entity_id)
        if not user:
            raise NotFoundError("User not found")
        return user

    def get_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """Get user by email"""
        if not email or not isinstance(email, str):
            raise InvalidInputError("Email is required")

        email = email.strip().lower()
        user = self.repository.find_by_email(email)
        if not user:
            raise NotFoundError("User not found")
        return user

    def get_all(self, filters: Optional[Dict[str, Any]] = None,
               limit: int = None, skip: int = None) -> List[Dict[str, Any]]:
        """Get all users with optional filters"""
        self._validate_pagination(limit, skip)
        return self.repository.find_by_filter(filters or {}, limit, skip)

    def update(self, entity_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Update user information"""
        self._validate_entity_id(entity_id)
        user = self.get_by_id(entity_id)  # Ensure user exists

        # Check authorization
        self._check_authorization(user['id'], "update", entity_id)

        # Validate and sanitize data
        sanitized_data = self._sanitize_input(data)
        self._validate_data_format(sanitized_data)

        # Remove sensitive fields that can't be updated directly
        sanitized_data.pop('password', None)
        sanitized_data.pop('created_at', None)

        try:
            updated = self.repository.update(entity_id, sanitized_data)
            if not updated:
                raise NotFoundError("User not found or update failed")

            updated_user = self.get_by_id(entity_id)

            self._log_action("user_updated", entity_id, None, {
                'updated_fields': list(sanitized_data.keys())
            })

            return self._create_success_response(
                updated_user,
                "User updated successfully"
            )
        except Exception as error:
            self._log_action("user_update_failed", entity_id, None, {
                'error': str(error)
            })
            raise error

    def delete(self, entity_id: str) -> bool:
        """Delete user (soft delete)"""
        self._validate_entity_id(entity_id)
        user = self.get_by_id(entity_id)  # Ensure user exists

        # Check authorization
        self._check_authorization(user['id'], "delete", entity_id)

        try:
            deleted = self.repository.soft_delete(entity_id)
            if not deleted:
                raise NotFoundError("User not found or deletion failed")

            self._log_action("user_deleted", entity_id, None, {
                'email': user['email']
            })

            return True
        except Exception as error:
            self._log_action("user_deletion_failed", entity_id, None, {
                'error': str(error)
            })
            raise error

    def authenticate(self, email: str, password: str) -> Dict[str, Any]:
        """Authenticate user with email and password"""
        if not email or not password:
            raise AuthenticationError("Email and password are required")

        try:
            user = self.get_by_email(email)

            # Check password
            stored_password = user.get('password_hash') or user.get('password')
            if not stored_password or not check_password_hash(stored_password, password):
                raise AuthenticationError("Invalid email or password")

            # Update last login
            self.repository.update_last_login(user['id'])

            self._log_action("user_login", user['id'], None, {
                'email': user['email']
            })

            return self._create_success_response(
                {
                    'id': user['id'],
                    'email': user['email'],
                    'first_name': user['first_name'],
                    'last_name': user['last_name'],
                    'role': user['role']
                },
                "Authentication successful"
            )
        except AuthenticationError:
            # Log failed login attempt without exposing user details
            self._log_action("login_failed", None, None, {
                'email': email,
                'reason': 'invalid_credentials'
            })
            raise

    def change_password(self, entity_id: str, current_password: str, new_password: str) -> Dict[str, Any]:
        """Change user password"""
        self._validate_entity_id(entity_id)
        user = self.get_by_id(entity_id)

        # Check authorization
        self._check_authorization(user['id'], "change_password", entity_id)

        # Validate current password
        stored_password = user.get('password_hash') or user.get('password')
        if not stored_password or not check_password_hash(stored_password, current_password):
            raise AuthenticationError("Current password is incorrect")

        # Validate new password
        self._validate_password(new_password)

        try:
            # Hash new password
            hashed_password = generate_password_hash(new_password)
            updated = self.repository.update(entity_id, {'password_hash': hashed_password})

            if not updated:
                raise NotFoundError("User not found or password change failed")

            self._log_action("password_changed", entity_id, None, {
                'email': user['email']
            })

            return self._create_success_response(
                None,
                "Password changed successfully"
            )
        except Exception as error:
            self._log_action("password_change_failed", entity_id, None, {
                'error': str(error)
            })
            raise error

    def get_user_profile(self, entity_id: str) -> Dict[str, Any]:
        """Get user profile with statistics"""
        self._validate_entity_id(entity_id)
        user = self.get_by_id(entity_id)

        # Get user statistics
        stats = self.repository.get_user_stats(entity_id)

        profile = {
            'user': user,
            'statistics': stats,
            'created_at': user.get('created_at'),
            'last_login_at': user.get('last_login_at')
        }

        return self._create_success_response(
            profile,
            "User profile retrieved successfully"
        )

    def deactivate_user(self, entity_id: str) -> Dict[str, Any]:
        """Deactivate user account"""
        self._validate_entity_id(entity_id)
        user = self.get_by_id(entity_id)

        # Check authorization
        self._check_authorization(user['id'], "deactivate", entity_id)

        try:
            deactivated = self.repository.deactivate_user(entity_id)
            if not deactivated:
                raise NotFoundError("User not found or deactivation failed")

            self._log_action("user_deactivated", entity_id, None, {
                'email': user['email']
            })

            return self._create_success_response(
                None,
                "User deactivated successfully"
            )
        except Exception as error:
            self._log_action("user_deactivation_failed", entity_id, None, {
                'error': str(error)
            })
            raise error

    def activate_user(self, entity_id: str) -> Dict[str, Any]:
        """Activate user account"""
        self._validate_entity_id(entity_id)
        user = self.get_by_id(entity_id)

        # Check authorization
        self._check_authorization(user['id'], "activate", entity_id)

        try:
            activated = self.repository.activate_user(entity_id)
            if not activated:
                raise NotFoundError("User not found or activation failed")

            self._log_action("user_activated", entity_id, None, {
                'email': user['email']
            })

            return self._create_success_response(
                None,
                "User activated successfully"
            )
        except Exception as error:
            self._log_action("user_activation_failed", entity_id, None, {
                'error': str(error)
            })
            raise error

    def get_active_users(self, limit: int = None, skip: int = None) -> List[Dict[str, Any]]:
        """Get all active users"""
        self._validate_pagination(limit, skip)
        return self.repository.find_active_users(limit, skip)

    def search_users(self, search_term: str, limit: int = None, skip: int = None) -> List[Dict[str, Any]]:
        """Search users by email or name"""
        self._validate_pagination(limit, skip)
        if not search_term or not isinstance(search_term, str):
            raise InvalidInputError("Search term is required")

        # Basic search implementation - to be enhanced with full-text search
        users = self.get_all(limit=limit, skip=skip)
        search_term = search_term.lower()

        filtered_users = []
        for user in users:
            if (search_term in user.get('email', '').lower() or
                search_term in user.get('first_name', '').lower() or
                search_term in user.get('last_name', '').lower()):
                filtered_users.append(user)

        return filtered_users