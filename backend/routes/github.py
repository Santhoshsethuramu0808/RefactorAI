from flask import Blueprint, request, jsonify, redirect
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import db, User, GitHubIntegration, GitHubRepo
from urllib.parse import urlencode
import requests
import os
import uuid
from datetime import datetime, timedelta

github_bp = Blueprint('github', __name__)

# GitHub OAuth Configuration
GITHUB_CLIENT_ID = os.getenv('GITHUB_CLIENT_ID')
GITHUB_CLIENT_SECRET = os.getenv('GITHUB_CLIENT_SECRET')
GITHUB_REDIRECT_URI = os.getenv('GITHUB_REDIRECT_URI', 'http://localhost:5000/api/github/callback')

@github_bp.route('/connect', methods=['GET'])
@jwt_required()
def github_connect():
    """Initiate GitHub OAuth flow"""
    if not GITHUB_CLIENT_ID:
        return jsonify({'message': 'GitHub integration not configured. Please set GITHUB_CLIENT_ID in environment variables'}), 500

    # Generate a random state parameter for security
    state = str(uuid.uuid4())
    
    # Store the state in session or as a temporary record (in a real app, use Redis or database)
    # For this implementation, we'll just pass it as a parameter
    
    params = {
        'client_id': GITHUB_CLIENT_ID,
        'redirect_uri': GITHUB_REDIRECT_URI,
        'scope': 'repo user:email',
        'state': state
    }
    
    auth_url = f"https://github.com/login/oauth/authorize?{urlencode(params)}"
    
    return jsonify({
        'auth_url': auth_url,
        'message': 'Please visit the auth_url to connect your GitHub account'
    })


@github_bp.route('/callback', methods=['GET'])
def github_callback():
    """Handle GitHub OAuth callback"""
    code = request.args.get('code')
    state = request.args.get('state')
    
    if not code:
        return jsonify({'message': 'Authorization code not provided'}), 400

    # Exchange the authorization code for an access token
    token_url = 'https://github.com/login/oauth/access_token'
    token_data = {
        'client_id': GITHUB_CLIENT_ID,
        'client_secret': GITHUB_CLIENT_SECRET,
        'code': code,
        'redirect_uri': GITHUB_REDIRECT_URI
    }
    
    headers = {'Accept': 'application/json'}
    token_response = requests.post(token_url, data=token_data, headers=headers)
    token_json = token_response.json()
    
    if 'access_token' not in token_json:
        return jsonify({'message': 'Failed to get access token from GitHub', 'error': token_json}), 400

    access_token = token_json['access_token']
    
    # Get GitHub user info
    user_response = requests.get('https://api.github.com/user', 
                                headers={'Authorization': f'token {access_token}'})
    github_user = user_response.json()
    
    if 'id' not in github_user:
        return jsonify({'message': 'Failed to get GitHub user info'}), 400

    # This endpoint can't use JWT as the user isn't logged in yet through our system
    # In a real implementation, we'd need to handle this differently
    # For now, let's assume there's a temporary session or we handle it post-authentication
    
    # Return the tokens for frontend to handle the next step
    return jsonify({
        'github_user': github_user,
        'access_token': access_token,
        'message': 'GitHub connection successful, please complete the integration on the frontend'
    })


