"""
Utility functions for MongoDB connection and operations
"""
from pymongo import MongoClient
from datetime import datetime, timedelta, timezone
import os
from bson import ObjectId
from werkzeug.security import generate_password_hash, check_password_hash
import json

# Re-export timezone utilities for convenience
from utils.timezone_utils import get_current_ist_time

# MongoDB connection setup - Use lazy loading to read env vars at runtime
# IMPORTANT: Read environment variables each time to ensure they're loaded
# This prevents issues when module is imported before dotenv is loaded

# Create a global client instance but don't connect immediately
# This is important for serverless environments like Vercel
_client = None
db = None

def get_db():
    """Get database instance, creating connection if needed"""
    global _client, db
    if _client is None:
        MONGODB_URI = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/')
        DB_NAME = os.getenv('MONGODB_DB_NAME', 'ai_code_reviewer')

        connect_opts = dict(
            serverSelectionTimeoutMS=int(os.getenv('MONGODB_SERVER_SELECTION_TIMEOUT_MS', 10000)),
            connectTimeoutMS=int(os.getenv('MONGODB_CONNECT_TIMEOUT_MS', 10000)),
            socketTimeoutMS=int(os.getenv('MONGODB_SOCKET_TIMEOUT_MS', 30000)),
            maxPoolSize=int(os.getenv('MONGODB_MAX_POOL_SIZE', 50)),
            # minPoolSize=0: do NOT maintain persistent connections proactively.
            # A non-zero minPoolSize causes the PyMongo background task to
            # continuously re-authenticate idle sockets against Atlas, producing
            # NetworkTimeout errors in the logs whenever the network is slow.
            # Connections are created on-demand and returned to the pool after use.
            minPoolSize=0,
            maxIdleTimeMS=int(os.getenv('MONGODB_MAX_IDLE_TIME_MS', 30000)),
            heartbeatFrequencyMS=int(os.getenv('MONGODB_HEARTBEAT_FREQUENCY_MS', 60000)),
            retryWrites=True,
            retryReads=True,
        )

        # For mongodb+srv:// (Atlas), force dnspython resolution using system resolver
        # as a workaround for DNS timeout issues on some networks.
        if MONGODB_URI.startswith('mongodb+srv://'):
            try:
                import dns.resolver
                # Use Google public DNS as fallback when system DNS fails
                dns.resolver.default_resolver = dns.resolver.Resolver(configure=False)
                dns.resolver.default_resolver.nameservers = ['8.8.8.8', '8.8.4.4', '1.1.1.1']
            except Exception:
                pass  # dnspython not available or already configured

        try:
            _client = MongoClient(MONGODB_URI, **connect_opts)
            # Trigger a cheap command to verify connectivity at startup
            _client.admin.command('ping')
            db = _client[DB_NAME]
        except Exception as conn_err:
            import logging as _log
            _log.getLogger('refactorai.mongo').error(
                'MongoDB connection failed (%s). Retrying with localhost fallback.', conn_err
            )
            # Fallback to local MongoDB for development
            fallback_uri = 'mongodb://localhost:27017/'
            _client = MongoClient(fallback_uri, **connect_opts)
            db = _client[DB_NAME]

    return db

# Collections - using lazy loading to avoid immediate connection
def get_users_collection():
    return get_db().users

def get_admins_collection():
    return get_db().admins

def get_projects_collection():
    return get_db().projects

def get_code_submissions_collection():
    return get_db().code_submissions

def get_reviews_collection():
    return get_db().reviews

def get_teams_collection():
    return get_db().teams

def get_team_members_collection():
    return get_db().team_members

def get_team_projects_collection():
    return get_db().team_projects

def get_github_repos_collection():
    return get_db().github_repos

def get_github_integrations_collection():
    return get_db().github_integrations

def get_code_reviews_collection():
    return get_db().code_reviews

def get_logs_collection():
    return get_db().logs

def get_tickets_collection():
    return get_db().tickets

def get_notifications_collection():
    return get_db().notifications

