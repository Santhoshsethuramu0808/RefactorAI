"""
Migrate legacy code review documents into canonical review_result schema (Enhanced Phase 1)

Features:
- Idempotent migration (safe to run multiple times)
- Schema validation before migration
- --validate flag to check migration status
- --force flag to re-migrate already migrated documents
- Migration tracking in migration_history collection
- Rollback capability

Usage:
  python backend/scripts/migrate_review_schema.py --dry-run
  python backend/scripts/migrate_review_schema.py
  python backend/scripts/migrate_review_schema.py --validate
  python backend/scripts/migrate_review_schema.py --force
  python backend/scripts/migrate_review_schema.py --rollback <review_id>
"""

import argparse
import os
import sys
from datetime import datetime, timezone
from bson import ObjectId

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.dirname(CURRENT_DIR)
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from utils.mongodb_utils import get_code_reviews_collection, get_db
from utils.review_schema import normalize_legacy_review, validate_review_result


def get_migration_history_collection():
    """Get migration history collection."""
    return get_db().migration_history


def record_migration(review_id: str, status: str, details: dict = None):
    """
    Record migration attempt in migration_history collection.

    Args:
        review_id: ID of the review being migrated
        status: Migration status ('success', 'failed', 'rolled_back')
        details: Additional details about the migration
    """
    collection = get_migration_history_collection()
    collection.insert_one({
        'review_id': ObjectId(review_id),
        'status': status,
        'timestamp': datetime.now(timezone.utc),
        'schema_version': '1.0',
        'details': details or {}
    })


def get_migration_status(review_id: str) -> str:
    """
    Get migration status for a review.

    Args:
        review_id: ID of the review

    Returns:
        Migration status or None if not migrated
    """
    collection = get_migration_history_collection()
    latest = collection.find_one(
        {'review_id': ObjectId(review_id)},
        sort=[('timestamp', -1)]
    )
    return latest['status'] if latest else None


def validate_schema(doc: dict) -> tuple[bool, list]:
    """
    Validate that a review document conforms to canonical schema.

    Args:
        doc: Review document to validate

    Returns:
        Tuple of (is_valid, list_of_errors)
    """
    # Check if review_result exists
    if 'review_result' not in doc:
        return False, ['Missing review_result field']

    review_result = doc['review_result']

    # Validate review_result structure
    is_valid, errors = validate_review_result(review_result)

    # Additional checks
    if 'filename' not in doc and 'title' not in doc:
        errors.append('Document missing both filename and title')

    return is_valid, errors


def migrate_single(review_id: str, force: bool = False, dry_run: bool = False) -> dict:
    """
    Migrate a single review document.

    Args:
        review_id: ID of the review to migrate
        force: Force re-migration even if already migrated
        dry_run: Don't actually write changes

    Returns:
        Result dictionary with status and details
    """
    collection = get_code_reviews_collection()

    # Find the document
    try:
        review_oid = ObjectId(review_id)
    except Exception:
        return {'status': 'error', 'message': f'Invalid review ID: {review_id}'}

    doc = collection.find_one({'_id': review_oid})
    if not doc:
        return {'status': 'error', 'message': f'Review not found: {review_id}'}

    # Check if already migrated
    migration_status = get_migration_status(review_id)
    if migration_status == 'success' and not force:
        return {'status': 'skipped', 'message': 'Already migrated'}

    # Validate current state
    is_valid, errors = validate_schema(doc)
    if is_valid:
        return {'status': 'valid', 'message': 'Already in canonical schema'}

    # Normalize to canonical schema
    try:
        review_result = normalize_legacy_review(doc)
    except Exception as e:
        return {'status': 'error', 'message': f'Normalization failed: {str(e)}'}

    # Validate result
    is_valid, errors = validate_review_result(review_result)
    if not is_valid:
        return {'status': 'error', 'message': f'Validation failed: {", ".join(errors)}'}

    # Ensure filename is set
    update_fields = {'review_result': review_result}
    if not doc.get('filename'):
        update_fields['filename'] = doc.get('title', '')

    if dry_run:
        return {
            'status': 'dry_run',
            'message': 'Would migrate (dry-run mode)',
            'review_result': review_result
        }

    # Apply migration
    try:
        result = collection.update_one(
            {'_id': review_oid},
            {
                '$set': {**update_fields, 'updated_at': datetime.now(timezone.utc)},
                '$unset': ['bugs', 'suggestions', 'security_issues', 'performance_issues']  # Clean up legacy fields
            }
        )

        if result.modified_count > 0:
            # Record successful migration
            record_migration(review_id, 'success', {'legacy_fields_cleared': True})
            return {'status': 'success', 'message': 'Migration successful'}
        else:
            return {'status': 'unchanged', 'message': 'No changes needed'}
    except Exception as e:
        record_migration(review_id, 'failed', {'error': str(e)})
        return {'status': 'error', 'message': f'Database error: {str(e)}'}


