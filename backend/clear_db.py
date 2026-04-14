"""
Clear all data from the database.
Run from the backend directory:  python clear_db.py
"""
import os
import sys
from dotenv import load_dotenv

# Load .env from project root (one level up from backend/)
load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

from pymongo import MongoClient

MONGODB_URI = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/')
DB_NAME     = os.getenv('MONGODB_DB_NAME', 'ai_code_reviewer')

COLLECTIONS = [
    'users',
    'admins',
    'code_reviews',
    'subscriptions',
    'invoices',
    'audit_logs',
    'csrf_tokens',
    'notifications',
    'support_tickets',
    'tickets',
    'projects',
    'team_projects',
    'teams',
    'team_members',
    'bugs',
    'oauth_states',
    'oauth_tokens',
    'password_reset_tokens',
    'account_lockouts',
    'ai_generations',
    'logs',
    'github_repos',
    'github_integrations',
    'learning_resources',
    'snippets',
]

def main():
    print(f"\nConnecting to: {DB_NAME} @ {MONGODB_URI[:40]}...")
    client = MongoClient(MONGODB_URI)
    db = client[DB_NAME]

    existing = db.list_collection_names()
    print(f"Collections found: {existing}\n")

    total_deleted = 0
    for name in COLLECTIONS:
        if name in existing:
            result = db[name].delete_many({})
            print(f"  Cleared {name:30s}  {result.deleted_count} documents removed")
            total_deleted += result.deleted_count
        else:
            print(f"  Skipped {name:30s}  (collection does not exist)")

    print(f"\nDone. {total_deleted} total documents removed.")
    client.close()

if __name__ == '__main__':
    print("=" * 50)
    print("  ReFactorAI - Database Clear Utility")
    print("=" * 50)
    confirm = input("\nThis will delete ALL data. Type YES to confirm: ")
    if confirm.strip() == 'YES':
        main()
    else:
        print("Aborted.")
        sys.exit(0)
