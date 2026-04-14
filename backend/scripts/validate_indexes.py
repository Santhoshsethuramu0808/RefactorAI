"""
Index Validation Tool (Phase 1)
Validates that all required indexes exist and reports index health.

Usage:
  python backend/scripts/validate_indexes.py
  python backend/scripts/validate_indexes.py --fix
  python backend/scripts/validate_indexes.py --collection code_reviews
"""

import argparse
import os
import sys
from datetime import datetime, timezone

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.dirname(CURRENT_DIR)
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from utils.mongodb_utils import get_db


# Required indexes for each collection
REQUIRED_INDEXES = {
    'users': [
        {'keys': {'email': 1}, 'unique': True, 'description': 'Unique email lookup'},
        {'keys': {'created_at': -1}, 'description': 'User creation order'},
    ],
    'admins': [
        {'keys': {'email': 1}, 'unique': True, 'description': 'Unique admin email lookup'},
    ],
    'code_reviews': [
        {'keys': {'user_id': 1, 'created_at': -1}, 'description': 'User reviews with pagination'},
        {'keys': {'user_id': 1, 'status': 1}, 'description': 'User reviews by status'},
        {'keys': {'status': 1, 'created_at': -1}, 'description': 'Processing queue'},
        {'keys': {'is_deleted': 1, 'created_at': -1}, 'description': 'Soft delete filter with pagination'},
        {'keys': {'project_id': 1}, 'description': 'Project reviews lookup'},
        {'keys': {'filename': 1}, 'description': 'Filename search'},
    ],
    'projects': [
        {'keys': {'user_id': 1, 'created_at': -1}, 'description': 'User projects with pagination'},
        {'keys': {'name': 1}, 'description': 'Project name search'},
    ],
    'teams': [
        {'keys': {'owner_id': 1}, 'description': 'Owner teams lookup'},
        {'keys': {'name': 1}, 'description': 'Team name search'},
    ],
    'subscriptions': [
        {'keys': {'user_id': 1}, 'description': 'User subscription lookup'},
        {'keys': {'status': 1, 'renewal_date': 1}, 'description': 'Renewal tracking'},
    ],
    'audit_logs': [
        {'keys': {'user_id': 1, 'timestamp': -1}, 'description': 'User audit trail'},
        {'keys': {'action_type': 1, 'timestamp': -1}, 'description': 'Action type tracking'},
        {'keys': {'timestamp': -1}, 'description': 'Recent audit logs'},
    ],
    'bug_reports': [
        {'keys': {'user_id': 1, 'created_at': -1}, 'description': 'User bug reports'},
        {'keys': {'status': 1}, 'description': 'Bug reports by status'},
    ],
    'migration_history': [
        {'keys': {'review_id': 1, 'timestamp': -1}, 'description': 'Migration history lookup'},
        {'keys': {'timestamp': -1}, 'description': 'Migration cleanup'},
    ]
}


def normalize_index_spec(index_spec: dict) -> str:
    """
    Normalize index specification to string for comparison.

    Args:
        index_spec: Index specification from list_indexes()

    Returns:
        Normalized string representation
    """
    keys = index_spec.get('key', {})
    # Sort keys for consistent comparison
    key_list = sorted([(k, v) for k, v in keys.items()])
    return str(key_list)


def required_key_matches(required: dict, actual: dict) -> bool:
    """
    Check if actual index matches required index specification.

    Args:
        required: Required index specification
        actual: Actual index from database

    Returns:
        True if they match
    """
    required_keys = required['keys']
    actual_keys = actual.get('key', {})

    # Compare key structure (ignoring direction for simplicity)
    required_list = sorted([(k, 1) for k in required_keys.keys()])
    actual_list = sorted([(k, 1) for k in actual_keys.keys()])

    return required_list == actual_list


def validate_collection_indexes(collection_name: str, fix: bool = False) -> dict:
    """
    Validate indexes for a collection.

    Args:
        collection_name: Name of the collection
        fix: Create missing indexes if True

    Returns:
        Validation result with status and details
    """
    db = get_db()

    if collection_name not in db.list_collection_names():
        return {
            'collection': collection_name,
            'status': 'error',
            'message': 'Collection does not exist'
        }

    collection = db[collection_name]
    required = REQUIRED_INDEXES.get(collection_name, [])

    # Get existing indexes
    existing_indexes = list(collection.list_indexes())
    existing_keys = {
        normalize_index_spec(idx): idx
        for idx in existing_indexes
    }

    results = {
        'collection': collection_name,
        'status': 'ok',
        'missing': [],
        'valid': [],
        'extra': [],
        'created': 0
    }

    # Check for missing indexes
    for required_idx in required:
        required_keys_str = str(sorted([(k, 1) for k in required_idx['keys'].keys()]))

        found = False
        for idx_name, idx_spec in existing_keys.items():
            if required_key_matches(required_idx, idx_spec):
                found = True
                results['valid'].append({
                    'description': required_idx['description'],
                    'name': idx_spec.get('name', '<unknown>'),
                    'keys': required_idx['keys']
                })
                break

        if not found:
            results['missing'].append({
                'description': required_idx['description'],
                'keys': required_idx['keys']
            })

            # Create index if fix is True
            if fix:
                try:
                    index_name = collection.create_index(
                        list(required_idx['keys'].items()),
                        unique=required_idx.get('unique', False)
                    )
                    results['created'] += 1
                    results['valid'].append({
                        'description': required_idx['description'],
                        'name': index_name,
                        'keys': required_idx['keys']
                    })
                except Exception as e:
                    results['status'] = 'error'
                    results['error'] = f"Failed to create index: {str(e)}"

    # Check for extra indexes (excluding _id)
    required_key_strs = set()
    for required_idx in required:
        required_key_strs.add(str(sorted([(k, 1) for k in required_idx['keys'].keys()])))

    for idx in existing_indexes:
        if idx['name'] != '_id':
            key_str = normalize_index_spec(idx)
            if key_str not in required_key_strs:
                results['extra'].append({
                    'name': idx['name'],
                    'keys': idx.get('key', {}),
                    'description': 'Extra index (may be safe to remove)'
                })

    if results['missing']:
        results['status'] = 'missing'

    return results


