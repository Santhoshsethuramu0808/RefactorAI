"""
Query Optimization Utilities - Phase 9
As per flow.md Phase 9 specification

This module provides utilities for optimizing MongoDB queries including:
- Projection helpers to limit returned fields
- Query plan analysis
- Bulk operation helpers
- Index usage hints
"""
from typing import List, Dict, Any, Optional, Union
from pymongo import ASCENDING, DESCENDING
from pymongo.collection import Collection
from datetime import datetime, timezone
import time


# ============================================
# Projection Helpers
# ============================================

class Projections:
    """
    Common projection definitions for MongoDB queries

    Using projections reduces data transfer and improves query performance
    Only return the fields you need!
    """

    # User projections
    USER_PUBLIC = {
        '_id': 1,
        'email': 1,
        'first_name': 1,
        'last_name': 1,
        'profile_picture': 1,
        'subscription_tier': 1,
        'created_at': 1
    }

    USER_MINIMAL = {
        '_id': 1,
        'email': 1,
        'first_name': 1,
        'last_name': 1
    }

    USER_WITH_SUBSCRIPTION = {
        '_id': 1,
        'email': 1,
        'first_name': 1,
        'last_name': 1,
        'subscription_tier': 1,
        'usage_stats': 1
    }

    # Review projections
    REVIEW_SUMMARY = {
        '_id': 1,
        'project_id': 1,
        'created_by': 1,
        'status': 1,
        'language': 1,
        'lines_of_code': 1,
        'created_at': 1,
        'updated_at': 1
    }

    REVIEW_DETAILS = {
        '_id': 1,
        'project_id': 1,
        'created_by': 1,
        'status': 1,
        'language': 1,
        'code_snippet': 1,
        'ai_feedback': 1,
        'severity': 1,
        'category': 1,
        'created_at': 1,
        'updated_at': 1
    }

    # Project projections
    PROJECT_SUMMARY = {
        '_id': 1,
        'name': 1,
        'description': 1,
        'owner_id': 1,
        'is_active': 1,
        'created_at': 1
    }

    # Subscription projections
    SUBSCRIPTION_STATUS = {
        '_id': 1,
        'user_id': 1,
        'plan': 1,
        'status': 1,
        'current_period_start': 1,
        'current_period_end': 1,
        'reviews_remaining': 1
    }

    # Bug report projections
    BUG_SUMMARY = {
        '_id': 1,
        'title': 1,
        'status': 1,
        'priority': 1,
        'severity': 1,
        'assigned_to': 1,
        'created_by': 1,
        'created_at': 1
    }

    # Audit log projections
    AUDIT_LOG_SUMMARY = {
        '_id': 1,
        'user_id': 1,
        'action_type': 1,
        'target_type': 1,
        'success': 1,
        'ip_address': 1,
        'created_at': 1
    }


# ============================================
# Query Builder
# ============================================

