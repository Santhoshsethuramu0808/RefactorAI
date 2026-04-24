"""
Optimized MongoDB Connection Pool with Connection Pooling and Caching
"""
import os
from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
import threading
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

MONGODB_URI = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/')
DB_NAME = os.getenv('MONGODB_DB_NAME', 'ai_code_reviewer')

# Connection pool settings
MAX_POOL_SIZE = int(os.getenv('MONGO_MAX_POOL_SIZE', '50'))
MIN_POOL_SIZE = int(os.getenv('MONGO_MIN_POOL_SIZE', '0'))
MAX_IDLE_TIME_MS = int(os.getenv('MONGO_MAX_IDLE_TIME_MS', '10000'))
CONNECT_TIMEOUT_MS = int(os.getenv('MONGO_CONNECT_TIMEOUT_MS', '5000'))
SERVER_SELECTION_TIMEOUT_MS = int(os.getenv('MONGO_SERVER_SELECTION_TIMEOUT_MS', '5000'))
RETRY_WRITES = os.getenv('MONGO_RETRY_WRITES', 'true').lower() == 'true'
W_CONCERN = os.getenv('MONGO_W_CONCERN', 'majority')

# Thread-local storage for connections
_local = threading.local()
_client: Optional[MongoClient] = None
_db = None
_client_lock = threading.Lock()
_last_health_check: Optional[datetime] = None
_HEALTH_CHECK_INTERVAL = timedelta(minutes=5)


def get_client() -> MongoClient:
    """
    Get or create MongoDB client with optimized connection pooling.
    Uses thread-safe singleton pattern with connection pooling.
    """
    global _client, _db, _last_health_check

    # Check thread-local first (faster for serverless)
    if hasattr(_local, 'client') and _local.client is not None:
        try:
            # Ping to verify connection is alive
            _local.client.admin.command('ping')
            return _local.client
        except Exception:
            # Connection is stale, will recreate
            _local.client = None

    with _client_lock:
        # Double-check after acquiring lock
        if _client is not None:
            try:
                # Periodic health check
                now = datetime.utcnow()
                if (_last_health_check is None or
                    now - _last_health_check > _HEALTH_CHECK_INTERVAL):
                    _client.admin.command('ping')
                    _last_health_check = now

                # Store in thread-local
                _local.client = _client
                return _client
            except Exception as e:
                logger.warning(f"MongoDB health check failed: {e}, reconnecting...")
                _client = None
                _db = None

        # Create new client with optimized settings
        try:
            _client = MongoClient(
                MONGODB_URI,
                # Connection pool settings
                maxPoolSize=MAX_POOL_SIZE,
                minPoolSize=MIN_POOL_SIZE,
                maxIdleTimeMS=MAX_IDLE_TIME_MS,
                # Timeout settings
                connectTimeoutMS=CONNECT_TIMEOUT_MS,
                serverSelectionTimeoutMS=SERVER_SELECTION_TIMEOUT_MS,
                socketTimeoutMS=30000,  # 30 seconds for socket operations
                # Write concern for data durability
                w=W_CONCERN,
                retryWrites=RETRY_WRITES,
                retryReads=True,
                # Performance optimizations
                tz_aware=True,
                # Compression for wire protocol
                zlibCompressionLevel=6,
            )

            # Test connection
            _client.admin.command('ping')
            _last_health_check = datetime.utcnow()

            # Store in thread-local
            _local.client = _client

            logger.info(f"MongoDB connection pool created (max={MAX_POOL_SIZE}, min={MIN_POOL_SIZE})")
            return _client

        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            raise


def get_db():
    """Get database instance with connection pooling"""
    global _db

    if _db is None:
        client = get_client()
        _db = client[DB_NAME]

    return _db


def close_connection():
    """Close MongoDB connection (cleanup)"""
    global _client, _db, _last_health_check

    with _client_lock:
        if _client is not None:
            try:
                _client.close()
                logger.info("MongoDB connection closed")
            except Exception as e:
                logger.error(f"Error closing MongoDB connection: {e}")
            finally:
                _client = None
                _db = None
                _last_health_check = None
                _local.client = None


def get_collection_cached(collection_name: str):
    """
    Get collection from the current active database.

    NOTE: lru_cache was intentionally removed here.  PyMongo Collection objects
    hold a reference to the underlying socket pool.  If the connection is reset
    (health-check failure → reconnect) the cached object becomes stale and
    subsequent operations raise NetworkTimeout or OperationFailure.

    Collection lookup is O(1) dictionary access inside PyMongo — the overhead
    is negligible compared to the cost of an actual DB round-trip.
    """
    return get_db()[collection_name]