def check_index_health(collection_name: str) -> dict:
    """
    Check index health and usage statistics.

    Args:
        collection_name: Name of the collection

    Returns:
        Health statistics
    """
    db = get_db()

    if collection_name not in db.list_collection_names():
        return {'collection': collection_name, 'status': 'error', 'message': 'Collection does not exist'}

    collection = db[collection_name]

    # Get collection statistics
    try:
        stats = db.command('collstats', collection_name)
    except Exception as e:
        return {'collection': collection_name, 'status': 'error', 'error': str(e)}

    return {
        'collection': collection_name,
        'status': 'ok',
        'document_count': stats.get('count', 0),
        'index_count': stats.get('nindexes', 0),
        'total_index_size': stats.get('totalIndexSize', 0),
        'total_index_size_human': format_bytes(stats.get('totalIndexSize', 0))
    }


def format_bytes(size_bytes: int) -> str:
    """Format bytes to human readable string."""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.2f} TB"


def print_validation_results(results: list):
    """Print validation results in a readable format."""
    has_errors = False

    for result in results:
        print(f"\n{'=' * 60}")
        print(f"Collection: {result['collection']}")
        print(f"{'=' * 60}")

        if result['status'] == 'error':
            print(f"ERROR: {result.get('message', 'Unknown error')}")
            has_errors = True
            continue

        if result['status'] == 'missing':
            print("STATUS: Missing indexes")
            has_errors = True
        elif result['status'] == 'ok':
            print("STATUS: OK")

        # Valid indexes
        if result.get('valid'):
            print("\nValid indexes:")
            for idx in result['valid']:
                print(f"  - {idx['description']}")
                print(f"    Keys: {idx['keys']}")

        # Missing indexes
        if result.get('missing'):
            print("\nMISSING indexes:")
            for idx in result['missing']:
                print(f"  - {idx['description']}")
                print(f"    Keys: {idx['keys']}")

        # Created indexes
        if result.get('created', 0) > 0:
            print(f"\nCreated {result['created']} missing index(es)")

        # Extra indexes
        if result.get('extra'):
            print("\nExtra indexes (consider removing):")
            for idx in result['extra']:
                print(f"  - {idx['name']}")
                print(f"    Keys: {idx['keys']}")

        # Health info
        health = check_index_health(result['collection'])
        if health['status'] == 'ok':
            print(f"\nHealth:")
            print(f"  Documents: {health['document_count']}")
            print(f"  Indexes: {health['index_count']}")
            print(f"  Total size: {health['total_index_size_human']}")


def main():
    parser = argparse.ArgumentParser(
        description='Validate MongoDB indexes',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Validate all collection indexes
  python backend/scripts/validate_indexes.py

  # Validate and create missing indexes
  python backend/scripts/validate_indexes.py --fix

  # Validate specific collection
  python backend/scripts/validate_indexes.py --collection code_reviews
        """
    )

    parser.add_argument('--fix', action='store_true',
                      help='Create missing indexes')
    parser.add_argument('--collection', type=str, metavar='COLLECTION',
                      help='Validate specific collection only')

    args = parser.parse_args()

    # Determine which collections to validate
    if args.collection:
        collections_to_check = [args.collection]
    else:
        # Get all collections
        db = get_db()
        collections_to_check = [name for name in db.list_collection_names()
                             if not name.startswith('system.')]

    # Validate indexes
    results = []
    for collection_name in collections_to_check:
        result = validate_collection_indexes(collection_name, fix=args.fix)
        results.append(result)

    # Print results
    print_validation_results(results)

    # Exit with error if any issues found
    has_issues = any(r['status'] in ['error', 'missing'] for r in results)
    if has_issues and not args.fix:
        print("\n\nIssues found. Run with --fix to create missing indexes.")
        sys.exit(1)
    elif has_issues and args.fix:
        print("\n\nSome issues could not be fixed. Please review errors above.")
        sys.exit(1)


if __name__ == '__main__':
    main()
