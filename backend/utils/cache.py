"""
Cache Utility - Redis caching with MongoDB fallback (100% FREE)
As per flow.md Phase 9 specification

This module provides caching functionality with automatic fallback to MongoDB
when Redis is not available, ensuring the application works without Redis.
"""
import json
import os
from datetime import timedelta
from typing import Any, Optional, Dict
from functools import wraps

try:
    import redis
    REDIS_AVAILABLE = True
    REDIS_CLIENT = None
except ImportError:
    REDIS_AVAILABLE = False


class CacheManager:
    """
    Cache manager with Redis primary storage and MongoDB fallback
    """

    def __init__(self):
        """Initialize cache manager with Redis connection (if available)"""
        self.redis_client = None
        self.use_redis = False

        # Try to connect to Redis
        if REDIS_AVAILABLE:
            try:
                redis_url = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
                self.redis_client = redis.from_url(
                    redis_url,
                    decode_responses=True,
                    socket_timeout=5,
                    socket_connect_timeout=5
                )
                # Test connection
                self.redis_client.ping()
                self.use_redis = True
                print("✅ Redis cache connected")
            except Exception as e:
                print(f"⚠️  Redis not available: {str(e)}")
                print("📦 Using MongoDB as cache fallback (free)")
                self.use_redis = False
        else:
            print("📦 Using MongoDB as cache (free)")

    def get(self, key: str, default=None) -> Optional[Any]:
        """
        Get value from cache (Redis or MongoDB fallback)

        Args:
            key: Cache key
            default: Default value if key not found

        Returns:
            Cached value or default
        """
        if self.use_redis:
            try:
                value = self.redis_client.get(key)
                if value is not None:
                    return json.loads(value)
            except Exception as e:
                print(f"Redis get failed, falling back to MongoDB: {str(e)}")
                # Fall through to MongoDB fallback
                self.use_redis = False

        # MongoDB fallback
        return self._get_from_mongodb(key, default)

    def set(self, key: str, value: Any, ttl: int = 300) -> bool:
        """
        Set value in cache with TTL

        Args:
            key: Cache key
            value: Value to cache (must be JSON serializable)
            ttl: Time to live in seconds (default: 5 minutes)

        Returns:
            True if successful, False otherwise
        """
        # Try Redis first
        if self.use_redis:
            try:
                serialized = json.dumps(value, default=str)
                if ttl > 0:
                    self.redis_client.setex(key, ttl, serialized)
                else:
                    self.redis_client.set(key, serialized)
                return True
            except Exception as e:
                print(f"Redis set failed, using MongoDB fallback: {str(e)}")
                self.use_redis = False

        # MongoDB fallback - store in a "cache" collection or just return success
        # For MongoDB, we'll use a simple approach: cache entries have expiry
        return self._set_in_mongodb(key, value, ttl)

    def delete(self, key: str) -> bool:
        """
        Delete value from cache

        Args:
            key: Cache key to delete

        Returns:
            True if successful
        """
        if self.use_redis:
            try:
                self.redis_client.delete(key)
                return True
            except Exception:
                pass

        # MongoDB fallback
        return self._delete_from_mongodb(key)

    def clear_all(self) -> bool:
        """
        Clear all cached values (use with caution)

        Returns:
            True if successful
        """
        if self.use_redis:
            try:
                self.redis_client.flushdb()
                return True
            except Exception:
                pass

        return self._clear_mongodb_cache()

    def exists(self, key: str) -> bool:
        """
        Check if key exists in cache

        Args:
            key: Cache key to check

        Returns:
            True if key exists
        """
        if self.use_redis:
            try:
                return bool(self.redis_client.exists(key))
            except Exception:
                pass

        return self._exists_in_mongodb(key)

    def increment(self, key: str, amount: int = 1) -> int:
        """
        Increment a counter in cache

        Args:
            key: Cache key
            amount: Amount to increment by

        Returns:
            New counter value
        """
        if self.use_redis:
            try:
                return self.redis_client.incr(key, amount)
            except Exception:
                pass

        # MongoDB fallback
        return self._increment_in_mongodb(key, amount)

    # ============================================
    # MongoDB Fallback Methods
    # ============================================

    def _get_from_mongodb(self, key: str, default=None) -> Optional[Any]:
        """Get value from MongoDB cache collection"""
        try:
            from utils.mongodb_utils import get_db
            cache_collection = get_db().cache
            doc = cache_collection.find_one({'_id': key})

            if doc:
                # Check if expired
                now = __import__('datetime').datetime.now(__import__('datetime').timezone.utc)
                if doc.get('expires_at', now) > now:
                    try:
                        return json.loads(doc['value'])
                    except:
                        return doc.get('value')
                else:
                    # Expired, delete it
                    cache_collection.delete_one({'_id': key})
        except Exception:
            pass

        return default

    def _set_in_mongodb(self, key: str, value: Any, ttl: int) -> bool:
        """Set value in MongoDB cache collection"""
        try:
            from utils.mongodb_utils import get_db
            from datetime import datetime, timezone

            cache_collection = get_db().cache
            expires_at = datetime.now(timezone.utc) + timedelta(seconds=ttl)

            # Serialize value
            try:
                serialized = json.dumps(value, default=str)
            except:
                serialized = str(value)

            # Upsert with TTL
            cache_collection.update_one(
                {'_id': key},
                {
                    '$set': {
                        'value': serialized,
                        'expires_at': expires_at,
                        'created_at': datetime.now(timezone.utc)
                    }
                },
                upsert=True
            )
            return True
        except Exception as e:
            print(f"MongoDB cache set failed: {str(e)}")
            return False

    def _delete_from_mongodb(self, key: str) -> bool:
        """Delete from MongoDB cache collection"""
        try:
            from utils.mongodb_utils import get_db
            cache_collection = get_db().cache
            cache_collection.delete_one({'_id': key})
            return True
        except Exception:
            return False

    def _clear_mongodb_cache(self) -> bool:
        """Clear all MongoDB cache entries"""
        try:
            from utils.mongodb_utils import get_db
            cache_collection = get_db().cache
            cache_collection.delete_many({})
            return True
        except Exception:
            return False

    def _exists_in_mongodb(self, key: str) -> bool:
        """Check if key exists in MongoDB cache"""
        try:
            from utils.mongodb_utils import get_db
            from datetime import datetime, timezone

            cache_collection = get_db().cache
            doc = cache_collection.find_one({'_id': key})

            if doc:
                now = datetime.now(timezone.utc)
                return doc.get('expires_at', now) > now
            return False
        except Exception:
            return False

    def _increment_in_mongodb(self, key: str, amount: int = 1) -> int:
        """Increment counter in MongoDB cache"""
        try:
            from utils.mongodb_utils import get_db
            from datetime import datetime, timezone

            cache_collection = get_db().cache
            doc = cache_collection.find_one({'_id': key})

            if doc:
                # Check if expired
                now = datetime.now(timezone.utc)
                if doc.get('expires_at', now) <= now:
                    # Expired, reset to 0
                    current = 0
                else:
                    try:
                        current = doc.get('count', 0)
                    except:
                        current = 0
            else:
                current = 0

            new_value = current + amount
            expires_at = datetime.now(timezone.utc) + timedelta(hours=24)

            cache_collection.update_one(
                {'_id': key},
                {
                    '$set': {
                        'count': new_value,
                        'expires_at': expires_at
                    }
                },
                upsert=True
            )

            return new_value
        except Exception:
            return 0