@github_bp.route('/complete-integration', methods=['POST'])
@jwt_required()
def complete_github_integration():
    """Complete GitHub integration by storing tokens in database"""
    try:
        user_id = int(get_jwt_identity())
        data = request.get_json()
        
        required_fields = ['access_token', 'github_user']
        for field in required_fields:
            if field not in data:
                return jsonify({'message': f'{field} is required'}), 400
        
        access_token = data['access_token']
        github_user = data['github_user']
        
        # Check if integration already exists for this user
        existing_integration = GitHubIntegration.query.filter_by(user_id=user_id).first()
        
        if existing_integration:
            # Update existing integration
            existing_integration.access_token = access_token
            existing_integration.github_user_id = str(github_user['id'])
            existing_integration.github_username = github_user.get('login', '')
            existing_integration.scopes = '["repo", "user:email"]'  # Default scopes
            existing_integration.token_expires_at = datetime.utcnow() + timedelta(hours=8)  # Assuming token doesn't expire
            existing_integration.is_active = True
            existing_integration.updated_at = datetime.utcnow()
        else:
            # Create new integration
            integration = GitHubIntegration(
                user_id=user_id,
                access_token=access_token,
                github_user_id=str(github_user['id']),
                github_username=github_user.get('login', ''),
                scopes='["repo", "user:email"]',  # Store as JSON string
                token_expires_at=datetime.utcnow() + timedelta(hours=8)  # Assuming token doesn't expire in this mock
            )
            db.session.add(integration)
        
        db.session.commit()
        
        return jsonify({
            'message': 'GitHub integration completed successfully',
            'integration': existing_integration.to_dict() if existing_integration else integration.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': 'Failed to complete GitHub integration', 'error': str(e)}), 500


@github_bp.route('/integration', methods=['GET'])
@jwt_required()
def get_github_integration():
    """Get current GitHub integration status"""
    try:
        user_id = int(get_jwt_identity())
        
        integration = GitHubIntegration.query.filter_by(user_id=user_id, is_active=True).first()
        
        if not integration:
            return jsonify({'message': 'GitHub not connected'}), 404
        
        return jsonify({'integration': integration.to_dict()}), 200
        
    except Exception as e:
        return jsonify({'message': 'Failed to get GitHub integration', 'error': str(e)}), 500


@github_bp.route('/integration', methods=['DELETE'])
@jwt_required()
def remove_github_integration():
    """Remove GitHub integration"""
    try:
        user_id = int(get_jwt_identity())
        
        integration = GitHubIntegration.query.filter_by(user_id=user_id).first()
        
        if not integration:
            return jsonify({'message': 'GitHub not connected'}), 404
        
        integration.is_active = False
        db.session.commit()
        
        return jsonify({'message': 'GitHub integration removed successfully'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': 'Failed to remove GitHub integration', 'error': str(e)}), 500


@github_bp.route('/repos', methods=['GET'])
@jwt_required()
def get_github_repos():
    """Get user's GitHub repositories"""
    try:
        user_id = int(get_jwt_identity())
        
        integration = GitHubIntegration.query.filter_by(user_id=user_id, is_active=True).first()
        if not integration:
            return jsonify({'message': 'GitHub integration required'}), 401

        # Use the stored access token to fetch user's repositories
        headers = {'Authorization': f'token {integration.access_token}'}
        repos_response = requests.get('https://api.github.com/user/repos', headers=headers)
        
        if repos_response.status_code != 200:
            return jsonify({'message': 'Failed to fetch repositories from GitHub'}), 400
        
        github_repos = repos_response.json()
        
        # Get existing repos in our database for this user
        existing_repos = GitHubRepo.query.filter_by(user_id=user_id).all()
        existing_repo_ids = {str(repo.github_id) for repo in existing_repos}
        
        # Add or update repos in our database
        for github_repo in github_repos:
            if str(github_repo['id']) not in existing_repo_ids:
                # Add new repo to database
                repo = GitHubRepo(
                    user_id=user_id,
                    name=github_repo['name'],
                    full_name=github_repo['full_name'],
                    owner=github_repo['owner']['login'],
                    github_id=str(github_repo['id']),
                    url=github_repo['html_url'],
                    description=github_repo.get('description', ''),
                    is_private=github_repo['private']
                )
                db.session.add(repo)
        
        db.session.commit()
        
        # Return repos from our database
        user_repos = GitHubRepo.query.filter_by(user_id=user_id, is_active=True).all()
        
        return jsonify({
            'repos': [repo.to_dict() for repo in user_repos],
            'message': f'Fetched {len(user_repos)} repositories from GitHub'
        }), 200
        
    except Exception as e:
        return jsonify({'message': 'Failed to get GitHub repositories', 'error': str(e)}), 500


@github_bp.route('/repos/<int:repo_id>/files', methods=['GET'])
@jwt_required()
def get_repo_files(repo_id):
    """Get files from a specific GitHub repository"""
    try:
        user_id = int(get_jwt_identity())
        
        repo = GitHubRepo.query.filter_by(id=repo_id, user_id=user_id, is_active=True).first()
        if not repo:
            return jsonify({'message': 'Repository not found or access denied'}), 404
        
        integration = GitHubIntegration.query.filter_by(user_id=user_id, is_active=True).first()
        if not integration:
            return jsonify({'message': 'GitHub integration required'}), 401

        # Get repository contents (main branch by default)
        headers = {'Authorization': f'token {integration.access_token}'}
        contents_url = f'https://api.github.com/repos/{repo.owner}/{repo.name}/contents'
        response = requests.get(contents_url, headers=headers)
        
        if response.status_code != 200:
            return jsonify({'message': 'Failed to fetch repository contents from GitHub'}), 400

        contents = response.json()
        
        # Filter for code files
        code_extensions = {'.py', '.js', '.java', '.cpp', '.c', '.h', '.html', '.css', '.ts', '.tsx', '.sql', '.php', '.rb', '.go', '.rs'}
        code_files = []
        
        for item in contents:
            if item['type'] == 'file':
                # Extract file extension
                import os
                _, ext = os.path.splitext(item['name'])
                if ext.lower() in code_extensions:
                    code_files.append({
                        'name': item['name'],
                        'path': item['path'],
                        'sha': item['sha'],
                        'download_url': item['download_url'],
                        'type': item['type'],
                        'size': item['size']
                    })

        return jsonify({
            'repo_name': repo.name,
            'files': code_files,
            'file_count': len(code_files)
        }), 200
        
    except Exception as e:
        return jsonify({'message': 'Failed to get repository files', 'error': str(e)}), 500


@github_bp.route('/repos/<int:repo_id>/pull-requests', methods=['GET'])
@jwt_required()
def get_repo_pull_requests(repo_id):
    """Get pull requests from a specific GitHub repository"""
    try:
        user_id = int(get_jwt_identity())
        
        repo = GitHubRepo.query.filter_by(id=repo_id, user_id=user_id, is_active=True).first()
        if not repo:
            return jsonify({'message': 'Repository not found or access denied'}), 404
        
        integration = GitHubIntegration.query.filter_by(user_id=user_id, is_active=True).first()
        if not integration:
            return jsonify({'message': 'GitHub integration required'}), 401

        # Get repository pull requests
        headers = {'Authorization': f'token {integration.access_token}'}
        pr_url = f'https://api.github.com/repos/{repo.owner}/{repo.name}/pulls?state=open'
        response = requests.get(pr_url, headers=headers)
        
        if response.status_code != 200:
            return jsonify({'message': 'Failed to fetch pull requests from GitHub'}), 400

        pull_requests = response.json()
        
        simplified_prs = []
        for pr in pull_requests:
            simplified_prs.append({
                'id': pr['id'],
                'number': pr['number'],
                'title': pr['title'],
                'state': pr['state'],
                'created_at': pr['created_at'],
                'updated_at': pr['updated_at'],
                'url': pr['html_url'],
                'user': {
                    'login': pr['user']['login'],
                    'avatar_url': pr['user']['avatar_url']
                },
                'draft': pr.get('draft', False)
            })

        return jsonify({
            'repo_name': repo.name,
            'pull_requests': simplified_prs,
            'count': len(simplified_prs)
        }), 200
        
    except Exception as e:
        return jsonify({'message': 'Failed to get repository pull requests', 'error': str(e)}), 500


@github_bp.route('/repos/<int:repo_id>/review-pull-request/<int:pr_number>', methods=['POST'])
@jwt_required()
def review_pull_request(repo_id, pr_number):
    """Review a specific pull request"""
    try:
        user_id = int(get_jwt_identity())
        
        repo = GitHubRepo.query.filter_by(id=repo_id, user_id=user_id, is_active=True).first()
        if not repo:
            return jsonify({'message': 'Repository not found or access denied'}), 404
        
        integration = GitHubIntegration.query.filter_by(user_id=user_id, is_active=True).first()
        if not integration:
            return jsonify({'message': 'GitHub integration required'}), 401

        # Get the pull request details
        headers = {'Authorization': f'token {integration.access_token}'}
        pr_url = f'https://api.github.com/repos/{repo.owner}/{repo.name}/pulls/{pr_number}'
        pr_response = requests.get(pr_url, headers=headers)
        
        if pr_response.status_code != 200:
            return jsonify({'message': 'Failed to fetch pull request from GitHub'}), 400

        pr_data = pr_response.json()
        
        # Also get the files in the pull request
        files_url = f'https://api.github.com/repos/{repo.owner}/{repo.name}/pulls/{pr_number}/files'
        files_response = requests.get(files_url, headers=headers)
        
        if files_response.status_code != 200:
            return jsonify({'message': 'Failed to fetch pull request files from GitHub'}), 400

        pr_files = files_response.json()
        
        # For now, just return the PR data and files
        # In a real implementation, we would perform AI analysis on the changes
        result = {
            'pull_request': {
                'number': pr_data['number'],
                'title': pr_data['title'],
                'body': pr_data['body'],
                'state': pr_data['state'],
                'created_at': pr_data['created_at'],
                'updated_at': pr_data['updated_at'],
                'url': pr_data['html_url'],
                'user': {
                    'login': pr_data['user']['login']
                }
            },
            'files_changed': len(pr_files),
            'changed_files': []
        }
        
        for file in pr_files:
            result['changed_files'].append({
                'filename': file['filename'],
                'status': file['status'],  # added, modified, removed
                'additions': file['additions'],
                'deletions': file['deletions'],
                'changes': file['changes'],
                'raw_url': file['raw_url'],
                'contents_url': file['contents_url']
            })

        return jsonify(result), 200
        
    except Exception as e:
        return jsonify({'message': f'Failed to review pull request: {str(e)}'}), 500