"""
Code review repository for the AI Code Reviewer application
Handles all code review submission and review data operations
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
from pymongo.database import Database
from pymongo.errors import PyMongoError, OperationFailure
from bson import ObjectId
import json

from .base_repository import BaseRepository
from exceptions.repository_exceptions import (
    RepositoryError,
    DatabaseConnectionError,
    QueryError,
    DataValidationError,
    ConstraintViolationError
)
from exceptions.service_exceptions import NotFoundError, ConflictError


class ReviewRepository(BaseRepository):
    """Repository for code review data operations"""

    def __init__(self, db: Database):
        """Initialize review repository"""
        super().__init__(db, 'code_reviews')
        self.required_fields = ['user_id', 'code', 'language', 'review_type', 'status']

    def _validate_data_format(self, data: Dict[str, Any]):
        """Validate review data format"""
        if 'language' in data and data['language'] not in self._get_supported_languages():
            raise DataValidationError(f"Unsupported language: {data['language']}")

        if 'review_type' in data and data['review_type'] not in self._get_supported_review_types():
            raise DataValidationError(f"Unsupported review type: {data['review_type']}")

        if 'status' in data and data['status'] not in self._get_supported_statuses():
            raise DataValidationError(f"Unsupported status: {data['status']}")

    def _get_supported_languages(self) -> List[str]:
        """Get supported programming languages"""
        return ['python', 'java', 'cpp', 'javascript', 'php', 'html', 'css', 'sql', 'go', 'rb']

    def _get_supported_review_types(self) -> List[str]:
        """Get supported review types"""
        return ['quick', 'deep', 'security', 'performance', 'bugfix']

    def _get_supported_statuses(self) -> List[str]:
        """Get supported review statuses"""
        return ['submitted', 'processing', 'completed', 'failed', 'cancelled']

    def create(self, data: Dict[str, Any]) -> str:
        """Create a new code review submission"""
        review_data = data.copy()

        # Ensure user_id is ObjectId
        if 'user_id' in review_data and isinstance(review_data['user_id'], str):
            review_data['user_id'] = ObjectId(review_data['user_id'])

        # Add timestamps
        from utils.mongodb_utils import get_current_ist_time
        review_data['created_at'] = get_current_ist_time()
        review_data['updated_at'] = get_current_ist_time()

        # Set default values
        if 'status' not in review_data:
            review_data['status'] = 'submitted'
        if 'is_draft' not in review_data:
            review_data['is_draft'] = False

        try:
            result = self.collection.insert_one(review_data)
            return str(result.inserted_id)
        except PyMongoError as e:
            raise RepositoryError(f"Failed to create review submission: {str(e)}")

    def find_by_id(self, entity_id: str) -> Optional[Dict[str, Any]]:
        """Find review by ID"""
        try:
            if not self._validate_id_format(entity_id):
                return None

            review_doc = self.collection.find_one({
                '_id': ObjectId(entity_id),
                '$or': [
                    {'is_deleted': False},
                    {'is_deleted': {'$exists': False}}
                ]
            })

            if review_doc:
                review_doc = self._convert_object_id(self._convert_timestamps(review_doc))
                # Convert user_id back to string
                if 'user_id' in review_doc:
                    review_doc['user_id'] = str(review_doc['user_id'])

            return review_doc
        except PyMongoError as e:
            raise RepositoryError(f"Database error while finding review by ID: {str(e)}")

    def find_by_filter(self, filter_dict: Dict[str, Any],
                      limit: int = None, skip: int = None,
                      sort: List[tuple] = None) -> List[Dict[str, Any]]:
        """Find reviews by filter"""
        try:
            query = {'is_deleted': False}  # flow.md v1.3.0 - filter out soft-deleted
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

            reviews = list(cursor)
            return [self._convert_object_id(self._convert_timestamps(review)) for review in reviews]
        except PyMongoError as e:
            raise QueryError(f"Database error while finding reviews: {str(e)}")

    def update(self, entity_id: str, data: Dict[str, Any]) -> bool:
        """Update a review"""
        try:
            if not self._validate_id_format(entity_id):
                return False

            # Ensure user_id is ObjectId if present
            update_data = data.copy()
            if 'user_id' in update_data and isinstance(update_data['user_id'], str):
                update_data['user_id'] = ObjectId(update_data['user_id'])

            # Add timestamp
            from utils.mongodb_utils import get_current_ist_time
            update_data['updated_at'] = get_current_ist_time()

            result = self.collection.update_one(
                {'_id': ObjectId(entity_id)},
                {'$set': update_data}
            )

            return result.modified_count > 0
        except PyMongoError as e:
            raise RepositoryError(f"Database error while updating review: {str(e)}")

    def delete(self, entity_id: str) -> bool:
        """
        Soft delete a review (flow.md v1.3.0 specification)

        Sets is_deleted=true instead of removing the document.
        This preserves:
        - Audit trail
        - Worker safety (background workers won't error on missing docs)
        - Compliance requirements
        - Recovery capability
        """
        try:
            if not self._validate_id_format(entity_id):
                return False

            from utils.mongodb_utils import get_current_ist_time
            result = self.collection.update_one(
                {'_id': ObjectId(entity_id)},
                {'$set': {
                    'is_deleted': True,
                    'updated_at': get_current_ist_time()
                }}
            )
            return result.modified_count > 0
        except PyMongoError as e:
            raise RepositoryError(f"Database error while deleting review: {str(e)}")

    def find_by_user_id(self, user_id: str, limit: int = None, skip: int = None,
                       sort: List[tuple] = None) -> List[Dict[str, Any]]:
        """Find reviews by user ID"""
        try:
            if isinstance(user_id, str):
                user_id = ObjectId(user_id)

            query = {'user_id': user_id, 'is_deleted': False}  # flow.md v1.3.0 - filter out soft-deleted

            cursor = self.collection.find(query)

            if sort:
                cursor = cursor.sort(sort)
            else:
                cursor = cursor.sort([('created_at', -1)])

            if skip:
                cursor = cursor.skip(skip)
            if limit:
                cursor = cursor.limit(limit)

            reviews = list(cursor)
            return [self._convert_object_id(self._convert_timestamps(review)) for review in reviews]
        except PyMongoError as e:
            raise QueryError(f"Database error while finding reviews by user ID: {str(e)}")

    def update_review_status(self, review_id: str, status: str) -> bool:
        """Update review status"""
        try:
            if not self._validate_id_format(review_id):
                return False

            if status not in self._get_supported_statuses():
                raise DataValidationError(f"Unsupported status: {status}")

            from utils.mongodb_utils import get_current_ist_time
            result = self.collection.update_one(
                {'_id': ObjectId(review_id)},
                {'$set': {
                    'status': status,
                    'updated_at': get_current_ist_time()
                }}
            )

            return result.modified_count > 0
        except PyMongoError as e:
            raise RepositoryError(f"Database error while updating review status: {str(e)}")

    def save_review_result(self, review_id: str, result_data: Dict[str, Any]) -> bool:
        """
        Save AI review result with schema validation

        Validates that the review_result conforms to the canonical schema before saving.
        """
        try:
            if not self._validate_id_format(review_id):
                return False

            review_data = result_data.copy()

            # Validate review_result schema if present
            if 'review_result' in review_data:
                from utils.review_schema import validate_review_result
                is_valid, errors = validate_review_result(review_data['review_result'])
                if not is_valid:
                    raise DataValidationError(f"Invalid review_result schema: {', '.join(errors)}")

            # Convert nested structures to JSON serializable format
            if 'review_data' in review_data:
                review_data['review_data'] = json.dumps(review_data['review_data'])
            if 'suggestions' in review_data:
                review_data['suggestions'] = json.dumps(review_data['suggestions'])
            if 'scorecard' in review_data:
                review_data['scorecard'] = json.dumps(review_data['scorecard'])

            from utils.mongodb_utils import get_current_ist_time
            review_data['updated_at'] = get_current_ist_time()

            result = self.collection.update_one(
                {'_id': ObjectId(review_id)},
                {'$set': review_data}
            )

            return result.modified_count > 0
        except DataValidationError:
            raise  # Re-raise validation errors
        except Exception as e:
            raise RepositoryError(f"Failed to save review result: {str(e)}")

    def get_review_stats(self, user_id: str = None) -> Dict[str, Any]:
        """Get review statistics"""
        try:
            query = {'is_deleted': False}  # flow.md v1.3.0 - filter out soft-deleted

            if user_id:
                if isinstance(user_id, str):
                    user_id = ObjectId(user_id)
                query['user_id'] = user_id

            # Get total reviews
            total_reviews = self.collection.count_documents(query)

            # Get reviews by status
            status_counts = {}
            for status in self._get_supported_statuses():
                status_counts[status] = self.collection.count_documents({
                    **query,
                    'status': status
                })

            # Get reviews by language
            language_counts = {}
            for language in self._get_supported_languages():
                language_counts[language] = self.collection.count_documents({
                    **query,
                    'language': language
                })

            # Get reviews by type
            type_counts = {}
            for review_type in self._get_supported_review_types():
                type_counts[review_type] = self.collection.count_documents({
                    **query,
                    'review_type': review_type
                })

            return {
                'total_reviews': total_reviews,
                'status_breakdown': status_counts,
                'language_breakdown': language_counts,
                'type_breakdown': type_counts
            }
        except PyMongoError as e:
            raise RepositoryError(f"Database error while getting review stats: {str(e)}")

    def find_draft_reviews(self, user_id: str = None, limit: int = None, skip: int = None) -> List[Dict[str, Any]]:
        """Find draft reviews"""
        try:
            query = {'is_draft': True, 'is_deleted': False}  # flow.md v1.3.0 - filter out soft-deleted

            if user_id:
                if isinstance(user_id, str):
                    user_id = ObjectId(user_id)
                query['user_id'] = user_id

            cursor = self.collection.find(query)
            cursor = cursor.sort([('created_at', -1)])

            if skip:
                cursor = cursor.skip(skip)
            if limit:
                cursor = cursor.limit(limit)

            reviews = list(cursor)
            return [self._convert_object_id(self._convert_timestamps(review)) for review in reviews]
        except PyMongoError as e:
            raise QueryError(f"Database error while finding draft reviews: {str(e)}")

    def get_recent_reviews(self, limit: int = 10, user_id: str = None) -> List[Dict[str, Any]]:
        """Get recent reviews"""
        try:
            query = {'is_deleted': False, 'status': 'completed'}  # flow.md v1.3.0 - filter out soft-deleted

            if user_id:
                if isinstance(user_id, str):
                    user_id = ObjectId(user_id)
                query['user_id'] = user_id

            cursor = self.collection.find(query)
            cursor = cursor.sort([('created_at', -1)]).limit(limit)

            reviews = list(cursor)
            return [self._convert_object_id(self._convert_timestamps(review)) for review in reviews]
        except PyMongoError as e:
            raise QueryError(f"Database error while getting recent reviews: {str(e)}")

    def cleanup_old_reviews(self, days_old: int = 30) -> int:
        """Clean up reviews older than specified days"""
        try:
            from datetime import timedelta
            from utils.mongodb_utils import get_current_ist_time

            cutoff_date = get_current_ist_time() - timedelta(days=days_old)

            result = self.collection.delete_many({
                'created_at': {'$lt': cutoff_date},
                'status': 'completed'
            })

            return result.deleted_count
        except PyMongoError as e:
            raise RepositoryError(f"Database error while cleaning up old reviews: {str(e)}")

    def search_reviews(self, search_term: str, user_id: str = None,
                     limit: int = None, skip: int = None) -> List[Dict[str, Any]]:
        """Search reviews by title or content"""
        try:
            query = {'is_deleted': False}  # flow.md v1.3.0 - filter out soft-deleted

            if user_id:
                if isinstance(user_id, str):
                    user_id = ObjectId(user_id)
                query['user_id'] = user_id

            # Text search in title and code
            query['$text'] = {'$search': search_term}

            cursor = self.collection.find(query)
            cursor = cursor.sort([('score', {'$meta': 'textScore'})])

            if skip:
                cursor = cursor.skip(skip)
            if limit:
                cursor = cursor.limit(limit)

            reviews = list(cursor)
            return [self._convert_object_id(self._convert_timestamps(review)) for review in reviews]
        except PyMongoError as e:
            raise QueryError(f"Database error while searching reviews: {str(e)}")

    def find_by_project_id(self, project_id: str, limit: int = None, skip: int = None) -> List[Dict[str, Any]]:
        """Find reviews by project ID"""
        try:
            query = {'project_id': project_id, 'is_deleted': False}  # flow.md v1.3.0 - filter out soft-deleted

            cursor = self.collection.find(query)
            cursor = cursor.sort([('created_at', -1)])

            if skip:
                cursor = cursor.skip(skip)
            if limit:
                cursor = cursor.limit(limit)

            reviews = list(cursor)
            return [self._convert_object_id(self._convert_timestamps(review)) for review in reviews]
        except PyMongoError as e:
            raise QueryError(f"Database error while finding reviews by project ID: {str(e)}")

    def delete_by_project_id(self, project_id: str) -> bool:
        """Delete all reviews associated with a project"""
        try:
            result = self.collection.delete_many({'project_id': project_id})
            return result.deleted_count > 0
        except PyMongoError as e:
            raise RepositoryError(f"Database error while deleting reviews by project ID: {str(e)}")

    def count_by_user_id(self, user_id: str) -> int:
        """Count reviews by user ID"""
        try:
            if isinstance(user_id, str):
                user_id = ObjectId(user_id)
            return self.collection.count_documents({
                'user_id': user_id,
                'is_deleted': False  # flow.md v1.3.0 - filter out soft-deleted
            })
        except PyMongoError as e:
            raise RepositoryError(f"Database error while counting reviews by user ID: {str(e)}")

    def get_user_stats(self, user_id: str) -> Dict[str, Any]:
        """Get user review statistics"""
        try:
            if isinstance(user_id, str):
                user_id = ObjectId(user_id)

            # Get total reviews
            total_reviews = self.collection.count_documents({
                'user_id': user_id,
                'is_deleted': False  # flow.md v1.3.0 - filter out soft-deleted
            })

            # Get reviews by status
            successful_reviews = self.collection.count_documents({
                'user_id': user_id,
                'status': 'completed',
                'is_deleted': False  # flow.md v1.3.0 - filter out soft-deleted
            })

            failed_reviews = self.collection.count_documents({
                'user_id': user_id,
                'status': 'failed',
                'is_deleted': False  # flow.md v1.3.0 - filter out soft-deleted
            })

            # Get reviews by language
            language_counts = {}
            for language in self._get_supported_languages():
                language_counts[language] = self.collection.count_documents({
                    'user_id': user_id,
                    'language': language,
                    'is_deleted': False  # flow.md v1.3.0 - filter out soft-deleted
                })

            # Calculate average review time (simplified)
            avg_review_time = 0  # Would need actual time tracking data

            return {
                'total_reviews': total_reviews,
                'successful_reviews': successful_reviews,
                'failed_reviews': failed_reviews,
                'language_breakdown': language_counts,
                'avg_review_time': avg_review_time
            }
        except PyMongoError as e:
            raise RepositoryError(f"Database error while getting user stats: {str(e)}")

    def count_reviews(self) -> int:
        """Count all reviews"""
        try:
            return self.collection.count_documents({
                'is_deleted': False  # flow.md v1.3.0 - filter out soft-deleted
            })
        except PyMongoError as e:
            raise RepositoryError(f"Database error while counting reviews: {str(e)}")

    def count_reviews_by_status(self, status: str) -> int:
        """Count reviews by status"""
        try:
            if status not in self._get_supported_statuses():
                raise DataValidationError(f"Unsupported status: {status}")

            return self.collection.count_documents({
                'status': status,
                'is_deleted': False  # flow.md v1.3.0 - filter out soft-deleted
            })
        except PyMongoError as e:
            raise RepositoryError(f"Database error while counting reviews by status: {str(e)}")

    def get_language_statistics(self) -> Dict[str, int]:
        """Get language usage statistics"""
        try:
            pipeline = [
                {'$match': {'is_deleted': False}},  # flow.md v1.3.0 - filter out soft-deleted
                {'$group': {'_id': '$language', 'count': {'$sum': 1}}},
                {'$sort': {'count': -1}}
            ]

            results = list(self.collection.aggregate(pipeline))

            return {item['_id']: item['count'] for item in results}
        except PyMongoError as e:
            raise RepositoryError(f"Database error while getting language statistics: {str(e)}")

    def get_review_type_statistics(self) -> Dict[str, int]:
        """Get review type statistics"""
        try:
            pipeline = [
                {'$match': {'is_deleted': False}},  # flow.md v1.3.0 - filter out soft-deleted
                {'$group': {'_id': '$review_type', 'count': {'$sum': 1}}},
                {'$sort': {'count': -1}}
            ]

            results = list(self.collection.aggregate(pipeline))

            return {item['_id']: item['count'] for item in results}
        except PyMongoError as e:
            raise RepositoryError(f"Database error while getting review type statistics: {str(e)}")

    def get_monthly_trends(self) -> List[Dict[str, Any]]:
        """Get monthly review trends"""
        try:
            from datetime import datetime
            from utils.mongodb_utils import get_current_ist_time

            pipeline = [
                {'$match': {'is_deleted': False}},  # flow.md v1.3.0 - filter out soft-deleted
                {
                    '$group': {
                        '_id': {
                            'year': {'$year': '$created_at'},
                            'month': {'$month': '$created_at'}
                        },
                        'count': {'$sum': 1},
                        'successful': {
                            '$sum': {
                                '$cond': [{'$eq': ['$status', 'completed']}, 1, 0]
                            }
                        }
                    }
                },
                {'$sort': {'_id.year': -1, '_id.month': -1}},
                {'$limit': 12}
            ]

            results = list(self.collection.aggregate(pipeline))

            return [
                {
                    'month': f"{item['_id']['year']}-{item['_id']['month']:02d}",
                    'total': item['count'],
                    'successful': item['successful']
                }
                for item in results
            ]
        except PyMongoError as e:
            raise RepositoryError(f"Database error while getting monthly trends: {str(e)}")

    def get_average_review_time(self) -> float:
        """Get average review time in seconds"""
        try:
            # For now, return 0 as we don't track completion time
            # This can be enhanced later by adding 'completed_at' timestamp
            return 0.0
        except PyMongoError as e:
            raise RepositoryError(f"Database error while getting average review time: {str(e)}")

    def get_review_status_statistics(self) -> Dict[str, int]:
        """Get review statistics by status"""
        try:
            stats = {}
            for status in self._get_supported_statuses():
                stats[status] = self.collection.count_documents({
                    'status': status,
                    'is_deleted': False  # flow.md v1.3.0 - filter out soft-deleted
                })
            return stats
        except PyMongoError as e:
            raise RepositoryError(f"Database error while getting review status statistics: {str(e)}")

    def count_reviews_created_last_days(self, days: int) -> int:
        """Count reviews created in the last N days"""
        try:
            from datetime import timedelta
            from utils.mongodb_utils import get_current_ist_time

            cutoff_date = get_current_ist_time() - timedelta(days=days)

            return self.collection.count_documents({
                'created_at': {'$gte': cutoff_date},
                'is_deleted': False  # flow.md v1.3.0 - filter out soft-deleted
            })
        except PyMongoError as e:
            raise RepositoryError(f"Database error while counting recent reviews: {str(e)}")

    def delete_by_user_id(self, user_id: str) -> int:
        """Delete all reviews by user ID"""
        try:
            if isinstance(user_id, str):
                user_id = ObjectId(user_id)

            result = self.collection.delete_many({
                'user_id': user_id
            })

            return result.deleted_count
        except PyMongoError as e:
            raise RepositoryError(f"Database error while deleting reviews by user ID: {str(e)}")

    def get_user_reviews_with_stats(self, user_id: str, limit: int = None, skip: int = None) -> Dict[str, Any]:
        """
        Get user reviews with stats in single $facet query (Performance Optimization)

        This method combines multiple queries into a single $facet aggregation:
        - Paginated review data
        - Total count for pagination
        - Dashboard statistics (total, completed, languages, avg score)

        Reduces database round-trips from 2 to 1 for submissions endpoint.
        """
        try:
            if isinstance(user_id, str):
                user_id = ObjectId(user_id)

            pipeline = [
                {
                    '$match': {
                        'user_id': user_id,
                        '$or': [
                            {'is_deleted': False},
                            {'is_deleted': {'$exists': False}}
                        ]
                    }
                },
                {
                    '$facet': {
                        # Paginated review data
                        'data': [
                            {'$sort': {'created_at': -1}},
                            {'$skip': skip or 0},
                            {'$limit': limit or 10},
                            {
                                '$project': {
                                    'id': {'$toString': '$_id'},
                                    'filename': {'$ifNull': ['$filename', '$title']},
                                    'language': 1,
                                    'review_type': 1,
                                    'status': 1,
                                    'created_at': 1,
                                    'completed_at': 1,
                                    'title': 1,
                                    'isDraft': '$is_draft',
                                    'scorecard': {'$ifNull': ['$review_result.scorecard', '$scorecard']}
                                }
                            }
                        ],
                        # Total count for pagination
                        'total': [
                            {'$count': 'count'}
                        ],
                        # Dashboard statistics
                        'stats': [
                            {
                                '$group': {
                                    '_id': None,
                                    'totalReviews': {'$sum': 1},
                                    'completedReviews': {
                                        '$sum': {
                                            '$cond': [
                                                {'$eq': ['$status', 'completed']},
                                                1,
                                                0
                                            ]
                                        }
                                    },
                                    'failedReviews': {
                                        '$sum': {
                                            '$cond': [
                                                {'$eq': ['$status', 'failed']},
                                                1,
                                                0
                                            ]
                                        }
                                    },
                                    'languages': {'$addToSet': '$language'},
                                    'avgScore': {
                                        '$avg': {
                                            '$ifNull': [
                                                '$review_result.scorecard.overall_score',
                                                {'$ifNull': [
                                                    '$review_result.scorecard.code_quality',
                                                    {'$ifNull': [
                                                        '$scorecard.overall_score',
                                                        '$scorecard.code_quality'
                                                    ]}
                                                ]}
                                            ]
                                        }
                                    }
                                }
                            }
                        ]
                    }
                }
            ]

            results = list(self.collection.aggregate(pipeline))
            result = results[0] if results else {'data': [], 'total': [{'count': 0}], 'stats': []}

            # Extract results from $facet output
            return {
                'submissions': result.get('data', []),
                'total': result['total'][0]['count'] if result.get('total') else 0,
                'stats': result['stats'][0] if result.get('stats') else {}
            }
        except PyMongoError as e:
            raise RepositoryError(f"Database error in aggregated query: {str(e)}")
