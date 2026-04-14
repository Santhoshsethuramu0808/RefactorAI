from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from bson import ObjectId
from datetime import datetime, timezone

from utils.mongodb_utils import get_custom_rules_collection

rules_bp = Blueprint('rules_bp', __name__)

VALID_CATEGORIES = {'style', 'security', 'performance', 'best-practices', 'architecture'}
VALID_SEVERITIES = {'low', 'medium', 'high', 'critical'}


def _rule_to_dict(doc):
    return {
        'id': str(doc['_id']),
        'name': doc['name'],
        'description': doc['description'],
        'category': doc['category'],
        'severity': doc['severity'],
        'enabled': doc.get('enabled', True),
        'created_at': doc['created_at'].isoformat()
    }


@rules_bp.route('/', methods=['GET'])
@jwt_required()
def get_rules():
    current_user_id = get_jwt_identity()

    cursor = get_custom_rules_collection().find(
        {'user_id': ObjectId(current_user_id)}
    ).sort('created_at', -1)

    rules = [_rule_to_dict(doc) for doc in cursor]
    return jsonify({'rules': rules}), 200


@rules_bp.route('/', methods=['POST'])
@jwt_required()
def create_rule():
    current_user_id = get_jwt_identity()
    data = request.get_json() or {}

    name = (data.get('name') or '').strip()
    description = (data.get('description') or '').strip()
    category = (data.get('category') or '').strip()
    severity = (data.get('severity') or '').strip()
    enabled = data.get('enabled', True)

    # Validate name
    if not name or len(name) < 2 or len(name) > 100:
        return jsonify({'error': 'name must be between 2 and 100 characters'}), 400

    # Validate description
    if not description or len(description) < 10 or len(description) > 500:
        return jsonify({'error': 'description must be between 10 and 500 characters'}), 400

    # Validate category
    if category not in VALID_CATEGORIES:
        return jsonify({'error': f'category must be one of: {", ".join(sorted(VALID_CATEGORIES))}'}), 400

    # Validate severity
    if severity not in VALID_SEVERITIES:
        return jsonify({'error': f'severity must be one of: {", ".join(sorted(VALID_SEVERITIES))}'}), 400

    now = datetime.now(timezone.utc)
    doc = {
        'user_id': ObjectId(current_user_id),
        'name': name,
        'description': description,
        'category': category,
        'severity': severity,
        'enabled': bool(enabled),
        'created_at': now,
        'updated_at': now
    }

    inserted_id = get_custom_rules_collection().insert_one(doc).inserted_id
    rule = get_custom_rules_collection().find_one({'_id': inserted_id})

    return jsonify({
        'message': 'Rule created successfully',
        'rule': _rule_to_dict(rule)
    }), 201


@rules_bp.route('/<rule_id>', methods=['PUT'])
@jwt_required()
def update_rule(rule_id):
    current_user_id = get_jwt_identity()

    try:
        oid = ObjectId(rule_id)
    except Exception:
        return jsonify({'error': 'Invalid rule ID'}), 400

    rule = get_custom_rules_collection().find_one({
        '_id': oid,
        'user_id': ObjectId(current_user_id)
    })

    if not rule:
        return jsonify({'error': 'Rule not found'}), 404

    data = request.get_json() or {}
    update_fields = {'updated_at': datetime.now(timezone.utc)}

    if 'name' in data:
        name = (data['name'] or '').strip()
        if not name or len(name) < 2 or len(name) > 100:
            return jsonify({'error': 'name must be between 2 and 100 characters'}), 400
        update_fields['name'] = name

    if 'description' in data:
        description = (data['description'] or '').strip()
        if not description or len(description) < 10 or len(description) > 500:
            return jsonify({'error': 'description must be between 10 and 500 characters'}), 400
        update_fields['description'] = description

    if 'category' in data:
        category = (data['category'] or '').strip()
        if category not in VALID_CATEGORIES:
            return jsonify({'error': f'category must be one of: {", ".join(sorted(VALID_CATEGORIES))}'}), 400
        update_fields['category'] = category

    if 'severity' in data:
        severity = (data['severity'] or '').strip()
        if severity not in VALID_SEVERITIES:
            return jsonify({'error': f'severity must be one of: {", ".join(sorted(VALID_SEVERITIES))}'}), 400
        update_fields['severity'] = severity

    if 'enabled' in data:
        update_fields['enabled'] = bool(data['enabled'])

    get_custom_rules_collection().update_one({'_id': oid}, {'$set': update_fields})
    updated = get_custom_rules_collection().find_one({'_id': oid})

    return jsonify({
        'message': 'Rule updated successfully',
        'rule': _rule_to_dict(updated)
    }), 200


@rules_bp.route('/<rule_id>', methods=['DELETE'])
@jwt_required()
def delete_rule(rule_id):
    current_user_id = get_jwt_identity()

    try:
        oid = ObjectId(rule_id)
    except Exception:
        return jsonify({'error': 'Invalid rule ID'}), 400

    rule = get_custom_rules_collection().find_one({
        '_id': oid,
        'user_id': ObjectId(current_user_id)
    })

    if not rule:
        return jsonify({'error': 'Rule not found'}), 404

    get_custom_rules_collection().delete_one({'_id': oid})

    return jsonify({'message': 'Rule deleted successfully'}), 200
