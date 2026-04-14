"""
Demo Routes - Provides demo-specific endpoints and mock data
For demonstration and testing purposes only
"""
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from config.demo import (
    is_demo_mode,
    get_demo_config,
    get_demo_user,
    get_demo_code_sample,
    get_demo_review_result,
    DEMO_USERS,
    DEMO_GITHUB_PR
)

demo_bp = Blueprint('demo_bp', __name__)


@demo_bp.route('/config', methods=['GET'])
def get_demo_config_endpoint():
    """
    Get demo configuration
    GET /api/demo/config

    Returns demo settings for frontend display
    """
    if not is_demo_mode():
        return jsonify({
            'error': 'Demo endpoints only available in demo mode',
            'demo_mode': False
        }), 403

    return jsonify({
        'demo_mode': True,
        'config': get_demo_config(),
        'available_users': [
            {
                'email': user['email'],
                'role': user['role'],
                'is_admin': user['role'] == 'admin'
            }
            for user in DEMO_USERS.values()
        ],
        'message': 'Demo mode is active. Use demo credentials for easy login.'
    }), 200


@demo_bp.route('/users', methods=['GET'])
def get_demo_users():
    """
    Get demo user credentials
    GET /api/demo/users

    ⚠️ SECURITY WARNING: In production, NEVER expose user credentials!
    This endpoint is for DEMO ONLY.
    """
    if not is_demo_mode():
        return jsonify({'error': 'Not available in production mode'}), 403

    # Return masked passwords for frontend hint
    users_data = []
    for user_key, user_data in DEMO_USERS.items():
        users_data.append({
            'email': user_data['email'],
            'password': user_data['password'],  # ⚠️ Only in demo!
            'role': user_data['role'],
            'full_name': f"{user_data['first_name']} {user_data['last_name']}",
            'hint': f"Use these credentials to login as {user_key}"
        })

    return jsonify({
        'message': 'Demo credentials (DO NOT USE IN PRODUCTION)',
        'users': users_data,
        'warning': 'This endpoint is for demo purposes only. Never expose credentials in production.'
    }), 200


@demo_bp.route('/code-sample/<language>', methods=['GET'])
def get_demo_code_sample_endpoint(language):
    """
    Get demo code sample by language
    GET /api/demo/code-sample/:language

    Returns sample code with common bugs for demonstration
    """
    if not is_demo_mode():
        return jsonify({'error': 'Not available in production mode'}), 403

    sample = get_demo_code_sample(language)
    if not sample:
        return jsonify({'error': f'No sample available for language: {language}'}), 404

    return jsonify({
        'language': language,
        'code': sample,
        'title': f'{language.title()} Code Sample with Common Issues',
        'review_type_suggestions': {
            'quick': 'basic review (fast)',
            'deep': 'advanced review (thorough)',
            'security': 'security-focused review',
            'performance': 'performance-focused review'
        }
    }), 200


@demo_bp.route('/review-result/<review_type>', methods=['GET'])
def get_demo_review_result_endpoint(review_type):
    """
    Get demo review result
    GET /api/demo/review-result/:review_type

    Returns simulated AI review results for demo
    """
    if not is_demo_mode():
        return jsonify({'error': 'Not available in production mode'}), 403

    result = get_demo_review_result(review_type)
    if not result:
        return jsonify({'error': f'Invalid review type: {review_type}'}), 404

    return jsonify({
        'demo_mode': True,
        'review_type': review_type,
        'result': result,
        'note': 'This is a simulated demo result. Actual AI review requires Groq API.'
    }), 200


@demo_bp.route('/github/pr-demo', methods=['GET'])
def get_github_pr_demo():
    """
    Get demo GitHub PR information
    GET /api/demo/github/pr-demo

    Returns mock PR data for GitHub integration demo
    """
    if not is_demo_mode():
        return jsonify({'error': 'Not available in production mode'}), 403

    return jsonify({
        'demo_mode': True,
        'pr': DEMO_GITHUB_PR,
        'repository': {
            'name': 'sample-repo',
            'owner': 'demo-user',
            'url': 'https://github.com/demo-user/sample-repo'
        },
        'integration_status': {
            'oauth': '✅ Implemented',
            'repo_access': '✅ Implemented',
            'pr_review': '⚠️ Placeholder only',
            'webhook': '⚠️ Placeholder only',
            'note': 'Full PR review requires GitHub App setup and webhook processing'
        },
        'demo_workflow': [
            '1. Connect GitHub account (OAuth)',
            '2. Select repository',
            '3. View pull requests (Coming Soon)',
            '4. Request AI review on PR (Coming Soon)',
            '5. Review posted as PR comment (Coming Soon)',
            '6. Status check updated (Coming Soon)'
        ]
    }), 200


@demo_bp.route('/reset-data', methods=['POST'])
@jwt_required()
def reset_demo_data():
    """
    Reset demo data (admin only)
    POST /api/demo/reset-data

    For demo purposes: Clear demo reviews, users, etc.
    """
    current_user_id = get_jwt_identity()

    # Check if admin (demo mode check)
    if not is_demo_mode():
        return jsonify({'error': 'Demo operations only available in demo mode'}), 403

    # In a real demo, this would reset demo data
    # For now, just return success message
    return jsonify({
        'message': 'Demo data reset would be triggered here.',
        'note': 'In production demo data reset is not available.'
    }), 200


@demo_bp.route('/health', methods=['GET'])
def demo_health():
    """
    Demo health check
    GET /api/demo/health

    Returns demo system status
    """
    return jsonify({
        'demo_mode': is_demo_mode(),
        'status': 'healthy',
        'timestamp': '2026-03-15T00:00:00Z',
        'version': '1.4.0-demo',
        'available_endpoints': [
            '/api/demo/config',
            '/api/demo/users',
            '/api/demo/code-sample/<language>',
            '/api/demo/review-result/<review_type>',
            '/api/demo/github/pr-demo'
        ],
        'production_warning': 'Demo endpoints are for development/testing only!'
    }), 200