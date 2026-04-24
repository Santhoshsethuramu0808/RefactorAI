import hashlib
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from bson import ObjectId
from datetime import datetime, timezone, timedelta

from utils.mongodb_utils import get_schedules_collection, create_code_review_document

schedules_bp = Blueprint('schedules_bp', __name__)

VALID_LANGUAGES = {'python', 'javascript', 'java', 'cpp', 'php', 'html', 'css', 'sql'}
VALID_REVIEW_TYPES = {'quick', 'deep', 'security', 'performance', 'bugfix'}
VALID_FREQUENCIES = {'daily', 'weekly', 'monthly'}


def _compute_next_run(frequency):
    now = datetime.now(timezone.utc)
    if frequency == 'daily':
        return now + timedelta(days=1)
    elif frequency == 'weekly':
        return now + timedelta(days=7)
    else:
        return now + timedelta(days=30)


def _serialize(doc):
    return {
        'id': str(doc['_id']),
        'name': doc['name'],
        'code': doc['code'],
        'language': doc['language'],
        'review_type': doc['review_type'],
        'frequency': doc['frequency'],
        'is_active': doc.get('is_active', True),
        'last_run_at': doc['last_run_at'].isoformat() if doc.get('last_run_at') else None,
        'next_run_at': doc['next_run_at'].isoformat() if doc.get('next_run_at') else None,
        'run_count': doc.get('run_count', 0),
        'last_review_id': doc.get('last_review_id'),
        'created_at': doc['created_at'].isoformat(),
        'updated_at': doc['updated_at'].isoformat(),
    }


@schedules_bp.route('/', methods=['GET'])
@jwt_required()
def list_schedules():
    uid = get_jwt_identity()
    docs = list(get_schedules_collection().find({'user_id': ObjectId(uid)}).sort('created_at', -1))
    return jsonify({'schedules': [_serialize(d) for d in docs]}), 200


@schedules_bp.route('/', methods=['POST'])
@jwt_required()
def create_schedule():
    uid = get_jwt_identity()
    data = request.get_json() or {}

    name = (data.get('name') or '').strip()
    if not name or len(name) < 2 or len(name) > 100:
        return jsonify({'error': 'name must be 2–100 characters'}), 400

    code = (data.get('code') or '').strip()
    if not code or len(code) < 10 or len(code) > 10000:
        return jsonify({'error': 'code must be 10–10000 characters'}), 400

    language = (data.get('language') or '').strip().lower()
    if language not in VALID_LANGUAGES:
        return jsonify({'error': f'language must be one of: {", ".join(sorted(VALID_LANGUAGES))}'}), 400

    review_type = (data.get('review_type') or '').strip().lower()
    if review_type not in VALID_REVIEW_TYPES:
        return jsonify({'error': f'review_type must be one of: {", ".join(sorted(VALID_REVIEW_TYPES))}'}), 400

    frequency = (data.get('frequency') or '').strip().lower()
    if frequency not in VALID_FREQUENCIES:
        return jsonify({'error': f'frequency must be one of: {", ".join(sorted(VALID_FREQUENCIES))}'}), 400

    now = datetime.now(timezone.utc)
    doc = {
        'user_id': ObjectId(uid),
        'name': name,
        'code': code,
        'language': language,
        'review_type': review_type,
        'frequency': frequency,
        'is_active': bool(data.get('is_active', True)),
        'last_run_at': None,
        'next_run_at': _compute_next_run(frequency),
        'run_count': 0,
        'last_review_id': None,
        'code_hash': hashlib.sha256(code.encode()).hexdigest(),
        'created_at': now,
        'updated_at': now,
    }
    inserted = get_schedules_collection().insert_one(doc)
    doc['_id'] = inserted.inserted_id
    return jsonify({'message': 'Schedule created', 'schedule': _serialize(doc)}), 201


@schedules_bp.route('/<schedule_id>', methods=['GET'])
@jwt_required()
def get_schedule(schedule_id):
    uid = get_jwt_identity()
    try:
        oid = ObjectId(schedule_id)
    except Exception:
        return jsonify({'error': 'Invalid schedule ID'}), 400
    doc = get_schedules_collection().find_one({'_id': oid, 'user_id': ObjectId(uid)})
    if not doc:
        return jsonify({'error': 'Schedule not found'}), 404
    return jsonify(_serialize(doc)), 200


