from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
import requests
from datetime import datetime

from services.factory import ServiceFactory
from exceptions.base_exception import BaseAIReviewerException

github_bp = Blueprint('github_bp', __name__)

# Get service instance (GitHub operations may use AuthService for user management)
auth_service = ServiceFactory.get_service('auth')

@github_bp.route('/connect', methods=['POST'])
@jwt_required()
def connect_github():
    """
    Connect GitHub account
    POST /api/github/connect
    Body: { github_token }
    """
    try:
        current_user_id = get_jwt_identity()
        data = request.get_json()

        if 'github_token' not in data:
            return jsonify({'error': 'GitHub token is required'}), 400

        github_token = data['github_token']

        # Verify the token by making a request to GitHub API
        headers = {
            'Authorization': f'token {github_token}',
            'Accept': 'application/vnd.github.v3+json'
        }

        response = requests.get('https://api.github.com/user', headers=headers)
        if response.status_code != 200:
            return jsonify({'error': 'Invalid GitHub token'}), 401

        user_data = response.json()

        # Check if integration already exists
        from utils.mongodb_utils import get_github_integrations_collection
        from bson import ObjectId

        collection = get_github_integrations_collection()
        existing_integration = collection.find_one({'user_id': ObjectId(current_user_id)})

        integration_data = {
            'user_id': str(current_user_id),
            'github_user_id': user_data['id'],
            'github_username': user_data['login'],
            'access_token': github_token,
            'is_active': True,
            'updated_at': datetime.utcnow()
        }

        if existing_integration:
            collection.update_one(
                {'_id': existing_integration['_id']},
                {'$set': integration_data}
            )
        else:
            integration_data['connected_at'] = datetime.utcnow()
            from mongodb_models import GitHubIntegration
            GitHubIntegration.create(integration_data)

        return jsonify({
            'message': 'GitHub connected successfully',
            'github_user': {
                'id': user_data['id'],
                'login': user_data['login'],
                'name': user_data.get('name'),
                'email': user_data.get('email')
            }
        }), 200

    except Exception as e:
        return jsonify({'error': f'Error connecting to GitHub: {str(e)}'}), 500

@github_bp.route('/repositories', methods=['GET'])
@jwt_required()
def get_repositories():
    current_user_id = get_jwt_identity()
    
    from utils.mongodb_utils import get_github_integrations_collection
    from bson import ObjectId
    
    # Retrieve the user's GitHub token
    collection = get_github_integrations_collection()
    integration = collection.find_one({'user_id': ObjectId(current_user_id)})
    
    if not integration or not integration.get('access_token'):
        return jsonify({'error': 'GitHub not connected. Please connect your account in Settings.'}), 400
    
    github_token = integration.get('access_token')
    
    # Get query parameters
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 30, type=int)
    type_filter = request.args.get('type', 'all')  # all, owner, member
    
    headers = {
        'Authorization': f'token {github_token}',
        'Accept': 'application/vnd.github.v3+json'
    }
    
    try:
        # Fetch repositories from GitHub
        params = {
            'page': page,
            'per_page': per_page,
            'sort': 'updated',
            'type': type_filter
        }
        
        response = requests.get('https://api.github.com/user/repos', headers=headers, params=params)
        
        if response.status_code != 200:
             return jsonify({'error': f'GitHub API Error: {response.status_code}'}), response.status_code
             
        repos = response.json()
        
        formatted_repos = []
        for repo in repos:
            formatted_repos.append({
                'id': repo['id'],
                'name': repo['name'],
                'full_name': repo['full_name'],
                'private': repo['private'],
                'html_url': repo['html_url'],
                'description': repo['description'],
                'language': repo['language'],
                'stargazers_count': repo['stargazers_count'],
                'updated_at': repo['updated_at']
            })
            
        return jsonify({
            'repositories': formatted_repos,
            'page': page,
            'per_page': per_page,
            'count': len(formatted_repos)
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'Error fetching repositories: {str(e)}'}), 500

@github_bp.route('/repositories/<owner>/<repo>/files', methods=['GET'])
@jwt_required()
def get_repository_files(owner, repo):
    current_user_id = get_jwt_identity()
    path = request.args.get('path', '')
    
    from utils.mongodb_utils import get_github_integrations_collection
    from bson import ObjectId
    
    integration = get_github_integrations_collection().find_one({'user_id': ObjectId(current_user_id)})
    
    if not integration or not integration.get('access_token'):
        return jsonify({'error': 'GitHub not connected'}), 400
        
    github_token = integration.get('access_token')
    
    headers = {
        'Authorization': f'token {github_token}',
        'Accept': 'application/vnd.github.v3+json'
    }
    
    try:
        url = f'https://api.github.com/repos/{owner}/{repo}/contents/{path}'
        response = requests.get(url, headers=headers)
        
        if response.status_code != 200:
            return jsonify({'error': f'GitHub API Error: {response.status_code}'}), response.status_code
            
        contents = response.json()
        
        # If result is a file (dict), wrap in list
        if isinstance(contents, dict) and not isinstance(contents, list):
             contents = [contents]
             
        files = []
        if isinstance(contents, list):
            for item in contents:
                files.append({
                    'name': item['name'],
                    'path': item['path'],
                    'type': item['type'],
                    'size': item['size'],
                    'sha': item['sha'],
                    'url': item['html_url'] if item['type'] == 'file' else None
                })
        
        return jsonify({
            'files': files,
            'path': path,
            'repository': f'{owner}/{repo}'
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'Error fetching repository contents: {str(e)}'}), 500

@github_bp.route('/review-request', methods=['POST'])
@jwt_required()
def request_github_review():
    current_user_id = get_jwt_identity()
    data = request.get_json()
    
    required_fields = ['owner', 'repo', 'pull_request_number']
    for field in required_fields:
        if field not in data:
            return jsonify({'error': f'{field} is required'}), 400
    
    # Placeholder for PR review logic
    return jsonify({
        'message': 'GitHub review request logic to be implemented',
        'status': 'pending'
    }), 200

@github_bp.route('/webhook', methods=['POST'])
def github_webhook():
    return jsonify({'message': 'Webhook received'}), 200