def get_ai_generations_collection():
    return get_db().ai_generations

def get_ai_github_pushes_collection():
    return get_db().ai_github_pushes

# New collections for flow.md implementation
def get_oauth_states_collection():
    return get_db().oauth_states

def get_subscriptions_collection():
    return get_db().subscriptions

def get_invoices_collection():
    return get_db().invoices

def get_bug_reports_collection():
    return get_db().bug_reports

def get_audit_logs_collection():
    return get_db().audit_logs

def get_usage_logs_collection():
    return get_db().usage_logs

# ============================================
# UI GENERATOR COLLECTIONS (Stitch-inspired features)
# ============================================
def get_ui_generations_collection():
    return get_db().ui_generations

def get_ui_components_collection():
    return get_db().ui_components

def get_color_palettes_collection():
    return get_db().color_palettes

def get_component_libraries_collection():
    return get_db().component_libraries

def get_custom_rules_collection():
    return get_db().custom_rules

def get_schedules_collection():
    return get_db().schedules

def get_review_comments_collection():
    return get_db().review_comments

def get_pr_assignment_rules_collection():
    return get_db().pr_assignment_rules

def get_api_keys_collection():
    return get_db().api_keys

def get_team_invites_collection():
    return get_db().team_invites

# Assign collections using lazy loading
users_collection = get_users_collection
admins_collection = get_admins_collection
projects_collection = get_projects_collection
code_submissions_collection = get_code_submissions_collection
reviews_collection = get_reviews_collection
teams_collection = get_teams_collection
team_members_collection = get_team_members_collection
team_projects_collection = get_team_projects_collection
github_repos_collection = get_github_repos_collection
github_integrations_collection = get_github_integrations_collection
code_reviews_collection = get_code_reviews_collection
logs_collection = get_logs_collection
tickets_collection = get_tickets_collection
notifications_collection = get_notifications_collection

def get_user_by_email(email, user_type='user'):
    """Find a user by email - user_type can be 'user' or 'admin'"""
    if not email or not isinstance(email, str):
        return None
    collection = get_admins_collection() if user_type == 'admin' else get_users_collection()
    user_doc = collection.find_one({'email': email})
    if user_doc:
        return UserDocument(user_doc)
    return None

def get_user_by_id(user_id, user_type='both'):
    """Find a user by ID - user_type can be 'user', 'admin', or 'both'"""
    if not user_id:
        return None

    # Helper to safely convert to ObjectId
    def to_object_id(value):
        try:
            return ObjectId(value) if isinstance(value, str) else value
        except Exception:
            return None

    if user_type == 'both':
        # Try users collection first
        user_doc = get_users_collection().find_one({'_id': to_object_id(user_id)})
        if user_doc:
            return UserDocument(user_doc)

        # If not found in users, try admins collection
        if isinstance(user_id, str):
            user_doc = get_admins_collection().find_one({'_id': ObjectId(user_id)})
        else:
            user_doc = get_admins_collection().find_one({'_id': user_id})
        if user_doc:
            return UserDocument(user_doc)

        return None
    else:
        # Specific collection search
        collection = get_admins_collection() if user_type == 'admin' else get_users_collection()
        if isinstance(user_id, str):
            user_doc = collection.find_one({'_id': ObjectId(user_id)})
        else:
            user_doc = collection.find_one({'_id': user_id})
        if user_doc:
            return UserDocument(user_doc)
        return None

def create_user(user_data):
    """Create a new user document - stores in appropriate collection based on role"""
    # Determine which collection to use based on role
    collection = get_admins_collection() if user_data.get('role') == 'admin' else get_users_collection()

    # Hash the password before storing
    if 'password' in user_data:
        user_data['password_hash'] = generate_password_hash(user_data['password'])
        del user_data['password']

    # Set creation timestamp
    user_data['created_at'] = datetime.now(timezone.utc)

    # Insert the new user and return it
    inserted_id = collection.insert_one(user_data).inserted_id
    user_doc = collection.find_one({'_id': inserted_id})
    return UserDocument(user_doc)

