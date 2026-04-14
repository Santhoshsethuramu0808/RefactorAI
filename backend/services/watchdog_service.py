"""
Watchdog Service for Stuck Review Monitoring (flow.md v1.3.0 specification)

Monitors background workers and fails reviews that have exceeded their timeout.
Prevents reviews from being stuck in "processing" state forever.

Cron job runs every 1 minute to check for:
- Reviews with status="processing"
- Reviews where worker_timeout_at < now (UTC)
"""

from datetime import datetime, timezone, timedelta
from bson import ObjectId

from utils.mongodb_utils import (
    get_code_reviews_collection,
    update_code_review_status,
    create_audit_log
)


# Configuration from flow.md
WATCHDOG_CHECK_INTERVAL_MINUTES = 1  # Check every 1 minute
WORKER_TIMEOUT_MINUTES = 2  # 2 minutes before marking as failed


class WatchdogService:
    """Service for monitoring and cleaning up stuck background jobs"""

    def __init__(self):
        self.stuck_reviews_found = 0
        self.reviews_failed = 0

    def check_for_stuck_reviews(self, dry_run=False):
        """
        Check for and handle stuck reviews

        Args:
            dry_run: If True, only report but don't update status

        Returns:
            dict: Summary of watchdog run
        """
        now_utc = datetime.now(timezone.utc)

        # Find reviews that are stuck (processing + timeout passed)
        stuck_reviews = get_code_reviews_collection().find({
            'status': 'processing',
            'worker_timeout_at': {'$lt': now_utc},
            'is_deleted': False
        })

        stuck_list = list(stuck_reviews)
        self.stuck_reviews_found = len(stuck_list)

        results = {
            'checked_at': now_utc.isoformat(),
            'stuck_count': self.stuck_reviews_found,
            'reviews_failed': 0,
            'reviews': []
        }

        for review in stuck_list:
            review_id = str(review['_id'])
            user_id = str(review['user_id'])
            started_at = review.get('worker_started_at')
            timeout_at = review.get('worker_timeout_at')

            review_info = {
                'review_id': review_id,
                'user_id': user_id,
                'started_at': started_at.isoformat() if started_at else None,
                'timeout_at': timeout_at.isoformat() if timeout_at else None,
                'phase': review.get('phase'),
                'action': dry_run and 'Would fail' or 'Failed'
            }

            if not dry_run:
                # Mark review as failed
                error_message = 'Worker timeout - background job did not complete within the expected time'

                update_code_review_status(
                    review_id,
                    'failed',
                    error_message=error_message
                )

                # Log the watchdog action
                try:
                    create_audit_log(
                        admin_id='system',  # System action
                        action='watchdog_timeout',
                        target_id=review_id,
                        target_type='code_review',
                        metadata={
                            'reason': 'worker_timeout',
                            'started_at': started_at.isoformat() if started_at else None,
                            'timeout_at': timeout_at.isoformat() if timeout_at else None,
                            'phase': review.get('phase')
                        }
                    )
                except Exception as e:
                    print(f"Watchdog: Failed to log audit: {e}")

                self.reviews_failed += 1
                results['reviews_failed'] += 1

            results['reviews'].append(review_info)

        return results

    def get_watchdog_stats(self, hours=24):
        """
        Get statistics about watchdog activity

        Args:
            hours: Number of hours to look back

        Returns:
            dict: Watchdog statistics
        """
        since = datetime.now(timezone.utc) - timedelta(hours=hours)

        # Count failed reviews with timeout error
        timeout_failures = get_code_reviews_collection().count_documents({
            'status': 'failed',
            'error_message': 'Worker timeout - background job did not complete within the expected time',
            'updated_at': {'$gte': since}
        })

        # Count currently stuck reviews
        currently_stuck = get_code_reviews_collection().count_documents({
            'status': 'processing',
            'worker_timeout_at': {'$lt': datetime.now(timezone.utc)},
            'is_deleted': False
        })

        return {
            'period_hours': hours,
            'timeout_failures': timeout_failures,
            'currently_stuck': currently_stuck,
            'last_check': self._get_last_watchdog_run()
        }

    def _get_last_watchdog_run(self):
        """Get the timestamp of the last watchdog run from audit logs"""
        try:
            from utils.mongodb_utils import get_audit_logs_collection

            last_run = get_audit_logs_collection().find_one({
                'action_type': 'watchdog_check'
            }, sort=[('timestamp', -1)])

            if last_run:
                return last_run['timestamp'].isoformat()
        except Exception:
            pass

        return None

    def log_watchdog_run(self, results):
        """Log watchdog run to audit logs"""
        try:
            create_audit_log(
                admin_id='system',
                action='watchdog_check',
                metadata={
                    'stuck_count': results['stuck_count'],
                    'reviews_failed': results['reviews_failed']
                }
            )
        except Exception as e:
            print(f"Watchdog: Failed to log run: {e}")


# Singleton instance
watchdog_service = WatchdogService()


def run_watchdog_check(dry_run=False):
    """
    Convenience function to run a single watchdog check

    Args:
        dry_run: If True, only report but don't update status

    Returns:
        dict: Watchdog check results
    """
    results = watchdog_service.check_for_stuck_reviews(dry_run=dry_run)
    if not dry_run:
        watchdog_service.log_watchdog_run(results)
    return results


if __name__ == '__main__':
    # Run watchdog when executed directly
    import sys

    dry_run = '--dry-run' in sys.argv

    print(f"🐕 Watchdog Service - Checking for stuck reviews...")
    if dry_run:
        print("⚠️  DRY RUN MODE - No changes will be made")

    results = run_watchdog_check(dry_run=dry_run)

    print(f"\n📊 Results:")
    print(f"   Stuck reviews found: {results['stuck_count']}")
    print(f"   Reviews failed: {results.get('reviews_failed', 0)}")

    if results['reviews']:
        print(f"\n📋 Details:")
        for review in results['reviews']:
            print(f"   - {review['review_id']}: {review['action']}")

    print(f"\n✅ Watchdog check complete")
