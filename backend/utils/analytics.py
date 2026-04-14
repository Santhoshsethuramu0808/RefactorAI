"""
Analytics Utilities - Admin dashboard aggregations
As per flow.md Phase 7 specification
"""
from datetime import datetime, timedelta, timezone
from bson import ObjectId
from collections import defaultdict

from utils.mongodb_utils import (
    get_users_collection,
    get_code_reviews_collection,
    get_subscriptions_collection,
    get_bug_reports_collection,
    get_audit_logs_collection,
    get_invoices_collection
)


def get_system_analytics():
    """
    Get aggregated system analytics for admin dashboard
    Returns ONLY aggregated numbers - no personal user data

    Returns:
        dict: Aggregated analytics metrics
    """
    users = get_users_collection()
    reviews = get_code_reviews_collection()
    subscriptions = get_subscriptions_collection()
    bugs = get_bug_reports_collection()
    invoices = get_invoices_collection()

    # Get current time in UTC
    now = datetime.now(timezone.utc)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_start = today_start - timedelta(days=7)
    month_start = today_start.replace(day=1)

    analytics = {}

    # User metrics (aggregated only)
    analytics['users'] = {
        'total': users.count_documents({'is_active': True}),
        'new_today': users.count_documents({
            'is_active': True,
            'created_at': {'$gte': today_start}
        }),
        'new_this_week': users.count_documents({
            'is_active': True,
            'created_at': {'$gte': week_start}
        }),
        'new_this_month': users.count_documents({
            'is_active': True,
            'created_at': {'$gte': month_start}
        }),
        'by_role': _count_by_field(users, 'role', {'is_active': True}),
        'by_subscription_tier': _count_by_field(users, 'subscription_tier', {'is_active': True})
    }

    # Review metrics
    analytics['reviews'] = {
        'total': reviews.count_documents({}),
        'completed': reviews.count_documents({'status': 'completed'}),
        'processing': reviews.count_documents({'status': 'processing'}),
        'failed': reviews.count_documents({'status': 'failed'}),
        'today': reviews.count_documents({
            'created_at': {'$gte': today_start}
        }),
        'this_week': reviews.count_documents({
            'created_at': {'$gte': week_start}
        }),
        'this_month': reviews.count_documents({
            'created_at': {'$gte': month_start}
        }),
        'by_language': _count_by_field(reviews, 'language', {}),
        'by_review_type': _count_by_field(reviews, 'review_type', {}),
        'average_completion_time': _get_avg_completion_time(reviews)
    }

    # Subscription metrics
    analytics['subscriptions'] = {
        'active': subscriptions.count_documents({'status': 'active'}),
        'by_plan': _count_by_field(subscriptions, 'plan_name', {}),
        'monthly_revenue': _get_monthly_revenue(invoices, month_start),
        'annual_revenue_projection': _get_annual_revenue_projection(invoices)
    }

    # Bug report metrics
    analytics['bugs'] = {
        'total': bugs.count_documents({}),
        'open': bugs.count_documents({'status': 'open'}),
        'in_progress': bugs.count_documents({'status': 'in_progress'}),
        'resolved': bugs.count_documents({'status': 'resolved'}),
        'by_severity': _count_by_field(bugs, 'severity', {}),
        'avg_resolution_time': _get_avg_bug_resolution_time(bugs)
    }

    # Revenue metrics (aggregated only)
    analytics['revenue'] = {
        'total_collected': _sum_field(invoices, 'total', {'status': 'paid'}),
        'pending': _sum_field(invoices, 'total', {'status': 'pending'}),
        'this_month': _sum_field(invoices, 'total', {
            'status': 'paid',
            'created_at': {'$gte': month_start}
        }),
        'by_plan': _get_revenue_by_plan(invoices, subscriptions)
    }

    # System health
    analytics['system'] = {
        'active_users_last_24h': _get_active_users_count(users),
        'reviews_last_24h': reviews.count_documents({
            'created_at': {'$gte': now - timedelta(hours=24)}
        }),
        'avg_response_time_ms': _get_avg_response_time(),
        'error_rate': _get_error_rate()
    }

    # Growth trends (last 30 days)
    analytics['trends'] = {
        'user_growth': _get_daily_trend(users, 'created_at', 30),
        'review_growth': _get_daily_trend(reviews, 'created_at', 30),
        'revenue_growth': _get_daily_revenue_trend(invoices, 30)
    }

    return analytics


