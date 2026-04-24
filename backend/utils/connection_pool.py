"""
Connection Pool Management - Optimized MongoDB connections (Phase 9)
As per flow.md Phase 9 specification

This module provides efficient connection pooling for MongoDB to minimize
connection overhead and improve performance.
"""
import os
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
from typing import Optional, Dict, Any
import threading


# ============================================
# Connection Pool Configuration
# ============================================

class ConnectionPoolConfig:
    """Configuration for MongoDB connection pool"""

    # Default pool settings
    MAX_POOL_SIZE = int(os.getenv('MONGO_MAX_POOL_SIZE', '100'))
    MIN_POOL_SIZE = int(os.getenv('MONGO_MIN_POOL_SIZE', '0'))
    MAX_IDLE_TIME_MS = int(os.getenv('MONGO_MAX_IDLE_TIME_MS', '10000'))
    WAIT_QUEUE_TIMEOUT_MS = int(os.getenv('MONGO_WAIT_QUEUE_TIMEOUT_MS', '1000'))
    CONNECT_TIMEOUT_MS = int(os.getenv('MONGO_CONNECT_TIMEOUT_MS', '5000'))
    SOCKET_TIMEOUT_MS = int(os.getenv('MONGO_SOCKET_TIMEOUT_MS', '30000'))
    SERVER_SELECTION_TIMEOUT_MS = int(os.getenv('MONGO_SERVER_SELECTION_TIMEOUT_MS', '5000'))

    # Retry settings
    MAX_RETRIES = int(os.getenv('MONGO_MAX_RETRIES', '3'))
    RETRY_DELAY_MS = int(os.getenv('MONGO_RETRY_DELAY_MS', '500'))


# ============================================
# Connection Pool Manager
# ============================================

class ConnectionPoolManager:
    """
    Singleton manager for MongoDB connection pool

    Thread-safe implementation with lazy initialization
    """

    _instance = None
    _lock = threading.Lock()
    _client: Optional[MongoClient] = None
    _db = None

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        """Initialize connection pool (only on first call)"""
        if self._client is None:
            self._initialize_pool()

    def _initialize_pool(self):
        """
        Initialize MongoDB connection pool with optimized settings

        Pool configuration per flow.md Phase 9:
        - Max pool size: 100 connections
        - Min pool size: 10 connections (always available)
        - Max idle time: 10 seconds
        - Wait queue timeout: 1 second
        """
        try:
            mongodb_uri = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/')
            db_name = os.getenv('MONGODB_DB_NAME', 'ai_code_reviewer')

            # Configure connection pool
            self._client = MongoClient(
                mongodb_uri,
                maxPoolSize=ConnectionPoolConfig.MAX_POOL_SIZE,
                minPoolSize=ConnectionPoolConfig.MIN_POOL_SIZE,
                maxIdleTimeMS=ConnectionPoolConfig.MAX_IDLE_TIME_MS,
                waitQueueTimeoutMS=ConnectionPoolConfig.WAIT_QUEUE_TIMEOUT_MS,
                connectTimeoutMS=ConnectionPoolConfig.CONNECT_TIMEOUT_MS,
                socketTimeoutMS=ConnectionPoolConfig.SOCKET_TIMEOUT_MS,
                serverSelectionTimeoutMS=ConnectionPoolConfig.SERVER_SELECTION_TIMEOUT_MS,
                retryWrites=True,
                retryReads=True,
                w='majority'  # Write concern
            )

            # Get database reference
            self._db = self._client[db_name]

            # Test connection
            self._client.admin.command('ping')

            import logging as _logging
            _logging.getLogger('refactorai.connection_pool').info(
                'MongoDB connection pool initialized (max: %d)', ConnectionPoolConfig.MAX_POOL_SIZE
            )

        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            import logging as _logging
            _logging.getLogger('refactorai.connection_pool').error(
                'MongoDB connection pool failed: %s', e
            )
            self._client = None
            self._db = None

    def get_client(self) -> Optional[MongoClient]:
        """Get MongoDB client (for advanced use cases)"""
        return self._client

    def get_database(self):
        """Get MongoDB database"""
        if self._db is None:
            self._initialize_pool()
        return self._db

    def get_collection(self, collection_name: str):
        """
        Get a collection from the database

        Args:
            collection_name: Name of the collection

        Returns:
            MongoDB collection object
        """
        db = self.get_database()
        if db is None:
            raise ConnectionError("MongoDB not connected")
        return db[collection_name]

    def is_connected(self) -> bool:
        """
        Check if MongoDB is connected

        Returns:
            True if connected
        """
        if self._client is None:
            return False

        try:
            self._client.admin.command('ping')
            return True
        except Exception:
            return False

    def get_pool_stats(self) -> Dict[str, Any]:
        """
        Get connection pool statistics

        Returns:
            Dictionary with pool statistics
        """
        if self._client is None:
            return {'status': 'not_connected'}

        try:
            # Get server info
            server_info = self._client.server_info()

            # Get pool stats (available in pymongo 3.6+)
            stats = {
                'status': 'connected',
                'server_version': server_info.get('version', 'unknown'),
                'max_pool_size': ConnectionPoolConfig.MAX_POOL_SIZE,
                'min_pool_size': ConnectionPoolConfig.MIN_POOL_SIZE,
            }

            # Add topology info if available
            if hasattr(self._client, '_topology'):
                topology = self._client._topology
                if hasattr(topology, 'description'):
                    topology_desc = topology.description
                    stats['servers'] = len(list(topology_desc.servers.values()))

            return stats

        except Exception as e:
            return {
                'status': 'error',
                'error': str(e)
            }

    def close(self):
        """Close all connections in the pool"""
        if self._client:
            self._client.close()
            self._client = None
            self._db = None
            import logging as _logging
            _logging.getLogger('refactorai.connection_pool').info('MongoDB connection pool closed')


