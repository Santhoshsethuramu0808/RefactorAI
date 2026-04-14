"""
Rate Limiter Middleware - Tier-based rate limiting per flow.md Phase 8
Implements subscription-tier-based rate limits for API endpoints

Tier Limits:
- Free: 10 reviews/day, 50 requests/hour
- Pro: 100 reviews/day, 200 requests/hour
- Premium: 1000 reviews/day, 1000 requests/hour
"""
from datetime import datetime, timedelta, timezone
from functools import wraps
from flask import request, jsonify
from flask_jwt_extended import get_jwt_identity
from collections import defaultdict
import time
import os
import logging

from utils.mongodb_utils import get_user_by_id

_log = logging.getLogger("refactorai.rate_limiter")


def _build_redis_client():
    """Return a Redis client if REDIS_URL is configured, else None."""
    redis_url = os.getenv('REDIS_URL', '').strip()
    if not redis_url:
        return None
    try:
        import redis
        client = redis.from_url(redis_url, decode_responses=True, socket_connect_timeout=2)
        client.ping()
        _log.info("RateLimiter: using Redis backend at %s", redis_url)
        return client
    except Exception as exc:
        _log.warning("RateLimiter: Redis unavailable (%s), falling back to in-memory storage", exc)
        return None


_redis_client = _build_redis_client()
_RATE_KEY_PREFIX = "rl:"
_RATE_KEY_TTL = 3601  # slightly more than 1 hour so hourly windows never outlive their key


class RateLimiter:
    """
    Rate limiter with tier-based limits.
    Uses Redis when REDIS_URL is configured; falls back to an in-process
    defaultdict (suitable for single-worker dev/test environments).
    """

    # Fallback in-memory storage: {key: [timestamp, ...]}
    _requests = defaultdict(list)

    # Tier-based limits (requests per hour)
    TIER_LIMITS = {
        'free': {
            'reviews_per_day': 10,
            'requests_per_hour': 50,
            'code_gen_per_day': 5
        },
        'pro': {
            'reviews_per_day': 100,
            'requests_per_hour': 200,
            'code_gen_per_day': 50
        },
        'premium': {
            'reviews_per_day': 1000,
            'requests_per_hour': 1000,
            'code_gen_per_day': 500
        }
    }

    # Default limits for unauthenticated users
    DEFAULT_LIMITS = {
        'auth_requests_per_minute': 10,
        'requests_per_hour': 20
    }

    @classmethod
    def check_rate_limit(cls, user_id, endpoint, action='request'):
        """
        Check if user has exceeded their rate limit

        Args:
            user_id: The user's ID
            endpoint: The API endpoint being called
            action: The type of action (request, review, code_gen)

        Returns:
            dict: {allowed: bool, remaining: int, reset_time: datetime}
        """
        # Get user's subscription tier
        user = get_user_by_id(user_id)
        if not user:
            return cls._check_default_limit(endpoint)

        tier = user.subscription_tier or 'free'
        limits = cls.TIER_LIMITS.get(tier, cls.TIER_LIMITS['free'])

        # Clean old in-memory requests (no-op when Redis is active)
        cls._cleanup_old_requests(user_id, endpoint)

        now = datetime.now(timezone.utc)

        if action == 'review':
            # Check daily review limit (seconds in a day = 86400)
            day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            seconds_since_day_start = (now - day_start).total_seconds()
            count = cls._get_window_counts(user_id, endpoint, seconds_since_day_start)
            limit = limits['reviews_per_day']
            remaining = max(0, limit - count)
            reset_time = (day_start + timedelta(days=1)).isoformat()

            return {
                'allowed': count < limit,
                'remaining': remaining,
                'limit': limit,
                'reset_time': reset_time
            }
        else:
            # Check hourly request limit
            count = cls._get_window_counts(user_id, endpoint, 3600)
            limit = limits['requests_per_hour']
            remaining = max(0, limit - count)
            reset_time = (now + timedelta(hours=1) - timedelta(hours=1)).isoformat()

            return {
                'allowed': count < limit,
                'remaining': remaining,
                'limit': limit,
                'reset_time': reset_time
            }

    @classmethod
    def _check_default_limit(cls, endpoint):
        """Check rate limit for unauthenticated users."""
        if 'auth' in endpoint:
            identifier = f"ip:{request.remote_addr}"
            count = cls._get_window_counts(identifier, endpoint, 60)
            limit = cls.DEFAULT_LIMITS['auth_requests_per_minute']
            now = time.time()

            if count >= limit:
                return {
                    'allowed': False,
                    'remaining': 0,
                    'limit': limit,
                    'reset_time': int(now + 60)
                }

            return {
                'allowed': True,
                'remaining': limit - count,
                'limit': limit,
                'reset_time': int(now + 60)
            }

        return {'allowed': True, 'remaining': 100, 'limit': 100}

    @classmethod
    def record_request(cls, identifier, endpoint):
        """Record a request for rate limiting."""
        key = f"{_RATE_KEY_PREFIX}{identifier}:{endpoint}"
        now = time.time()

        if _redis_client:
            try:
                pipe = _redis_client.pipeline()
                pipe.zadd(key, {str(now): now})
                pipe.expire(key, _RATE_KEY_TTL)
                pipe.execute()
                return
            except Exception as exc:
                _log.warning("RateLimiter.record_request Redis error: %s", exc)

        # Fallback: in-memory
        mem_key = f"{identifier}:{endpoint}"
        cls._requests[mem_key].append(now)

    @classmethod
    def _cleanup_old_requests(cls, identifier, endpoint):
        """Remove timestamps older than 1 hour (in-memory path only)."""
        if _redis_client:
            # Redis sorted sets are pruned in _get_window_counts; nothing to do here
            return
        mem_key = f"{identifier}:{endpoint}"
        if mem_key in cls._requests:
            hour_ago = time.time() - 3600
            cls._requests[mem_key] = [r for r in cls._requests[mem_key] if r > hour_ago]
            if not cls._requests[mem_key]:
                del cls._requests[mem_key]

    @classmethod
    def _get_window_counts(cls, identifier, endpoint, window_seconds):
        """
        Return the number of requests recorded within the last *window_seconds*.
        Uses Redis sorted sets when available; falls back to the in-memory list.
        """
        now = time.time()
        window_start = now - window_seconds
        redis_key = f"{_RATE_KEY_PREFIX}{identifier}:{endpoint}"

        if _redis_client:
            try:
                # Remove expired members then count the live window
                pipe = _redis_client.pipeline()
                pipe.zremrangebyscore(redis_key, '-inf', window_start)
                pipe.zcard(redis_key)
                _, count = pipe.execute()
                return int(count)
            except Exception as exc:
                _log.warning("RateLimiter._get_window_counts Redis error: %s", exc)

        # Fallback: in-memory
        mem_key = f"{identifier}:{endpoint}"
        return len([r for r in cls._requests.get(mem_key, []) if r >= window_start])


