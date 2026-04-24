"""
Async MongoDB Operations for High-Performance API
Uses motor for async MongoDB operations
"""
import os
import asyncio
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from bson import ObjectId
import logging

logger = logging.getLogger(__name__)

# Try to import motor, fallback to sync operations if not available
try:
    from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
    MOTOR_AVAILABLE = True
except ImportError:
    MOTOR_AVAILABLE = False
    logger.warning("Motor not available, using sync MongoDB operations")

MONGODB_URI = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/')
DB_NAME = os.getenv('MONGODB_DB_NAME', 'ai_code_reviewer')

# Async client (lazy initialization)
_async_client: Optional['AsyncIOMotorClient'] = None
_async_db: Optional['AsyncIOMotorDatabase'] = None


async def get_async_client() -> 'AsyncIOMotorClient':
    """Get or create async MongoDB client"""
    global _async_client, _async_db

    if not MOTOR_AVAILABLE:
        raise RuntimeError("Motor not installed. Install with: pip install motor")

    if _async_client is None:
        _async_client = AsyncIOMotorClient(
            MONGODB_URI,
            maxPoolSize=50,
            minPoolSize=0,
            connectTimeoutMS=5000,
            serverSelectionTimeoutMS=5000,
            heartbeatFrequencyMS=60000,
            retryWrites=True,
            w='majority',
            tz_aware=True
        )
        _async_db = _async_client[DB_NAME]

        # Verify connection
        await _async_client.admin.command('ping')
        logger.info("Async MongoDB client initialized")

    return _async_client


async def get_async_db() -> 'AsyncIOMotorDatabase':
    """Get async database instance"""
    if _async_db is None:
        await get_async_client()
    return _async_db


class AsyncMongoOperations:
    """High-performance async MongoDB operations"""

    @staticmethod
    async def find_one(collection: str, filter_dict: Dict[str, Any],
                      projection: Dict[str, Any] = None) -> Optional[Dict]:
        """Find one document with optional projection"""
        db = await get_async_db()
        return await db[collection].find_one(filter_dict, projection)

    @staticmethod
    async def find_many(collection: str, filter_dict: Dict[str, Any],
                       projection: Dict[str, Any] = None,
                       sort: list = None,
                       limit: int = 0,
                       skip: int = 0) -> List[Dict]:
        """Find many documents with projection, sorting, and pagination"""
        db = await get_async_db()
        cursor = db[collection].find(filter_dict, projection)

        if sort:
            cursor = cursor.sort(sort)
        if skip:
            cursor = cursor.skip(skip)
        if limit:
            cursor = cursor.limit(limit)

        return await cursor.to_list(length=limit or None)

    @staticmethod
    async def insert_one(collection: str, document: Dict[str, Any]) -> str:
        """Insert one document"""
        db = await get_async_db()
        result = await db[collection].insert_one(document)
        return str(result.inserted_id)

    @staticmethod
    async def update_one(collection: str, filter_dict: Dict[str, Any],
                        update_dict: Dict[str, Any],
                        upsert: bool = False) -> bool:
        """Update one document"""
        db = await get_async_db()
        result = await db[collection].update_one(
            filter_dict,
            {'$set': update_dict},
            upsert=upsert
        )
        return result.modified_count > 0 or result.upserted_id is not None

    @staticmethod
    async def delete_one(collection: str, filter_dict: Dict[str, Any]) -> bool:
        """Delete one document"""
        db = await get_async_db()
        result = await db[collection].delete_one(filter_dict)
        return result.deleted_count > 0

    @staticmethod
    async def count_documents(collection: str, filter_dict: Dict[str, Any]) -> int:
        """Count documents matching filter"""
        db = await get_async_db()
        return await db[collection].count_documents(filter_dict)

    @staticmethod
    async def aggregate(collection: str, pipeline: List[Dict],
                      allow_disk_use: bool = True) -> List[Dict]:
        """Run aggregation pipeline"""
        db = await get_async_db()
        cursor = db[collection].aggregate(pipeline, allowDiskUse=allow_disk_use)
        return await cursor.to_list(length=None)

    @staticmethod
    async def bulk_write(collection: str, operations: List[Dict]) -> Dict[str, int]:
        """Perform bulk write operations"""
        from motor.motor_asyncio import AsyncIOMotorClientSession
        db = await get_async_db()
        result = await db[collection].bulk_write(operations, ordered=False)
        return {
            'inserted_count': result.inserted_count,
            'modified_count': result.modified_count,
            'deleted_count': result.deleted_count,
            'upserted_count': result.upserted_count
        }

    @staticmethod
    async def find_with_pagination(collection: str,
                                   filter_dict: Dict[str, Any],
                                   page: int = 1,
                                   per_page: int = 10,
                                   projection: Dict[str, Any] = None,
                                   sort: list = None) -> Tuple[List[Dict], int]:
        """
        Find documents with pagination metadata.
        Returns (documents, total_count)
        """
        db = await get_async_db()

        # Get total count
        total_count = await db[collection].count_documents(filter_dict)

        # Get paginated results
        skip = (page - 1) * per_page
        cursor = db[collection].find(filter_dict, projection)

        if sort:
            cursor = cursor.sort(sort)

        cursor = cursor.skip(skip).limit(per_page)
        documents = await cursor.to_list(length=per_page)

        return documents, total_count

    @staticmethod
    async def create_index(collection: str,
                          keys: list,
                          unique: bool = False,
                          background: bool = True) -> str:
        """Create an index"""
        db = await get_async_db()
        result = await db[collection].create_index(
            keys,
            unique=unique,
            background=background
        )
        return result

    @staticmethod
    async def distinct(collection: str, field: str,
                     filter_dict: Dict[str, Any] = None) -> List[Any]:
        """Get distinct values for a field"""
        db = await get_async_db()
        return await db[collection].distinct(field, filter_dict)


