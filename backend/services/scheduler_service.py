"""
Scheduled Reviews Executor

Runs a background thread that polls every 60 seconds for active schedules
whose next_run_at has passed, fires off a review worker for each one, and
advances the schedule's next_run_at.

No external dependencies beyond what is already in requirements.txt —
uses Python's built-in threading + time instead of APScheduler so that
the project stays dependency-light.
"""

import logging
import threading
import time
from datetime import datetime, timedelta, timezone

from bson import ObjectId

logger = logging.getLogger("refactorai.scheduler")

# How often (in seconds) the scheduler wakes up to check for due schedules
POLL_INTERVAL = 60


def _compute_next_run(frequency: str, from_dt: datetime) -> datetime:
    if frequency == "weekly":
        return from_dt + timedelta(days=7)
    if frequency == "monthly":
        return from_dt + timedelta(days=30)
    return from_dt + timedelta(days=1)  # daily (default)


def _send_weekly_digests():
    """
    Send weekly digest in-app notifications to users who haven't received one in the past 6 days.
    Called from the scheduler loop every 60 s; does nothing for most users most of the time.
    """
    try:
        from utils.mongodb_utils import get_users_collection, get_code_reviews_collection
        from utils.notifications import store_user_notification

        now = datetime.now(timezone.utc)
        cutoff = now - timedelta(days=6)
        week_ago = now - timedelta(days=7)

        users_col = get_users_collection()
        reviews_col = get_code_reviews_collection()

        # Find users whose last digest was sent more than 6 days ago (or never)
        users = list(users_col.find({
            '$or': [
                {'last_digest_sent_at': {'$lt': cutoff}},
                {'last_digest_sent_at': {'$exists': False}},
            ],
        }, {'_id': 1, 'first_name': 1}))

        if not users:
            return

        for user in users:
            uid = user['_id']
            name = user.get('first_name') or 'there'

            # Aggregate last 7 days of completed reviews
            pipeline = [
                {'$match': {
                    'user_id': uid,
                    'status': 'completed',
                    'created_at': {'$gte': week_ago},
                }},
                {'$group': {
                    '_id': None,
                    'count': {'$sum': 1},
                    'avg_score': {'$avg': '$results.scorecard.overall_score'},
                    'top_language': {'$first': '$language'},
                }},
            ]
            stats = list(reviews_col.aggregate(pipeline))
            count = stats[0]['count'] if stats else 0
            avg = round(stats[0].get('avg_score') or 0) if stats else 0
            top_lang = (stats[0].get('top_language') or 'N/A').upper() if stats else 'N/A'

            if count > 0:
                message = f"This week: {count} review{'s' if count != 1 else ''}, avg score {avg}/100, top language {top_lang}. Great work!"
            else:
                message = "You haven't run any reviews this week. Head to the editor to submit your first one!"

            try:
                store_user_notification(
                    user_id=str(uid),
                    title=f"Weekly Digest — {now.strftime('%b %d')}",
                    message=message,
                    notification_type="weekly_digest",
                )
            except Exception:
                pass

            # Update last_digest_sent_at regardless of notification success
            users_col.update_one({'_id': uid}, {'$set': {'last_digest_sent_at': now}})

    except Exception as exc:
        logger.error(f"[scheduler] weekly digest error: {exc}")


def _run_due_schedules():
    """
    Find all active schedules that are due and fire a review worker for each.
    Called from the background scheduler thread.
    """
    try:
        from utils.mongodb_utils import get_schedules_collection, create_code_review_document
        from services.review_worker_service import start_review_worker

        now = datetime.now(timezone.utc)
        col = get_schedules_collection()

        due = list(col.find({
            "is_active": True,
            "next_run_at": {"$lte": now}
        }))

        if not due:
            return

        logger.info(f"[scheduler] {len(due)} schedule(s) due — firing reviews")

        for schedule in due:
            schedule_id = schedule["_id"]
            user_id = str(schedule["user_id"])

            try:
                review_doc = create_code_review_document(user_id, {
                    "title": schedule["name"],
                    "filename": f"{schedule['name'].replace(' ', '_').lower()}.{schedule['language'][:3]}",
                    "code": schedule["code"],
                    "language": schedule["language"],
                    "review_type": schedule["review_type"],
                })
                review_id = str(review_doc["_id"])
                start_review_worker(review_id)

                next_run = _compute_next_run(schedule.get("frequency", "daily"), now)
                col.update_one(
                    {"_id": schedule_id},
                    {
                        "$set": {
                            "last_run_at": now,
                            "last_review_id": review_id,
                            "next_run_at": next_run,
                            "updated_at": now,
                        },
                        "$inc": {"run_count": 1},
                    },
                )

                # Fire an in-app notification so the user knows the review ran
                try:
                    from utils.notifications import store_user_notification
                    store_user_notification(
                        user_id=user_id,
                        title="Scheduled Review Started",
                        message=f"Scheduled review '{schedule['name']}' has been triggered automatically.",
                        notification_type="scheduled_review",
                        related_id=review_id,
                    )
                except Exception:
                    pass

                logger.info(
                    f"[scheduler] schedule={schedule_id} → review={review_id} (next: {next_run.isoformat()})"
                )

            except Exception as exc:
                logger.error(f"[scheduler] Failed to run schedule {schedule_id}: {exc}")

    except Exception as exc:
        logger.error(f"[scheduler] Unexpected error in _run_due_schedules: {exc}")


class SchedulerService:
    """
    Lightweight background scheduler using a daemon thread.
    Call start() once after the Flask app initialises.
    """

    def __init__(self):
        self._thread: threading.Thread | None = None
        self._stop_event = threading.Event()

    def start(self):
        if self._thread and self._thread.is_alive():
            logger.debug("[scheduler] Already running, skipping start()")
            return

        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._loop,
            name="refactorai-scheduler",
            daemon=True,
        )
        self._thread.start()
        logger.info(f"[scheduler] Started (poll interval: {POLL_INTERVAL}s)")

    def stop(self):
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=5)
        logger.info("[scheduler] Stopped")

    def _loop(self):
        # Track iteration count to throttle weekly digest (runs once every ~100 ticks = ~100 min)
        tick = 0
        while not self._stop_event.is_set():
            _run_due_schedules()
            tick += 1
            if tick % 100 == 0:
                _send_weekly_digests()
            self._stop_event.wait(POLL_INTERVAL)


# Singleton — imported by app.py
scheduler_service = SchedulerService()
