"""
Test Fixtures and Configuration (Phase 8)
Provides reusable test fixtures for pytest.

Features:
- Flask test client
- Authentication helpers
- CSRF token helpers
- Sample data generators
"""

import pytest
from app import app
from flask_jwt_extended import create_access_token, create_refresh_token
from bson import ObjectId
from datetime import datetime, timezone
from werkzeug.security import generate_password_hash
from utils.mongodb_utils import get_users_collection


@pytest.fixture
def client():
    """Flask test client."""
    app.config['TESTING'] = True
    with app.test_client() as test_client:
        yield test_client


@pytest.fixture
def test_user():
    """Sample test user data."""
    return {
        'email': 'test@example.com',
        'password': 'TestPassword123!',
        'name': 'Test User',
        'role': 'user'
    }


@pytest.fixture
def test_admin():
    """Sample test admin data."""
    return {
        'email': 'admin@example.com',
        'password': 'AdminPassword123!',
        'name': 'Test Admin',
        'role': 'admin'
    }


@pytest.fixture
def test_user_id():
    """Sample test user ObjectId."""
    return ObjectId('507f1f77bcf86cd799439011')


@pytest.fixture
def auth_headers(client, test_user_id):
    """Headers with JWT authentication."""
    # Ensure authenticated test user exists so quota checks can pass.
    get_users_collection().update_one(
        {'_id': test_user_id},
        {
            '$set': {
                'email': 'test@example.com',
                'password_hash': generate_password_hash('TestPassword123!'),
                'first_name': 'Test',
                'last_name': 'User',
                'role': 'user',
                'subscription_tier': 'free',
                'created_at': datetime.now(timezone.utc),
                'usage_stats': {
                    'reviews_count': 0,
                    'reviews_this_month': 0,
                    'code_gen_count': 0,
                    'last_reset': datetime.now(timezone.utc).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
                }
            }
        },
        upsert=True
    )
    with app.app_context():
        token = create_access_token(identity=str(test_user_id))
    return {'Authorization': f'Bearer {token}'}


@pytest.fixture
def csrf_headers(client, auth_headers):
    """CSRF header generated via real endpoint (cookie stored in test client)."""
    response = client.get('/api/auth/csrf-token', headers=auth_headers)
    assert response.status_code == 200
    csrf_token = response.get_json().get('csrf_token')
    assert csrf_token

    return {'X-CSRF-Token': csrf_token}


@pytest.fixture
def sample_review_data():
    """Sample code review submission data."""
    return {
        'code': '''def hello():
    print("Hello, World!")''',
        'language': 'python',
        'review_type': 'quick',
        'filename': 'hello.py',
        'title': 'Test Review'
    }


@pytest.fixture
def sample_review_result():
    """Sample canonical review result data."""
    return {
        'summary': 'Code review completed successfully',
        'aiSuggestions': [
            {
                'type': 'style',
                'description': 'Add docstring to function',
                'explanation': 'Functions should have docstrings for documentation',
                'severity': 'info',
                'line_number': 1,
                'suggestedFix': 'def hello():\n    """Print hello message."""\n    print("Hello, World!")'
            }
        ],
        'issues': [],
        'improvedCode': '''def hello():
    """Print hello message."""
    print("Hello, World!")''',
        'test_suggestions': [
            {
                'description': 'Test with different inputs',
                'example': 'assert hello() is None'
            }
        ],
        'overall_score': 85,
        'ai_response': 'Test AI response',
        'review_type': 'quick',
        'language': 'python',
        'scorecard': {
            'code_quality': 85,
            'maintainability': 80,
            'security': 90,
            'performance': 85,
            'readability': 88,
            'best_practices': 82,
            'overall_score': 85
        },
        'detailed_explanations': {
            'code_structure': {
                'functions_count': 1,
                'classes_count': 0,
                'explanation': 'Single function defined'
            },
            'security_considerations': {
                'issues_count': 0,
                'issues': [],
                'explanation': 'No security issues found'
            },
            'performance_notes': {
                'issues_count': 0,
                'issues': [],
                'explanation': 'Performance is adequate'
            },
            'best_practices': {
                'issues_count': 1,
                'issues': [{
                    'description': 'Missing function docstring'
                }],
                'explanation': 'Add docstring for documentation'
            },
            'readability_assessment': {
                'issues_count': 0,
                'issues': [],
                'explanation': 'Code is readable'
            },
            'maintainability_tips': {
                'issues_count': 0,
                'issues': [],
                'explanation': 'Code is maintainable'
            }
        },
        'predictive_analytics': {
            'bugAnalysis': {'bugLikelihood': 0.1, 'riskLevel': 'Low'},
            'maintainabilityAnalysis': {'maintainabilityScore': 85, 'grade': 'A'},
            'technicalDebtAnalysis': {'technicalDebtRatio': 0.05, 'debtLevel': 'Low'},
            'codeMetrics': {
                'linesOfCode': 4,
                'numFunctions': 1,
                'cyclomaticComplexity': 1,
                'commentRatio': 0.25
            }
        }
    }


@pytest.fixture
def mock_groq_response(monkeypatch):
    """Mock Groq API response."""
    def mock_completion(*args, **kwargs):
        class MockChoice:
            def __init__(self):
                self.message = MockMessage()

        class MockMessage:
            def __init__(self):
                self.content = '''{
    "summary": "Code review completed",
    "overall_score": 85,
    "bugs": [],
    "suggestions": [
        {"category": "style", "suggestion": "Add docstring", "example": "def hello():\\n    \\"Print hello message.\\""}
    ]
}'''

        class MockCompletion:
            def __init__(self):
                self.choices = [MockChoice()]

        return MockCompletion()

    monkeypatch.setattr('groq.Groq', 'chat', lambda *args, **kwargs: MockCompletions())


@pytest.fixture
def mock_mongodb(monkeypatch):
    """Mock MongoDB operations."""
    mock_collection = {}

    def mock_find_one(query):
        # Return mock review if matching ID
        if '_id' in query:
            return mock_collection.get(str(query['_id']))
        return None

    def mock_update_one(query, update):
        # Mock update
        return type('obj', (object,), {'modified_count': 1})()

    monkeypatch.setattr('utils.mongodb_utils.get_code_reviews_collection', lambda: type('obj', (object,), {'find_one': mock_find_one, 'update_one': mock_update_one})())


@pytest.fixture
def mock_email_service(monkeypatch):
    """Mock email service."""
    def mock_send_email(*args, **kwargs):
        return True

    monkeypatch.setattr('utils.email_service.send_password_reset_email', mock_send_email)
    monkeypatch.setattr('utils.email_service.send_welcome_email', mock_send_email)


class MockCompletions:
    """Mock Groq completions client."""

    def create(self, *args, **kwargs):
        return None
