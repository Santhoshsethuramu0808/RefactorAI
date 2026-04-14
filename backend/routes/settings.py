from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from bson import ObjectId
from utils.mongodb_utils import get_users_collection

settings_bp = Blueprint('settings_bp', __name__)

VALID_PROVIDERS = {'groq', 'openai', 'anthropic'}


@settings_bp.route('/ai-provider', methods=['GET'])
@jwt_required()
def get_ai_provider():
    current_user_id = get_jwt_identity()
    user = get_users_collection().find_one({'_id': ObjectId(current_user_id)}, {'ai_provider': 1, 'custom_ai_api_key': 1})
    if not user:
        return jsonify({'error': 'User not found'}), 404
    return jsonify({
        'provider': user.get('ai_provider', 'groq'),
        'has_custom_key': bool(user.get('custom_ai_api_key'))
    }), 200


@settings_bp.route('/ai-provider', methods=['PUT'])
@jwt_required()
def update_ai_provider():
    current_user_id = get_jwt_identity()
    data = request.get_json() or {}

    provider = (data.get('provider') or '').strip().lower()
    if provider not in VALID_PROVIDERS:
        return jsonify({'error': f'provider must be one of: {", ".join(sorted(VALID_PROVIDERS))}'}), 400

    update_fields = {'ai_provider': provider}

    api_key = (data.get('api_key') or '').strip()
    if api_key:
        update_fields['custom_ai_api_key'] = api_key
    elif data.get('clear_key'):
        update_fields['custom_ai_api_key'] = None

    get_users_collection().update_one({'_id': ObjectId(current_user_id)}, {'$set': update_fields})

    return jsonify({'message': 'AI provider updated', 'provider': provider}), 200
