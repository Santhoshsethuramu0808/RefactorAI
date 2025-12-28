from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
import requests
import os

github_bp = Blueprint('github_bp', __name__)

@github_bp.route('/connect', methods=['POST'])
@jwt_required()
def connect_github():
    current_user_id = get_jwt_identity()['id']
    data = request.get_json()
    
    if 'github_token' not in data:
        return jsonify({'error': 'GitHub token is required'}), 400
    
    github_token = data['github_token']
    
    # Verify the token by making a request to GitHub API
    headers = {
        'Authorization': f'token {github_token}',
        'Accept': 'application/vnd.github.v3+json'
    }
    
    try:
        response = requests.get('https://api.github.com/user', headers=headers)
        if response.status_code != 200:
            return jsonify({'error': 'Invalid GitHub token'}), 401
        
        user_data = response.json()
        
        # In a real implementation, you would save the token to the user record
        # For now, we'll just return success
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
    current_user_id = get_jwt_identity()['id']
    # In a real implementation, you would retrieve the user's GitHub token from the database
    # and use it to fetch their repositories
    # For now, we'll return an empty list
    
    # Get query parameters
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 30, type=int)
    type_filter = request.args.get('type', 'all')  # all, owner, member
    
    return jsonify({
        'repositories': [],
        'total': 0,
        'page': page,
        'per_page': per_page
    }), 200

@github_bp.route('/repositories/<owner>/<repo>/files', methods=['GET'])
@jwt_required()
def get_repository_files(owner, repo):
    current_user_id = get_jwt_identity()['id']
    path = request.args.get('path', '')
    
    # In a real implementation, you would use the GitHub API to fetch repository contents
    # For now, we'll return an empty list
    return jsonify({
        'files': [],
        'path': path,
        'repository': f'{owner}/{repo}'
    }), 200

@github_bp.route('/review-request', methods=['POST'])
@jwt_required()
def request_github_review():
    current_user_id = get_jwt_identity()['id']
    data = request.get_json()
    
    required_fields = ['owner', 'repo', 'pull_request_number']
    for field in required_fields:
        if field not in data:
            return jsonify({'error': f'{field} is required'}), 400
    
    owner = data['owner']
    repo = data['repo']
    pull_request_number = data['pull_request_number']
    
    # In a real implementation, this would:
    # 1. Fetch the pull request diff from GitHub
    # 2. Perform code review using the AI
    # 3. Potentially post comments back to GitHub
    # For now, we'll return a placeholder response
    return jsonify({
        'message': 'GitHub review request received',
        'repository': f'{owner}/{repo}',
        'pull_request_number': pull_request_number,
        'status': 'processing'
    }), 200

@github_bp.route('/webhook', methods=['POST'])
def github_webhook():
    # This would handle GitHub webhooks (e.g., push events, pull request events)
    # For now, we'll just return a success response
    return jsonify({'message': 'Webhook received'}), 200