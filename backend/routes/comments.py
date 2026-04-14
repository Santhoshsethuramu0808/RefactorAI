from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from bson import ObjectId
from datetime import datetime, timezone

from utils.mongodb_utils import (
    get_review_comments_collection,
    get_code_reviews_collection,
    get_users_collection,
)

comments_bp = Blueprint('comments_bp', __name__)


def _serialize(c):
    return {
        'id': str(c['_id']),
        'review_id': str(c['review_id']),
        'user_id': str(c['user_id']),
        'author_name': c.get('author_name', ''),
        'text': c['text'],
        'line_number': c.get('line_number'),
        'is_resolved': c.get('is_resolved', False),
        'resolved_by': str(c['resolved_by']) if c.get('resolved_by') else None,
        'resolved_at': c['resolved_at'].isoformat() if c.get('resolved_at') else None,
        'created_at': c['created_at'].isoformat(),
        'updated_at': c['updated_at'].isoformat(),
    }


def _get_review(review_id_str):
    try:
        oid = ObjectId(review_id_str)
    except Exception:
        return None, ('Invalid review ID', 400)
    doc = get_code_reviews_collection().find_one({'_id': oid, 'is_deleted': {'$ne': True}})
    if not doc:
        return None, ('Review not found', 404)
    return doc, None


@comments_bp.route('/<review_id>', methods=['GET'])
@jwt_required()
def list_comments(review_id):
    review, err = _get_review(review_id)
    if err:
        return jsonify({'error': err[0]}), err[1]
    docs = list(get_review_comments_collection().find({'review_id': review['_id']}).sort('created_at', 1))
    return jsonify([_serialize(c) for c in docs]), 200


@comments_bp.route('/<review_id>', methods=['POST'])
@jwt_required()
def add_comment(review_id):
    review, err = _get_review(review_id)
    if err:
        return jsonify({'error': err[0]}), err[1]

    data = request.get_json() or {}
    text = (data.get('text') or '').strip()
    if not text:
        return jsonify({'error': 'text is required'}), 400
    if len(text) > 1000:
        return jsonify({'error': 'text must be at most 1000 characters'}), 400

    line_number = data.get('line_number')
    if line_number is not None:
        if not isinstance(line_number, int) or line_number < 1 or line_number > 99999:
            return jsonify({'error': 'line_number must be an integer between 1 and 99999'}), 400

    uid = get_jwt_identity()
    user = get_users_collection().find_one({'_id': ObjectId(uid)})
    author_name = 'Unknown'
    if user:
        first = user.get('first_name', '')
        last = user.get('last_name', '')
        full = f"{first} {last}".strip()
        author_name = full or user.get('email', 'Unknown')

    now = datetime.now(timezone.utc)
    doc = {
        'review_id': review['_id'],
        'user_id': ObjectId(uid),
        'author_name': author_name,
        'text': text,
        'line_number': line_number,
        'is_resolved': False,
        'resolved_by': None,
        'resolved_at': None,
        'created_at': now,
        'updated_at': now,
    }
    result = get_review_comments_collection().insert_one(doc)
    doc['_id'] = result.inserted_id
    return jsonify(_serialize(doc)), 201


@comments_bp.route('/<review_id>/<comment_id>', methods=['PUT'])
@jwt_required()
def update_comment(review_id, comment_id):
    review, err = _get_review(review_id)
    if err:
        return jsonify({'error': err[0]}), err[1]

    try:
        coid = ObjectId(comment_id)
    except Exception:
        return jsonify({'error': 'Invalid comment ID'}), 400

    comment = get_review_comments_collection().find_one({'_id': coid, 'review_id': review['_id']})
    if not comment:
        return jsonify({'error': 'Comment not found'}), 404

    uid = get_jwt_identity()
    if str(comment['user_id']) != uid:
        return jsonify({'error': 'Only the author can update this comment'}), 403

    data = request.get_json() or {}
    text = (data.get('text') or '').strip()
    if not text:
        return jsonify({'error': 'text is required'}), 400
    if len(text) > 1000:
        return jsonify({'error': 'text must be at most 1000 characters'}), 400

    line_number = data.get('line_number', comment.get('line_number'))
    if line_number is not None:
        if not isinstance(line_number, int) or line_number < 1 or line_number > 99999:
            return jsonify({'error': 'line_number must be an integer between 1 and 99999'}), 400

    now = datetime.now(timezone.utc)
    get_review_comments_collection().update_one({'_id': coid}, {'$set': {
        'text': text, 'line_number': line_number, 'updated_at': now
    }})
    updated = get_review_comments_collection().find_one({'_id': coid})
    return jsonify(_serialize(updated)), 200


@comments_bp.route('/<review_id>/<comment_id>', methods=['DELETE'])
@jwt_required()
def delete_comment(review_id, comment_id):
    review, err = _get_review(review_id)
    if err:
        return jsonify({'error': err[0]}), err[1]

    try:
        coid = ObjectId(comment_id)
    except Exception:
        return jsonify({'error': 'Invalid comment ID'}), 400

    comment = get_review_comments_collection().find_one({'_id': coid, 'review_id': review['_id']})
    if not comment:
        return jsonify({'error': 'Comment not found'}), 404

    uid = get_jwt_identity()
    if str(comment['user_id']) != uid:
        return jsonify({'error': 'Only the author can delete this comment'}), 403

    get_review_comments_collection().delete_one({'_id': coid})
    return jsonify({'message': 'Comment deleted'}), 200


@comments_bp.route('/<review_id>/<comment_id>/resolve', methods=['POST'])
@jwt_required()
def resolve_comment(review_id, comment_id):
    review, err = _get_review(review_id)
    if err:
        return jsonify({'error': err[0]}), err[1]

    try:
        coid = ObjectId(comment_id)
    except Exception:
        return jsonify({'error': 'Invalid comment ID'}), 400

    comment = get_review_comments_collection().find_one({'_id': coid, 'review_id': review['_id']})
    if not comment:
        return jsonify({'error': 'Comment not found'}), 404

    data = request.get_json() or {}
    if 'resolved' not in data:
        return jsonify({'error': "'resolved' field is required"}), 400
    resolved = data['resolved']
    if not isinstance(resolved, bool):
        return jsonify({'error': "'resolved' must be a boolean"}), 400

    uid = get_jwt_identity()
    now = datetime.now(timezone.utc)
    get_review_comments_collection().update_one({'_id': coid}, {'$set': {
        'is_resolved': resolved,
        'resolved_by': ObjectId(uid) if resolved else None,
        'resolved_at': now if resolved else None,
        'updated_at': now,
    }})
    updated = get_review_comments_collection().find_one({'_id': coid})
    return jsonify(_serialize(updated)), 200
