from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from bson import ObjectId
from datetime import datetime, timezone

from utils.mongodb_utils import get_projects_collection, get_code_reviews_collection

projects_bp = Blueprint('projects_bp', __name__)


def _project_to_dict(doc):
    return {
        'id': str(doc['_id']),
        'name': doc.get('name', ''),
        'description': doc.get('description', ''),
        'review_count': doc.get('review_count', 0),
        'created_at': doc['created_at'].isoformat() if hasattr(doc.get('created_at'), 'isoformat') else str(doc.get('created_at', '')),
        'updated_at': doc['updated_at'].isoformat() if hasattr(doc.get('updated_at'), 'isoformat') else str(doc.get('updated_at', ''))
    }


@projects_bp.route('/', methods=['POST'])
@jwt_required()
def create_project():
    current_user_id = get_jwt_identity()
    data = request.get_json() or {}

    name = (data.get('name') or '').strip()
    if not name:
        return jsonify({'error': 'name is required'}), 400

    now = datetime.now(timezone.utc)
    doc = {
        'user_id': ObjectId(current_user_id),
        'name': name,
        'description': data.get('description', ''),
        'review_count': 0,
        'created_at': now,
        'updated_at': now
    }

    inserted_id = get_projects_collection().insert_one(doc).inserted_id
    project = get_projects_collection().find_one({'_id': inserted_id})

    return jsonify({
        'message': 'Project created successfully',
        'project': _project_to_dict(project)
    }), 201


@projects_bp.route('/', methods=['GET'])
@jwt_required()
def get_projects():
    current_user_id = get_jwt_identity()

    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    skip = (page - 1) * per_page

    query = {'user_id': ObjectId(current_user_id)}
    total = get_projects_collection().count_documents(query)

    cursor = (
        get_projects_collection()
        .find(query)
        .sort('created_at', -1)
        .skip(skip)
        .limit(per_page)
    )

    projects = []
    for doc in cursor:
        project_dict = _project_to_dict(doc)
        # Live review_count from code_reviews collection
        project_dict['review_count'] = get_code_reviews_collection().count_documents({
            'project_id': doc['_id'],
            'is_deleted': {'$ne': True}
        })
        projects.append(project_dict)

    return jsonify({
        'projects': projects,
        'total': total,
        'pages': (total + per_page - 1) // per_page,
        'current_page': page
    }), 200


@projects_bp.route('/<project_id>', methods=['GET'])
@jwt_required()
def get_project(project_id):
    current_user_id = get_jwt_identity()

    try:
        oid = ObjectId(project_id)
    except Exception:
        return jsonify({'error': 'Invalid project ID'}), 400

    project = get_projects_collection().find_one({
        '_id': oid,
        'user_id': ObjectId(current_user_id)
    })

    if not project:
        return jsonify({'error': 'Project not found'}), 404

    project_dict = _project_to_dict(project)
    project_dict['review_count'] = get_code_reviews_collection().count_documents({
        'project_id': oid,
        'is_deleted': {'$ne': True}
    })

    return jsonify(project_dict), 200


@projects_bp.route('/<project_id>', methods=['PUT'])
@jwt_required()
def update_project(project_id):
    current_user_id = get_jwt_identity()

    try:
        oid = ObjectId(project_id)
    except Exception:
        return jsonify({'error': 'Invalid project ID'}), 400

    project = get_projects_collection().find_one({
        '_id': oid,
        'user_id': ObjectId(current_user_id)
    })

    if not project:
        return jsonify({'error': 'Project not found'}), 404

    data = request.get_json() or {}
    update_fields = {'updated_at': datetime.now(timezone.utc)}

    if 'name' in data:
        name = (data['name'] or '').strip()
        if not name:
            return jsonify({'error': 'name cannot be empty'}), 400
        update_fields['name'] = name

    if 'description' in data:
        update_fields['description'] = data['description']

    get_projects_collection().update_one({'_id': oid}, {'$set': update_fields})
    updated = get_projects_collection().find_one({'_id': oid})

    return jsonify({
        'message': 'Project updated successfully',
        'project': _project_to_dict(updated)
    }), 200


@projects_bp.route('/<project_id>', methods=['DELETE'])
@jwt_required()
def delete_project(project_id):
    current_user_id = get_jwt_identity()

    try:
        oid = ObjectId(project_id)
    except Exception:
        return jsonify({'error': 'Invalid project ID'}), 400

    project = get_projects_collection().find_one({
        '_id': oid,
        'user_id': ObjectId(current_user_id)
    })

    if not project:
        return jsonify({'error': 'Project not found'}), 404

    # Cascading soft-delete all reviews in this project
    get_code_reviews_collection().update_many(
        {'project_id': oid},
        {'$set': {'is_deleted': True}}
    )

    # Hard-delete the project document
    get_projects_collection().delete_one({'_id': oid})

    return jsonify({'message': 'Project deleted successfully'}), 200


@projects_bp.route('/<project_id>/reviews', methods=['GET'])
@jwt_required()
def get_project_reviews(project_id):
    current_user_id = get_jwt_identity()

    try:
        oid = ObjectId(project_id)
    except Exception:
        return jsonify({'error': 'Invalid project ID'}), 400

    # Verify project ownership
    project = get_projects_collection().find_one({
        '_id': oid,
        'user_id': ObjectId(current_user_id)
    })

    if not project:
        return jsonify({'error': 'Project not found'}), 404

    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    skip = (page - 1) * per_page

    query = {
        'project_id': oid,
        'is_deleted': {'$ne': True}
    }
    total = get_code_reviews_collection().count_documents(query)

    cursor = (
        get_code_reviews_collection()
        .find(query)
        .sort('created_at', -1)
        .skip(skip)
        .limit(per_page)
    )

    reviews = []
    for doc in cursor:
        scorecard = doc.get('scorecard') or {}
        reviews.append({
            'id': str(doc['_id']),
            'filename': doc.get('filename', ''),
            'language': doc.get('language', ''),
            'review_type': doc.get('review_type', ''),
            'status': doc.get('status', ''),
            'overall_score': scorecard.get('overall_score', 0),
            'created_at': doc['created_at'].isoformat() if hasattr(doc.get('created_at'), 'isoformat') else str(doc.get('created_at', '')),
            'completed_at': doc['completed_at'].isoformat() if doc.get('completed_at') and hasattr(doc.get('completed_at'), 'isoformat') else None
        })

    return jsonify({
        'reviews': reviews,
        'total': total,
        'pages': (total + per_page - 1) // per_page,
        'current_page': page
    }), 200