def get_users(filter_query=None, pagination=None, user_type='both'):
    """Get users with optional filtering and pagination - user_type can be 'user', 'admin', or 'both'"""
    if filter_query is None:
        filter_query = {}

    if user_type == 'both':
        # Get users from both collections
        users_list = []

        # Get users from users collection
        users_cursor = get_users_collection().find(filter_query)
        if pagination:
            page, per_page = pagination
            users_cursor = users_cursor.skip((page - 1) * per_page).limit(per_page)

        for doc in users_cursor:
            users_list.append(UserDocument(doc))

        # Get users from admins collection
        admins_cursor = get_admins_collection().find(filter_query)
        if pagination:
            # For admins, we need to adjust pagination if we want to combine results
            # For now, we'll just get all admins and combine
            page, per_page = pagination
            admins_cursor = admins_cursor.skip((page - 1) * per_page).limit(per_page)

        for doc in admins_cursor:
            users_list.append(UserDocument(doc))

        return users_list
    else:
        # Specific collection search
        collection = get_admins_collection() if user_type == 'admin' else get_users_collection()
        cursor = collection.find(filter_query)

        if pagination:
            page, per_page = pagination
            cursor = cursor.skip((page - 1) * per_page).limit(per_page)

        users = []
        for doc in cursor:
            users.append(UserDocument(doc))
        return users

def update_user(user_id, update_data, user_type='user'):
    """Update a user document - user_type can be 'user' or 'admin'"""
    collection = get_admins_collection() if user_type == 'admin' else get_users_collection()
    if isinstance(user_id, str):
        result = collection.update_one({'_id': ObjectId(user_id)}, {'$set': update_data})
    else:
        result = collection.update_one({'_id': user_id}, {'$set': update_data})

    return result.modified_count > 0

def delete_user(user_id, user_type='user'):
    """Delete a user document - user_type can be 'user' or 'admin'"""
    collection = get_admins_collection() if user_type == 'admin' else get_users_collection()
    if isinstance(user_id, str):
        result = collection.delete_one({'_id': ObjectId(user_id)})
    else:
        result = collection.delete_one({'_id': user_id})

    return result.deleted_count > 0


