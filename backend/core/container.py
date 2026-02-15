"""
Dependency Injection Container
Manages application dependencies for clean architecture
"""
from pymongo import MongoClient
from .config import get_config


class Container:
    """Dependency injection container"""

    def __init__(self):
        self._config = get_config()
        self._mongo_client = None
        self._db = None
        _singletons = {}

    @property
    def config(self):
        """Get application configuration"""
        return self._config

    @property
    def mongo_client(self):
        """Get MongoDB client (singleton)"""
        if self._mongo_client is None:
            self._mongo_client = MongoClient(self._config.MONGODB_URI)
        return self._mongo_client

    @property
    def mongo_db(self):
        """Get MongoDB database (singleton)"""
        if self._db is None:
            self._db = self.mongo_client[self._config.DATABASE_NAME]
        return self._db


# Global container instance
container = Container()