class QueryBuilder:
    """
    Helper for building optimized MongoDB queries

    Provides fluent interface for common query patterns
    """

    def __init__(self, collection: Collection):
        self.collection = collection
        self.filters = {}
        self.projection = None
        self.sort_spec = None
        self.limit_val = None
        self.skip_val = None
        self.hint = None

    def filter_by(self, **kwargs) -> 'QueryBuilder':
        """Add filter conditions"""
        self.filters.update(kwargs)
        return self

    def filter_in(self, field: str, values: List[Any]) -> 'QueryBuilder':
        """Add $in filter"""
        self.filters[field] = {'$in': values}
        return self

    def filter_range(self, field: str, gte: Any = None, lte: Any = None) -> 'QueryBuilder':
        """Add range filter ($gte, $lte)"""
        range_filter = {}
        if gte is not None:
            range_filter['$gte'] = gte
        if lte is not None:
            range_filter['$lte'] = lte
        if range_filter:
            self.filters[field] = range_filter
        return self

    def filter_date_range(self, field: str, start: datetime = None, end: datetime = None) -> 'QueryBuilder':
        """Add date range filter"""
        return self.filter_range(field, start, end)

    def filter_text_search(self, field: str, text: str) -> 'QueryBuilder':
        """Add text search filter"""
        self.filters[field] = {'$regex': text, '$options': 'i'}
        return self

    def with_projection(self, projection: Dict[str, int]) -> 'QueryBuilder':
        """Set projection (fields to return)"""
        self.projection = projection
        return self

    def sort_by(self, field: str, direction: int = ASCENDING) -> 'QueryBuilder':
        """Add sort specification"""
        self.sort_spec = [(field, direction)]
        return self

    def sort_multi(self, *sort_specs: tuple) -> 'QueryBuilder':
        """Add multiple sort specifications"""
        self.sort_spec = list(sort_specs)
        return self

    def limit(self, count: int) -> 'QueryBuilder':
        """Set result limit"""
        self.limit_val = count
        return self

    def skip(self, count: int) -> 'QueryBuilder':
        """Set skip count"""
        self.skip_val = count
        return self

    def with_hint(self, index_name: str) -> 'QueryBuilder':
        """Add index hint to force index usage"""
        self.hint = index_name
        return self

    def count(self) -> int:
        """Execute count query"""
        return self.collection.count_documents(self.filters)

    def find_one(self) -> Optional[Dict[str, Any]]:
        """Execute find_one query"""
        query = self.collection.find(self.filters, self.projection)
        if self.hint:
            query = query.hint(self.hint)
        return query.limit(1).next() if query.limit(1).count() > 0 else None

    def find_many(self) -> List[Dict[str, Any]]:
        """Execute find query and return results"""
        query = self.collection.find(self.filters, self.projection)

        if self.sort_spec:
            query = query.sort(self.sort_spec)

        if self.skip_val:
            query = query.skip(self.skip_val)

        if self.limit_val:
            query = query.limit(self.limit_val)

        if self.hint:
            query = query.hint(self.hint)

        return list(query)

    def execute(self) -> List[Dict[str, Any]]:
        """Execute find query (alias for find_many)"""
        return self.find_many()

    def paginate(self, page: int, per_page: int) -> Dict[str, Any]:
        """
        Execute paginated query

        Args:
            page: Page number (1-based)
            per_page: Items per page

        Returns:
            Dict with items, total, page, pages
        """
        total = self.count()
        total_pages = (total + per_page - 1) // per_page if total > 0 else 0

        items = self.skip((page - 1) * per_page).limit(per_page).find_many()

        return {
            'items': items,
            'total': total,
            'page': page,
            'per_page': per_page,
            'pages': total_pages,
            'has_next': page < total_pages,
            'has_prev': page > 1
        }


# ============================================
# Bulk Operation Helpers
# ============================================