@schedules_bp.route('/<schedule_id>', methods=['PUT'])
@jwt_required()
def update_schedule(schedule_id):
    uid = get_jwt_identity()
    try:
        oid = ObjectId(schedule_id)
    except Exception:
        return jsonify({'error': 'Invalid schedule ID'}), 400

    doc = get_schedules_collection().find_one({'_id': oid, 'user_id': ObjectId(uid)})
    if not doc:
        return jsonify({'error': 'Schedule not found'}), 404

    data = request.get_json() or {}
    updates = {'updated_at': datetime.now(timezone.utc)}

    if 'name' in data:
        name = (data['name'] or '').strip()
        if not name or len(name) < 2 or len(name) > 100:
            return jsonify({'error': 'name must be 2–100 characters'}), 400
        updates['name'] = name

    if 'code' in data:
        code = (data['code'] or '').strip()
        if not code or len(code) < 10 or len(code) > 10000:
            return jsonify({'error': 'code must be 10–10000 characters'}), 400
        updates['code'] = code
        updates['code_hash'] = hashlib.sha256(code.encode()).hexdigest()

    if 'language' in data:
        language = (data['language'] or '').strip().lower()
        if language not in VALID_LANGUAGES:
            return jsonify({'error': f'language must be one of: {", ".join(sorted(VALID_LANGUAGES))}'}), 400
        updates['language'] = language

    if 'review_type' in data:
        review_type = (data['review_type'] or '').strip().lower()
        if review_type not in VALID_REVIEW_TYPES:
            return jsonify({'error': f'review_type must be one of: {", ".join(sorted(VALID_REVIEW_TYPES))}'}), 400
        updates['review_type'] = review_type

    if 'frequency' in data:
        frequency = (data['frequency'] or '').strip().lower()
        if frequency not in VALID_FREQUENCIES:
            return jsonify({'error': f'frequency must be one of: {", ".join(sorted(VALID_FREQUENCIES))}'}), 400
        updates['frequency'] = frequency
        updates['next_run_at'] = _compute_next_run(frequency)

    if 'is_active' in data:
        updates['is_active'] = bool(data['is_active'])

    get_schedules_collection().update_one({'_id': oid}, {'$set': updates})
    updated = get_schedules_collection().find_one({'_id': oid})
    return jsonify({'message': 'Schedule updated', 'schedule': _serialize(updated)}), 200


@schedules_bp.route('/<schedule_id>', methods=['DELETE'])
@jwt_required()
def delete_schedule(schedule_id):
    uid = get_jwt_identity()
    try:
        oid = ObjectId(schedule_id)
    except Exception:
        return jsonify({'error': 'Invalid schedule ID'}), 400
    doc = get_schedules_collection().find_one({'_id': oid, 'user_id': ObjectId(uid)})
    if not doc:
        return jsonify({'error': 'Schedule not found'}), 404
    get_schedules_collection().delete_one({'_id': oid})
    return jsonify({'message': 'Schedule deleted'}), 200


@schedules_bp.route('/<schedule_id>/run', methods=['POST'])
@jwt_required()
def run_schedule_now(schedule_id):
    uid = get_jwt_identity()
    try:
        oid = ObjectId(schedule_id)
    except Exception:
        return jsonify({'error': 'Invalid schedule ID'}), 400

    doc = get_schedules_collection().find_one({'_id': oid, 'user_id': ObjectId(uid)})
    if not doc:
        return jsonify({'error': 'Schedule not found'}), 404

    # Skip if code hasn't changed since the last successful run
    current_hash = hashlib.sha256(doc['code'].encode()).hexdigest()
    if doc.get('code_hash') == current_hash and doc.get('run_count', 0) > 0:
        return jsonify({
            'message': 'Code is unchanged since the last review — skipping to avoid duplicate analysis.',
            'skipped': True,
            'last_review_id': doc.get('last_review_id'),
        }), 200

    review_doc = create_code_review_document(uid, {
        'title': doc['name'],
        'filename': f"{doc['name'].replace(' ', '_').lower()}.{doc['language'][:3]}",
        'code': doc['code'],
        'language': doc['language'],
        'review_type': doc['review_type'],
    })
    review_id = str(review_doc['_id'])

    from services.review_worker_service import start_review_worker
    start_review_worker(review_id)

    now = datetime.now(timezone.utc)
    get_schedules_collection().update_one({'_id': oid}, {'$set': {
        'last_run_at': now,
        'last_review_id': review_id,
        'next_run_at': _compute_next_run(doc['frequency']),
        'code_hash': current_hash,
        'updated_at': now,
    }, '$inc': {'run_count': 1}})

    return jsonify({'message': 'Review started', 'review_id': review_id}), 200
