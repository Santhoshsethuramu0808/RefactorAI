"""
Authentication controller for the AI Code Reviewer application
Handles user authentication, registration, and profile management
"""

from flask import request, jsonify
from controllers.base_controller import BaseController
from services.auth_service import AuthService
from repositories.user_repository import UserRepository
from utils.mongodb_utils import get_db
from exceptions.controller_exceptions import RequestValidationError


class AuthController(BaseController):
    """Controller for authentication operations"""

    def __init__(self):
        """Initialize authentication controller"""
        super().__init__('auth', '/api/auth')

    def _register_routes(self):
        """Register all authentication routes"""
        # Public routes
        self.blueprint.add_url_rule('/register', 'register', self.register, methods=['POST'])
        self.blueprint.add_url_rule('/login', 'login', self.login, methods=['POST'])
        self.blueprint.add_url_rule('/profile', 'get_profile', self.get_profile, methods=['GET'])
        self.blueprint.add_url_rule('/profile', 'update_profile', self.update_profile, methods=['PUT'])

        # Protected routes (would need authentication decorator)
        self.blueprint.add_url_rule('/password', 'change_password', self.change_password, methods=['PUT'])

    def _get_service(self) -> AuthService:
        """Get authentication service instance"""
        db = get_db()
        user_repository = UserRepository(db)
        return AuthService(user_repository)

    def _get_user_id_from_request(self) -> str:
        """Get user ID from JWT token"""
        from flask_jwt_extended import get_jwt_identity
        user_id = get_jwt_identity()
        if not user_id:
            raise RequestValidationError("Authentication required")
        return user_id

    def register(self):
        """Register a new user"""
        def handler():
            data = self._get_request_data()

            # Validate required fields
            self._validate_required_fields(data, [
                'email', 'password', 'first_name', 'last_name'
            ])

            # Create user
            service = self._get_service()
            result = service.create(data)

            return self._success_response(result['data'], "User registered successfully")

        return self._handle_request(handler)

    def login(self):
        """Authenticate user"""
        def handler():
            data = self._get_request_data()

            # Validate required fields
            self._validate_required_fields(data, ['email', 'password'])

            # Authenticate user
            service = self._get_service()
            result = service.authenticate(data['email'], data['password'])

            return self._success_response(result['data'], "Login successful")

        return self._handle_request(handler)

    def get_profile(self):
        """Get user profile"""
        def handler():
            user_id = self._get_user_id_from_request()

            # Get user profile
            service = self._get_service()
            result = service.get_user_profile(user_id)

            return self._success_response(result['data'])

        return self._handle_request(handler)

    def update_profile(self):
        """Update user profile"""
        def handler():
            user_id = self._get_user_id_from_request()
            data = self._get_request_data()

            # Update user profile
            service = self._get_service()
            result = service.update(user_id, data)

            return self._success_response(result['data'], "Profile updated successfully")

        return self._handle_request(handler)

    def change_password(self):
        """Change user password"""
        def handler():
            user_id = self._get_user_id_from_request()
            data = self._get_request_data()

            # Validate required fields
            self._validate_required_fields(data, ['current_password', 'new_password'])

            # Change password
            service = self._get_service()
            result = service.change_password(
                user_id,
                data['current_password'],
                data['new_password']
            )

            return self._success_response(result['data'], "Password changed successfully")

        return self._handle_request(handler)

    def _log_error(self, error: Exception) -> None:
        """Log authentication errors"""
        # Basic error logging for authentication
        pass