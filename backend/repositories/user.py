"""
Repository Layer - Data Access Objects
Abstracts database operations for clean separation of concerns
"""
from typing import List, Optional, Dict, Any
from bson import ObjectId
from datetime import datetime
from pymongo import ASCENDING, DESCENDING
from core.container import container


class BaseRepository:
    """Base repository with common CRUD operations"""

    def __init__(self, collection_name: str):
        """Initialize repository with MongoDB collection"""
        self.collection = container.mongo_db[collection_name]

    def _to_object_id(self, id: str) -> ObjectId:
        """Convert string ID to ObjectId"""
        try:
            return ObjectId(id)
        except Exception:
            raise ValueError(f"Invalid ObjectId: {id}")

    def find_by_id(self, id: str) -> Optional[Dict]:
        """Find document by ID"""
        try:
            doc = self.collection.find_one({'_id': self._to_object_id(id)})
            if doc:
                doc['id'] = str(doc['_id'])
            return doc
        except Exception:
            return None

    def find_all(self, filter_query: Optional[Dict] = None, sort: Optional[List[tuple]] = None,
                 limit: Optional[int] = None, skip: Optional[int] = None) -> List[Dict]:
        """Find all documents matching filter"""
        cursor = self.collection.find(filter_query or {})

        if sort:
            for field, direction in sort:
                cursor = cursor.sort(field, direction)

        if skip:
            cursor = cursor.skip(skip)

        if limit:
            cursor = cursor.limit(limit)

        docs = list(cursor)
        for doc in docs:
            doc['id'] = str(doc['_id'])
        return docs

    def count(self, filter_query: Optional[Dict] = None) -> int:
        """Count documents matching filter"""
        return self.collection.count_documents(filter_query or {})

    def create(self, data: Dict) -> Dict:
        """Create a new document"""
        data['created_at'] = datetime.utcnow()
        if 'updated_at' not in data:
            data['updated_at'] = datetime.utcnow()

        result = self.collection.insert_one(data)
        return self.find_by_id(str(result.inserted_id))

    def update(self, id: str, data: Dict) -> bool:
        """Update document by ID"""
        data['updated_at'] = datetime.utcnow()
        result = self.collection.update_one(
            {'_id': self._to_object_id(id)},
            {'$set': data}
        )
        return result.modified_count > 0

    def delete(self, id: str) -> bool:
        """Delete document by ID"""
        result = self.collection.delete_one({'_id': self._to_object_id(id)})
        return result.deleted_count > 0

    def exists(self, filter_query: Dict) -> bool:
        """Check if any document matches filter"""
        return self.collection.count_documents(filter_query) > 0


class UserRepository(BaseRepository):
    """User repository with specific user operations"""

    def __init__(self):
        super().__init__('users')

    def find_by_email(self, email: str) -> Optional[Dict]:
        """Find user by email"""
        doc = self.collection.find_one({'email': email.lower()})
        if doc:
            doc['id'] = str(doc['_id'])
        return doc

    def find_admin_by_email(self, email: str) -> Optional[Dict]:
        """Find admin by email"""
        admins = container.mongo_db['admins']
        doc = admins.find_one({'email': email.lower()})
        if doc:
            doc['id'] = str(doc['_id'])
        return doc

    def find_any_by_email(self, email: str) -> Optional[Dict]:
        """Find user or admin by email"""
        doc = self.find_by_email(email)
        if not doc:
            doc = self.find_admin_by_email(email)
        return doc

    def search(self, query: str, page: int = 1, per_page: int = 20) -> List[Dict]:
        """Search users by name or email"""
        filter_query = {
            '$or': [
                {'first_name': {'$regex': query, '$options': 'i'}},
                {'last_name': {'$regex': query, '$options': 'i'}},
                {'email': {'$regex': query, '$options': 'i'}}
            ]
        }
        skip = (page - 1) * per_page
        return self.find_all(filter_query, limit=per_page, skip=skip)

    def get_active_users(self, page: int = 1, per_page: int = 20) -> List[Dict]:
        """Get all active users"""
        return self.find_all(
            {'is_active': True},
            sort=[('created_at', DESCENDING)],
            limit=per_page,
            skip=(page - 1) * per_page
        )

    def update_last_login(self, user_id: str) -> bool:
        """Update user's last login timestamp"""
        return self.update(user_id, {'last_login_at': datetime.utcnow()})

    def get_user_stats(self) -> Dict[str, Any]:
        """Get user statistics"""
        total_users = self.count()
        active_users = self.count({'is_active': True})
        admins = container.mongo_db['admins'].count_documents({})

        # Get users by role if role field exists
        role_distribution = {}
        pipeline = [
            {'$group': {'_id': '$role', 'count': {'$sum': 1}}}
        ]
        for doc in self.collection.aggregate(pipeline):
            role_distribution[doc['_id']] = doc['count']

        return {
            'total_users': total_users,
            'active_users': active_users,
            'admin_count': admins,
            'role_distribution': role_distribution
        }