def _count_by_field(collection, field, query_filter=None):
    """Count documents grouped by a field"""
    if query_filter is None:
        query_filter = {}

    pipeline = [
        {'$match': query_filter},
        {'$group': {'_id': f'${field}', 'count': {'$sum': 1}}},
        {'$sort': {'count': -1}}
    ]

    results = list(collection.aggregate(pipeline))
    return {str(r['_id']) if r['_id'] else 'null': r['count'] for r in results}


def _sum_field(collection, field, query_filter=None):
    """Sum a field across documents"""
    if query_filter is None:
        query_filter = {}

    pipeline = [
        {'$match': query_filter},
        {'$group': {'_id': None, 'total': {'$sum': f'${field}'}}}
    ]

    results = list(collection.aggregate(pipeline))
    return results[0]['total'] if results else 0


def _get_avg_completion_time(reviews_collection):
    """Get average completion time for reviews in minutes"""
    pipeline = [
        {'$match': {
            'status': 'completed',
            'started_at': {'$exists': True},
            'completed_at': {'$exists': True}
        }},
        {'$project': {
            'duration_minutes': {
                '$divide': [
                    {'$subtract': ['$completed_at', '$started_at']},
                    60000  # Convert ms to minutes
                ]
            }
        }},
        {'$group': {'_id': None, 'avg_minutes': {'$avg': '$duration_minutes'}}}
    ]

    results = list(reviews_collection.aggregate(pipeline))
    return round(results[0]['avg_minutes'], 2) if results else 0


def _get_monthly_revenue(invoices_collection, month_start):
    """Get revenue for current month"""
    return _sum_field(invoices_collection, 'total', {
        'status': 'paid',
        'created_at': {'$gte': month_start}
    })


def _get_annual_revenue_projection(invoices_collection):
    """Get annual revenue projection based on last 3 months"""
    now = datetime.now(timezone.utc)
    three_months_ago = (now.replace(day=1) - timedelta(days=90)).replace(day=1)

    # Get average monthly revenue from last 3 months
    monthly_revenues = []
    for i in range(3):
        month_start = (now - timedelta(days=i*30)).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        month_end = (month_start + timedelta(days=32)).replace(day=1) - timedelta(microseconds=1)

        revenue = _sum_field(invoices_collection, 'total', {
            'status': 'paid',
            'created_at': {'$gte': month_start, '$lte': month_end}
        })
        monthly_revenues.append(revenue)

    avg_monthly = sum(monthly_revenues) / len(monthly_revenues) if monthly_revenues else 0
    return round(avg_monthly * 12, 2)


def _get_revenue_by_plan(invoices_collection, subscriptions_collection):
    """Get revenue breakdown by subscription plan"""
    pipeline = [
        {'$match': {'status': 'paid'}},
        {'$lookup': {
            'from': 'subscriptions',
            'localField': 'subscription_id',
            'foreignField': '_id',
            'as': 'subscription'
        }},
        {'$unwind': {'path': '$subscription', 'preserveNullAndEmptyArrays': True}},
        {'$group': {
            '_id': '$subscription.plan_name',
            'revenue': {'$sum': '$total'},
            'count': {'$sum': 1}
        }}
    ]

    results = list(invoices_collection.aggregate(pipeline))
    return {
        r['_id'] if r['_id'] else 'unknown': {
            'revenue': r['revenue'],
            'count': r['count']
        } for r in results
    }


def _get_avg_bug_resolution_time(bugs_collection):
    """Get average bug resolution time in hours"""
    pipeline = [
        {'$match': {
            'status': 'resolved',
            'created_at': {'$exists': True},
            'updated_at': {'$exists': True}
        }},
        {'$project': {
            'duration_hours': {
                '$divide': [
                    {'$subtract': ['$updated_at', '$created_at']},
                    3600000  # Convert ms to hours
                ]
            }
        }},
        {'$group': {'_id': None, 'avg_hours': {'$avg': '$duration_hours'}}}
    ]

    results = list(bugs_collection.aggregate(pipeline))
    return round(results[0]['avg_hours'], 2) if results else 0