class UserDocument:
    """Wrapper class for user documents from MongoDB"""

    def __init__(self, user_doc):
        self.id = str(user_doc['_id'])
        self.email = user_doc.get('email', '')
        self.password_hash = user_doc.get('password_hash', '')
        self.first_name = user_doc.get('first_name', '')
        self.last_name = user_doc.get('last_name', '')
        self.role = user_doc.get('role', 'user')
        self.is_active = user_doc.get('is_active', True)
        self.created_at = user_doc.get('created_at', datetime.now(timezone.utc))
        self.last_login_at = user_doc.get('last_login_at', None)
        self.updated_at = user_doc.get('updated_at', datetime.now(timezone.utc))

        # Flow.md required fields
        self.subscription_tier = user_doc.get('subscription_tier', 'free')
        self.token_version = user_doc.get('token_version', 0)
        self.oauth_provider = user_doc.get('oauth_provider', None)
        self.provider_user_id = user_doc.get('provider_user_id', None)
        self.profile_picture = user_doc.get('profile_picture', None)
        self.github_access_token = user_doc.get('github_access_token', None)

        # Usage stats (embedded object as per flow.md)
        usage_stats = user_doc.get('usage_stats', {})
        self.usage_stats = {
            'reviews_count': usage_stats.get('reviews_count', 0),
            'reviews_this_month': usage_stats.get('reviews_this_month', 0),
            'code_gen_count': usage_stats.get('code_gen_count', 0),
            'last_reset': usage_stats.get('last_reset', self._get_first_of_month_utc())
        }

        # Preferences and stats
        self.theme = user_doc.get('theme', 'light')
        self.language_preference = user_doc.get('language_preference', 'en')
        self.total_reviews = user_doc.get('total_reviews', 0)
        self.languages_used = user_doc.get('languages_used', [])
        self.improvement_trends = user_doc.get('improvement_trends', {})

        # Additional settings fields
        self.bio = user_doc.get('bio', '')
        self.email_notifications = user_doc.get('email_notifications', True)
        self.push_notifications = user_doc.get('push_notifications', False)
        self.sms_notifications = user_doc.get('sms_notifications', False)
        self.profile_visibility = user_doc.get('profile_visibility', 'public')
        self.two_factor_auth = user_doc.get('two_factor_auth', False)
        self.github_token = user_doc.get('github_token', '')

        # Store the raw document
        self.doc = user_doc

    def _get_first_of_month_utc(self):
        """Get the first day of current month in UTC"""
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc)
        return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    
    def check_password(self, password):
        """Check if the provided password matches the stored hash"""
        return check_password_hash(self.password_hash, password)
    
    def to_dict(self):
        """Convert the user document to a dictionary"""
        return {
            'id': self.id,
            'email': self.email,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'role': self.role,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if hasattr(self.created_at, 'isoformat') else str(self.created_at),
            'updated_at': self.updated_at.isoformat() if hasattr(self.updated_at, 'isoformat') else str(self.updated_at),
            'last_login_at': self.last_login_at.isoformat() if self.last_login_at and hasattr(self.last_login_at, 'isoformat') else None,
            # Flow.md required fields
            'subscription_tier': self.subscription_tier,
            'token_version': self.token_version,
            'oauth_provider': self.oauth_provider,
            'profile_picture': self.profile_picture,
            'usage_stats': self.usage_stats,
            # Existing fields
            'theme': self.theme,
            'language_preference': self.language_preference,
            'total_reviews': self.total_reviews,
            'languages_used': self.languages_used,
            'improvement_trends': self.improvement_trends,
            'bio': self.bio,
            'email_notifications': self.email_notifications,
            'push_notifications': self.push_notifications,
            'sms_notifications': self.sms_notifications,
            'profile_visibility': self.profile_visibility,
            'two_factor_auth': self.two_factor_auth
        }
    
    def update_last_login(self):
        """Update the last login timestamp"""
        update_data = {'last_login_at': datetime.now(timezone.utc)}
        update_user(self.id, update_data)
        self.last_login_at = update_data['last_login_at']


# ============================================
# QUOTA SYSTEM (flow.md v1.3.0 - ATOMIC)
# ============================================

# Subscription tier quotas (monthly)
SUBSCRIPTION_QUOTAS = {
    'free': 10,      # 10 reviews/month
    'pro': 100,      # 100 reviews/month
    'premium': 1000  # 1000 reviews/month
}


def get_quota_for_subscription(subscription_tier):
    """Get the monthly quota for a subscription tier"""
    return SUBSCRIPTION_QUOTAS.get(subscription_tier.lower(), 10)


