import fnmatch
import re
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from bson import ObjectId
from datetime import datetime, timezone

from utils.mongodb_utils import get_pr_assignment_rules_collection

pr_assignment_bp = Blueprint('pr_assignment_bp', __name__)

VALID_REVIEW_TYPES = {'quick', 'deep', 'security', 'performance', 'bugfix'}
EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')


def _serialize(r):
    return {
        'id': str(r['_id']),
        'name': r['name'],
        'path_pattern': r['path_pattern'],
        'review_type': r['review_type'],
        'assignee_email': r.get('assignee_email'),
        'is_active': r.get('is_active', True),
        'created_at': r['created_at'].isoformat(),
        'updated_at': r['updated_at'].isoformat(),
    }


def _validate(data):
    name = (data.get('name') or '').strip()
    if len(name) < 2 or len(name) > 100:
        return None, 'name must be 2–100 characters'

    pattern = (data.get('path_pattern') or '').strip()
    if len(pattern) < 1 or len(pattern) > 200:
        return None, 'path_pattern must be 1–200 characters'

    review_type = (data.get('review_type') or '').strip().lower()
    if review_type not in VALID_REVIEW_TYPES:
        return None, f'review_type must be one of: {", ".join(sorted(VALID_REVIEW_TYPES))}'

    email = (data.get('assignee_email') or '').strip() or None
    if email and not EMAIL_RE.match(email):
        return None, 'assignee_email must be a valid email address'

    return {
        'name': name, 'path_pattern': pattern, 'review_type': review_type,
        'assignee_email': email, 'is_active': bool(data.get('is_active', True))
    }, None


@pr_assignment_bp.route('/rules', methods=['GET'])
@jwt_required()
def list_rules():
    uid = get_jwt_identity()
    docs = list(get_pr_assignment_rules_collection().find({'user_id': ObjectId(uid)}).sort('created_at', -1))
    return jsonify({'rules': [_serialize(d) for d in docs]}), 200


@pr_assignment_bp.route('/rules', methods=['POST'])
@jwt_required()
def create_rule():
    uid = get_jwt_identity()
    cleaned, err = _validate(request.get_json() or {})
    if err:
        return jsonify({'error': err}), 400

    now = datetime.now(timezone.utc)
    doc = {'user_id': ObjectId(uid), **cleaned, 'created_at': now, 'updated_at': now}
    result = get_pr_assignment_rules_collection().insert_one(doc)
    doc['_id'] = result.inserted_id

    # In-app notification for the user
    try:
        from utils.notifications import store_user_notification
        assignee = cleaned.get('assignee_email') or 'unassigned'
        store_user_notification(
            user_id=uid,
            title="PR Auto-Assign Rule Created",
            message=f"Rule '{cleaned['name']}' will auto-assign '{cleaned['path_pattern']}' PRs to {assignee}.",
            notification_type="pr_rule_created",
            related_id=str(result.inserted_id),
        )
    except Exception:
        pass

    return jsonify({'message': 'Rule created', 'rule': _serialize(doc)}), 201


@pr_assignment_bp.route('/rules/<rule_id>', methods=['PUT'])
@jwt_required()
def update_rule(rule_id):
    uid = get_jwt_identity()
    try:
        oid = ObjectId(rule_id)
    except Exception:
        return jsonify({'error': 'Invalid rule ID'}), 400

    doc = get_pr_assignment_rules_collection().find_one({'_id': oid})
    if not doc:
        return jsonify({'error': 'Rule not found'}), 404
    if str(doc['user_id']) != uid:
        return jsonify({'error': 'Forbidden'}), 403

    cleaned, err = _validate(request.get_json() or {})
    if err:
        return jsonify({'error': err}), 400

    get_pr_assignment_rules_collection().update_one(
        {'_id': oid}, {'$set': {**cleaned, 'updated_at': datetime.now(timezone.utc)}}
    )
    return jsonify({'message': 'Rule updated', 'rule': _serialize(get_pr_assignment_rules_collection().find_one({'_id': oid}))}), 200


@pr_assignment_bp.route('/rules/<rule_id>', methods=['DELETE'])
@jwt_required()
def delete_rule(rule_id):
    uid = get_jwt_identity()
    try:
        oid = ObjectId(rule_id)
    except Exception:
        return jsonify({'error': 'Invalid rule ID'}), 400

    doc = get_pr_assignment_rules_collection().find_one({'_id': oid})
    if not doc:
        return jsonify({'error': 'Rule not found'}), 404
    if str(doc['user_id']) != uid:
        return jsonify({'error': 'Forbidden'}), 403

    get_pr_assignment_rules_collection().delete_one({'_id': oid})
    return jsonify({'message': 'Rule deleted'}), 200


@pr_assignment_bp.route('/preview', methods=['POST'])
@jwt_required()
def preview_rules():
    uid = get_jwt_identity()
    data = request.get_json() or {}
    file_paths = data.get('file_paths', [])
    if not isinstance(file_paths, list):
        return jsonify({'error': 'file_paths must be a list'}), 400

    rules = list(get_pr_assignment_rules_collection().find({'user_id': ObjectId(uid), 'is_active': True}))

    matches = []
    for path in file_paths:
        for rule in rules:
            if fnmatch.fnmatch(path, rule['path_pattern']):
                matches.append({
                    'file_path': path,
                    'matched_rule_name': rule['name'],
                    'review_type': rule['review_type'],
                    'assignee_email': rule.get('assignee_email'),
                })
                break

    return jsonify({'matches': matches}), 200