def rate_limit(max_per_minute=None, max_per_hour=None, tier_based=False):
    """
    Rate limiting decorator

    Args:
        max_per_minute: Override limit per minute
        max_per_hour: Override limit per hour
        tier_based: Use tier-based limits (requires authentication)
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Get identifier (user_id or IP)
            try:
                user_id = get_jwt_identity()
                identifier = user_id or request.remote_addr
                endpoint = request.endpoint or request.path

                if tier_based and user_id:
                    # Check tier-based limit
                    result = RateLimiter.check_rate_limit(user_id, endpoint)

                    if not result['allowed']:
                        return jsonify({
                            'error': 'Rate limit exceeded',
                            'message': f'You have exceeded your rate limit. Please try again later.',
                            'limit': result['limit'],
                            'reset_time': result['reset_time']
                        }), 429

                    # Record the request
                    RateLimiter.record_request(user_id, endpoint)
                elif max_per_minute or max_per_hour:
                    # Clean old in-memory requests (no-op when Redis is active)
                    RateLimiter._cleanup_old_requests(identifier, endpoint)

                    if max_per_minute:
                        count = RateLimiter._get_window_counts(identifier, endpoint, 60)
                        if count >= max_per_minute:
                            return jsonify({
                                'error': 'Rate limit exceeded',
                                'message': f'Maximum {max_per_minute} requests per minute allowed.',
                                'retry_after': 60
                            }), 429

                    if max_per_hour:
                        count = RateLimiter._get_window_counts(identifier, endpoint, 3600)
                        if count >= max_per_hour:
                            return jsonify({
                                'error': 'Rate limit exceeded',
                                'message': f'Maximum {max_per_hour} requests per hour allowed.',
                                'retry_after': 3600
                            }), 429

                    # Record the request
                    RateLimiter.record_request(identifier, endpoint)

            except Exception:
                # If rate limiting fails, allow the request (fail open)
                pass

            return f(*args, **kwargs)
        return decorated_function
    return decorator


def check_review_quota(user_id):
    """
    Check if user has remaining review quota for the day/month

    Args:
        user_id: The user's ID

    Returns:
        dict: {has_quota: bool, remaining: int, limit: int, resets_at: str}
    """
    user = get_user_by_id(user_id)
    if not user:
        return {'has_quota': False, 'remaining': 0, 'limit': 0}

    tier = user.subscription_tier or 'free'
    limits = RateLimiter.TIER_LIMITS.get(tier, RateLimiter.TIER_LIMITS['free'])

    # Get usage stats
    usage_stats = user.usage_stats or {}
    reviews_this_month = usage_stats.get('reviews_this_month', 0)

    # Check if we need to reset (UTC-based)
    now = datetime.now(timezone.utc)
    last_reset = usage_stats.get('last_reset')

    if not last_reset or last_reset.month != now.month or last_reset.year != now.year:
        # Reset needed (handled in review submission)
        reviews_this_month = 0

    limit = limits['reviews_per_day']
    remaining = max(0, limit - reviews_this_month)

    # Calculate reset time (first of next month UTC)
    next_month = (now.replace(day=1) + timedelta(days=32)).replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    return {
        'has_quota': remaining > 0,
        'remaining': remaining,
        'limit': limit,
        'resets_at': next_month.isoformat()
    }


def get_rate_limit_status(user_id=None):
    """
    Get current rate limit status for a user

    Args:
        user_id: Optional user ID (defaults to current user)

    Returns:
        dict: Rate limit status for all endpoints
    """
    if not user_id:
        try:
            user_id = get_jwt_identity()
        except:
            return {'message': 'No user authenticated'}

    user = get_user_by_id(user_id)
    if not user:
        return {'error': 'User not found'}

    tier = user.subscription_tier or 'free'
    limits = RateLimiter.TIER_LIMITS.get(tier, RateLimiter.TIER_LIMITS['free'])

    # Get current usage
    usage_stats = user.usage_stats or {}

    return {
        'tier': tier,
        'limits': limits,
        'usage': {
            'reviews_this_month': usage_stats.get('reviews_this_month', 0),
            'code_gen_count': usage_stats.get('code_gen_count', 0),
            'total_reviews': usage_stats.get('reviews_count', 0)
        }
    }