def check_and_increment_quota_atomic(user_id):
    """
    ATOMIC quota check and increment (flow.md v1.3.0 - prevents race conditions)

    Uses MongoDB's find_one_and_update to atomically:
    1. Check if user's monthly reviews < quota
    2. Increment the counter if quota not exceeded
    3. Reset if new month (UTC)

    Returns:
        dict: {
            'success': bool,
            'reviews_this_month': int,
            'quota': int,
            'subscription_tier': str,
            'reset': bool  # True if quota was reset this call
        }

    CRITICAL: This prevents TOCTOU race conditions from concurrent requests
    """
    from datetime import datetime, timezone

    # Convert string ID to ObjectId if needed
    if isinstance(user_id, str):
        user_id = ObjectId(user_id)

    # Get current UTC time and first of next month
    now_utc = datetime.now(timezone.utc)
    first_of_next_month = (now_utc.replace(day=1) + timedelta(days=32)).replace(day=1)

    # First, get the user's current subscription tier from users or admins collection
    users_coll = get_users_collection()
    admins_coll = get_admins_collection()

    user_doc = users_coll.find_one({'_id': user_id})
    target_coll = users_coll
    if not user_doc:
        user_doc = admins_coll.find_one({'_id': user_id})
        target_coll = admins_coll
    if not user_doc:
        return {'success': False, 'error': 'User not found'}

    subscription_tier = user_doc.get('subscription_tier', 'free')
    quota = get_quota_for_subscription(subscription_tier)

    # Check if we need to reset quota (month-based comparison, NOT 30-day)
    usage_stats = user_doc.get('usage_stats', {})
    last_reset = usage_stats.get('last_reset')

    # Get current month in UTC as string (YYYY-MM)
    current_month_str = now_utc.strftime('%Y-%m')
    last_reset_month_str = last_reset.strftime('%Y-%m') if last_reset else None

    needs_reset = last_reset_month_str != current_month_str

    if needs_reset:
        # Reset quota - set reviews_this_month to 0 and update last_reset to first of this month (UTC)
        first_of_this_month = now_utc.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

        # First, reset the quota (no quota check needed during reset)
        reset_result = target_coll.update_one(
            {'_id': user_id},
            {
                '$set': {
                    'usage_stats.reviews_this_month': 0,
                    'usage_stats.last_reset': first_of_this_month
                }
            }
        )

        # Now increment (with quota check)
        updated_user = target_coll.find_one_and_update(
            {'_id': user_id, 'usage_stats.reviews_this_month': {'$lt': quota}},
            {'$inc': {
                'usage_stats.reviews_this_month': 1,
                'usage_stats.reviews_count': 1
            }},
            return_document=True
        )

        if updated_user:
            return {
                'success': True,
                'reviews_this_month': updated_user.get('usage_stats', {}).get('reviews_this_month', 1),
                'quota': quota,
                'subscription_tier': subscription_tier,
                'reset': True
            }
    else:
        # No reset needed, just atomic check and increment
        updated_user = target_coll.find_one_and_update(
            {'_id': user_id, 'usage_stats.reviews_this_month': {'$lt': quota}},
            {'$inc': {
                'usage_stats.reviews_this_month': 1,
                'usage_stats.reviews_count': 1
            }},
            return_document=True
        )

        if updated_user:
            return {
                'success': True,
                'reviews_this_month': updated_user.get('usage_stats', {}).get('reviews_this_month', 0),
                'quota': quota,
                'subscription_tier': subscription_tier,
                'reset': False
            }

    # If we get here, quota was exceeded
    return {
        'success': False,
        'error': 'Monthly quota exceeded',
        'reviews_this_month': usage_stats.get('reviews_this_month', quota),
        'quota': quota,
        'subscription_tier': subscription_tier,
        'reset': False
    }


def rollback_quota_atomic(user_id):
    """
    Roll back a previously-incremented quota counter after a failed review.

    Uses a $inc of -1 floored at 0 via $max to avoid going negative if the
    document was already reset between the original increment and this rollback.

    Args:
        user_id: str or ObjectId of the user whose quota should be decremented

    Returns:
        bool: True if rollback succeeded, False otherwise
    """
    from datetime import datetime, timezone
    import logging as _logging

    _log = _logging.getLogger("refactorai.quota")

    try:
        if isinstance(user_id, str):
            user_id = ObjectId(user_id)

        for coll in (get_users_collection(), get_admins_collection()):
            # Decrement only when the counter is already >= 1 to prevent going negative
            result = coll.update_one(
                {'_id': user_id, 'usage_stats.reviews_this_month': {'$gte': 1}},
                {
                    '$inc': {
                        'usage_stats.reviews_this_month': -1,
                        'usage_stats.reviews_count': -1
                    }
                }
            )
            if result.matched_count:
                _log.info(f"Quota rolled back for user_id={user_id}")
                return True

        _log.warning(f"Quota rollback: user not found or counter already 0 for user_id={user_id}")
        return False
    except Exception as exc:
        _log.error(f"Quota rollback failed for user_id={user_id}: {exc}")
        return False