class BulkOperationHelper:
    """
    Helper for efficient bulk operations

    Bulk operations are much faster than individual inserts/updates
    """

    def __init__(self, collection: Collection, ordered: bool = False):
        """
        Initialize bulk operation helper

        Args:
            collection: MongoDB collection
            ordered: If False, continue on error (better performance)
        """
        self.collection = collection
        self.ordered = ordered

    def bulk_insert(self, documents: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Bulk insert documents

        Args:
            documents: List of documents to insert

        Returns:
            Result with inserted_count
        """
        if not documents:
            return {'inserted_count': 0}

        try:
            result = self.collection.insert_many(
                documents,
                ordered=self.ordered
            )
            return {
                'inserted_count': len(result.inserted_ids),
                'ids': result.inserted_ids
            }
        except Exception as e:
            return {
                'inserted_count': 0,
                'error': str(e)
            }

    def bulk_update(self, updates: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Bulk update documents

        Args:
            updates: List of update specs, each with:
                - filter: Query filter
                - update: Update operation
                - upsert: Whether to upsert (default False)

        Returns:
            Result with modified_count, upserted_count
        """
        if not updates:
            return {'modified_count': 0, 'upserted_count': 0}

        try:
            from pymongo import UpdateOne

            operations = []
            for update_spec in updates:
                filter_doc = update_spec.get('filter', {})
                update_doc = update_spec.get('update', {})
                upsert = update_spec.get('upsert', False)

                operations.append(
                    UpdateOne(filter_doc, update_doc, upsert=upsert)
                )

            result = self.collection.bulk_write(
                operations,
                ordered=self.ordered
            )

            return {
                'matched_count': result.matched_count,
                'modified_count': result.modified_count,
                'upserted_count': result.upserted_count,
                'upserted_ids': result.upserted_ids
            }

        except Exception as e:
            return {
                'modified_count': 0,
                'upserted_count': 0,
                'error': str(e)
            }

    def bulk_delete(self, filters: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Bulk delete documents

        Args:
            filters: List of query filters

        Returns:
            Result with deleted_count
        """
        if not filters:
            return {'deleted_count': 0}

        try:
            from pymongo import DeleteMany

            operations = [DeleteMany(f) for f in filters]

            result = self.collection.bulk_write(
                operations,
                ordered=self.ordered
            )

            return {'deleted_count': result.deleted_count}

        except Exception as e:
            return {
                'deleted_count': 0,
                'error': str(e)
            }


# ============================================
# Query Performance Monitor
# ============================================

class QueryPerformanceMonitor:
    """
    Monitor and analyze query performance

    Helps identify slow queries for optimization
    """

    def __init__(self, collection: Collection):
        self.collection = collection
        self.slow_query_threshold_ms = 100  # Log queries slower than 100ms

    def explain_query(self, filter: Dict[str, Any],
                     projection: Dict[str, int] = None,
                     sort: List[tuple] = None) -> Dict[str, Any]:
        """
        Get query execution plan

        Args:
            filter: Query filter
            projection: Optional projection
            sort: Optional sort specification

        Returns:
            Query execution plan details
        """
        query = self.collection.find(filter, projection)
        if sort:
            query = query.sort(sort)

        plan = query.explain()

        return {
            'query_planner': plan.get('queryPlanner', {}),
            'execution_stats': plan.get('executionStats', {}),
            'server_info': plan.get('serverInfo', {}),
            'uses_index': self._uses_index(plan),
            'docs_examined': plan.get('executionStats', {}).get('totalDocsExamined', 0),
            'keys_examined': plan.get('executionStats', {}).get('totalKeysExamined', 0),
            'execution_time_ms': plan.get('executionStats', {}).get('executionTimeMillis', 0)
        }

    def _uses_index(self, plan: Dict) -> bool:
        """Check if query uses an index"""
        winning_plan = plan.get('queryPlanner', {}).get('winningPlan', {})
        stage = winning_plan.get('stage', '')
        return 'IXSCAN' in stage or winning_plan.get('inputStage', {}).get('stage') == 'IXSCAN'

    def execute_and_monitor(self, filter: Dict[str, Any],
                           projection: Dict[str, int] = None,
                           operation: str = 'find') -> Dict[str, Any]:
        """
        Execute query and monitor performance

        Args:
            filter: Query filter
            projection: Optional projection
            operation: Operation type (find, count, etc.)

        Returns:
            Result with data and performance metrics
        """
        start = time.time()

        try:
            if operation == 'find':
                result = list(self.collection.find(filter, projection))
            elif operation == 'find_one':
                result = self.collection.find_one(filter, projection)
            elif operation == 'count':
                result = self.collection.count_documents(filter)
            else:
                result = None

            elapsed_ms = (time.time() - start) * 1000

            response = {
                'data': result,
                'execution_time_ms': round(elapsed_ms, 2),
                'is_slow': elapsed_ms > self.slow_query_threshold_ms
            }

            if response['is_slow']:
                print(f"⚠️  Slow query detected ({operation}): {elapsed_ms:.2f}ms")
                print(f"   Filter: {filter}")

            return response

        except Exception as e:
            return {
                'data': None,
                'error': str(e),
                'execution_time_ms': round((time.time() - start) * 1000, 2)
            }


# ============================================
# Aggregation Pipeline Helpers
# ============================================

class AggregationHelper:
    """
    Helpers for building optimized aggregation pipelines
    """

    @staticmethod
    def match(filters: Dict[str, Any]) -> Dict[str, Any]:
        """Create $match stage"""
        return {'$match': filters}

    @staticmethod
    def project(fields: Dict[str, Any]) -> Dict[str, Any]:
        """Create $project stage"""
        return {'$project': fields}

    @staticmethod
    def lookup(from_collection: str, local_field: str,
               foreign_field: str, as_name: str) -> Dict[str, Any]:
        """Create $lookup stage (left join)"""
        return {
            '$lookup': {
                'from': from_collection,
                'localField': local_field,
                'foreignField': foreign_field,
                'as': as_name
            }
        }

    @staticmethod
    def unwind(field: str, include_array_index: str = None) -> Dict[str, Any]:
        """Create $unwind stage"""
        spec = {'$unwind': f'${field}'}
        if include_array_index:
            spec['$unwind']['includeArrayIndex'] = include_array_index
        return spec

    @staticmethod
    def group(_id: Dict[str, Any], accumulators: Dict[str, Any] = None) -> Dict[str, Any]:
        """Create $group stage"""
        stage = {'$group': {'_id': _id}}
        if accumulators:
            stage['$group'].update(accumulators)
        return stage

    @staticmethod
    def sort(field: str, direction: int = ASCENDING) -> Dict[str, Any]:
        """Create $sort stage"""
        return {'$sort': {field: direction}}

    @staticmethod
    def limit(count: int) -> Dict[str, Any]:
        """Create $limit stage"""
        return {'$limit': count}

    @staticmethod
    def skip(count: int) -> Dict[str, Any]:
        """Create $skip stage"""
        return {'$skip': count}

    @staticmethod
    def facet(pipelines: Dict[str, List[Dict]]) -> Dict[str, Any]:
        """Create $facet stage (multiple aggregations in parallel)"""
        return {'$facet': pipelines}

    @staticmethod
    def count_output(field: str = 'count') -> Dict[str, Any]:
        """Create $count stage"""
        return {'$count': field}


# ============================================
# Common Aggregation Pipelines
# ============================================

class CommonAggregations:
    """
    Pre-built aggregation pipelines for common queries

    These pipelines are optimized with proper projections and limits
    """

    @staticmethod
    def with_user_lookup(collection: Collection, user_field: str = 'created_by'):
        """
        Create a pipeline that looks up user details

        Args:
            collection: Base collection
            user_field: Field containing user ID

        Returns:
            Aggregation pipeline
        """
        return [
            {
                '$lookup': {
                    'from': 'users',
                    'localField': user_field,
                    'foreignField': '_id',
                    'as': 'user_details',
                    'pipeline': [
                        {'$project': Projections.USER_PUBLIC}
                    ]
                }
            },
            {
                '$addFields': {
                    'user_details': {'$arrayElemAt': ['$user_details', 0]}
                }
            }
        ]

    @staticmethod
    def group_by_date(collection: Collection,
                     date_field: str = 'created_at',
                     output_field: str = 'count'):
        """
        Group documents by date

        Args:
            collection: Base collection
            date_field: Date field to group by
            output_field: Name of output count field

        Returns:
            Aggregation pipeline
        """
        return [
            {
                '$group': {
                    '_id': {
                        'year': {'$year': f'${date_field}'},
                        'month': {'$month': f'${date_field}'},
                        'day': {'$dayOfMonth': f'${date_field}'}
                    },
                    output_field: {'$sum': 1},
                    'date': {
                        '$dateTrunc': {
                            'date': f'${date_field}',
                            'unit': 'day'
                        }
                    }
                }
            },
            {
                '$sort': {'date': 1}
            }
        ]

    @staticmethod
    def get_unique_values(collection: Collection, field: str) -> List[str]:
        """
        Get unique values for a field efficiently

        Args:
            collection: Base collection
            field: Field to get unique values from

        Returns:
            List of unique values
        """
        pipeline = [
            {'$group': {'_id': f'${field}'}},
            {'$sort': {'_id': 1}},
            {'$limit': 1000}  # Prevent runaway queries
        ]

        results = list(collection.aggregate(pipeline))
        return [r['_id'] for r in results if r['_id'] is not None]
