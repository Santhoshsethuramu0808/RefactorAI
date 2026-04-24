"""
Admin controller for the AI Code Reviewer application
Handles administrative operations including user management and analytics
"""

from flask import request, jsonify
from controllers.base_controller import BaseController
from services.admin_service import AdminService
from repositories.user_repository import UserRepository
from repositories.review_repository import ReviewRepository
from utils.mongodb_utils import get_db
from exceptions.controller_exceptions import RequestValidationError


class AdminController(BaseController):
    """Controller for admin operations"""

    def __init__(self):
        """Initialize admin controller"""
        super().__init__('admin', '/api/admin')

    def _register_routes(self):
        """Register all admin routes"""
        # Admin routes
        self.blueprint.add_url_rule('/users', 'get_users', self.get_users, methods=['GET'])
        self.blueprint.add_url_rule('/users/<user_id>', 'get_user', self.get_user, methods=['GET'])
        self.blueprint.add_url_rule('/users/<user_id>', 'update_user', self.update_user, methods=['PUT'])
        self.blueprint.add_url_rule('/users/<user_id>', 'delete_user', self.delete_user, methods=['DELETE'])
        self.blueprint.add_url_rule('/users/<user_id>/ban', 'ban_user', self.ban_user, methods=['POST'])
        self.blueprint.add_url_rule('/users/<user_id>/unban', 'unban_user', self.unban_user, methods=['POST'])

        self.blueprint.add_url_rule('/analytics', 'get_analytics', self.get_analytics, methods=['GET'])
        self.blueprint.add_url_rule('/reviews/stats', 'get_review_stats', self.get_review_stats, methods=['GET'])
        self.blueprint.add_url_rule('/system/health', 'get_system_health', self.get_system_health, methods=['GET'])
        self.blueprint.add_url_rule('/system/logs', 'get_system_logs', self.get_system_logs, methods=['GET'])

        self.blueprint.add_url_rule('/settings', 'get_settings', self.get_settings, methods=['GET'])
        self.blueprint.add_url_rule('/settings', 'update_settings', self.update_settings, methods=['PUT'])

    def _get_service(self) -> AdminService:
        """Get admin service instance"""
        db = get_db()
        user_repository = UserRepository(db)
        review_repository = ReviewRepository(db)
        return AdminService(user_repository, review_repository)

    def _get_user_id_from_request(self) -> str:
        """Get user ID from JWT token"""
        from flask_jwt_extended import get_jwt_identity
        user_id = get_jwt_identity()
        if not user_id:
            raise RequestValidationError("Authentication required")
        return user_id

    def _check_admin_privileges(self) -> None:
        """Check if user has admin privileges"""
        from services.auth_service import AuthService
        from repositories.user_repository import UserRepository
        from utils.mongodb_utils import get_db

        db = get_db()
        user_repository = UserRepository(db)
        auth_service = AuthService(user_repository)

        user_id = self._get_user_id_from_request()
        user = auth_service.get_user_profile(user_id)

        if user.get('role') != 'admin':
            raise RequestValidationError("Admin privileges required")

    def get_users(self):
        """Get all users (admin only)"""
        def handler():
            self._check_admin_privileges()
            data = self._get_request_data()

            # Parse pagination parameters
            pagination = self._validate_pagination_params(data)

            # Get users
            service = self._get_service()
            result = service.get_all_users(
                limit=pagination['limit'],
                skip=pagination['skip']
            )

            return self._success_response({
                'users': result['users'],
                'total': result['total'],
                'limit': pagination['limit'],
                'skip': pagination['skip']
            })

        return self._handle_request(handler)

    def get_user(self):
        """Get specific user details (admin only)"""
        def handler():
            self._check_admin_privileges()
            user_id = request.view_args['user_id']

            # Get user
            service = self._get_service()
            user = service.get_user_details(user_id)

            return self._success_response(user)

        return self._handle_request(handler)

    def update_user(self):
        """Update user information (admin only)"""
        def handler():
            self._check_admin_privileges()
            user_id = request.view_args['user_id']
            data = self._get_request_data()

            # Update user
            service = self._get_service()
            result = service.update_user(user_id, data)

            return self._success_response(result['data'], "User updated successfully")

        return self._handle_request(handler)

    def delete_user(self):
        """Delete user (admin only)"""
        def handler():
            self._check_admin_privileges()
            user_id = request.view_args['user_id']

            # Delete user
            service = self._get_service()
            service.delete_user(user_id)

            return self._success_response(None, "User deleted successfully")

        return self._handle_request(handler)

    def ban_user(self):
        """Ban a user (admin only)"""
        def handler():
            self._check_admin_privileges()
            user_id = request.view_args['user_id']

            # Ban user
            service = self._get_service()
            service.ban_user(user_id)

            return self._success_response(None, "User banned successfully")

        return self._handle_request(handler)

    def unban_user(self):
        """Unban a user (admin only)"""
        def handler():
            self._check_admin_privileges()
            user_id = request.view_args['user_id']

            # Unban user
            service = self._get_service()
            service.unban_user(user_id)

            return self._success_response(None, "User unbanned successfully")

        return self._handle_request(handler)

    def get_analytics(self):
        """Get system analytics (admin only)"""
        def handler():
            self._check_admin_privileges()

            # Get analytics
            service = self._get_service()
            analytics = service.get_system_analytics()

            return self._success_response(analytics)

        return self._handle_request(handler)

    def get_review_stats(self):
        """Get review statistics (admin only)"""
        def handler():
            self._check_admin_privileges()

            # Get review stats
            service = self._get_service()
            stats = service.get_review_statistics()

            return self._success_response(stats)

        return self._handle_request(handler)

    def get_system_health(self):
        """Get system health status (admin only)"""
        def handler():
            self._check_admin_privileges()

            # Get system health
            service = self._get_service()
            health = service.get_system_health()

            return self._success_response(health)

        return self._handle_request(handler)

    def get_system_logs(self):
        """Get system logs (admin only)"""
        def handler():
            self._check_admin_privileges()
            data = self._get_request_data()

            # Parse parameters
            limit = data.get('limit', 100)
            level = data.get('level', 'all')
            start_date = data.get('start_date')
            end_date = data.get('end_date')

            # Get system logs
            service = self._get_service()
            logs = service.get_system_logs(
                limit=limit,
                level=level,
                start_date=start_date,
                end_date=end_date
            )

            return self._success_response({
                'logs': logs,
                'total': len(logs),
                'limit': limit
            })

        return self._handle_request(handler)

    def get_settings(self):
        """Get system settings (admin only)"""
        def handler():
            self._check_admin_privileges()

            # Get settings
            service = self._get_service()
            settings = service.get_system_settings()

            return self._success_response(settings)

        return self._handle_request(handler)

    def update_settings(self):
        """Update system settings (admin only)"""
        def handler():
            self._check_admin_privileges()
            data = self._get_request_data()

            # Update settings
            service = self._get_service()
            result = service.update_system_settings(data)

            return self._success_response(result['data'], "Settings updated successfully")

        return self._handle_request(handler)

    def _log_error(self, error: Exception) -> None:
        """Log admin controller errors"""
        # Basic error logging for admin operations
        pass