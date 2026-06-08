"""
API Keys - programmatic access for CI/CD pipelines and integrations
GET    /api/api-keys                  - list user's keys (masked)
POST   /api/api-keys                  - create new key (full key returned once)
DELETE /api/api-keys/:key_id          - revoke key
GET    /api/api-keys/:key_id/usage    - per-key usage stats (user)
"""
import os
import hashlib
import hmac
import secrets
from datetime import datetime, timezone, timedelta

from bson import ObjectId
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity

from utils.mongodb_utils import get_api_keys_collection, get_db

api_keys_bp = Blueprint('api_keys_bp', __name__)

EXPIRY_OPTIONS = {
    30:  '30 days',
    90:  '90 days',
    180: '6 months',
    365: '1 year',
}


def _hash_key(raw_key: str) -> str:
    secret = os.getenv('SECRET_KEY', '').encode()
    return hmac.new(secret, raw_key.encode(), hashlib.sha256).hexdigest()


def _get_usage_collection():
    return get_db().api_key_usage


# ── List keys ────────────────────────────────────────────────────────────────

@api_keys_bp.route('', methods=['GET'])
@jwt_required()
def list_keys():
    uid = get_jwt_identity()
    keys = list(get_api_keys_collection().find(
        {'user_id': ObjectId(uid), 'is_active': True},
        {'key_hash': 0}
    ))
    now = datetime.now(timezone.utc)
    result = []
    for k in keys:
        expires_at = k.get('expires_at')
        days_left = None
        if expires_at:
            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=timezone.utc)
            delta = (expires_at - now).days
            days_left = max(delta, 0)

        result.append({
            'id':           str(k['_id']),
            'name':         k.get('name', ''),
            'key_prefix':   k.get('key_prefix', ''),
            'last_used_at': k['last_used_at'].isoformat() if k.get('last_used_at') else None,
            'created_at':   k['created_at'].isoformat(),
            'expires_at':   expires_at.isoformat() if expires_at else None,
            'days_left':    days_left,
            'usage_count':  k.get('usage_count', 0),
        })
    return jsonify({'api_keys': result}), 200


# ── Create key ───────────────────────────────────────────────────────────────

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

    # Optional expiry in days (30 / 90 / 180 / 365 / null = no expiry)
    expires_in_days = data.get('expires_in_days')
    expires_at = None
    if expires_in_days is not None:
        try:
            expires_in_days = int(expires_in_days)
            if expires_in_days not in EXPIRY_OPTIONS:
                return jsonify({'error': f'expires_in_days must be one of {list(EXPIRY_OPTIONS)}'}), 400
            expires_at = datetime.now(timezone.utc) + timedelta(days=expires_in_days)
        except (ValueError, TypeError):
            return jsonify({'error': 'expires_in_days must be an integer'}), 400

    # Enforce max 10 active keys per user
    existing = get_api_keys_collection().count_documents({'user_id': ObjectId(uid), 'is_active': True})
    if existing >= 10:
        return jsonify({'error': 'Maximum of 10 API keys allowed. Revoke one first.'}), 429

    raw_key    = 'rai_' + secrets.token_hex(20)
    key_prefix = raw_key[:12] + '...'
    now        = datetime.now(timezone.utc)

    doc = {
        'user_id':     ObjectId(uid),
        'name':        name,
        'key_prefix':  key_prefix,
        'key_hash':    _hash_key(raw_key),
        'is_active':   True,
        'last_used_at': None,
        'created_at':  now,
        'expires_at':  expires_at,
        'usage_count': 0,
    }
    result = get_api_keys_collection().insert_one(doc)

    return jsonify({
        'id':          str(result.inserted_id),
        'name':        name,
        'key_prefix':  key_prefix,
        'key':         raw_key,
        'created_at':  now.isoformat(),
        'expires_at':  expires_at.isoformat() if expires_at else None,
        'message':     'Copy this key now — it will not be shown again.',
    }), 201


# ── Revoke key ───────────────────────────────────────────────────────────────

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


# ── Per-key usage stats ───────────────────────────────────────────────────────

@api_keys_bp.route('/<key_id>/usage', methods=['GET'])
@jwt_required()
def key_usage(key_id):
    uid = get_jwt_identity()
    try:
        oid = ObjectId(key_id)
    except Exception:
        return jsonify({'error': 'Invalid key ID'}), 400

    key_doc = get_api_keys_collection().find_one(
        {'_id': oid, 'user_id': ObjectId(uid)},
        {'key_hash': 0}
    )
    if not key_doc:
        return jsonify({'error': 'Key not found'}), 404

    # Last 30 days of calls, grouped by day
    since = datetime.now(timezone.utc) - timedelta(days=30)
    pipeline = [
        {'$match': {'key_id': oid, 'timestamp': {'$gte': since}}},
        {'$group': {
            '_id': {
                'year':  {'$year':  '$timestamp'},
                'month': {'$month': '$timestamp'},
                'day':   {'$dayOfMonth': '$timestamp'},
            },
            'count': {'$sum': 1},
        }},
        {'$sort': {'_id.year': 1, '_id.month': 1, '_id.day': 1}},
    ]
    daily = list(_get_usage_collection().aggregate(pipeline))
    daily_counts = [
        {
            'date': f"{d['_id']['year']}-{d['_id']['month']:02d}-{d['_id']['day']:02d}",
            'count': d['count'],
        }
        for d in daily
    ]

    # Endpoint breakdown
    endpoint_pipeline = [
        {'$match': {'key_id': oid}},
        {'$group': {'_id': '$endpoint', 'count': {'$sum': 1}}},
        {'$sort': {'count': -1}},
        {'$limit': 10},
    ]
    endpoints = [
        {'endpoint': e['_id'] or 'unknown', 'count': e['count']}
        for e in _get_usage_collection().aggregate(endpoint_pipeline)
    ]

    return jsonify({
        'key_id':      key_id,
        'name':        key_doc.get('name'),
        'total_calls': key_doc.get('usage_count', 0),
        'daily':       daily_counts,
        'endpoints':   endpoints,
    }), 200


# ── Middleware helper ─────────────────────────────────────────────────────────

def verify_api_key(raw_key: str):
    """
    Verify an API key and return the user_id string if valid.
    Also enforces expiry, increments usage_count, and logs the call.
    Returns None if invalid or expired.
    """
    if not raw_key or not raw_key.startswith('rai_'):
        return None

    key_hash = _hash_key(raw_key)
    col      = get_api_keys_collection()
    doc      = col.find_one({'key_hash': key_hash, 'is_active': True})
    if not doc:
        return None

    # Enforce expiry
    expires_at = doc.get('expires_at')
    if expires_at:
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if datetime.now(timezone.utc) > expires_at:
            return None   # key has expired — treat as invalid

    now = datetime.now(timezone.utc)

    # Increment counter + update last_used_at (best-effort)
    col.update_one(
        {'_id': doc['_id']},
        {
            '$set': {'last_used_at': now},
            '$inc': {'usage_count': 1},
        }
    )

    # Log the call for per-key analytics (non-blocking best-effort)
    try:
        endpoint = request.endpoint or request.path
        _get_usage_collection().insert_one({
            'key_id':    doc['_id'],
            'user_id':   doc['user_id'],
            'endpoint':  endpoint,
            'ip':        request.remote_addr,
            'timestamp': now,
        })
    except Exception:
        pass  # never block a real request due to logging failure

    return str(doc['user_id'])