# ============================================
# Global Instance
# ============================================

_pool_manager = None


def get_pool_manager() -> ConnectionPoolManager:
    """
    Get the global connection pool manager instance

    Returns:
        ConnectionPoolManager singleton instance
    """
    global _pool_manager
    if _pool_manager is None:
        _pool_manager = ConnectionPoolManager()
    return _pool_manager


# ============================================
# Convenience Functions
# ============================================

def get_db():
    """
    Get MongoDB database (uses connection pool)

    This is the preferred way to access the database

    Returns:
        MongoDB database object
    """
    return get_pool_manager().get_database()


def get_collection(collection_name: str):
    """
    Get a collection (uses connection pool)

    Args:
        collection_name: Name of the collection

    Returns:
        MongoDB collection object
    """
    return get_pool_manager().get_collection(collection_name)


def is_connected() -> bool:
    """
    Check if MongoDB is connected

    Returns:
        True if connected
    """
    return get_pool_manager().is_connected()


def get_pool_statistics() -> Dict[str, Any]:
    """
    Get connection pool statistics

    Returns:
        Dictionary with pool statistics
    """
    return get_pool_manager().get_pool_stats()


def close_connections():
    """Close all MongoDB connections"""
    get_pool_manager().close()


# ============================================
# Context Manager for Transactions
# ============================================

class TransactionContext:
    """
    Context manager for MongoDB transactions

    Usage:
        with TransactionContext() as session:
            collection.update_one({'_id': id}, {'$set': {...}}, session=session)
            collection.insert_one({...}, session=session)
    """

    def __init__(self):
        self.session = None
        self.client = None

    def __enter__(self):
        self.client = get_pool_manager().get_client()
        if self.client and self.client.topology_description.has_servers():
            # Start a session for transactions
            self.session = self.client.start_session()
            self.session.start_transaction()
        return self.session

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            if exc_type is None:
                # Commit if no exception
                self.session.commit_transaction()
            else:
                # Abort on exception
                self.session.abort_transaction()
            self.session.end_session()
        return False


# ============================================
# Connection Health Check
# ============================================

def health_check() -> Dict[str, Any]:
    """
    Perform health check on MongoDB connection

    Returns:
        Health check result with status and metrics
    """
    pool_manager = get_pool_manager()

    result = {
        'status': 'unknown',
        'connected': False,
        'latency_ms': None,
        'pool_stats': {}
    }

    if pool_manager.is_connected():
        import time
        start = time.time()

        try:
            # Ping the database
            pool_manager.get_client().admin.command('ping')

            latency = (time.time() - start) * 1000
            result['status'] = 'healthy'
            result['connected'] = True
            result['latency_ms'] = round(latency, 2)
            result['pool_stats'] = pool_manager.get_pool_stats()

        except Exception as e:
            result['status'] = 'error'
            result['error'] = str(e)
    else:
        result['status'] = 'disconnected'

    return result
