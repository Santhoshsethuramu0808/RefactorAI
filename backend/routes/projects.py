from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import User, Project, CodeReview
from datetime import datetime

projects_bp = Blueprint('projects_bp', __name__)

@projects_bp.route('/', methods=['POST'])
@jwt_required()
def create_project():
    current_user_id = get_jwt_identity()

    data = request.get_json()

    required_fields = ['name']
    for field in required_fields:
        if field not in data:
            return jsonify({'error': f'{field} is required'}), 400

    project = Project(
        name=data['name'].strip(),
        description=data.get('description', ''),
        user_id=current_user_id
    )

    project.save()

    return jsonify({
        'message': 'Project created successfully',
        'project': {
            'id': project.id,
            'name': project.name,
            'description': project.description,
            'created_at': project.created_at.isoformat() if hasattr(project.created_at, 'isoformat') else str(project.created_at),
            'updated_at': project.updated_at.isoformat() if hasattr(project.updated_at, 'isoformat') else str(project.updated_at)
        }
    }), 201

@projects_bp.route('/', methods=['GET'])
@jwt_required()
def get_projects():
    current_user_id = get_jwt_identity()

    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)

    # For MongoDB-based models, we can't use paginate directly with SQLAlchemy
    # Instead, we'll fetch the projects and handle pagination ourselves
    all_projects = Project.query().filter_by(user_id=current_user_id)
    all_projects_list = all_projects.items if hasattr(all_projects, 'items') else []
    if not hasattr(all_projects, 'items'):  # Direct list from MongoDB
        all_projects_list = all_projects

    # Sort projects by created_at descending
    all_projects_list.sort(key=lambda p: p.created_at, reverse=True)

    total = len(all_projects_list)

    # Apply manual pagination
    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    paginated_projects = all_projects_list[start_idx:end_idx]

    return jsonify({
        'projects': [{
            'id': project.id,
            'name': project.name,
            'description': project.description,
            'created_at': project.created_at.isoformat() if hasattr(project.created_at, 'isoformat') else str(project.created_at),
            'updated_at': project.updated_at.isoformat() if hasattr(project.updated_at, 'isoformat') else str(project.updated_at)
        } for project in paginated_projects],
        'total': total,
        'pages': (total + per_page - 1) // per_page,  # Calculate total pages
        'current_page': page
    }), 200

@projects_bp.route('/<project_id>', methods=['GET'])
@jwt_required()
def get_project(project_id):
    current_user_id = get_jwt_identity()

    # For MongoDB-based model, we need to use the query differently
    all_projects = Project.query().filter_by(user_id=current_user_id)
    project = None
    all_projects_list = all_projects.items if hasattr(all_projects, 'items') else []
    if not hasattr(all_projects, 'items'):  # Direct list from MongoDB
        all_projects_list = all_projects

    for p in all_projects_list:
        if str(p.id) == str(project_id):
            project = p
            break

    if not project:
        return jsonify({'error': 'Project not found'}), 404

    return jsonify({
        'id': project.id,
        'name': project.name,
        'description': project.description,
        'created_at': project.created_at.isoformat() if hasattr(project.created_at, 'isoformat') else str(project.created_at),
        'updated_at': project.updated_at.isoformat() if project.updated_at and hasattr(project.updated_at, 'isoformat') else str(project.updated_at) if project.updated_at else None
    }), 200

@projects_bp.route('/<project_id>', methods=['PUT'])
@jwt_required()
def update_project(project_id):
    current_user_id = get_jwt_identity()

    # For MongoDB-based model, we need to use the query differently
    all_projects = Project.query().filter_by(user_id=current_user_id)
    project = None
    all_projects_list = all_projects.items if hasattr(all_projects, 'items') else []
    if not hasattr(all_projects, 'items'):  # Direct list from MongoDB
        all_projects_list = all_projects

    for p in all_projects_list:
        if str(p.id) == str(project_id):
            project = p
            break

    if not project:
        return jsonify({'error': 'Project not found'}), 404

    data = request.get_json()

    if 'name' in data:
        project.name = data['name'].strip()
    if 'description' in data:
        project.description = data['description']

    project.updated_at = datetime.utcnow()
    project.save()  # Save to MongoDB

    return jsonify({
        'message': 'Project updated successfully',
        'project': {
            'id': project.id,
            'name': project.name,
            'description': project.description,
            'updated_at': project.updated_at.isoformat() if hasattr(project.updated_at, 'isoformat') else str(project.updated_at)
        }
    }), 200

@projects_bp.route('/<project_id>', methods=['DELETE'])
@jwt_required()
def delete_project(project_id):
    current_user_id = get_jwt_identity()

    # For MongoDB-based model, we need to use the query differently
    all_projects = Project.query().filter_by(user_id=current_user_id)
    project = None
    all_projects_list = all_projects.items if hasattr(all_projects, 'items') else []
    if not hasattr(all_projects, 'items'):  # Direct list from MongoDB
        all_projects_list = all_projects

    for p in all_projects_list:
        if str(p.id) == str(project_id):
            project = p
            break

    if not project:
        return jsonify({'error': 'Project not found'}), 404

    # Note: We're not deleting associated reviews here because that logic needs to be implemented
    # in the MongoDB model layer - the CodeReview model doesn't currently have a delete method

    # Delete the project in MongoDB
    from mongodb_models import Project as MongoProject
    result = MongoProject.delete(project.id)

    if result:
        return jsonify({'message': 'Project deleted successfully'}), 200
    else:
        return jsonify({'error': 'Failed to delete project'}), 500

@projects_bp.route('/<project_id>/reviews', methods=['GET'])
@jwt_required()
def get_project_reviews(project_id):
    current_user_id = get_jwt_identity()

    # For MongoDB-based model, we need to use the query differently
    all_projects = Project.query().filter_by(user_id=current_user_id)
    project = None
    all_projects_list = all_projects.items if hasattr(all_projects, 'items') else []
    if not hasattr(all_projects, 'items'):  # Direct list from MongoDB
        all_projects_list = all_projects

    for p in all_projects_list:
        if str(p.id) == str(project_id):
            project = p
            break

    if not project:
        return jsonify({'error': 'Project not found'}), 404

    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)

    # For MongoDB-based models, we can't use paginate directly with SQLAlchemy
    # Instead, we'll fetch the reviews and handle pagination ourselves
    all_reviews = CodeReview.query().filter_by(project_id=project_id)
    all_reviews_list = all_reviews.items if hasattr(all_reviews, 'items') else []
    if not hasattr(all_reviews, 'items'):  # Direct list from MongoDB
        all_reviews_list = all_reviews

    # Sort reviews by created_at descending
    all_reviews_list.sort(key=lambda r: r.created_at, reverse=True)

    total = len(all_reviews_list)

    # Apply manual pagination
    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    paginated_reviews = all_reviews_list[start_idx:end_idx]

    return jsonify({
        'reviews': [{
            'id': review.id,
            'filename': review.filename,
            'language': review.language,
            'review_type': review.review_type,
            'status': review.status,
            'created_at': review.created_at.isoformat() if hasattr(review.created_at, 'isoformat') else str(review.created_at),
            'completed_at': review.completed_at.isoformat() if review.completed_at and hasattr(review.completed_at, 'isoformat') else str(review.completed_at) if review.completed_at else None
        } for review in paginated_reviews],
        'total': total,
        'pages': (total + per_page - 1) // per_page,  # Calculate total pages
        'current_page': page
    }), 200