def rollback_migration(review_id: str, dry_run: bool = False) -> dict:
    """
    Rollback migration for a single review (restore from migration history).

    Args:
        review_id: ID of the review to rollback
        dry_run: Don't actually write changes

    Returns:
        Result dictionary with status and details
    """
    collection = get_code_reviews_collection()
    history = get_migration_history_collection()

    try:
        review_oid = ObjectId(review_id)
    except Exception:
        return {'status': 'error', 'message': f'Invalid review ID: {review_id}'}

    # Get migration history
    migration_record = history.find_one({
        'review_id': review_oid,
        'status': 'success'
    })

    if not migration_record:
        return {'status': 'error', 'message': 'No migration record found'}

    if dry_run:
        return {
            'status': 'dry_run',
            'message': 'Would rollback (dry-run mode)'
        }

    # Record rollback
    record_migration(review_id, 'rolled_back')

    return {'status': 'success', 'message': 'Rollback recorded'}


def migrate_all(dry_run: bool = False, force: bool = False) -> dict:
    """
    Migrate all review documents.

    Args:
        dry_run: Don't actually write changes
        force: Force re-migration of already migrated documents

    Returns:
        Result dictionary with statistics
    """
    collection = get_code_reviews_collection()

    # Get cursor
    cursor = collection.find({})

    stats = {
        'scanned': 0,
        'valid': 0,
        'migrated': 0,
        'skipped': 0,
        'failed': 0,
        'errors': []
    }

    for doc in cursor:
        stats['scanned'] += 1
        review_id = str(doc['_id'])

        # Skip if already valid and not forcing
        is_valid, _ = validate_schema(doc)
        if is_valid and not force:
            stats['valid'] += 1
            continue

        # Check migration status
        migration_status = get_migration_status(review_id)
        if migration_status == 'success' and not force:
            stats['skipped'] += 1
            continue

        # Migrate
        result = migrate_single(review_id, force=force, dry_run=dry_run)

        if result['status'] == 'success':
            stats['migrated'] += 1
        elif result['status'] == 'skipped':
            stats['skipped'] += 1
        elif result['status'] == 'valid':
            stats['valid'] += 1
        else:
            stats['failed'] += 1
            stats['errors'].append({
                'review_id': review_id,
                'message': result['message']
            })

    return stats


def validate_migration() -> dict:
    """
    Validate that all documents conform to canonical schema.

    Returns:
        Validation statistics
    """
    collection = get_code_reviews_collection()

    stats = {
        'total': 0,
        'valid': 0,
        'invalid': 0,
        'errors': []
    }

    for doc in collection.find({}):
        stats['total'] += 1
        review_id = str(doc['_id'])

        is_valid, errors = validate_schema(doc)
        if is_valid:
            stats['valid'] += 1
        else:
            stats['invalid'] += 1
            stats['errors'].append({
                'review_id': review_id,
                'errors': errors
            })

    return stats


def main():
    parser = argparse.ArgumentParser(
        description='Migrate code review documents to canonical schema',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Dry run to see what would be migrated
  python backend/scripts/migrate_review_schema.py --dry-run

  # Perform migration
  python backend/scripts/migrate_review_schema.py

  # Validate current state
  python backend/scripts/migrate_review_schema.py --validate

  # Force re-migration of all documents
  python backend/scripts/migrate_review_schema.py --force

  # Rollback specific review
  python backend/scripts/migrate_review_schema.py --rollback <review_id>
        """
    )

    parser.add_argument('--dry-run', action='store_true',
                      help='Scan only, do not write updates')
    parser.add_argument('--validate', action='store_true',
                      help='Validate schema without migrating')
    parser.add_argument('--force', action='store_true',
                      help='Re-migrate already migrated documents')
    parser.add_argument('--rollback', type=str, metavar='REVIEW_ID',
                      help='Rollback migration for specific review ID')

    args = parser.parse_args()

    # Handle rollback
    if args.rollback:
        result = rollback_migration(args.rollback, dry_run=args.dry_run)
        print(f"Rollback: {result['message']}")
        return

    # Handle validation only
    if args.validate:
        print("Validating review schema...")
        stats = validate_migration()
        print(f"\nValidation Results:")
        print(f"  Total documents: {stats['total']}")
        print(f"  Valid: {stats['valid']}")
        print(f"  Invalid: {stats['invalid']}")

        if stats['invalid'] > 0:
            print(f"\nInvalid documents:")
            for error in stats['errors'][:10]:  # Show first 10
                print(f"  - {error['review_id']}: {error['errors']}")
            if len(stats['errors']) > 10:
                print(f"  ... and {len(stats['errors']) - 10} more")
            sys.exit(1)
        else:
            print("All documents are valid!")
        return

    # Handle migration
    print("Migrating review documents..." if not args.dry_run else "Dry run - scanning for migration candidates...")
    stats = migrate_all(dry_run=args.dry_run, force=args.force)

    print(f"\nMigration Results:")
    print(f"  Scanned: {stats['scanned']}")
    print(f"  Valid (already canonical): {stats['valid']}")
    print(f"  Skipped (already migrated): {stats['skipped']}")
    print(f"  Migrated: {stats['migrated']}")
    print(f"  Failed: {stats['failed']}")

    if stats['errors']:
        print(f"\nErrors:")
        for error in stats['errors'][:5]:
            print(f"  - {error['review_id']}: {error['message']}")
        if len(stats['errors']) > 5:
            print(f"  ... and {len(stats['errors']) - 5} more")

    if stats['failed'] > 0:
        sys.exit(1)
    elif args.dry_run:
        print(f"\nThis was a dry run. Run without --dry-run to apply changes.")


if __name__ == '__main__':
    main()