def get_user_quota_status(user_id):
    """
    Get user's current quota status without incrementing

    Returns:
        dict: {
            'reviews_this_month': int,
            'quota': int,
            'remaining': int,
            'subscription_tier': str,
            'resets_on': str  # ISO date of next reset
        }
    """
    from datetime import datetime, timezone, timedelta

    if isinstance(user_id, str):
        user_id = ObjectId(user_id)

    user_doc = get_users_collection().find_one({'_id': user_id})
    if not user_doc:
        user_doc = get_admins_collection().find_one({'_id': user_id})
    if not user_doc:
        return None

    subscription_tier = user_doc.get('subscription_tier', 'free')
    quota = get_quota_for_subscription(subscription_tier)

    usage_stats = user_doc.get('usage_stats', {})
    reviews_this_month = usage_stats.get('reviews_this_month', 0)

    # Calculate next reset date (first of next month, UTC)
    now_utc = datetime.now(timezone.utc)
    first_of_next_month = (now_utc.replace(day=1) + timedelta(days=32)).replace(day=1)

    return {
        'reviews_this_month': reviews_this_month,
        'quota': quota,
        'remaining': max(0, quota - reviews_this_month),
        'subscription_tier': subscription_tier,
        'resets_on': first_of_next_month.isoformat()
    }


# ============================================
# BRUTE-FORCE LOGIN PROTECTION
# ============================================

_MAX_FAILED_ATTEMPTS = 5       # lock after this many consecutive failures
_LOCKOUT_MINUTES = 15          # minutes to lock the account


def get_account_lockout(email: str) -> dict:
    """
    Return lock status for an email address.

    Returns:
        dict: {'locked': bool, 'until': datetime|None, 'attempts': int}
    """
    from datetime import datetime, timezone

    email = email.strip().lower()
    user_doc = get_users_collection().find_one({'email': email}, {'failed_login_attempts': 1, 'lockout_until': 1})
    if not user_doc:
        user_doc = get_admins_collection().find_one({'email': email}, {'failed_login_attempts': 1, 'lockout_until': 1})

    if not user_doc:
        return {'locked': False, 'until': None, 'attempts': 0}

    attempts = user_doc.get('failed_login_attempts', 0)
    lockout_until = user_doc.get('lockout_until')

    if lockout_until:
        # normalise to aware datetime
        if lockout_until.tzinfo is None:
            lockout_until = lockout_until.replace(tzinfo=timezone.utc)
        if lockout_until > datetime.now(timezone.utc):
            return {'locked': True, 'until': lockout_until, 'attempts': attempts}

    return {'locked': False, 'until': None, 'attempts': attempts}


def record_failed_login(email: str) -> dict:
    """
    Increment failed-login counter; lock the account when threshold is reached.

    Returns:
        dict: {'attempts': int, 'locked': bool, 'lockout_until': datetime|None}
    """
    from datetime import datetime, timezone, timedelta

    email = email.strip().lower()
    now = datetime.now(timezone.utc)

    # Find which collection owns this email
    coll = get_users_collection()
    user_doc = coll.find_one({'email': email}, {'_id': 1, 'failed_login_attempts': 1})
    if not user_doc:
        coll = get_admins_collection()
        user_doc = coll.find_one({'email': email}, {'_id': 1, 'failed_login_attempts': 1})

    if not user_doc:
        return {'attempts': 0, 'locked': False, 'lockout_until': None}

    new_attempts = user_doc.get('failed_login_attempts', 0) + 1
    update_payload = {'failed_login_attempts': new_attempts}
    lockout_until = None

    if new_attempts >= _MAX_FAILED_ATTEMPTS:
        lockout_until = now + timedelta(minutes=_LOCKOUT_MINUTES)
        update_payload['lockout_until'] = lockout_until

    coll.update_one({'_id': user_doc['_id']}, {'$set': update_payload})

    return {
        'attempts': new_attempts,
        'locked': lockout_until is not None,
        'lockout_until': lockout_until,
    }


def clear_failed_logins(email: str) -> None:
    """Reset the failed-login counter and remove any lockout after a successful login."""
    email = email.strip().lower()
    reset = {'$unset': {'failed_login_attempts': '', 'lockout_until': ''}}
    if not get_users_collection().find_one_and_update({'email': email}, reset):
        get_admins_collection().find_one_and_update({'email': email}, reset)


