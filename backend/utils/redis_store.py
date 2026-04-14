"""
CSRF Token Store with Redis Backend (Phase 2)

Provides per-session CSRF token storage with TTL for enhanced security.
Fallbacks to in-memory dict for development environments without Redis.

Features:
- Per-session token generation
- Token expiration (TTL)
- Token validation
- Double-submit verification
"""

import secrets
import os
from typing import Optional, Dict
from datetime import datetime, timedelta, timezone


class CSRFTokenStore:
    """
    CSRF token storage with Redis backend and in-memory fallback.

    Stores tokens per-session with automatic expiration.
    """

    def __init__(self):
        self._redis_client = None
        self._memory_store: Dict[str, dict] = {}
        self._use_redis = False

        # Try to initialize Redis
        self._init_redis()

    def _init_redis(self):
        """Initialize Redis client if available."""
        redis_url = os.getenv('REDIS_URL', '').strip()

        if not redis_url or redis_url.startswith('memory://'):
            # Use in-memory fallback
            return

        try:
            import redis
            self._redis_client = redis.from_url(
                redis_url,
                decode_responses=True,
                socket_timeout=2,
                socket_connect_timeout=2
            )
            # Test connection
            self._redis_client.ping()
            self._use_redis = True
        except Exception as e:
            # Fall back to in-memory store
            self._use_redis = False
            print(f"Redis unavailable for CSRF tokens, using in-memory: {e}")

    def generate_token(self, session_id: str, ttl_seconds: int = 3600) -> str:
        """
        Generate a new CSRF token for a session.

        Args:
            session_id: User's session ID (from JWT)
            ttl_seconds: Time-to-live for the token in seconds (default 1 hour)

        Returns:
            Generated CSRF token
        """
        token = secrets.token_urlsafe(32)

        if self._use_redis and self._redis_client:
            # Store in Redis with TTL
            key = f"csrf:{session_id}"
            self._redis_client.setex(key, ttl_seconds, token)
        else:
            # Store in memory with expiration timestamp
            self._memory_store[session_id] = {
                'token': token,
                'expires_at': datetime.now(timezone.utc) + timedelta(seconds=ttl_seconds)
            }

        return token

    def validate_token(self, session_id: str, token: str) -> bool:
        """
        Validate CSRF token for a session.

        Args:
            session_id: User's session ID (from JWT)
            token: CSRF token to validate

        Returns:
            True if token is valid and not expired
        """
        if not session_id or not token:
            return False

        if self._use_redis and self._redis_client:
            # Validate against Redis
            key = f"csrf:{session_id}"
            stored_token = self._redis_client.get(key)

            if stored_token is None:
                # Token expired or doesn't exist
                return False

            # Validate token
            return secrets.compare_digest(stored_token, token)
        else:
            # Validate against in-memory store
            if session_id not in self._memory_store:
                return False

            stored = self._memory_store[session_id]

            # Check expiration
            if datetime.now(timezone.utc) > stored['expires_at']:
                # Clean up expired token
                del self._memory_store[session_id]
                return False

            # Validate token
            return secrets.compare_digest(stored['token'], token)

    def revoke_token(self, session_id: str) -> bool:
        """
        Revoke CSRF token for a session.

        Args:
            session_id: User's session ID

        Returns:
            True if token was revoked
        """
        if self._use_redis and self._redis_client:
            key = f"csrf:{session_id}"
            result = self._redis_client.delete(key)
            return result > 0
        else:
            if session_id in self._memory_store:
                del self._memory_store[session_id]
                return True
            return False

    def cleanup_expired(self):
        """Clean up expired tokens from in-memory store."""
        now = datetime.now(timezone.utc)
        expired_keys = [
            session_id
            for session_id, data in self._memory_store.items()
            if data['expires_at'] <= now
        ]

        for key in expired_keys:
            del self._memory_store[key]

        return len(expired_keys)


# Singleton instance
csrf_token_store = CSRFTokenStore()


def get_csrf_token_store() -> CSRFTokenStore:
    """Get the CSRF token store singleton instance."""
    return csrf_token_store
