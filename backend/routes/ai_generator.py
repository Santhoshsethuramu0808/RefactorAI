from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
import requests
from datetime import datetime

ai_generator_bp = Blueprint('ai_generator', __name__)

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

@ai_generator_bp.route('/models', methods=['GET'])
@jwt_required()
def get_available_models():
    """Get list of available Groq models"""
    models = [
        {
            'id': 'llama-3.3-70b-versatile',
            'name': 'Llama 3.3 70B Versatile',
            'description': 'Best overall model for coding',
            'context_length': 131072,
            'speed': 'Fast',
            'quality': 'Very High'
        },
        {
            'id': 'llama-3.1-70b-versatile',
            'name': 'Llama 3.1 70B Versatile',
            'description': 'High quality for complex code',
            'context_length': 131072,
            'speed': 'Fast',
            'quality': 'Very High'
        },
        {
            'id': 'llama-3.1-8b-instant',
            'name': 'Llama 3.1 8B Instant',
            'description': 'Ultra-fast for simple code',
            'context_length': 131072,
            'speed': 'Very Fast',
            'quality': 'Good'
        },
        {
            'id': 'mixtral-8x7b-32768',
            'name': 'Mixtral 8x7b',
            'description': 'Great for multi-file code generation',
            'context_length': 32768,
            'speed': 'Fast',
            'quality': 'High'
        },
        {
            'id': 'gemma2-9b-it',
            'name': 'Gemma 2 9B',
            'description': 'Fast and efficient',
            'context_length': 8192,
            'speed': 'Very Fast',
            'quality': 'Good'
        }
    ]
    return jsonify({'models': models})

@ai_generator_bp.route('/generate', methods=['POST'])
@jwt_required()
def generate_code():
    """Generate code using Groq API"""
    data = request.get_json()

    user_id = get_jwt_identity()
    groq_api_key = data.get('groq_api_key')
    model = data.get('model', 'llama-3.3-70b-versatile')
    prompt = data.get('prompt')
    language = data.get('language', 'python')
    context = data.get('context', '')

    if not groq_api_key:
        return jsonify({'error': 'Groq API key is required'}), 400

    if not prompt:
        return jsonify({'error': 'Prompt is required'}), 400

    # Build the system prompt for code generation
    system_prompt = f"""You are an expert code generator. Generate clean, well-documented code based on the user's requirements.

Rules:
- Generate ONLY the code, no explanations unless asked
- Include proper comments
- Follow best practices for {language}
- Make code production-ready
- Use proper error handling
- Include type hints if applicable
- Follow PEP 8 for Python, ESLint for JavaScript"""

    try:
        # Call Groq API
        headers = {
            'Authorization': f'Bearer {groq_api_key}',
            'Content-Type': 'application/json'
        }

        payload = {
            'model': model,
            'messages': [
                {'role': 'system', 'content': system_prompt},
                {'role': 'user', 'content': f"Language: {language}\n\nTask: {prompt}\n\n{context}"}
            ],
            'temperature': 0.3,  # Lower for more deterministic code
            'max_tokens': 4096
        }

        response = requests.post(GROQ_API_URL, headers=headers, json=payload, timeout=30)
        response.raise_for_status()

        result = response.json()
        generated_code = result['choices'][0]['message']['content']

        # Extract code if it's in markdown code blocks
        if '```' in generated_code:
            # Remove markdown code blocks
            lines = generated_code.split('\n')
            code_started = False
            code_lines = []
            for line in lines:
                if line.strip().startswith('```'):
                    if not code_started:
                        code_started = True
                        continue
                    else:
                        break
                if code_started:
                    code_lines.append(line)
            generated_code = '\n'.join(code_lines)

        # Save generation history
        from utils.mongodb_utils import get_ai_generations_collection
        from bson import ObjectId

        collection = get_ai_generations_collection()
        collection.insert_one({
            'user_id': ObjectId(user_id) if isinstance(user_id, str) else user_id,
            'model': model,
            'prompt': prompt,
            'language': language,
            'generated_code': generated_code,
            'created_at': datetime.utcnow()
        })

        return jsonify({
            'code': generated_code,
            'model': model,
            'tokens_used': result.get('usage', {}).get('total_tokens', 0)
        })

    except requests.exceptions.RequestException as e:
        return jsonify({'error': f'Groq API error: {str(e)}'}), 500
    except Exception as e:
        return jsonify({'error': f'Error generating code: {str(e)}'}), 500

