"""
Base repository class for the AI Code Reviewer application
Provides common data access operations with proper error handling
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, Union
from bson import ObjectId
from datetime import datetime
from pymongo.database import Database
from pymongo.errors import PyMongoError

from exceptions.repository_exceptions import (
    RepositoryError,
    DatabaseConnectionError,
    QueryError,
    DataValidationError,
    ConstraintViolationError
)


class BaseRepository(ABC):
    """Abstract base repository for all data access operations"""

    def __init__(self, db: Database, collection_name: str):
        """
        Initialize repository with database connection

        Args:
            db: MongoDB database instance
            collection_name: Name of the collection to work with
        """
        self.db = db
        self.collection = db[collection_name]
        self.collection_name = collection_name

    def _convert_object_id(self, doc: Dict[str, Any]) -> Dict[str, Any]:
        """
        Convert ObjectId to string for JSON serialization

        Args:
            doc: Document to convert

        Returns:
            Document with converted ObjectId
        """
        if doc and '_id' in doc:
            doc['id'] = str(doc['_id'])
            doc['_id'] = str(doc['_id'])
        return doc

    def _convert_timestamps(self, doc: Dict[str, Any]) -> Dict[str, Any]:
        """
        Convert datetime objects to ISO strings

        Args:
            doc: Document to convert

        Returns:
            Document with converted timestamps
        """
        if doc:
            for key in ['created_at', 'updated_at', 'deleted_at']:
                if key in doc and isinstance(doc[key], datetime):
                    doc[key] = doc[key].isoformat()
        return doc

    def _validate_id_format(self, entity_id: str) -> bool:
        """
        Validate if the ID is a valid ObjectId format

        Args:
            entity_id: ID to validate

        Returns:
            True if valid, False otherwise
        """
        try:
            ObjectId(entity_id)
            return True
        except Exception:
            return False

    @abstractmethod
    def create(self, data: Dict[str, Any]) -> str:
        """
        Create a new document

        Args:
            data: Document data to create

        Returns:
            ID of the created document
        """
        pass

    @abstractmethod
    def find_by_id(self, entity_id: str) -> Optional[Dict[str, Any]]:
        """
        Find document by ID

        Args:
            entity_id: ID of the document to find

        Returns:
            Document if found, None otherwise
        """
        pass

    @abstractmethod
    def find_by_filter(self, filter_dict: Dict[str, Any],
                      limit: int = None, skip: int = None,
                      sort: List[tuple] = None) -> List[Dict[str, Any]]:
        """
        Find documents by filter

        Args:
            filter_dict: Filter criteria
            limit: Maximum number of documents to return
            skip: Number of documents to skip
            sort: Sort criteria as list of tuples

        Returns:
            List of matching documents
        """
        pass

    @abstractmethod
    def update(self, entity_id: str, data: Dict[str, Any]) -> bool:
        """
        Update a document

        Args:
            entity_id: ID of the document to update
            data: Updated data

        Returns:
            True if updated successfully, False otherwise
        """
        pass

    @abstractmethod
    def delete(self, entity_id: str) -> bool:
        """
        Delete a document

        Args:
            entity_id: ID of the document to delete

        Returns:
            True if deleted successfully, False otherwise
        """
        pass

    def count(self, filter_dict: Dict[str, Any] = None) -> int:
        """
        Count documents matching filter

        Args:
            filter_dict: Filter criteria

        Returns:
            Number of matching documents
        """
        try:
            if filter_dict:
                return self.collection.count_documents(filter_dict)
            return self.collection.count_documents({})
        except PyMongoError as e:
            raise RepositoryError(f"Database error while counting: {str(e)}")

    def exists(self, entity_id: str) -> bool:
        """
        Check if document exists by ID

        Args:
            entity_id: ID of the document to check

        Returns:
            True if exists, False otherwise
        """
        try:
            if not self._validate_id_format(entity_id):
                return False
            return self.collection.count_documents({'_id': ObjectId(entity_id)}) > 0
        except PyMongoError as e:
            raise RepositoryError(f"Database error while checking existence: {str(e)}")

    def soft_delete(self, entity_id: str) -> bool:
        """
        Soft delete a document by setting deleted_at timestamp

        Args:
            entity_id: ID of the document to soft delete

        Returns:
            True if soft deleted successfully, False otherwise
        """
        try:
            if not self._validate_id_format(entity_id):
                return False

            result = self.collection.update_one(
                {'_id': ObjectId(entity_id)},
                {'$set': {'deleted_at': datetime.utcnow()}}
            )
            return result.modified_count > 0
        except PyMongoError as e:
            raise RepositoryError(f"Database error while soft deleting: {str(e)}")

    def find_active(self, filter_dict: Dict[str, Any] = None,
                   limit: int = None, skip: int = None) -> List[Dict[str, Any]]:
        """
        Find active documents (not deleted)

        Args:
            filter_dict: Additional filter criteria
            limit: Maximum number of documents to return
            skip: Number of documents to skip

        Returns:
            List of active documents
        """
        try:
            query = {'deleted_at': {'$exists': False}}
            if filter_dict:
                query.update(filter_dict)

            cursor = self.collection.find(query)

            if skip:
                cursor = cursor.skip(skip)
            if limit:
                cursor = cursor.limit(limit)
            if hasattr(self, '_get_default_sort'):
                cursor = cursor.sort(self._get_default_sort())

            documents = list(cursor)
            return [self._convert_object_id(self._convert_timestamps(doc)) for doc in documents]
        except PyMongoError as e:
            raise RepositoryError(f"Database error while finding active documents: {str(e)}")

    def create_with_validation(self, data: Dict[str, Any],
                             required_fields: List[str] = None) -> str:
        """
        Create document with validation

        Args:
            data: Document data to create
            required_fields: List of required fields

        Returns:
            ID of the created document
        """
        # Validate required fields
        if required_fields:
            for field in required_fields:
                if field not in data or not data[field]:
                    raise DataValidationError(f"Required field '{field}' is missing or empty")

        # Validate data format
        self._validate_data_format(data)

        try:
            return self.create(data)
        except Exception as e:
            raise RepositoryError(f"Failed to create document: {str(e)}")

    def _validate_data_format(self, data: Dict[str, Any]):
        """
        Validate data format (to be overridden by specific repositories)

        Args:
            data: Data to validate
        """
        pass