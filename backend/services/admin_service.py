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
        if not user:
            raise ForbiddenError("User not found")
        if user.get('role') != 'admin':
            raise ForbiddenError("Admin privileges required")
        if user.get('is_active') is False:
            raise ForbiddenError("Admin account is not active")

    def get_all_users(self, limit: int = None, skip: int = None, requester_id: str = None,
                      search: str = None) -> Dict[str, Any]:
        """Get all users (admin only). Returns dict with 'users' list and 'total' DB count."""
        self._validate_pagination(limit, skip)
        if requester_id:
            self._validate_admin_permission(requester_id)
        total = self.repository.count_users_total(search=search)
        users = self.repository.get_all_users(limit, skip)
        return {'users': users, 'total': total}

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
            # Count reviews before deletion so the audit log records the correct number
            reviews_to_delete = self.review_repository.count_by_user_id(user_id)

            # Delete user's reviews first
            self.review_repository.delete_by_user_id(user_id)

            # Delete user
            deleted = self.repository.delete_user(user_id)
            if not deleted:
                raise NotFoundError("User not found or deletion failed")

            self._log_action("user_deleted_by_admin", self._get_current_user_id(), user_id, {
                'deleted_user_email': user['email'],
                'total_reviews_deleted': reviews_to_delete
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
        """Get comprehensive system analytics (admin only) - Uses flow.md analytics utility"""
        try:
            from utils.analytics import get_system_analytics
            return get_system_analytics()
        except Exception as error:
            raise ServiceError(f"Analytics generation failed: {str(error)}")

    def change_user_role(self, user_id: str, new_role: str) -> Dict[str, Any]:
        """Change a user's role (admin only) - flow.md Phase 7"""
        self._validate_entity_id(user_id)
        self._validate_admin_permission(self._get_current_user_id())
        self._validate_role(new_role)

        from utils.mongodb_utils import update_user, get_user_by_id
        from utils.audit_logger import log_admin_action, AuditAction

        # Verify user exists
        user = get_user_by_id(user_id)
        if not user:
            raise NotFoundError("User not found")

        old_role = user.role
        if old_role == new_role:
            raise ValidationError("User already has this role")

        # Update user role
        update_data = {'role': new_role, 'updated_at': datetime.utcnow()}
        updated = update_user(user_id, update_data)

        if not updated:
            raise ServiceError("Failed to update user role")

        # Log the action
        log_admin_action(
            self._get_current_user_id(),
            AuditAction.ADMIN_VIEW_USERS,
            user_id,
            {'action': 'role_change', 'old_role': old_role, 'new_role': new_role}
        )

        # Return updated user
        updated_user = get_user_by_id(user_id)
        return self._create_success_response(
            {'id': user_id, 'email': updated_user.email, 'role': new_role},
            f"User role changed from {old_role} to {new_role}"
        )

    def get_audit_logs(self, page: int = 1, per_page: int = 100, action_type: str = None,
                      user_id: str = None, start_date: str = None, end_date: str = None) -> Dict[str, Any]:
        """Get audit logs with filtering - flow.md Phase 7"""
        from utils.analytics import get_audit_logs_collection
        from bson import ObjectId
        from datetime import datetime

        self._validate_pagination(page, per_page)

        collection = get_audit_logs_collection()
        skip = (page - 1) * per_page

        # Build query
        query = {}
        if action_type:
            query['action_type'] = action_type
        if user_id:
            query['user_id'] = ObjectId(user_id) if isinstance(user_id, str) else user_id
        if start_date or end_date:
            query['timestamp'] = {}
            if start_date:
                # Validate date format to prevent injection
                try:
                    query['timestamp']['$gte'] = datetime.fromisoformat(start_date)
                except ValueError:
                    raise ValidationError(f'Invalid start_date format: {start_date}')
            if end_date:
                try:
                    query['timestamp']['$lte'] = datetime.fromisoformat(end_date)
                except ValueError:
                    raise ValidationError(f'Invalid end_date format: {end_date}')

        total = collection.count_documents(query)
        cursor = collection.find(query).sort('timestamp', -1).skip(skip).limit(per_page)
        logs = list(cursor)

        # Format logs
        formatted_logs = []
        for log in logs:
            formatted_logs.append({
                'id': str(log['_id']),
                'user_id': str(log['user_id']) if log.get('user_id') else None,
                'action_type': log.get('action_type'),
                'target_id': str(log['target_id']) if log.get('target_id') else None,
                'target_type': log.get('target_type'),
                'metadata': log.get('metadata', {}),
                'ip_address': log.get('ip_address'),
                'timestamp': log['timestamp'].isoformat() if hasattr(log['timestamp'], 'isoformat') else str(log['timestamp'])
            })

        return {
            'logs': formatted_logs,
            'total': total,
            'page': page,
            'pages': (total + per_page - 1) // per_page
        }

    def bulk_user_action(self, user_ids: list, action: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
        """Perform bulk action on multiple users - flow.md Phase 7"""
        self._validate_admin_permission(self._get_current_user_id())

        from utils.mongodb_utils import update_user, get_users_collection
        from utils.audit_logger import log_admin_action, AuditAction
        from bson import ObjectId

        valid_actions = ['activate', 'deactivate', 'delete', 'change_role', 'reset_quota']
        if action not in valid_actions:
            raise ValidationError(f"Invalid bulk action: {action}")

        results = {'success': [], 'failed': []}

        for user_id in user_ids:
            try:
                user_id_obj = ObjectId(user_id) if isinstance(user_id, str) else user_id

                # Verify user exists
                user = get_users_collection().find_one({'_id': user_id_obj})
                if not user:
                    results['failed'].append({'user_id': str(user_id), 'error': 'User not found'})
                    continue

                # Perform action
                if action == 'activate':
                    update_user(str(user_id_obj), {'is_active': True, 'updated_at': datetime.utcnow()})
                elif action == 'deactivate':
                    update_user(str(user_id_obj), {'is_active': False, 'updated_at': datetime.utcnow()})
                elif action == 'delete':
                    get_users_collection().delete_one({'_id': user_id_obj})
                elif action == 'change_role':
                    if params and params.get('role'):
                        self._validate_role(params['role'])
                        update_user(str(user_id_obj), {'role': params['role'], 'updated_at': datetime.utcnow()})
                elif action == 'reset_quota':
                    from utils.mongodb_utils import get_user_by_id
                    user_obj = get_user_by_id(str(user_id_obj))
                    if user_obj:
                        new_usage_stats = user_obj.usage_stats.copy()
                        new_usage_stats['reviews_this_month'] = 0
                        new_usage_stats['code_gen_count'] = 0
                        update_user(str(user_id_obj), {'usage_stats': new_usage_stats})

                results['success'].append(str(user_id))

            except Exception as e:
                results['failed'].append({'user_id': str(user_id), 'error': str(e)})

        # Log bulk action
        log_admin_action(
            self._get_current_user_id(),
            'bulk_user_action',
            None,
            {'action': action, 'user_ids': user_ids, 'results': {'success_count': len(results['success']), 'failed_count': len(results['failed'])}}
        )

        return {
            'message': f"Bulk {action} completed",
            'results': results
        }

    def get_user_analytics(self, user_id: str) -> Dict[str, Any]:
        """Get analytics for a specific user - flow.md Phase 7"""
        from utils.analytics import get_user_analytics
        return get_user_analytics(user_id)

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

            def _pct_ok(val, threshold=90):
                """Return 'healthy'/'degraded' for a numeric percentage, or 'healthy' if unavailable."""
                if val is None:
                    return 'healthy'
                try:
                    return 'healthy' if float(val) < threshold else 'degraded'
                except (ValueError, TypeError):
                    return 'healthy'

            services = {
                'database':    'healthy' if db_status['healthy'] else 'unhealthy',
                'api_service': 'healthy' if api_status['healthy'] else 'unhealthy',
                'cpu':         _pct_ok(resource_status.get('cpu_usage')),
                'memory':      _pct_ok(resource_status.get('memory_usage')),
                'disk':        _pct_ok(resource_status.get('disk_usage')),
                'errors':      'healthy' if error_status.get('critical_errors', 0) == 0 else 'degraded',
            }

            all_healthy = all(v == 'healthy' for v in services.values())
            any_unhealthy = any(v == 'unhealthy' for v in services.values())
            overall = 'healthy' if all_healthy else ('unhealthy' if any_unhealthy else 'degraded')

            return {
                'status': overall,
                'services': services,
                'details': {
                    'database': {
                        'status': 'healthy' if db_status['healthy'] else 'unhealthy',
                        'response_time': db_status['response_time'],
                        'last_check': db_status['last_check'],
                    },
                    'api_service': {
                        'status': 'healthy' if api_status['healthy'] else 'unhealthy',
                        'uptime': api_status['uptime'],
                        'last_check': api_status['last_check'],
                    },
                    'system_resources': {
                        'cpu_usage': resource_status['cpu_usage'],
                        'memory_usage': resource_status['memory_usage'],
                        'disk_usage': resource_status['disk_usage'],
                    },
                    'error_status': {
                        'critical_errors': error_status['critical_errors'],
                        'warning_count': error_status['warning_count'],
                        'last_24h': error_status['last_24h'],
                    },
                },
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
        return self.get_all_users(limit, skip)['users']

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
        valid_roles = ['admin', 'developer', 'user', 'premium_user', 'banned']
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
            import time
            uptime_seconds = round(time.time() - self._start_time) if hasattr(self, '_start_time') else None
            return {
                'healthy': True,
                'uptime': uptime_seconds,
                'last_check': get_current_ist_time().isoformat()
            }
        except Exception:
            return {
                'healthy': False,
                'uptime': None,
                'last_check': get_current_ist_time().isoformat()
            }

    def _check_system_resources(self) -> Dict[str, Any]:
        """Check system resource usage — returns numeric percentages"""
        try:
            import psutil
            cpu_usage    = psutil.cpu_percent(interval=0.1)
            memory       = psutil.virtual_memory()
            disk         = psutil.disk_usage('/')
            return {
                'cpu_usage':    round(cpu_usage, 1),
                'memory_usage': round(memory.percent, 1),
                'disk_usage':   round(disk.percent, 1),
            }
        except Exception:
            return {
                'cpu_usage':    None,
                'memory_usage': None,
                'disk_usage':   None,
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