def _get_active_users_count(users_collection, hours=24):
    """Get count of users active in last N hours"""
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
    return users_collection.count_documents({
        'last_login_at': {'$gte': cutoff}
    })


def _get_avg_response_time():
    """Get average API response time (placeholder - would need logging)"""
    # This would typically come from a performance monitoring system
    # For now, return a reasonable default
    return 150  # milliseconds


def _get_error_rate():
    """Get system error rate (placeholder - would need logging)"""
    # This would typically come from a logging/monitoring system
    # For now, return a reasonable default
    return 0.02  # 2% error rate


def _get_daily_trend(collection, date_field, days=30):
    """Get daily count trend for a collection"""
    now = datetime.now(timezone.utc)
    trends = []

    for i in range(days):
        day_start = (now - timedelta(days=i)).replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)

        count = collection.count_documents({
            date_field: {'$gte': day_start, '$lt': day_end}
        })

        trends.append({
            'date': day_start.strftime('%Y-%m-%d'),
            'count': count
        })

    return list(reversed(trends))


def _get_daily_revenue_trend(invoices_collection, days=30):
    """Get daily revenue trend"""
    now = datetime.now(timezone.utc)
    trends = []

    for i in range(days):
        day_start = (now - timedelta(days=i)).replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)

        revenue = _sum_field(invoices_collection, 'total', {
            'status': 'paid',
            'created_at': {'$gte': day_start, '$lt': day_end}
        })

        trends.append({
            'date': day_start.strftime('%Y-%m-%d'),
            'revenue': revenue
        })

    return list(reversed(trends))


def get_user_analytics(user_id):
    """
    Get analytics for a specific user (admin view)
    Returns aggregated stats for a single user

    Args:
        user_id: The user's ID

    Returns:
        dict: User analytics
    """
    from utils.mongodb_utils import get_code_reviews_collection, get_bug_reports_collection

    user_id_obj = ObjectId(user_id) if isinstance(user_id, str) else user_id

    reviews = get_code_reviews_collection()
    bugs = get_bug_reports_collection()

    user_reviews = list(reviews.find({'user_id': user_id_obj}))
    user_bugs = list(bugs.find({'user_id': user_id_obj}))

    return {
        'total_reviews': len(user_reviews),
        'completed_reviews': len([r for r in user_reviews if r.get('status') == 'completed']),
        'total_bugs_reported': len(user_bugs),
        'resolved_bugs': len([b for b in user_bugs if b.get('status') == 'resolved']),
        'languages_used': _count_list_values([r.get('language') for r in user_reviews]),
        'review_types_used': _count_list_values([r.get('review_type') for r in user_reviews])
    }


def _count_list_values(values):
    """Count occurrences in a list"""
    counts = defaultdict(int)
    for v in values:
        if v:
            counts[v] += 1
    return dict(counts)


def get_subscription_analytics():
    """
    Get detailed subscription analytics

    Returns:
        dict: Subscription analytics
    """
    subscriptions = get_subscriptions_collection()
    users = get_users_collection()

    pipeline = [
        {'$match': {'status': 'active'}},
        {'$group': {
            '_id': '$plan_name',
            'count': {'$sum': 1},
            'total_revenue': {'$sum': '$price'}
        }}
    ]

    results = list(subscriptions.aggregate(pipeline))

    # Get users by subscription tier
    tier_counts = _count_by_field(users, 'subscription_tier', {'is_active': True})

    return {
        'active_subscriptions': {
            r['_id']: {
                'count': r['count'],
                'revenue': r['total_revenue']
            } for r in results
        },
        'users_by_tier': tier_counts,
        'total_subscribers': sum(tier_counts.values()),
        'free_tier_users': tier_counts.get('free', 0),
        'paid_tier_users': tier_counts.get('pro', 0) + tier_counts.get('premium', 0)
    }
