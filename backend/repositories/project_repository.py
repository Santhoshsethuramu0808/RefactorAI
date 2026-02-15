"""
Project repository for the AI Code Reviewer application
Handles data access operations for projects
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
from bson import ObjectId

from repositories.base_repository import BaseRepository
from exceptions.repository_exceptions import RepositoryError
from utils.mongodb_utils import get_db


class ProjectRepository(BaseRepository):
    """Repository for project data operations"""

    def __init__(self, db):
        """Initialize project repository"""
        super().__init__(db, 'projects')
        self.required_fields = ['user_id', 'name', 'status']

    def _get_object_id(self, entity_id: str) -> ObjectId:
        """Convert string ID to ObjectId"""
        if isinstance(entity_id, ObjectId):
            return entity_id
        try:
            return ObjectId(entity_id)
        except Exception:
            raise RepositoryError(f"Invalid ID format: {entity_id}")

    def _validate_required_fields(self, data: Dict[str, Any]) -> None:
        """Validate required fields are present"""
        missing_fields = [field for field in self.required_fields if field not in data or not data[field]]
        if missing_fields:
            raise RepositoryError(f"Required fields are missing: {', '.join(missing_fields)}")

    def create(self, data: Dict[str, Any]) -> str:
        """Create a new project"""
        try:
            self._validate_required_fields(data)
            self._validate_data_format(data)

            # Insert project
            result = self.collection.insert_one(data)
            if not result.acknowledged:
                raise RepositoryError("Failed to create project")

            return str(result.inserted_id)
        except Exception as error:
            raise RepositoryError(f"Project creation failed: {str(error)}")

    def find_by_id(self, entity_id: str) -> Optional[Dict[str, Any]]:
        """Find project by ID"""
        try:
            project = self.collection.find_one({'_id': self._get_object_id(entity_id)})
            if project:
                # Convert ObjectId to string for consistency
                project['_id'] = str(project['_id'])
                return project
            return None
        except Exception as error:
            raise RepositoryError(f"Project lookup failed: {str(error)}")

    def find_by_filter(self, filters: Dict[str, Any], limit: int = None, skip: int = None, sort: List[tuple] = None) -> List[Dict[str, Any]]:
        """Find projects by filter criteria"""
        try:
            query = {}
            if 'user_id' in filters:
                query['user_id'] = filters['user_id']
            if 'status' in filters:
                query['status'] = filters['status']

            cursor = self.collection.find(query)

            # Apply sorting
            if sort:
                cursor = cursor.sort(sort)
            else:
                cursor = cursor.sort([('created_at', -1)])

            # Apply pagination
            if skip is not None:
                cursor = cursor.skip(skip)
            if limit is not None:
                cursor = cursor.limit(limit)

            projects = list(cursor)

            # Convert ObjectIds to strings
            for project in projects:
                project['_id'] = str(project['_id'])

            return projects
        except Exception as error:
            raise RepositoryError(f"Project filter query failed: {str(error)}")

    def update(self, entity_id: str, data: Dict[str, Any]) -> bool:
        """Update project data"""
        try:
            self._validate_entity_id(entity_id)

            # Remove _id from update data if present
            if '_id' in data:
                del data['_id']

            result = self.collection.update_one(
                {'_id': self._get_object_id(entity_id)},
                {'$set': data}
            )

            return result.modified_count > 0
        except Exception as error:
            raise RepositoryError(f"Project update failed: {str(error)}")

    def delete(self, entity_id: str) -> bool:
        """Delete project"""
        try:
            self._validate_entity_id(entity_id)
            result = self.collection.delete_one({'_id': self._get_object_id(entity_id)})
            return result.deleted_count > 0
        except Exception as error:
            raise RepositoryError(f"Project deletion failed: {str(error)}")

    def find_by_user_id(self, user_id: str, limit: int = None, skip: int = None) -> List[Dict[str, Any]]:
        """Find projects by user ID"""
        try:
            query = {'user_id': user_id}
            cursor = self.collection.find(query).sort([('created_at', -1)])

            # Apply pagination
            if skip is not None:
                cursor = cursor.skip(skip)
            if limit is not None:
                cursor = cursor.limit(limit)

            projects = list(cursor)

            # Convert ObjectIds to strings
            for project in projects:
                project['_id'] = str(project['_id'])

            return projects
        except Exception as error:
            raise RepositoryError(f"User project lookup failed: {str(error)}")

    def find_by_project_id(self, project_id: str, limit: int = None, skip: int = None) -> List[Dict[str, Any]]:
        """Find reviews for a specific project"""
        try:
            from repositories.review_repository import ReviewRepository

            review_repo = ReviewRepository(get_db())
            return review_repo.find_by_project_id(project_id, limit, skip)
        except Exception as error:
            raise RepositoryError(f"Project reviews lookup failed: {str(error)}")

    def get_project_stats(self, user_id: str = None) -> Dict[str, Any]:
        """Get project statistics"""
        try:
            pipeline = [
                {'$group': {
                    '_id': '$status',
                    'count': {'$sum': 1}
                }}
            ]

            if user_id:
                pipeline.insert(0, {'$match': {'user_id': user_id}})

            stats = self.collection.aggregate(pipeline)
            stats_dict = {stat['_id']: stat['count'] for stat in stats}

            # Calculate additional metrics
            total_projects = sum(stats_dict.values())
            active_projects = stats_dict.get('active', 0)
            inactive_projects = total_projects - active_projects

            # Calculate average reviews per project
            avg_reviews = 0
            if total_projects > 0:
                from repositories.review_repository import ReviewRepository
                review_repo = ReviewRepository(get_db())
                total_reviews = len(review_repo.find_by_filter({}))
                avg_reviews = total_reviews / total_projects

            return {
                'total_projects': total_projects,
                'active_projects': active_projects,
                'inactive_projects': inactive_projects,
                'avg_reviews_per_project': avg_reviews
            }
        except Exception as error:
            raise RepositoryError(f"Project stats calculation failed: {str(error)}")

    def get_recent_projects(self, limit: int = 10, user_id: str = None) -> List[Dict[str, Any]]:
        """Get recent projects"""
        try:
            query = {}
            if user_id:
                query['user_id'] = user_id

            cursor = self.collection.find(query).sort([('created_at', -1)]).limit(limit)
            projects = list(cursor)

            # Convert ObjectIds to strings
            for project in projects:
                project['_id'] = str(project['_id'])

            return projects
        except Exception as error:
            raise RepositoryError(f"Recent projects lookup failed: {str(error)}")

    def search_projects(self, search_term: str, user_id: str = None,
                       limit: int = None, skip: int = None) -> List[Dict[str, Any]]:
        """Search projects by name or description"""
        try:
            query = {
                '$or': [
                    {'name': {'$regex': search_term, '$options': 'i'}},
                    {'description': {'$regex': search_term, '$options': 'i'}}
                ]
            }

            if user_id:
                query['user_id'] = user_id

            cursor = self.collection.find(query).sort([('created_at', -1)])

            # Apply pagination
            if skip is not None:
                cursor = cursor.skip(skip)
            if limit is not None:
                cursor = cursor.limit(limit)

            projects = list(cursor)

            # Convert ObjectIds to strings
            for project in projects:
                project['_id'] = str(project['_id'])

            return projects
        except Exception as error:
            raise RepositoryError(f"Project search failed: {str(error)}")

    def delete_project_reviews(self, project_id: str) -> bool:
        """Delete all reviews associated with a project"""
        try:
            from repositories.review_repository import ReviewRepository

            review_repo = ReviewRepository(get_db())
            return review_repo.delete_by_project_id(project_id)
        except Exception as error:
            raise RepositoryError(f"Project reviews deletion failed: {str(error)}")

    def get_project_activity(self, project_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent activity for a project"""
        try:
            from repositories.review_repository import ReviewRepository

            review_repo = ReviewRepository(get_db())
            reviews = review_repo.find_by_project_id(project_id, limit)

            # Sort by created_at descending
            reviews.sort(key=lambda r: r.get('created_at', ''), reverse=True)

            return reviews
        except Exception as error:
            raise RepositoryError(f"Project activity lookup failed: {str(error)}")