@ai_generator_bp.route('/push-to-github', methods=['POST'])
@jwt_required()
def push_to_github():
    """Push generated code to GitHub repository"""
    data = request.get_json()

    user_id = get_jwt_identity()
    code = data.get('code')
    repo_name = data.get('repo_name')  # username/repo-name
    file_path = data.get('file_path')
    commit_message = data.get('commit_message', 'Add generated code from AI Code Reviewer')
    branch = data.get('branch', 'main')

    if not all([code, repo_name, file_path]):
        return jsonify({'error': 'code, repo_name, and file_path are required'}), 400

    # Get user's GitHub token
    from utils.mongodb_utils import get_github_integrations_collection
    from bson import ObjectId

    github_integration = get_github_integrations_collection().find_one({
        'user_id': ObjectId(user_id) if isinstance(user_id, str) else user_id
    })

    if not github_integration:
        return jsonify({'error': 'GitHub not connected. Please connect your account in Settings.'}), 400

    github_token = github_integration.get('access_token')

    try:
        # GitHub API to get current file SHA (if exists)
        headers = {
            'Authorization': f'token {github_token}',
            'Accept': 'application/vnd.github.v3+json'
        }

        # Check if file exists
        get_url = f'https://api.github.com/repos/{repo_name}/contents/{file_path}'
        get_response = requests.get(get_url, headers=headers)

        if get_response.status_code == 200:
            # File exists, get SHA for update
            file_data = get_response.json()
            sha = file_data['sha']
            url = get_url
        else:
            # New file
            sha = None
            url = get_url

        # Prepare payload
        payload = {
            'message': commit_message,
            'content': code,  # GitHub API automatically handles base64 encoding
            'branch': branch
        }

        if sha:
            payload['sha'] = sha

        # Create or update file
        response = requests.put(url, headers=headers, json=payload)
        response.raise_for_status()

        result = response.json()

        # Log the push
        from utils.mongodb_utils import get_ai_github_pushes_collection
        pushes_collection = get_ai_github_pushes_collection()
        pushes_collection.insert_one({
            'user_id': ObjectId(user_id) if isinstance(user_id, str) else user_id,
            'repo_name': repo_name,
            'file_path': file_path,
            'branch': branch,
            'commit_sha': result.get('commit', {}).get('sha'),
            'created_at': datetime.utcnow()
        })

        return jsonify({
            'message': 'Code pushed to GitHub successfully',
            'commit_url': result.get('commit', {}).get('html_url'),
            'file_url': result.get('content', {}).get('html_url')
        })

    except requests.exceptions.RequestException as e:
        return jsonify({'error': f'GitHub API error: {str(e)}'}), 500
    except Exception as e:
        return jsonify({'error': f'Error pushing to GitHub: {str(e)}'}), 500

@ai_generator_bp.route('/history', methods=['GET'])
@jwt_required()
def get_generation_history():
    """Get user's code generation history"""
    user_id = get_jwt_identity()

    from bson import ObjectId
    from utils.mongodb_utils import get_ai_generations_collection

    collection = get_ai_generations_collection()
    generations = collection.find({
        'user_id': ObjectId(user_id) if isinstance(user_id, str) else user_id
    }).sort('created_at', -1).limit(20)

    return jsonify({
        'generations': [{
            'id': str(gen['_id']),
            'model': gen['model'],
            'prompt': gen['prompt'],
            'language': gen['language'],
            'created_at': gen['created_at'].isoformat()
        } for gen in generations]
    })