# ============================================
# AUDIT LOGGING (flow.md v1.3.0)
# ============================================

def create_audit_log(admin_id, action, target_id=None, target_type=None,
                     metadata=None, ip_address=None, user_agent=None):
    """
    Create an audit log entry for admin actions

    Required for compliance: view_user, view_reviews, change_role, view_analytics
    """
    from datetime import datetime, timezone

    log_entry = {
        'admin_id': ObjectId(admin_id) if isinstance(admin_id, str) else admin_id,
        'action_type': action,
        'target_id': ObjectId(target_id) if target_id and isinstance(target_id, str) else target_id,
        'target_type': target_type,
        'metadata': metadata or {},
        'ip_address': ip_address,
        'user_agent': user_agent,
        'timestamp': datetime.now(timezone.utc)
    }

    return get_audit_logs_collection().insert_one(log_entry)


# ============================================
# CODE REVIEW HELPERS (flow.md v1.3.0)
# ============================================

def create_code_review_document(user_id, data):
    """
    Create a code review document with v1.3.0 fields

    Required fields:
        - user_id
        - title
        - code
        - language
        - review_type

    Auto-set fields:
        - status: 'processing'
        - phase: null
        - error_message: null
        - raw_ai_response: null
        - is_deleted: false
        - ai_prompt_version: 'v1.0'
        - model_used: 'qwen-32b'
        - worker_started_at: null
        - worker_timeout_at: null
        - created_at: now (UTC)
        - updated_at: now (UTC)
    """
    from datetime import datetime, timezone

    if isinstance(user_id, str):
        user_id = ObjectId(user_id)

    if 'project_id' in data and data['project_id'] and isinstance(data['project_id'], str):
        data['project_id'] = ObjectId(data['project_id'])

    review_doc = {
        'user_id': user_id,
        'title': data.get('title', ''),
        'filename': data.get('filename', data.get('title', '')),
        'code': data.get('code', ''),
        'language': data.get('language', 'python'),
        'review_type': data.get('review_type', 'basic'),
        'project_id': data.get('project_id'),

        # Status fields
        'status': 'processing',
        'phase': None,  # Current processing phase for SSE tracking
        'error_message': None,  # Error details when status='failed'

        # AI tracking fields
        'ai_prompt_version': 'v1.0',  # Track which prompt version was used
        'model_used': 'llama-3.3-70b-versatile',  # Track which AI model was used
        'raw_ai_response': None,  # Full AI JSON response stored separately

        # Soft delete
        'is_deleted': False,  # Soft delete instead of hard delete

        # Worker monitoring
        'worker_started_at': None,
        'worker_timeout_at': None,

        # Results (to be filled by worker)
        'scorecard': None,
        'bugs': [],
        'security_issues': [],
        'performance_issues': [],
        'suggestions': [],
        # Keep as object to satisfy collection validator; populated by worker later.
        'review_result': {},

        # Timestamps
        'created_at': datetime.now(timezone.utc),
        'updated_at': datetime.now(timezone.utc),
        'completed_at': None
    }

    inserted_id = get_code_reviews_collection().insert_one(review_doc).inserted_id
    return get_code_reviews_collection().find_one({'_id': inserted_id})