# Optimized query helpers for common operations
class CodeReviewQueries:
    """Optimized queries for code reviews"""

    @staticmethod
    async def get_user_reviews(user_id: str,
                               page: int = 1,
                               per_page: int = 10,
                               status: Optional[str] = None,
                               language: Optional[str] = None) -> Tuple[List[Dict], int]:
        """Get user's reviews with pagination and filtering"""
        filter_dict = {'user_id': ObjectId(user_id)}

        if status:
            filter_dict['status'] = status
        if language:
            filter_dict['language'] = language

        # Projection to only return needed fields
        projection = {
            'code': 0,  # Exclude code field for list view
            'review_result.ai_response': 0,  # Exclude large AI response
        }

        sort = [('created_at', DESCENDING)]

        return await AsyncMongoOperations.find_with_pagination(
            'code_reviews',
            filter_dict,
            page=page,
            per_page=per_page,
            projection=projection,
            sort=sort
        )

    @staticmethod
    async def get_review_stats(user_id: str) -> Dict[str, Any]:
        """Get aggregated statistics for user's reviews"""
        pipeline = [
            {'$match': {'user_id': ObjectId(user_id)}},
            {
                '$group': {
                    '_id': None,
                    'total_reviews': {'$sum': 1},
                    'completed_reviews': {
                        '$sum': {'$cond': [{'$eq': ['$status', 'completed']}, 1, 0]}
                    },
                    'languages': {'$addToSet': '$language'},
                    'avg_score': {
                        '$avg': '$review_result.scorecard.code_quality'
                    }
                }
            },
            {
                '$project': {
                    '_id': 0,
                    'total_reviews': 1,
                    'completed_reviews': 1,
                    'languages_used': {'$size': '$languages'},
                    'avg_score': {'$ifNull': ['$avg_score', 0]}
                }
            }
        ]

        result = await AsyncMongoOperations.aggregate('code_reviews', pipeline)
        return result[0] if result else {
            'total_reviews': 0,
            'completed_reviews': 0,
            'languages_used': 0,
            'avg_score': 0
        }


class UserQueries:
    """Optimized queries for user operations"""

    @staticmethod
    async def get_user_by_email(email: str) -> Optional[Dict]:
        """Get user by email with minimal projection"""
        return await AsyncMongoOperations.find_one(
            'users',
            {'email': email},
            projection={
                'password_hash': 1,
                'email': 1,
                'first_name': 1,
                'last_name': 1,
                'role': 1,
                'is_active': 1,
                'theme': 1
            }
        )

    @staticmethod
    async def update_last_login(user_id: str) -> bool:
        """Update user's last login timestamp"""
        return await AsyncMongoOperations.update_one(
            'users',
            {'_id': ObjectId(user_id)},
            {'last_login_at': datetime.utcnow()}
        )


async def close_async_connection():
    """Close async MongoDB connection"""
    global _async_client, _async_db

    if _async_client is not None:
        _async_client.close()
        _async_client = None
        _async_db = None
        logger.info("Async MongoDB connection closed")


# Cleanup on shutdown
async def cleanup():
    await close_async_connection()
