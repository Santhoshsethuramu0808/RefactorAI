from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
import requests
import hmac
import hashlib
import logging
import os
import base64
from datetime import datetime

from services.factory import ServiceFactory
from exceptions.base_exception import BaseAIReviewerException

logger = logging.getLogger("refactorai.github")

github_bp = Blueprint('github_bp', __name__)


def _get_fernet():
    """Return a Fernet cipher derived from SECRET_KEY, or None if key is unset/default."""
    try:
        from cryptography.fernet import Fernet
        secret = os.getenv('SECRET_KEY', '')
        if not secret or secret in ('dev-secret-key', 'dev-secret-key-change-in-production'):
            return None
        key_bytes = hashlib.sha256(secret.encode()).digest()
        return Fernet(base64.urlsafe_b64encode(key_bytes))
    except Exception:
        return None


def _encrypt_token(token: str) -> str:
    cipher = _get_fernet()
    if cipher is None:
        return token
    return cipher.encrypt(token.encode()).decode()


def _decrypt_token(value: str) -> str:
    cipher = _get_fernet()
    if cipher is None:
        return value
    try:
        return cipher.decrypt(value.encode()).decode()
    except Exception:
        return value  # legacy plaintext token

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
        user_oid = ObjectId(current_user_id)
        existing_integration = collection.find_one({'user_id': user_oid})

        integration_data = {
            'user_id': user_oid,
            'github_user_id': user_data['id'],
            'github_username': user_data['login'],
            'access_token': _encrypt_token(github_token),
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
            collection.insert_one(integration_data)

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
        logger.exception(f"Error in connect_github: {e}")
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
    
    github_token = _decrypt_token(integration.get('access_token', ''))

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
        
    github_token = _decrypt_token(integration.get('access_token', ''))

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

def _get_github_token(user_id):
    """Retrieve and decrypt the stored GitHub access token for a user."""
    from utils.mongodb_utils import get_github_integrations_collection
    from bson import ObjectId
    integration = get_github_integrations_collection().find_one({'user_id': ObjectId(user_id)})
    if not integration:
        return None
    return _decrypt_token(integration.get('access_token', ''))


def _github_headers(token):
    return {'Authorization': f'token {token}', 'Accept': 'application/vnd.github.v3+json'}


@github_bp.route('/review-request', methods=['POST'])
@jwt_required()
def request_github_review():
    """
    Review a GitHub Pull Request using AI.
    POST /api/github/review-request
    Body: { owner, repo, pull_request_number, review_type? }

    Flow:
    1. Fetch changed files from GitHub PR diff
    2. Concatenate relevant file contents (up to 40 KB total)
    3. Submit to AI review worker
    4. Return review_id for SSE streaming
    """
    current_user_id = get_jwt_identity()
    data = request.get_json() or {}

    required_fields = ['owner', 'repo', 'pull_request_number']
    for field in required_fields:
        if field not in data:
            return jsonify({'error': f'{field} is required'}), 400

    owner = data['owner']
    repo = data['repo']
    pr_number = data['pull_request_number']
    review_type = data.get('review_type', 'deep')

    github_token = _get_github_token(current_user_id)
    if not github_token:
        return jsonify({'error': 'GitHub not connected. Connect your account in Settings.'}), 400

    headers = _github_headers(github_token)

    try:
        # Step 1: Fetch PR metadata
        pr_resp = requests.get(
            f'https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}',
            headers=headers, timeout=15
        )
        if pr_resp.status_code != 200:
            return jsonify({'error': f'GitHub API error: {pr_resp.status_code}'}), pr_resp.status_code

        pr_data = pr_resp.json()
        pr_title = pr_data.get('title', f'PR #{pr_number}')

        # Step 2: Fetch changed files list
        files_resp = requests.get(
            f'https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}/files',
            headers=headers, timeout=15
        )
        if files_resp.status_code != 200:
            return jsonify({'error': 'Failed to fetch PR files'}), 502

        pr_files = files_resp.json()

        # Step 3: Build a consolidated diff/code snippet (max 40 KB)
        MAX_BYTES = 40_000
        code_parts = []
        total_bytes = 0
        primary_language = 'unknown'

        for f in pr_files:
            status = f.get('status')  # added, modified, removed
            if status == 'removed':
                continue
            filename = f.get('filename', '')
            patch = f.get('patch', '')  # unified diff
            if not patch:
                continue

            ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''
            ext_to_lang = {
                'py': 'python', 'js': 'javascript', 'ts': 'typescript',
                'java': 'java', 'cpp': 'cpp', 'c': 'c', 'cs': 'csharp',
                'php': 'php', 'go': 'go', 'rb': 'ruby', 'html': 'html',
                'css': 'css', 'sql': 'sql',
            }
            lang = ext_to_lang.get(ext, ext or 'unknown')
            if primary_language == 'unknown' and lang != 'unknown':
                primary_language = lang

            chunk = f"// File: {filename} ({status})\n{patch}\n\n"
            chunk_bytes = len(chunk.encode())
            if total_bytes + chunk_bytes > MAX_BYTES:
                break
            code_parts.append(chunk)
            total_bytes += chunk_bytes

        if not code_parts:
            return jsonify({'error': 'No reviewable diff found in this PR'}), 400

        combined_code = ''.join(code_parts)

        # Step 4: Submit to review worker
        from utils.mongodb_utils import create_code_review_document, check_and_increment_quota_atomic
        from services.review_worker_service import start_review_worker

        quota_result = check_and_increment_quota_atomic(current_user_id)
        if not quota_result['success']:
            return jsonify({
                'error': 'Monthly quota exceeded',
                'message': quota_result.get('error', 'You have used your monthly quota of reviews.'),
            }), 429

        review_data = {
            'title': f"PR Review: {pr_title}",
            'filename': f"{owner}/{repo}#PR{pr_number}",
            'code': combined_code,
            'language': primary_language,
            'review_type': review_type,
        }
        review_doc = create_code_review_document(current_user_id, review_data)
        review_id = str(review_doc['_id'])

        start_review_worker(review_id)

        return jsonify({
            'message': 'PR review started',
            'review_id': review_id,
            'status': 'processing',
            'pr': {'owner': owner, 'repo': repo, 'number': pr_number, 'title': pr_title},
            'files_reviewed': len(code_parts),
        }), 202

    except Exception as e:
        logger.exception(f"Error in request_github_review: {e}")
        return jsonify({'error': f'Failed to start PR review: {str(e)}'}), 500


@github_bp.route('/webhook', methods=['POST'])
def github_webhook():
    """
    GitHub Webhook Handler with HMAC signature verification.
    POST /api/github/webhook

    Configure GITHUB_WEBHOOK_SECRET in .env and set the same secret
    in your GitHub repository/organisation webhook settings.

    Handles:
    - pull_request (opened / synchronize / reopened) → triggers AI review
    """
    # ── 1. Verify signature ───────────────────────────────────────────────
    webhook_secret = os.getenv('GITHUB_WEBHOOK_SECRET', '').strip()
    if webhook_secret:
        signature_header = request.headers.get('X-Hub-Signature-256', '')
        if not signature_header.startswith('sha256='):
            return jsonify({'error': 'Missing webhook signature'}), 401
        raw_body = request.get_data()
        expected = 'sha256=' + hmac.new(
            webhook_secret.encode(), raw_body, hashlib.sha256
        ).hexdigest()
        if not hmac.compare_digest(expected, signature_header):
            return jsonify({'error': 'Invalid webhook signature'}), 401

    event_type = request.headers.get('X-GitHub-Event', 'unknown')
    payload = request.get_json(silent=True) or {}

    logger.info("GitHub webhook received: event=%s action=%s", event_type, payload.get('action'))

    # ── 2. Handle pull_request events ────────────────────────────────────
    if event_type == 'pull_request' and payload.get('action') in ('opened', 'synchronize', 'reopened'):
        pr = payload.get('pull_request', {})
        repo_data = payload.get('repository', {})
        owner = repo_data.get('owner', {}).get('login', '')
        repo = repo_data.get('name', '')
        pr_number = pr.get('number')
        sender_login = payload.get('sender', {}).get('login', '')

        if owner and repo and pr_number:
            # Find a user with this GitHub username
            from utils.mongodb_utils import get_users_collection
            user_doc = get_users_collection().find_one(
                {'github_username': sender_login},
                {'_id': 1}
            )
            if user_doc:
                # Trigger review asynchronously
                import threading
                def _trigger():
                    try:
                        from utils.mongodb_utils import (
                            check_and_increment_quota_atomic,
                            create_code_review_document,
                            get_github_integrations_collection,
                        )
                        from services.review_worker_service import start_review_worker
                        from bson import ObjectId

                        uid = str(user_doc['_id'])
                        integration = get_github_integrations_collection().find_one(
                            {'user_id': ObjectId(uid)}
                        )
                        token = _decrypt_token(integration.get('access_token', '')) if integration else None
                        if not token:
                            return

                        hdrs = _github_headers(token)
                        files_resp = requests.get(
                            f'https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}/files',
                            headers=hdrs, timeout=15
                        )
                        if files_resp.status_code != 200:
                            return

                        MAX_BYTES = 40_000
                        code_parts, total_bytes, primary_lang = [], 0, 'unknown'
                        ext_map = {
                            'py': 'python', 'js': 'javascript', 'ts': 'typescript',
                            'java': 'java', 'cpp': 'cpp', 'c': 'c',
                        }
                        for f in files_resp.json():
                            if f.get('status') == 'removed':
                                continue
                            patch = f.get('patch', '')
                            if not patch:
                                continue
                            ext = f.get('filename', '').rsplit('.', 1)[-1].lower()
                            if primary_lang == 'unknown':
                                primary_lang = ext_map.get(ext, ext or 'unknown')
                            chunk = f"// {f['filename']}\n{patch}\n\n"
                            b = len(chunk.encode())
                            if total_bytes + b > MAX_BYTES:
                                break
                            code_parts.append(chunk)
                            total_bytes += b

                        if not code_parts:
                            return

                        quota_result = check_and_increment_quota_atomic(uid)
                        if not quota_result['success']:
                            return

                        review_doc = create_code_review_document(uid, {
                            'title': f"Webhook PR: {owner}/{repo}#{pr_number}",
                            'filename': f"{owner}/{repo}#PR{pr_number}",
                            'code': ''.join(code_parts),
                            'language': primary_lang,
                            'review_type': 'deep',
                        })
                        start_review_worker(str(review_doc['_id']))
                    except Exception as exc:
                        logger.exception("Webhook-triggered review failed: %s", exc)

                threading.Thread(target=_trigger, daemon=True).start()

    return jsonify({'received': True, 'event': event_type}), 202