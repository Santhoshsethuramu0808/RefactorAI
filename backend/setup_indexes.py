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
        # Users collection indexes
        'users': [
            [('email', ASCENDING)],  # Unique email lookups
            [('username', ASCENDING)],  # Username searches
            [('created_at', DESCENDING)],  # Sort by newest
            [('is_active', ASCENDING)],  # Filter active users
        ],

        # Admins collection indexes
        'admins': [
            [('email', ASCENDING)],  # Unique email lookups
            [('created_at', DESCENDING)],  # Sort by newest
        ],

        # Code reviews collection indexes
        'code_reviews': [
            [('user_id', ASCENDING)],  # User's reviews
            [('created_at', DESCENDING)],  # Sort by newest
            [('language', ASCENDING)],  # Filter by language
            [('review_type', ASCENDING)],  # Filter by review type
            [('user_id', ASCENDING), ('created_at', DESCENDING)],  # Compound: user's reviews sorted
            [('status', ASCENDING), ('created_at', DESCENDING)],  # Compound: pending reviews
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
                    print(f"✅ Created index '{index_name}' on '{collection_name}'")
                except Exception as e:
                    print(f"❌ Error creating index on '{collection_name}': {e}")
            else:
                print(f"ℹ️  Index '{index_name}' already exists on '{collection_name}'")

    # Create unique constraints
    print("\n🔑 Setting up unique constraints...")

    # Unique email for users
    try:
        db.users.create_index('email', unique=True, background=True)
        print("✅ Unique constraint on users.email")
    except Exception as e:
        print(f"⚠️  Warning: {e}")

    # Unique email for admins
    try:
        db.admins.create_index('email', unique=True, background=True)
        print("✅ Unique constraint on admins.email")
    except Exception as e:
        print(f"⚠️  Warning: {e}")

    print("\n✨ Index setup complete!")

    # Print index information
    print("\n📊 Current indexes:")
    for collection_name in indexes.keys():
        count = len(db[collection_name].index_information())
        print(f"   {collection_name}: {count} indexes")

    client.close()


if __name__ == '__main__':
    print("🚀 Starting MongoDB index setup...")
    setup_indexes()
