"""
Seed minimal development data for local testing.

Usage:
  python backend/scripts/seed_dev_data.py
"""

import os
import sys
from datetime import datetime, timezone

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.dirname(CURRENT_DIR)
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from utils.mongodb_utils import (
    get_users_collection,
    get_admins_collection,
    create_user,
    create_code_review_document,
    update_code_review_status
)


def ensure_user(email, first_name, role='user'):
    collection = get_admins_collection() if role == 'admin' else get_users_collection()
    doc = collection.find_one({'email': email})
    if doc:
        return str(doc['_id'])

    user = create_user({
        'email': email,
        'password': 'password123',
        'first_name': first_name,
        'last_name': 'Dev',
        'role': role,
        'is_active': True,
        'usage_stats': {
            'reviews_count': 0,
            'reviews_this_month': 0,
            'code_gen_count': 0,
            'last_reset': datetime.now(timezone.utc)
        }
    })
    return user.id


def seed_reviews(user_id):
    sample = create_code_review_document(user_id, {
        'title': 'hello_world.py',
        'filename': 'hello_world.py',
        'code': 'print("hello world")\n',
        'language': 'python',
        'review_type': 'quick'
    })

    update_code_review_status(
        str(sample['_id']),
        'completed',
        raw_ai_response='Sample AI response',
        results={
            'scorecard': {
                'overall_score': 88,
                'code_quality': 90,
                'security_score': 85,
                'performance_score': 86,
                'maintainability': 89
            },
            'bugs': [],
            'security_issues': [],
            'performance_issues': [],
            'suggestions': [{
                'category': 'readability',
                'suggestion': 'Add docstring',
                'example': 'def main():\n    """entry point"""'
            }]
        }
    )


def main():
    admin_id = ensure_user('admin@codereviewer.com', 'Admin', role='admin')
    user_id = ensure_user('user@example.com', 'User', role='user')
    seed_reviews(user_id)
    print(f'Seed complete | admin_id={admin_id} user_id={user_id}')


if __name__ == '__main__':
    main()