def update_code_review_status(review_id, status, phase=None, error_message=None,
                              worker_started_at=None, worker_timeout_at=None,
                              raw_ai_response=None, results=None):
    """
    Update code review status atomically

    Used by background workers and watchdog
    """
    from datetime import datetime, timezone

    if isinstance(review_id, str):
        review_id = ObjectId(review_id)

    update_data = {
        'status': status,
        'updated_at': datetime.now(timezone.utc)
    }
    current_doc = get_code_reviews_collection().find_one({'_id': review_id})

    if phase is not None:
        update_data['phase'] = phase

    if error_message is not None:
        update_data['error_message'] = error_message

    if worker_started_at is not None:
        update_data['worker_started_at'] = worker_started_at

    if worker_timeout_at is not None:
        update_data['worker_timeout_at'] = worker_timeout_at

    if raw_ai_response is not None:
        update_data['raw_ai_response'] = raw_ai_response

    if results:
        update_data.update(results)
        # Predictive analytics: prefer value passed in results, fall back to stored doc value
        predictive_analytics_to_store = (
            results.get('predictive_analytics')
            or (current_doc or {}).get('predictive_analytics')
        )
        # Canonical storage shape for frontend/API contract
        update_data['review_result'] = {
            'summary': 'Review completed',
            'aiSuggestions': [],
            'issues': [],
            'improvedCode': current_doc.get('code') if current_doc else None,
            'test_suggestions': [],
            'overall_score': (results.get('scorecard') or {}).get('overall_score', 0),
            'ai_response': raw_ai_response,
            'review_type': current_doc.get('review_type') if current_doc else None,
            'language': current_doc.get('language') if current_doc else None,
            'scorecard': results.get('scorecard') or {},
            'detailed_explanations': results.get('detailed_explanations') or {},
            'predictive_analytics': predictive_analytics_to_store
        }

        # Map worker suggestions + bugs into aiSuggestions shape expected by frontend.
        ai_suggestions = []
        for suggestion in results.get('suggestions', []):
            ai_suggestions.append({
                'type': suggestion.get('category', 'general'),
                'description': suggestion.get('suggestion', ''),
                'explanation': suggestion.get('example', ''),
                'severity': 'info',
                'line_number': None,
                'suggestedFix': suggestion.get('example', '')
            })
        for bug in results.get('bugs', []):
            ai_suggestions.append({
                'type': 'bug',
                'description': bug.get('description', ''),
                'explanation': bug.get('suggestion', ''),
                'severity': bug.get('severity', 'medium'),
                'line_number': bug.get('line_number'),
                'suggestedFix': bug.get('suggestion', '')
            })

        update_data['review_result']['aiSuggestions'] = ai_suggestions

    if status == 'completed':
        update_data['completed_at'] = datetime.now(timezone.utc)

    result = get_code_reviews_collection().update_one(
        {'_id': review_id},
        {'$set': update_data}
    )

    return result.modified_count > 0


def soft_delete_code_review(review_id):
    """
    Soft delete a code review (sets is_deleted=true)

    This preserves:
    - Audit trail
    - Worker safety (background workers won't error on missing docs)
    - Compliance requirements
    - Recovery capability
    """
    if isinstance(review_id, str):
        review_id = ObjectId(review_id)

    result = get_code_reviews_collection().update_one(
        {'_id': review_id},
        {'$set': {
            'is_deleted': True,
            'updated_at': datetime.now(timezone.utc)
        }}
    )

    return result.modified_count > 0


class MongoCodeReview:
    """Utility class for code review operations on MongoDB"""

    @staticmethod
    def update_status(review_id, status, started_at=None, completed_at=None):
        """Update the status of a code review"""
        from bson import ObjectId
        if isinstance(review_id, str):
            review_id = ObjectId(review_id)

        update_data = {'status': status, 'updated_at': datetime.now(timezone.utc)}
        if started_at:
            update_data['started_at'] = started_at
        if completed_at:
            update_data['completed_at'] = completed_at

        get_code_reviews_collection().update_one(
            {'_id': review_id},
            {'$set': update_data}
        )

    @staticmethod
    def update_with_results(review_id, result, predictive_analytics=None):
        """Update a code review with AI results"""
        from bson import ObjectId
        if isinstance(review_id, str):
            review_id = ObjectId(review_id)

        update_data = {
            'result': result,
            'review_result': result,
            'status': 'completed',
            'completed_at': datetime.now(timezone.utc),
            'updated_at': datetime.now(timezone.utc)
        }
        if predictive_analytics:
            update_data['predictive_analytics'] = predictive_analytics

        get_code_reviews_collection().update_one(
            {'_id': review_id},
            {'$set': update_data}
        )
