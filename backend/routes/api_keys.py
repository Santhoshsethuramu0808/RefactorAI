"""
API Keys - programmatic access for CI/CD pipelines and integrations
GET    /api/api-keys          - list user's keys (masked)
POST   /api/api-keys          - create new key (full key returned once)
DELETE /api/api-keys/:key_id  - revoke key
"""
import os
import hashlib
import secrets
from datetime import datetime, timezone

from bson import ObjectId
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity

from utils.mongodb_utils import get_api_keys_collection

api_keys_bp = Blueprint('api_keys_bp', __name__)


def _hash_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode()).hexdigest()


@api_keys_bp.route('', methods=['GET'])
@jwt_required()
def list_keys():
    uid = get_jwt_identity()
    keys = list(get_api_keys_collection().find(
        {'user_id': ObjectId(uid), 'is_active': True},
        {'key_hash': 0}  # never return the hash
    ))
    result = []
    for k in keys:
        result.append({
            'id': str(k['_id']),
            'name': k.get('name', ''),
            'key_prefix': k.get('key_prefix', ''),
            'last_used_at': k['last_used_at'].isoformat() if k.get('last_used_at') else None,
            'created_at': k['created_at'].isoformat(),
        })
    return jsonify({'api_keys': result}), 200


@api_keys_bp.route('', methods=['POST'])
@jwt_required()
def create_key():
    uid = get_jwt_identity()
    data = request.get_json() or {}
    name = (data.get('name') or '').strip()
    if not name:
        return jsonify({'error': 'name is required'}), 400
    if len(name) > 64:
        return jsonify({'error': 'name too long (max 64 chars)'}), 400

    # Enforce max 10 active keys per user
    existing = get_api_keys_collection().count_documents({'user_id': ObjectId(uid), 'is_active': True})
    if existing >= 10:
        return jsonify({'error': 'Maximum of 10 API keys allowed. Revoke one first.'}), 429

    raw_key = 'rai_' + secrets.token_hex(20)   # 44 chars total, unique prefix
    key_prefix = raw_key[:12] + '...'
    now = datetime.now(timezone.utc)

    doc = {
        'user_id': ObjectId(uid),
        'name': name,
        'key_prefix': key_prefix,
        'key_hash': _hash_key(raw_key),
        'is_active': True,
        'last_used_at': None,
        'created_at': now,
    }
    result = get_api_keys_collection().insert_one(doc)

    return jsonify({
        'id': str(result.inserted_id),
        'name': name,
        'key_prefix': key_prefix,
        'key': raw_key,          # returned ONCE — user must copy it
        'created_at': now.isoformat(),
        'message': 'Copy this key now — it will not be shown again.',
    }), 201


@api_keys_bp.route('/<key_id>', methods=['DELETE'])
@jwt_required()
def revoke_key(key_id):
    uid = get_jwt_identity()
    try:
        oid = ObjectId(key_id)
    except Exception:
        return jsonify({'error': 'Invalid key ID'}), 400

    res = get_api_keys_collection().update_one(
        {'_id': oid, 'user_id': ObjectId(uid)},
        {'$set': {'is_active': False}}
    )
    if res.matched_count == 0:
        return jsonify({'error': 'Key not found'}), 404
    return jsonify({'message': 'API key revoked'}), 200


def verify_api_key(raw_key: str):
    """
    Middleware helper: verify an API key and return the user_id string if valid.
    Returns None if invalid.
    Usage in routes: add  X-API-Key: <key>  header.
    """
    if not raw_key or not raw_key.startswith('rai_'):
        return None
    key_hash = _hash_key(raw_key)
    col = get_api_keys_collection()
    doc = col.find_one({'key_hash': key_hash, 'is_active': True})
    if not doc:
        return None
    # Update last_used_at (best-effort)
    col.update_one({'_id': doc['_id']}, {'$set': {'last_used_at': datetime.now(timezone.utc)}})
    return str(doc['user_id'])
