#!/usr/bin/env python3
"""
MongoDB Index Setup Script
Creates optimized indexes for better query performance
"""

import os
import sys
from pymongo import MongoClient, ASCENDING, DESCENDING, HASHED
from dotenv import load_dotenv

load_dotenv(override=True)

MONGODB_URI = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/')
MONGODB_DB_NAME = os.getenv('MONGODB_DB_NAME', 'ai_code_reviewer')

def setup_indexes():
    """Create MongoDB indexes for optimal performance"""
    client = MongoClient(MONGODB_URI)
    db = client[MONGODB_DB_NAME]

    indexes = {
        # Users collection indexes (flow.md v1.3.0)
        'users': [
            [('email', ASCENDING)],  # Unique email lookups
            [('subscription_tier', ASCENDING)],  # Filter by subscription tier
            [('role', ASCENDING)],  # Filter by role
            [('created_at', DESCENDING)],  # Sort by newest
            [('is_active', ASCENDING)],  # Filter active users
        ],

        # Admins collection indexes
        'admins': [
            [('email', ASCENDING)],  # Unique email lookups
            [('created_at', DESCENDING)],  # Sort by newest
        ],

        # Code reviews collection indexes (flow.md v1.3.0)
        'code_reviews': [
            [('user_id', ASCENDING), ('created_at', DESCENDING)],  # User's reviews sorted
            [('project_id', ASCENDING)],  # Project reviews
            [('status', ASCENDING)],  # Filter by status
            [('user_id', ASCENDING), ('status', ASCENDING)],  # User's reviews by status
            [('is_deleted', ASCENDING)],  # Filter out soft-deleted (v1.3.0)
            [('worker_timeout_at', ASCENDING)],  # Watchdog queries (v1.3.0)
            [('status', ASCENDING), ('worker_timeout_at', ASCENDING)],  # Stuck reviews (v1.3.0)
            [('created_at', DESCENDING)],  # Sort by newest
            [('code', 'text')],  # Full-text search on code
        ],

        # Projects collection indexes
        'projects': [
            [('user_id', ASCENDING)],  # User's projects
            [('team_id', ASCENDING)],  # Team projects
            [('created_at', DESCENDING)],  # Sort by newest
            [('name', ASCENDING)],  # Name searches
        ],

        # Teams collection indexes
        'teams': [
            [('owner_id', ASCENDING)],  # Owner's teams
            [('created_at', DESCENDING)],  # Sort by newest
            [('name', ASCENDING)],  # Name searches
        ],

        # Team members collection indexes
        'team_members': [
            [('team_id', ASCENDING)],  # Team members
            [('user_id', ASCENDING)],  # User's teams
            [('team_id', ASCENDING), ('user_id', ASCENDING)],  # Compound: unique membership
        ],

        # GitHub repositories collection indexes
        'github_repos': [
            [('user_id', ASCENDING)],  # User's repos
            [('repo_id', HASHED)],  # Hashed for exact lookups
            [('is_active', ASCENDING)],  # Filter active repos
        ],

        # Tickets collection indexes
        'tickets': [
            [('user_id', ASCENDING)],  # User's tickets
            [('status', ASCENDING)],  # Filter by status
            [('priority', ASCENDING)],  # Filter by priority
            [('created_at', DESCENDING)],  # Sort by newest
            [('status', ASCENDING), ('created_at', DESCENDING)],  # Compound: pending tickets
        ],

        # Notifications collection indexes
        'notifications': [
            [('user_id', ASCENDING)],  # User's notifications
            [('is_read', ASCENDING)],  # Filter unread
            [('created_at', DESCENDING)],  # Sort by newest
            [('user_id', ASCENDING), ('is_read', ASCENDING), ('created_at', DESCENDING)],  # Compound: user's unread
        ],

        # Subscriptions collection indexes (flow.md)
        'subscriptions': [
            [('user_id', ASCENDING)],  # User's subscriptions
            [('status', ASCENDING), ('end_date', ASCENDING)],  # Active subscriptions expiring soon
            [('plan_name', ASCENDING)],  # Filter by plan
        ],

        # Invoices collection indexes (flow.md)
        'invoices': [
            [('user_id', ASCENDING), ('created_at', DESCENDING)],  # User's invoices sorted
            [('invoice_number', ASCENDING)],  # Unique invoice lookup
            [('subscription_id', ASCENDING)],  # Invoices for subscription
            [('status', ASCENDING)],  # Filter by status
        ],

        # Bug reports collection indexes (flow.md)
        'bug_reports': [
            [('user_id', ASCENDING), ('status', ASCENDING)],  # User's bugs by status
            [('assigned_to', ASCENDING), ('status', ASCENDING)],  # Developer's assigned bugs
            [('severity', ASCENDING)],  # Filter by severity
            [('status', ASCENDING)],  # Filter by status
            [('created_at', DESCENDING)],  # Sort by newest
        ],

        # Audit logs collection indexes (flow.md)
        'audit_logs': [
            [('user_id', ASCENDING), ('timestamp', DESCENDING)],  # User's activity log
            [('action_type', ASCENDING), ('timestamp', DESCENDING)],  # Action audit trail
            [('timestamp', DESCENDING)],  # Recent logs
            [('target_type', ASCENDING), ('target_id', ASCENDING)],  # Target audit trail
        ],

        # OAuth states collection - TTL index (flow.md)
        'oauth_states': [
            [('state', ASCENDING)],  # Unique state lookup
            [('created_at', ASCENDING)],  # TTL index for cleanup
        ],

        # OAuth tokens collection - TTL and consumed index (flow.md v1.3.0)
        'oauth_tokens': [
            [('code', ASCENDING)],  # Unique code lookup
            [('is_consumed', ASCENDING)],  # Filter consumed codes
            [('expires_at', ASCENDING)],  # TTL index for cleanup
        ],

        # Usage logs collection - TTL index (flow.md v1.3.0 - for high-scale deployments)
        'usage_logs': [
            [('user_id', ASCENDING), ('timestamp', DESCENDING)],  # User's usage history
            [('action_type', ASCENDING), ('timestamp', DESCENDING)],  # Action tracking
            [('timestamp', DESCENDING)],  # Recent logs (TTL)
        ],
    }

    # Create indexes
    for collection_name, index_specs in indexes.items():
        collection = db[collection_name]
        existing_indexes = collection.index_information()

        for spec in index_specs:
            index_name = '_'.join(f"{field}_{direction}" for field, direction in spec)
            if index_name not in existing_indexes:
                try:
                    collection.create_index(spec, background=True)
                    print(f"[OK] Created index '{index_name}' on '{collection_name}'")
                except Exception as e:
                    print(f"[ERROR] Error creating index on '{collection_name}': {e}")
            else:
                print(f"[INFO] Index '{index_name}' already exists on '{collection_name}'")

    # Create unique constraints
    print("\n[KEY] Setting up unique constraints...")

    # Unique email for users
    try:
        db.users.create_index('email', unique=True, background=True)
        print("[OK] Unique constraint on users.email")
    except Exception as e:
        print(f"[WARN] Warning: {e}")

    # Unique email for admins
    try:
        db.admins.create_index('email', unique=True, background=True)
        print("[OK] Unique constraint on admins.email")
    except Exception as e:
        print(f"[WARN] Warning: {e}")

    # Unique invoice numbers (flow.md)
    try:
        db.invoices.create_index('invoice_number', unique=True, background=True)
        print("[OK] Unique constraint on invoices.invoice_number")
    except Exception as e:
        print(f"[WARN] Warning: {e}")

    # Unique OAuth state (flow.md)
    try:
        db.oauth_states.create_index('state', unique=True, background=True)
        print("[OK] Unique constraint on oauth_states.state")
    except Exception as e:
        print(f"[WARN] Warning: {e}")

    # TTL index for OAuth states (5 minutes) - flow.md
    print("\n[TIME] Setting up TTL indexes...")
    try:
        db.oauth_states.create_index('created_at', expireAfterSeconds=300, background=True)
        print("[OK] TTL index on oauth_states.created_at (5 minutes)")
    except Exception as e:
        print(f"[WARN] Warning: {e}")

    # TTL index for usage_logs (90 days) - flow.md v1.3.0 (high-scale deployments)
    try:
        db.usage_logs.create_index('timestamp', expireAfterSeconds=7776000, background=True)  # 90 days
        print("[OK] TTL index on usage_logs.timestamp (90 days)")
    except Exception as e:
        print(f"[WARN] Warning: {e}")

    print("\n[DONE] Index setup complete!")

    # Print index information
    print("\n[INFO] Current indexes:")
    all_collections = list(indexes.keys()) + ['users', 'admins']
    for collection_name in set(all_collections):
        try:
            count = len(db[collection_name].index_information())
            print(f"   {collection_name}: {count} indexes")
        except Exception:
            pass

    client.close()


if __name__ == '__main__':
    print("[START] Starting MongoDB index setup...")
    setup_indexes()
