from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import db, Project, CodeSubmission, User
import json
from datetime import datetime

projects_bp = Blueprint('projects', __name__)

@projects_bp.route('/', methods=['POST'])
@jwt_required()
def create_project():
    """Create a new project"""
    try:
        user_id = int(get_jwt_identity())
        data = request.get_json()

        required_fields = ['name']
        for field in required_fields:
            if field not in data:
                return jsonify({'message': f'{field} is required'}), 400

        project = Project(
            user_id=user_id,
            name=data['name'],
            description=data.get('description', ''),
            is_active=data.get('is_active', True)
        )

        db.session.add(project)
        db.session.commit()

        return jsonify({'project': project.to_dict()}), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({'message': 'Failed to create project', 'error': str(e)}), 500


@projects_bp.route('/', methods=['GET'])
@jwt_required()
def get_projects():
    """Get all projects for the current user"""
    try:
        user_id = int(get_jwt_identity())
        
        # Get filter parameters
        is_active = request.args.get('is_active')
        if is_active is not None:
            is_active = is_active.lower() == 'true'
        
        query = Project.query.filter_by(user_id=user_id)
        if is_active is not None:
            query = query.filter_by(is_active=is_active)
        
        projects = query.order_by(Project.created_at.desc()).all()

        return jsonify({'projects': [p.to_dict() for p in projects]}), 200

    except Exception as e:
        return jsonify({'message': 'Failed to get projects', 'error': str(e)}), 500


@projects_bp.route('/<int:project_id>', methods=['GET'])
@jwt_required()
def get_project(project_id):
    """Get a specific project with its files"""
    try:
        user_id = int(get_jwt_identity())
        project = Project.query.filter_by(id=project_id, user_id=user_id).first()

        if not project:
            return jsonify({'message': 'Project not found'}), 404

        # Get all code submissions for this project
        submissions = CodeSubmission.query.filter_by(
            project_id=project_id, 
            user_id=user_id
        ).order_by(CodeSubmission.created_at.desc()).all()

        return jsonify({
            'project': project.to_dict(),
            'files': [s.to_dict() for s in submissions]
        }), 200

    except Exception as e:
        return jsonify({'message': 'Failed to get project', 'error': str(e)}), 500


@projects_bp.route('/<int:project_id>', methods=['PUT'])
@jwt_required()
def update_project(project_id):
    """Update a project"""
    try:
        user_id = int(get_jwt_identity())
        project = Project.query.filter_by(id=project_id, user_id=user_id).first()

        if not project:
            return jsonify({'message': 'Project not found'}), 404

        data = request.get_json()

        # Update allowed fields
        if 'name' in data:
            project.name = data['name']
        if 'description' in data:
            project.description = data['description']
        if 'is_active' in data:
            project.is_active = data['is_active']

        project.updated_at = datetime.utcnow()
        db.session.commit()

        return jsonify({'project': project.to_dict()}), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({'message': 'Failed to update project', 'error': str(e)}), 500


@projects_bp.route('/<int:project_id>', methods=['DELETE'])
@jwt_required()
def delete_project(project_id):
    """Delete a project and all its files"""
    try:
        user_id = int(get_jwt_identity())
        project = Project.query.filter_by(id=project_id, user_id=user_id).first()

        if not project:
            return jsonify({'message': 'Project not found'}), 404

        # Delete all code submissions associated with this project
        CodeSubmission.query.filter_by(project_id=project_id).delete()

        # Delete the project itself
        db.session.delete(project)
        db.session.commit()

        return jsonify({'message': 'Project deleted successfully'}), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({'message': 'Failed to delete project', 'error': str(e)}), 500


@projects_bp.route('/<int:project_id>/files', methods=['POST'])
@jwt_required()
def add_file_to_project(project_id):
    """Add a file to a project"""
    try:
        user_id = int(get_jwt_identity())
        project = Project.query.filter_by(id=project_id, user_id=user_id).first()

        if not project:
            return jsonify({'message': 'Project not found'}), 404

        # Handle both form data and JSON data
        if request.is_json:
            data = request.get_json()
            code_content = data.get('code', '')
            file_name = data.get('file_name', f'file_{len(project.code_submissions) + 1}')
            language = data.get('language', 'python')
            title = data.get('title', file_name)
            review_type = data.get('review_type', 'quick')
        else:
            code_content = request.form.get('code', '')
            file_name = request.form.get('file_name', f'file_{len(project.code_submissions) + 1}')
            language = request.form.get('language', 'python')
            title = request.form.get('title', file_name)
            review_type = request.form.get('review_type', 'quick')

            # Handle file upload
            file = request.files.get('file')
            if file:
                file_name = file.filename
                code_content = file.read().decode('utf-8')

        if not code_content:
            return jsonify({'message': 'Code content is required'}), 400

        submission = CodeSubmission(
            user_id=user_id,
            project_id=project_id,
            title=title,
            code=code_content,
            language=language,
            review_type=review_type,
            file_name=file_name
        )

        db.session.add(submission)
        db.session.commit()

        return jsonify({'file': submission.to_dict()}), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({'message': 'Failed to add file to project', 'error': str(e)}), 500


@projects_bp.route('/<int:project_id>/files', methods=['GET'])
@jwt_required()
def get_project_files(project_id):
    """Get all files in a project"""
    try:
        user_id = int(get_jwt_identity())
        project = Project.query.filter_by(id=project_id, user_id=user_id).first()

        if not project:
            return jsonify({'message': 'Project not found'}), 404

        submissions = CodeSubmission.query.filter_by(
            project_id=project_id,
            user_id=user_id
        ).order_by(CodeSubmission.created_at.desc()).all()

        return jsonify({'files': [s.to_dict() for s in submissions]}), 200

    except Exception as e:
        return jsonify({'message': 'Failed to get project files', 'error': str(e)}), 500