class CodeSubmissionRepository(BaseRepository):
    """Code submission repository"""

    def __init__(self):
        super().__init__('code_submissions')

    def find_by_user_id(self, user_id: str, page: int = 1, per_page: int = 20,
                        sort: Optional[List[tuple]] = None) -> List[Dict]:
        """Find submissions by user ID"""
        filter_query = {'user_id': ObjectId(user_id)}
        skip = (page - 1) * per_page

        if sort is None:
            sort = [('created_at', DESCENDING)]

        return self.find_all(filter_query, sort=sort, limit=per_page, skip=skip)

    def find_by_project_id(self, project_id: str) -> List[Dict]:
        """Find submissions by project ID"""
        return self.find_all(
            {'project_id': ObjectId(project_id)},
            sort=[('created_at', DESCENDING)]
        )

    def find_by_status(self, status: str, user_id: Optional[str] = None) -> List[Dict]:
        """Find submissions by status"""
        filter_query = {'status': status}
        if user_id:
            filter_query['user_id'] = ObjectId(user_id)
        return self.find_all(filter_query, sort=[('created_at', DESCENDING)])

    def get_by_language(self, language: str) -> List[Dict]:
        """Get submissions by programming language"""
        return self.find_all({'language': language}, sort=[('created_at', DESCENDING)])

    def update_status(self, submission_id: str, status: str,
                      started_at: Optional[datetime] = None,
                      completed_at: Optional[datetime] = None) -> bool:
        """Update submission status and timestamps"""
        update_data = {'status': status}
        if started_at:
            update_data['started_at'] = started_at
        if completed_at:
            update_data['completed_at'] = completed_at
        if status in ['completed', 'error', 'cancelled']:
            update_data['completed_at'] = completed_at or datetime.utcnow()

        return self.update(submission_id, update_data)

    def get_user_submission_stats(self, user_id: str) -> Dict[str, Any]:
        """Get submission statistics for a user"""
        total = self.count({'user_id': ObjectId(user_id)})
        by_status = {}
        by_language = {}

        # Get status distribution
        pipeline = [
            {'$match': {'user_id': ObjectId(user_id)}},
            {'$group': {'_id': '$status', 'count': {'$sum': 1}}}
        ]
        for doc in self.collection.aggregate(pipeline):
            by_status[doc['_id']] = doc['count']

        # Get language distribution
        pipeline = [
            {'$match': {'user_id': ObjectId(user_id)}},
            {'$group': {'_id': '$language', 'count': {'$sum': 1}}}
        ]
        for doc in self.collection.aggregate(pipeline):
            by_language[doc['_id']] = doc['count']

        return {
            'total_submissions': total,
            'by_status': by_status,
            'by_language': by_language
        }


class ReviewRepository(BaseRepository):
    """Review repository"""

    def __init__(self):
        super().__init__('reviews')

    def find_by_submission_id(self, submission_id: str) -> List[Dict]:
        """Find reviews by submission ID"""
        return self.find_all(
            {'submission_id': ObjectId(submission_id)},
            sort=[('created_at', DESCENDING)]
        )

    def find_by_user_id(self, user_id: str, limit: int = 50) -> List[Dict]:
        """Find recent reviews by user ID"""
        return self.find_all(
            {'user_id': ObjectId(user_id)},
            sort=[('created_at', DESCENDING)],
            limit=limit
        )

    def get_review_stats(self) -> Dict[str, Any]:
        """Get review statistics"""
        total = self.count()

        pipeline = [
            {'$group': {'_id': '$review_type', 'count': {'$sum': 1}}}
        ]
        by_type = {}
        for doc in self.collection.aggregate(pipeline):
            by_type[doc['_id']] = doc['count']

        return {
            'total_reviews': total,
            'by_type': by_type
        }


class ProjectRepository(BaseRepository):
    """Project repository"""

    def __init__(self):
        super().__init__('projects')

    def find_by_user_id(self, user_id: str, include_inactive: bool = False) -> List[Dict]:
        """Find projects by user ID"""
        filter_query = {'user_id': ObjectId(user_id)}
        if not include_inactive:
            filter_query['is_active'] = True
        return self.find_all(filter_query, sort=[('updated_at', DESCENDING)])

    def get_project_count(self, user_id: str) -> int:
        """Get project count for user"""
        return self.count({'user_id': ObjectId(user_id), 'is_active': True})


class GitHubRepository(BaseRepository):
    """GitHub integration repository"""

    def __init__(self):
        super().__init__('github_integrations')

    def find_by_user_id(self, user_id: str) -> Optional[Dict]:
        """Find GitHub integration by user ID"""
        return self.find_by_id(user_id)

    def get_repos(self, integration_id: str) -> List[Dict]:
        """Get repositories for a GitHub integration"""
        repos = container.mongo_db['github_repos']
        cursor = repos.find({'integration_id': ObjectId(integration_id)})
        return list(cursor)
