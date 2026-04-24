"""
User repository for the AI Code Reviewer application
Handles all user-related data access operations
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
from pymongo.database import Database
from pymongo.errors import PyMongoError, DuplicateKeyError
from bson import ObjectId

from .base_repository import BaseRepository
from exceptions.repository_exceptions import (
    RepositoryError,
    DatabaseConnectionError,
    QueryError,
    DataValidationError,
    ConstraintViolationError
)
from exceptions.service_exceptions import NotFoundError, ConflictError


class UserRepository(BaseRepository):
    """Repository for user data operations"""

    def __init__(self, db: Database):
        """Initialize user repository"""
        super().__init__(db, 'users')
        self.required_fields = ['email', 'password', 'first_name', 'last_name']

    def _validate_data_format(self, data: Dict[str, Any]):
        """Validate user data format"""
        if 'email' in data:
            if '@' not in data['email']:
                raise DataValidationError("Invalid email format")
            if not data['email'].strip():
                raise DataValidationError("Email cannot be empty")

        if 'password' in data and len(data['password']) < 6:
            raise DataValidationError("Password must be at least 6 characters long")

        if 'role' in data and data['role'] not in ['user', 'admin']:
            raise DataValidationError("Role must be either 'user' or 'admin'")

    def create(self, data: Dict[str, Any]) -> str:
        """Create a new user"""
        # Add default values
        from utils.mongodb_utils import get_current_ist_time

        user_data = data.copy()
        user_data['created_at'] = get_current_ist_time()
        user_data['updated_at'] = get_current_ist_time()
        user_data['is_active'] = True
        user_data['last_login_at'] = None

        try:
            result = self.collection.insert_one(user_data)
            return str(result.inserted_id)
        except DuplicateKeyError as e:
            raise ConstraintViolationError(f"User with this email already exists: {str(e)}")
        except PyMongoError as e:
            raise RepositoryError(f"Failed to create user: {str(e)}")

    def find_by_id(self, entity_id: str) -> Optional[Dict[str, Any]]:
        """Find user by ID"""
        try:
            if not self._validate_id_format(entity_id):
                return None

            user_doc = self.collection.find_one({
                '_id': ObjectId(entity_id),
                'deleted_at': {'$exists': False}
            })

            if user_doc:
                user_doc = self._convert_object_id(self._convert_timestamps(user_doc))

            return user_doc
        except PyMongoError as e:
            raise RepositoryError(f"Database error while finding user by ID: {str(e)}")

    def find_by_filter(self, filter_dict: Dict[str, Any],
                      limit: int = None, skip: int = None,
                      sort: List[tuple] = None) -> List[Dict[str, Any]]:
        """Find users by filter"""
        try:
            # Apply default filters
            query = {'deleted_at': {'$exists': False}}
            if filter_dict:
                query.update(filter_dict)

            cursor = self.collection.find(query)

            if sort:
                cursor = cursor.sort(sort)
            else:
                cursor = cursor.sort([('created_at', -1)])

            if skip:
                cursor = cursor.skip(skip)
            if limit:
                cursor = cursor.limit(limit)

            users = list(cursor)
            return [self._convert_object_id(self._convert_timestamps(user)) for user in users]
        except PyMongoError as e:
            raise QueryError(f"Database error while finding users: {str(e)}")

    def update(self, entity_id: str, data: Dict[str, Any]) -> bool:
        """Update a user"""
        try:
            if not self._validate_id_format(entity_id):
                return False

            # Remove sensitive fields from updates
            from utils.mongodb_utils import get_current_ist_time
            update_data = data.copy()
            sensitive_fields = ['password', 'created_at']
            for field in sensitive_fields:
                update_data.pop(field, None)

            update_data['updated_at'] = get_current_ist_time()

            result = self.collection.update_one(
                {'_id': ObjectId(entity_id)},
                {'$set': update_data}
            )

            return result.modified_count > 0
        except PyMongoError as e:
            raise RepositoryError(f"Database error while updating user: {str(e)}")

    def delete(self, entity_id: str) -> bool:
        """Delete a user"""
        try:
            if not self._validate_id_format(entity_id):
                return False

            result = self.collection.delete_one({'_id': ObjectId(entity_id)})
            return result.deleted_count > 0
        except PyMongoError as e:
            raise RepositoryError(f"Database error while deleting user: {str(e)}")

    def find_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """Find user by email"""
        try:
            user_doc = self.collection.find_one({
                'email': email.lower().strip(),
                'deleted_at': {'$exists': False}
            })

            if user_doc:
                user_doc = self._convert_object_id(self._convert_timestamps(user_doc))

            return user_doc
        except PyMongoError as e:
            raise RepositoryError(f"Database error while finding user by email: {str(e)}")

    def update_last_login(self, entity_id: str) -> bool:
        """Update user's last login timestamp"""
        try:
            if not self._validate_id_format(entity_id):
                return False

            from utils.mongodb_utils import get_current_ist_time
            result = self.collection.update_one(
                {'_id': ObjectId(entity_id)},
                {'$set': {'last_login_at': get_current_ist_time()}}
            )

            return result.modified_count > 0
        except PyMongoError as e:
            raise RepositoryError(f"Database error while updating last login: {str(e)}")

    def get_user_stats(self, entity_id: str) -> Dict[str, Any]:
        """Get user statistics"""
        try:
            if not self._validate_id_format(entity_id):
                raise NotFoundError("User not found")

            # Get user's review statistics
            from utils.mongodb_utils import code_reviews_collection
            reviews_collection = code_reviews_collection()

            stats = {
                'total_reviews': reviews_collection.count_documents({'user_id': ObjectId(entity_id)}),
                'active_reviews': reviews_collection.count_documents({
                    'user_id': ObjectId(entity_id),
                    'status': 'completed'
                }),
                'languages_used': len(reviews_collection.distinct('language', {'user_id': ObjectId(entity_id)})),
                'created_at': None
            }

            # Get user creation date
            user_doc = self.find_by_id(entity_id)
            if user_doc:
                stats['created_at'] = user_doc.get('created_at')

            return stats
        except PyMongoError as e:
            raise RepositoryError(f"Database error while getting user stats: {str(e)}")

    def find_active_users(self, limit: int = None, skip: int = None) -> List[Dict[str, Any]]:
        """Find all active users"""
        try:
            query = {'is_active': True, 'deleted_at': {'$exists': False}}

            cursor = self.collection.find(query)
            cursor = cursor.sort([('created_at', -1)])

            if skip:
                cursor = cursor.skip(skip)
            if limit:
                cursor = cursor.limit(limit)

            users = list(cursor)
            return [self._convert_object_id(self._convert_timestamps(user)) for user in users]
        except PyMongoError as e:
            raise QueryError(f"Database error while finding active users: {str(e)}")

    def deactivate_user(self, entity_id: str) -> bool:
        """Deactivate a user"""
        try:
            if not self._validate_id_format(entity_id):
                return False

            from utils.mongodb_utils import get_current_ist_time
            result = self.collection.update_one(
                {'_id': ObjectId(entity_id)},
                {'$set': {'is_active': False, 'updated_at': get_current_ist_time()}}
            )

            return result.modified_count > 0
        except PyMongoError as e:
            raise RepositoryError(f"Database error while deactivating user: {str(e)}")

    def activate_user(self, entity_id: str) -> bool:
        """Activate a user"""
        try:
            if not self._validate_id_format(entity_id):
                return False

            from utils.mongodb_utils import get_current_ist_time
            result = self.collection.update_one(
                {'_id': ObjectId(entity_id)},
                {'$set': {'is_active': True, 'updated_at': get_current_ist_time()}}
            )

            return result.modified_count > 0
        except PyMongoError as e:
            raise RepositoryError(f"Database error while activating user: {str(e)}")

    def get_users_by_role(self, role: str, limit: int = None, skip: int = None) -> List[Dict[str, Any]]:
        """Get users by role"""
        try:
            query = {'role': role, 'deleted_at': None}

            cursor = self.collection.find(query)
            cursor = cursor.sort([('created_at', -1)])

            if skip:
                cursor = cursor.skip(skip)
            if limit:
                cursor = cursor.limit(limit)

            users = list(cursor)
            return [self._convert_object_id(self._convert_timestamps(user)) for user in users]
        except PyMongoError as e:
            raise QueryError(f"Database error while getting users by role: {str(e)}")

    # Admin-specific methods
    def get_all_users(self, limit: int = None, skip: int = None) -> List[Dict[str, Any]]:
        """Get all users (admin only)"""
        try:
            query = {'deleted_at': {'$exists': False}}

            cursor = self.collection.find(query)
            cursor = cursor.sort([('created_at', -1)])

            if skip:
                cursor = cursor.skip(skip)
            if limit:
                cursor = cursor.limit(limit)

            users = list(cursor)
            return [self._convert_object_id(self._convert_timestamps(user)) for user in users]
        except PyMongoError as e:
            raise QueryError(f"Database error while getting all users: {str(e)}")

    def count_users_total(self, search: str = None) -> int:
        """Count total non-deleted users, optionally filtered by a search term on email/name."""
        try:
            query = {'deleted_at': {'$exists': False}}
            if search:
                import re
                pattern = re.compile(re.escape(search), re.IGNORECASE)
                query['$or'] = [
                    {'email': {'$regex': pattern}},
                    {'first_name': {'$regex': pattern}},
                    {'last_name': {'$regex': pattern}}
                ]
            return self.collection.count_documents(query)
        except PyMongoError as e:
            raise RepositoryError(f"Database error while counting users: {str(e)}")

    def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get user by ID (admin only)"""
        try:
            user_doc = self.collection.find_one({
                '_id': ObjectId(user_id),
                'deleted_at': {'$exists': False}
            })

            if user_doc:
                user_doc = self._convert_object_id(self._convert_timestamps(user_doc))

            return user_doc
        except PyMongoError as e:
            raise RepositoryError(f"Database error while getting user by ID: {str(e)}")

    def update_user(self, user_id: str, data: Dict[str, Any]) -> bool:
        """Update user (admin only)"""
        try:
            if not self._validate_id_format(user_id):
                return False

            # Update data
            from utils.mongodb_utils import get_current_ist_time
            update_data = data.copy()
            update_data['updated_at'] = get_current_ist_time()

            result = self.collection.update_one(
                {'_id': ObjectId(user_id)},
                {'$set': update_data}
            )

            return result.modified_count > 0
        except PyMongoError as e:
            raise RepositoryError(f"Database error while updating user: {str(e)}")

    def delete_user(self, user_id: str) -> bool:
        """Delete user (admin only)"""
        try:
            if not self._validate_id_format(user_id):
                return False

            from utils.mongodb_utils import get_current_ist_time
            result = self.collection.update_one(
                {'_id': ObjectId(user_id)},
                {'$set': {'deleted_at': get_current_ist_time()}}
            )

            return result.modified_count > 0
        except PyMongoError as e:
            raise RepositoryError(f"Database error while deleting user: {str(e)}")

    def count_users(self) -> int:
        """Count total users"""
        try:
            return self.collection.count_documents({'deleted_at': {'$exists': False}})
        except PyMongoError as e:
            raise RepositoryError(f"Database error while counting users: {str(e)}")

    def count_users_by_status(self, status: str) -> int:
        """Count users by status"""
        try:
            # Handle both is_active boolean and status string
            if status == 'active':
                return self.collection.count_documents({
                    'is_active': True,
                    'deleted_at': {'$exists': False}
                })
            elif status == 'inactive':
                return self.collection.count_documents({
                    'is_active': False,
                    'deleted_at': {'$exists': False}
                })
            else:
                # Try status field
                return self.collection.count_documents({
                    'status': status,
                    'deleted_at': {'$exists': False}
                })
        except PyMongoError as e:
            raise RepositoryError(f"Database error while counting users by status: {str(e)}")

    def count_users_created_today(self) -> int:
        """Count users created today"""
        try:
            from datetime import timedelta
            from utils.mongodb_utils import get_current_ist_time

            # Get start of today in IST
            today = get_current_ist_time().replace(hour=0, minute=0, second=0, microsecond=0)

            return self.collection.count_documents({
                'created_at': {'$gte': today},
                'deleted_at': {'$exists': False}
            })
        except PyMongoError as e:
            raise RepositoryError(f"Database error while counting users created today: {str(e)}")

    def get_system_logs(self, filters: Dict[str, Any] = None, limit: int = 100) -> List[Dict[str, Any]]:
        """Get system logs (admin only)"""
        try:
            # This would typically be a separate collection
            # For now, return empty list
            return []
        except PyMongoError as e:
            raise RepositoryError(f"Database error while getting system logs: {str(e)}")

    def get_system_settings(self) -> Dict[str, Any]:
        """Get system settings (admin only)"""
        try:
            # This would typically be in a separate settings collection
            # For now, return default settings
            return {
                'max_file_size': 16 * 1024 * 1024,  # 16MB
                'max_reviews_per_day': 100,
                'supported_languages': ['python', 'java', 'cpp', 'javascript', 'php', 'html', 'css', 'sql'],
                'ai_provider': 'groq',
                'enable_notifications': True,
                'maintenance_mode': False
            }
        except PyMongoError as e:
            raise RepositoryError(f"Database error while getting system settings: {str(e)}")

    def update_system_settings(self, data: Dict[str, Any]) -> bool:
        """Update system settings (admin only)"""
        try:
            # This would typically update a separate settings collection
            # For now, just return success
            return True
        except PyMongoError as e:
            raise RepositoryError(f"Database error while updating system settings: {str(e)}")

    def check_connection(self) -> bool:
        """Check database connection"""
        try:
            self.collection.database.client.admin.command('ping')
            return True
        except PyMongoError:
            return False