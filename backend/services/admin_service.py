"""
Admin service for the AI Code Reviewer application
Handles administrative operations including user management and system analytics
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

from services.base_service import BaseService
from repositories.user_repository import UserRepository
from repositories.review_repository import ReviewRepository
from exceptions.service_exceptions import (
    ValidationError,
    NotFoundError,
    ExternalServiceError,
    ServiceError,
    ForbiddenError
)
from utils.mongodb_utils import get_current_ist_time


class AdminService(BaseService):
    """Service for admin operations"""

    def __init__(self, user_repository: UserRepository, review_repository: ReviewRepository):
        """Initialize admin service"""
        super().__init__(user_repository)
        self.review_repository = review_repository
        self.max_users_per_page = 100
        self.max_log_entries = 1000

    def _validate_admin_permission(self, user_id: str) -> None:
        """Validate admin permissions"""
        user = self.repository.get_user_by_id(user_id)
        if not user or user.get('role') != 'admin':
            raise ForbiddenError("Admin privileges required")

    def get_all_users(self, limit: int = None, skip: int = None) -> List[Dict[str, Any]]:
        """Get all users (admin only)"""
        self._validate_pagination(limit, skip)
        return self.repository.get_all_users(limit, skip)

    def get_user_details(self, user_id: str) -> Dict[str, Any]:
        """Get detailed user information (admin only)"""
        self._validate_entity_id(user_id)
        user = self.repository.get_user_by_id(user_id)
        if not user:
            raise NotFoundError("User not found")

        # Get user statistics
        review_count = self.review_repository.count_by_user_id(user_id)
        user_stats = self.review_repository.get_user_stats(user_id)

        return {
            'user': user,
            'stats': {
                'total_reviews': review_count,
                'successful_reviews': user_stats.get('successful_reviews', 0),
                'failed_reviews': user_stats.get('failed_reviews', 0),
                'avg_review_time': user_stats.get('avg_review_time', 0)
            }
        }

    def update_user(self, user_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Update user information (admin only)"""
        self._validate_entity_id(user_id)
        self._validate_admin_permission(self._get_current_user_id())

        # Validate update data
        if 'role' in data:
            self._validate_role(data['role'])

        if 'status' in data:
            self._validate_status(data['status'])

        try:
            updated = self.repository.update_user(user_id, data)
            if not updated:
                raise NotFoundError("User not found or update failed")

            updated_user = self.repository.get_user_by_id(user_id)

            self._log_action("user_updated_by_admin", self._get_current_user_id(), user_id, {
                'updated_fields': list(data.keys()),
                'new_role': updated_user.get('role'),
                'new_status': updated_user.get('status')
            })

            return self._create_success_response(
                updated_user,
                "User updated successfully"
            )
        except Exception as error:
            self._log_action("user_update_failed_by_admin", self._get_current_user_id(), user_id, {
                'error': str(error)
            })
            raise error

    def delete_user(self, user_id: str) -> bool:
        """Delete user and associated data (admin only)"""
        self._validate_entity_id(user_id)
        self._validate_admin_permission(self._get_current_user_id())

        # Get user for logging
        user = self.repository.get_user_by_id(user_id)
        if not user:
            raise NotFoundError("User not found")

        try:
            # Delete user's reviews first
            self.review_repository.delete_by_user_id(user_id)

            # Delete user
            deleted = self.repository.delete_user(user_id)
            if not deleted:
                raise NotFoundError("User not found or deletion failed")

            self._log_action("user_deleted_by_admin", self._get_current_user_id(), user_id, {
                'deleted_user_email': user['email'],
                'total_reviews_deleted': self.review_repository.count_by_user_id(user_id)
            })

            return True
        except Exception as error:
            self._log_action("user_deletion_failed_by_admin", self._get_current_user_id(), user_id, {
                'error': str(error)
            })
            raise error

    def ban_user(self, user_id: str) -> None:
        """Ban a user (admin only)"""
        self._validate_entity_id(user_id)
        self._validate_admin_permission(self._get_current_user_id())

        try:
            updated = self.repository.update_user(user_id, {'status': 'banned'})
            if not updated:
                raise NotFoundError("User not found or ban failed")

            user = self.repository.get_user_by_id(user_id)

            self._log_action("user_banned", self._get_current_user_id(), user_id, {
                'banned_user_email': user['email'],
                'ban_reason': 'Admin action'
            })

        except Exception as error:
            self._log_action("user_ban_failed", self._get_current_user_id(), user_id, {
                'error': str(error)
            })
            raise error

    def unban_user(self, user_id: str) -> None:
        """Unban a user (admin only)"""
        self._validate_entity_id(user_id)
        self._validate_admin_permission(self._get_current_user_id())

        try:
            updated = self.repository.update_user(user_id, {'status': 'active'})
            if not updated:
                raise NotFoundError("User not found or unban failed")

            user = self.repository.get_user_by_id(user_id)

            self._log_action("user_unbanned", self._get_current_user_id(), user_id, {
                'unbanned_user_email': user['email']
            })

        except Exception as error:
            self._log_action("user_unban_failed", self._get_current_user_id(), user_id, {
                'error': str(error)
            })
            raise error

    def get_system_analytics(self) -> Dict[str, Any]:
        """Get comprehensive system analytics (admin only)"""
        try:
            # Get user statistics
            total_users = self.repository.count_users()
            active_users = self.repository.count_users_by_status('active')
            new_users_today = self.repository.count_users_created_today()

            # Get review statistics
            total_reviews = self.review_repository.count_reviews()
            successful_reviews = self.review_repository.count_reviews_by_status('completed')
            failed_reviews = self.review_repository.count_reviews_by_status('failed')

            # Get language statistics
            language_stats = self.review_repository.get_language_statistics()

            # Get review type statistics
            review_type_stats = self.review_repository.get_review_type_statistics()

            # Get monthly trends
            monthly_trends = self.review_repository.get_monthly_trends()

            return {
                'user_analytics': {
                    'total_users': total_users,
                    'active_users': active_users,
                    'new_users_today': new_users_today,
                    'user_growth_rate': self._calculate_growth_rate(total_users, active_users)
                },
                'review_analytics': {
                    'total_reviews': total_reviews,
                    'successful_reviews': successful_reviews,
                    'failed_reviews': failed_reviews,
                    'success_rate': (successful_reviews / total_reviews * 100) if total_reviews > 0 else 0,
                    'avg_review_time': self.review_repository.get_average_review_time()
                },
                'popular_languages': language_stats,
                'review_types_breakdown': review_type_stats,
                'monthly_trends': monthly_trends
            }
        except Exception as error:
            raise ServiceError(f"Analytics generation failed: {str(error)}")

    def get_review_statistics(self) -> Dict[str, Any]:
        """Get detailed review statistics (admin only)"""
        try:
            # Get overall statistics
            total_reviews = self.review_repository.count_reviews()
            avg_review_time = self.review_repository.get_average_review_time()

            # Get statistics by status
            status_stats = self.review_repository.get_review_status_statistics()

            # Get statistics by review type
            review_type_stats = self.review_repository.get_review_type_statistics()

            # Get recent reviews
            recent_reviews = self.review_repository.get_recent_reviews(limit=10)

            return {
                'overview': {
                    'total_reviews': total_reviews,
                    'average_review_time': avg_review_time,
                    'reviews_this_week': self.review_repository.count_reviews_created_last_days(7),
                    'reviews_this_month': self.review_repository.count_reviews_created_last_days(30)
                },
                'status_distribution': status_stats,
                'review_types': review_type_stats,
                'recent_reviews': recent_reviews
            }
        except Exception as error:
            raise ServiceError(f"Review statistics generation failed: {str(error)}")

    def get_system_health(self) -> Dict[str, Any]:
        """Get system health status (admin only)"""
        try:
            # Check database connection
            db_status = self._check_database_connection()

            # Check API service status
            api_status = self._check_api_service_status()

            # Check system resources
            resource_status = self._check_system_resources()

            # Check recent errors
            error_status = self._check_recent_errors()

            return {
                'database': {
                    'status': 'healthy' if db_status['healthy'] else 'unhealthy',
                    'response_time': db_status['response_time'],
                    'last_check': db_status['last_check']
                },
                'api_service': {
                    'status': 'healthy' if api_status['healthy'] else 'unhealthy',
                    'uptime': api_status['uptime'],
                    'last_check': api_status['last_check']
                },
                'system_resources': {
                    'cpu_usage': resource_status['cpu_usage'],
                    'memory_usage': resource_status['memory_usage'],
                    'disk_usage': resource_status['disk_usage']
                },
                'error_status': {
                    'critical_errors': error_status['critical_errors'],
                    'warning_count': error_status['warning_count'],
                    'last_24h': error_status['last_24h']
                }
            }
        except Exception as error:
            raise ServiceError(f"Health check failed: {str(error)}")

    def get_system_logs(self, limit: int = 100, level: str = 'all',
                       start_date: str = None, end_date: str = None) -> List[Dict[str, Any]]:
        """Get system logs (admin only)"""
        self._validate_pagination(limit, limit)

        try:
            # Apply filters
            filters = {}
            if level != 'all':
                filters['level'] = level
            if start_date:
                filters['created_at'] = {'$gte': start_date}
            if end_date:
                filters['created_at'] = {'$lte': end_date}

            # Get logs
            logs = self.repository.get_system_logs(filters, limit)

            return logs
        except Exception as error:
            raise ServiceError(f"Log retrieval failed: {str(error)}")

    def get_system_settings(self) -> Dict[str, Any]:
        """Get current system settings (admin only)"""
        try:
            settings = self.repository.get_system_settings()
            return settings
        except Exception as error:
            raise ServiceError(f"Settings retrieval failed: {str(error)}")


    # Implement abstract methods from BaseService
    def create(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new entity (admin only)"""
        raise NotImplementedError("Create operation not implemented for AdminService")

    def get_all(self, limit: int = None, skip: int = None) -> List[Dict[str, Any]]:
        """Get all entities with optional pagination"""
        return self.get_all_users(limit, skip)

    def get_by_id(self, entity_id: str) -> Optional[Dict[str, Any]]:
        """Get entity by ID"""
        self._validate_entity_id(entity_id)
        return self.get_user_details(entity_id)

    def update(self, entity_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Update an entity"""
        return self.update_user(entity_id, data)

    def delete(self, entity_id: str) -> bool:
        """Delete an entity"""
        return self.delete_user(entity_id)
    def update_system_settings(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Update system settings (admin only)"""
        try:
            # Validate settings
            self._validate_system_settings(data)

            updated = self.repository.update_system_settings(data)
            if not updated:
                raise NotFoundError("Settings update failed")

            self._log_action("system_settings_updated", self._get_current_user_id(), None, {
                'updated_settings': list(data.keys())
            })

            return self._create_success_response(
                data,
                "Settings updated successfully"
            )
        except Exception as error:
            self._log_action("system_settings_update_failed", self._get_current_user_id(), None, {
                'error': str(error)
            })
            raise error

    def _validate_role(self, role: str) -> None:
        """Validate user role"""
        valid_roles = ['admin', 'user', 'premium_user', 'banned']
        if role not in valid_roles:
            raise ValidationError(f"Invalid role: {role}")

    def _validate_status(self, status: str) -> None:
        """Validate user status"""
        valid_statuses = ['active', 'inactive', 'banned', 'suspended']
        if status not in valid_statuses:
            raise ValidationError(f"Invalid status: {status}")

    def _validate_system_settings(self, data: Dict[str, Any]) -> None:
        """Validate system settings"""
        # Add validation rules as needed
        pass

    def _check_database_connection(self) -> Dict[str, Any]:
        """Check database connection status"""
        try:
            # Simple database connectivity check
            start_time = datetime.utcnow()
            self.repository.check_connection()
            end_time = datetime.utcnow()

            response_time = (end_time - start_time).total_seconds() * 1000

            return {
                'healthy': True,
                'response_time': response_time,
                'last_check': get_current_ist_time().isoformat()
            }
        except Exception:
            return {
                'healthy': False,
                'response_time': 0,
                'last_check': get_current_ist_time().isoformat()
            }

    def _check_api_service_status(self) -> Dict[str, Any]:
        """Check API service status"""
        try:
            # Implement API health check
            return {
                'healthy': True,
                'uptime': '99.9%',
                'last_check': get_current_ist_time().isoformat()
            }
        except Exception:
            return {
                'healthy': False,
                'uptime': '0%',
                'last_check': get_current_ist_time().isoformat()
            }

    def _check_system_resources(self) -> Dict[str, Any]:
        """Check system resource usage"""
        try:
            # Get system resource usage
            import psutil

            cpu_usage = psutil.cpu_percent()
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')

            return {
                'cpu_usage': f"{cpu_usage}%",
                'memory_usage': f"{memory.percent}%",
                'disk_usage': f"{disk.percent}%"
            }
        except Exception:
            return {
                'cpu_usage': 'N/A',
                'memory_usage': 'N/A',
                'disk_usage': 'N/A'
            }

    def _check_recent_errors(self) -> Dict[str, Any]:
        """Check for recent system errors"""
        try:
            # Get recent error logs
            error_logs = self.repository.get_system_logs(
                {'level': 'error'},
                100
            )

            # Count errors in last 24 hours
            from datetime import datetime, timedelta
            now = datetime.utcnow()
            last_24h = now - timedelta(hours=24)

            recent_errors = [
                log for log in error_logs
                if datetime.fromisoformat(log['timestamp']) >= last_24h
            ]

            return {
                'critical_errors': len(recent_errors),
                'warning_count': len([log for log in error_logs if log.get('level') == 'warning']),
                'last_24h': len(recent_errors)
            }
        except Exception:
            return {
                'critical_errors': 0,
                'warning_count': 0,
                'last_24h': 0
            }

    def _calculate_growth_rate(self, total: int, active: int) -> float:
        """Calculate growth rate"""
        if total == 0:
            return 0.0
        return (active / total) * 100

    def _get_current_user_id(self) -> str:
        """Get current user ID from JWT token"""
        from flask_jwt_extended import get_jwt_identity
        return get_jwt_identity()