# Optimized query helpers with projection and caching
class MongoQueryOptimizer:
    """Helper class for optimized MongoDB queries"""

    @staticmethod
    def find_with_projection(collection: str, filter_dict: Dict[str, Any],
                            projection: Dict[str, Any] = None,
                            sort: list = None,
                            limit: int = 0,
                            skip: int = 0) -> list:
        """
        Optimized find with projection, sorting, and pagination.
        Returns only specified fields to reduce data transfer.
        """
        coll = get_collection_cached(collection)

        query = coll.find(filter_dict, projection)

        if sort:
            query = query.sort(sort)

        if skip:
            query = query.skip(skip)

        if limit:
            query = query.limit(limit)

        return list(query)

    @staticmethod
    def aggregate_pipeline(collection: str, pipeline: list,
                          allow_disk_use: bool = True) -> list:
        """
        Optimized aggregation with disk use for large datasets.
        """
        coll = get_collection_cached(collection)
        return list(coll.aggregate(pipeline, allowDiskUse=allow_disk_use))

    @staticmethod
    def bulk_write_operations(collection: str, operations: list) -> dict:
        """
        Perform bulk write operations for better performance.
        """
        coll = get_collection_cached(collection)
        result = coll.bulk_write(operations, ordered=False)
        return {
            'inserted_count': result.inserted_count,
            'modified_count': result.modified_count,
            'deleted_count': result.deleted_count,
            'upserted_count': result.upserted_count
        }

    @staticmethod
    def count_documents_cached(collection: str, filter_dict: Dict[str, Any],
                              ttl_seconds: int = 60) -> int:
        """
        Count documents with optional caching for frequently accessed counts.
        """
        import time
        cache_key = f"count_{collection}_{str(filter_dict)}"

        # Simple in-memory cache with TTL
        if not hasattr(MongoQueryOptimizer, '_count_cache'):
            MongoQueryOptimizer._count_cache = {}

        cache_entry = MongoQueryOptimizer._count_cache.get(cache_key)
        if cache_entry:
            timestamp, count = cache_entry
            if time.time() - timestamp < ttl_seconds:
                return count

        # Cache miss or expired, fetch from DB
        coll = get_collection_cached(collection)
        count = coll.count_documents(filter_dict)

        # Store in cache
        MongoQueryOptimizer._count_cache[cache_key] = (time.time(), count)

        return count


# Collection getters with lazy loading and caching
def get_users_collection():
    return get_collection_cached('users')

def get_admins_collection():
    return get_collection_cached('admins')

def get_code_reviews_collection():
    return get_collection_cached('code_reviews')

def get_projects_collection():
    return get_collection_cached('projects')

def get_teams_collection():
    return get_collection_cached('teams')

def get_team_members_collection():
    return get_collection_cached('team_members')

def get_tickets_collection():
    return get_collection_cached('tickets')

def get_notifications_collection():
    return get_collection_cached('notifications')

def get_github_repos_collection():
    return get_collection_cached('github_repos')

def get_ai_generations_collection():
    return get_collection_cached('ai_generations')

def get_logs_collection():
    return get_collection_cached('logs')

def get_subscriptions_collection():
    return get_collection_cached('subscriptions')

def get_invoices_collection():
    return get_collection_cached('invoices')

def get_bug_reports_collection():
    return get_collection_cached('bug_reports')

def get_audit_logs_collection():
    return get_collection_cached('audit_logs')

def get_usage_logs_collection():
    return get_collection_cached('usage_logs')

def get_ui_generations_collection():
    return get_collection_cached('ui_generations')

def get_custom_rules_collection():
    return get_collection_cached('custom_rules')

def get_schedules_collection():
    return get_collection_cached('schedules')

def get_review_comments_collection():
    return get_collection_cached('review_comments')

def get_pr_assignment_rules_collection():
    return get_collection_cached('pr_assignment_rules')

def get_api_keys_collection():
    return get_collection_cached('api_keys')

def get_team_invites_collection():
    return get_collection_cached('team_invites')

def get_oauth_states_collection():
    return get_collection_cached('oauth_states')

def get_github_integrations_collection():
    return get_collection_cached('github_integrations')


# Cleanup on module unload (for production server restarts)
import atexit
atexit.register(close_connection)