# Global cache manager instance
_cache_manager = None


def get_cache_manager() -> CacheManager:
    """Get or create the global cache manager instance"""
    global _cache_manager
    if _cache_manager is None:
        _cache_manager = CacheManager()
    return _cache_manager


# ============================================
# Decorators for caching
# ============================================

def cached(ttl: int = 300, key_prefix: str = None):
    """
    Decorator to cache function results

    Args:
        ttl: Time to live in seconds (default: 5 minutes)
        key_prefix: Optional prefix for cache keys

    Example:
        @cached(ttl=600, key_prefix="user")
        def get_user_profile(user_id):
            ...
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Generate cache key
            cache_key = _generate_cache_key(f, args, kwargs, key_prefix)

            cache_mgr = get_cache_manager()

            # Try to get from cache
            cached_value = cache_mgr.get(cache_key)
            if cached_value is not None:
                return cached_value

            # Call function
            result = f(*args, **kwargs)

            # Store in cache
            cache_mgr.set(cache_key, result, ttl)

            return result
        return decorated_function


def cache_result(key: str, ttl: int = 300):
    """
    Helper function to cache a result

    Args:
        key: Cache key
        ttl: Time to live in seconds
        value: Value to cache

    Returns:
        True if cached successfully
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            result = f(*args, **kwargs)

            # Store result in cache
            cache_mgr = get_cache_manager()
            cache_mgr.set(key, result, ttl)

            return result
        return decorated_function


def invalidate_cache(key_pattern: str):
    """
    Invalidate cache entries matching a pattern

    Args:
        key_pattern: Pattern to match (simple prefix matching for now)

    Returns:
        Number of keys invalidated
    """
    cache_mgr = get_cache_manager()

    if cache_mgr.use_redis:
        try:
            # Redis supports pattern-based deletion
            keys = cache_mgr.redis_client.keys(f"{key_pattern}*")
            if keys:
                return cache_mgr.redis_client.delete(*keys)
        except Exception:
            pass

    # For MongoDB, we'd need to scan the cache collection
    return cache_mgr.delete(key_pattern)


# ============================================
# Cache Key Generators
# ============================================

def _generate_cache_key(func, args, kwargs, prefix=None) -> str:
    """Generate a cache key from function call"""
    # Simple key generation - can be enhanced
    parts = []

    if prefix:
        parts.append(prefix)

    parts.append(func.__name__)

    # Add positional args (for simple types)
    for arg in args:
        if isinstance(arg, (str, int, float, bool)):
            parts.append(str(arg))
        elif isinstance(arg, dict):
            # For dicts, sort keys for consistency
            sorted_items = sorted(arg.items())
            parts.append(str(sorted_items))

    # Add keyword args (sorted for consistency)
    if kwargs:
        sorted_kwargs = sorted(kwargs.items())
        parts.append(str(sorted_kwargs))

    return ":".join(parts)


# Predefined cache keys
class CacheKeys:
    """Constants for common cache keys"""

    # User cache keys
    USER_PROFILE = "user:profile"
    USER_QUOTA = "user:quota"
    USER_SUBSCRIPTION = "user:subscription"

    # Review cache keys
    REVIEW_RESULT = "review:result"
    REVIEW_STATS = "review:stats"

    # Project cache keys
    PROJECT_STATS = "project:stats"

    # System cache keys
    SYSTEM_STATS = "system:stats"
    ANALYTICS_DAILY = "analytics:daily"


# ============================================
# TTL Constants
# ============================================

class CacheTTL:
    """Cache TTL constants in seconds"""

    # Short-lived cache (1 minute)
    MINUTE = 60

    # Medium cache (5 minutes)
    SHORT = 300

    # Medium-long cache (15 minutes)
    MEDIUM = 900

    # Long cache (1 hour)
    LONG = 3600

    # Very long cache (24 hours)
    DAY = 86400

    # Week-long cache
    WEEK = 604800
