"""
One-shot script to promote santhoshsethuramu@gmail.com to admin.
Run from the backend directory:
    python make_admin.py
"""
import os
import sys
from dotenv import load_dotenv

# Load .env from project root
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env'), override=True)

from pymongo import MongoClient
from datetime import datetime, timezone

MONGODB_URI = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/')
DB_NAME = os.getenv('MONGODB_DB_NAME', 'ai_code_reviewer')
TARGET_EMAIL = 'santhoshsethuramu@gmail.com'

client = MongoClient(
    MONGODB_URI,
    serverSelectionTimeoutMS=10000,
    connectTimeoutMS=10000,
)
db = client[DB_NAME]

def promote():
    # Try users collection first
    user = db.users.find_one({'email': TARGET_EMAIL})
    if user:
        db.users.update_one(
            {'email': TARGET_EMAIL},
            {'$set': {'role': 'admin', 'updated_at': datetime.now(timezone.utc)}}
        )
        print(f"[users] Promoted {TARGET_EMAIL} to admin (id={user['_id']})")
        return

    # Try admins collection
    admin = db.admins.find_one({'email': TARGET_EMAIL})
    if admin:
        db.admins.update_one(
            {'email': TARGET_EMAIL},
            {'$set': {'role': 'admin', 'updated_at': datetime.now(timezone.utc)}}
        )
        print(f"[admins] Already in admins collection, role set to admin (id={admin['_id']})")
        return

    print(f"ERROR: No user found with email {TARGET_EMAIL}")
    print("Make sure the user has registered first.")
    sys.exit(1)

if __name__ == '__main__':
    try:
        promote()
        client.close()
    except Exception as e:
        print(f"Failed: {e}")
        sys.exit(1)
