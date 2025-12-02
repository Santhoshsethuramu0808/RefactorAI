from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import db, User, Team, TeamMember, Project, TeamProject
import json
from datetime import datetime

teams_bp = Blueprint('teams', __name__)

@teams_bp.route('/', methods=['POST'])
@jwt_required()
def create_team():
    """Create a new team"""
    try:
        user_id = int(get_jwt_identity())
        data = request.get_json()

        required_fields = ['name']
        for field in required_fields:
            if field not in data:
                return jsonify({'message': f'{field} is required'}), 400

        team = Team(
            name=data['name'],
            description=data.get('description', ''),
            created_by=user_id
        )

        db.session.add(team)
        db.session.commit()

        # Add the creator as an admin member
        team_member = TeamMember(
            team_id=team.id,
            user_id=user_id,
            role='admin'
        )
        db.session.add(team_member)
        db.session.commit()

        return jsonify({'team': team.to_dict()}), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({'message': 'Failed to create team', 'error': str(e)}), 500


@teams_bp.route('/', methods=['GET'])
@jwt_required()
def get_teams():
    """Get all teams that the user is a member of"""
    try:
        user_id = int(get_jwt_identity())
        
        # Get teams where user is a member
        team_member_records = TeamMember.query.filter_by(user_id=user_id, is_active=True).all()
        team_ids = [tm.team_id for tm in team_member_records]
        
        teams = Team.query.filter(Team.id.in_(team_ids), Team.is_active==True).all()

        # Add member count to each team
        team_data = []
        for team in teams:
            team_dict = team.to_dict()
            member_count = TeamMember.query.filter_by(team_id=team.id, is_active=True).count()
            team_dict['member_count'] = member_count
            team_data.append(team_dict)

        return jsonify({'teams': team_data}), 200

    except Exception as e:
        return jsonify({'message': 'Failed to get teams', 'error': str(e)}), 500


@teams_bp.route('/<int:team_id>', methods=['GET'])
@jwt_required()
def get_team(team_id):
    """Get team details with members and projects"""
    try:
        user_id = int(get_jwt_identity())
        
        # Verify user is member of the team
        team_member = TeamMember.query.filter_by(team_id=team_id, user_id=user_id, is_active=True).first()
        if not team_member:
            return jsonify({'message': 'Not a member of this team'}), 403

        team = Team.query.get(team_id)
        if not team:
            return jsonify({'message': 'Team not found'}), 404

        # Get team members
        members = TeamMember.query.filter_by(team_id=team_id, is_active=True).all()
        member_details = []
        for tm in members:
            user = User.query.get(tm.user_id)
            if user:
                member_detail = tm.to_dict()
                member_detail['user'] = {
                    'id': user.id,
                    'email': user.email,
                    'first_name': user.first_name,
                    'last_name': user.last_name
                }
                member_details.append(member_detail)

        # Get team projects
        team_projects = TeamProject.query.filter_by(team_id=team_id, is_active=True).all()
        project_ids = [tp.project_id for tp in team_projects]
        projects = Project.query.filter(Project.id.in_(project_ids)).all()

        return jsonify({
            'team': team.to_dict(),
            'members': member_details,
            'projects': [p.to_dict() for p in projects]
        }), 200

    except Exception as e:
        return jsonify({'message': 'Failed to get team details', 'error': str(e)}), 500


@teams_bp.route('/<int:team_id>', methods=['PUT'])
@jwt_required()
def update_team(team_id):
    """Update team details"""
    try:
        user_id = int(get_jwt_identity())
        
        # Verify user is admin of the team
        team_member = TeamMember.query.filter_by(team_id=team_id, user_id=user_id).first()
        if not team_member or team_member.role != 'admin':
            return jsonify({'message': 'Only team admins can update team'}), 403

        data = request.get_json()

        team = Team.query.get(team_id)
        if not team:
            return jsonify({'message': 'Team not found'}), 404

        # Update allowed fields
        if 'name' in data:
            team.name = data['name']
        if 'description' in data:
            team.description = data['description']
        if 'is_active' in data:
            team.is_active = data['is_active']

        team.updated_at = datetime.utcnow()
        db.session.commit()

        return jsonify({'team': team.to_dict()}), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({'message': 'Failed to update team', 'error': str(e)}), 500


@teams_bp.route('/<int:team_id>', methods=['DELETE'])
@jwt_required()
def delete_team(team_id):
    """Delete a team (only admin can do this)"""
    try:
        user_id = int(get_jwt_identity())
        
        # Verify user is admin of the team
        team_member = TeamMember.query.filter_by(team_id=team_id, user_id=user_id).first()
        if not team_member or team_member.role != 'admin':
            return jsonify({'message': 'Only team admins can delete team'}), 403

        team = Team.query.get(team_id)
        if not team:
            return jsonify({'message': 'Team not found'}), 404

        # Mark team as inactive instead of deleting to preserve references
        team.is_active = False
        team.updated_at = datetime.utcnow()
        db.session.commit()

        return jsonify({'message': 'Team deactivated successfully'}), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({'message': 'Failed to delete team', 'error': str(e)}), 500


@teams_bp.route('/<int:team_id>/members', methods=['POST'])
@jwt_required()
def add_team_member(team_id):
    """Add a user to a team"""
    try:
        user_id = int(get_jwt_identity())
        
        # Verify user is admin of the team
        team_member = TeamMember.query.filter_by(team_id=team_id, user_id=user_id).first()
        if not team_member or team_member.role != 'admin':
            return jsonify({'message': 'Only team admins can add members'}), 403

        data = request.get_json()
        required_fields = ['email', 'role']
        for field in required_fields:
            if field not in data:
                return jsonify({'message': f'{field} is required'}), 400

        # Find user by email
        user = User.query.filter_by(email=data['email']).first()
        if not user:
            return jsonify({'message': 'User not found'}), 404

        # Check if user is already a member
        existing_member = TeamMember.query.filter_by(team_id=team_id, user_id=user.id).first()
        if existing_member:
            if existing_member.is_active:
                return jsonify({'message': 'User is already a member of this team'}), 400
            else:
                # Reactivate existing member
                existing_member.is_active = True
                existing_member.role = data['role']
                existing_member.joined_at = datetime.utcnow()
                db.session.commit()
                return jsonify({'message': 'Team member reactivated'}), 200

        team_member = TeamMember(
            team_id=team_id,
            user_id=user.id,
            role=data['role'],
            is_active=True
        )

        db.session.add(team_member)
        db.session.commit()

        return jsonify({'member': team_member.to_dict()}), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({'message': 'Failed to add team member', 'error': str(e)}), 500


@teams_bp.route('/<int:team_id>/members/<int:user_id>', methods=['DELETE'])
@jwt_required()
def remove_team_member(team_id, user_id):
    """Remove a user from a team"""
    try:
        current_user_id = int(get_jwt_identity())
        
        # Verify current user is admin of the team or removing themselves
        current_member = TeamMember.query.filter_by(team_id=team_id, user_id=current_user_id).first()
        if not current_member:
            return jsonify({'message': 'Not a member of this team'}), 403
        
        target_member = TeamMember.query.filter_by(team_id=team_id, user_id=user_id).first()
        if not target_member:
            return jsonify({'message': 'Target user is not a member of this team'}), 404

        # If not admin, only allow removing self
        if current_member.role != 'admin' and current_user_id != user_id:
            return jsonify({'message': 'Only team admins can remove other members'}), 403

        # If trying to remove admin that would be the last one
        if target_member.role == 'admin':
            admin_count = TeamMember.query.filter_by(
                team_id=team_id, 
                role='admin', 
                is_active=True
            ).count()
            if admin_count <= 1:
                return jsonify({'message': 'Cannot remove the last admin of the team'}), 400

        # Mark member as inactive instead of deleting
        target_member.is_active = False
        db.session.commit()

        return jsonify({'message': 'Team member removed successfully'}), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({'message': 'Failed to remove team member', 'error': str(e)}), 500


@teams_bp.route('/<int:team_id>/projects', methods=['POST'])
@jwt_required()
def add_project_to_team(team_id):
    """Add a project to a team"""
    try:
        user_id = int(get_jwt_identity())
        
        # Verify user is member of the team
        team_member = TeamMember.query.filter_by(team_id=team_id, user_id=user_id).first()
        if not team_member or not team_member.is_active:
            return jsonify({'message': 'Not a member of this team'}), 403

        # Verify user has permission (admin or member depending on settings)
        if team_member.role not in ['admin', 'member']:
            return jsonify({'message': 'Insufficient permissions'}), 403

        data = request.get_json()
        required_fields = ['project_id']
        for field in required_fields:
            if field not in data:
                return jsonify({'message': f'{field} is required'}), 400

        project_id = data['project_id']
        
        # Verify project belongs to team member or user has access
        project = Project.query.filter_by(id=project_id, user_id=user_id).first()
        if not project:
            return jsonify({'message': 'Project not found or does not belong to you'}), 404

        # Check if project is already added to team
        existing = TeamProject.query.filter_by(team_id=team_id, project_id=project_id).first()
        if existing:
            if existing.is_active:
                return jsonify({'message': 'Project is already added to this team'}), 400
            else:
                # Reactivate existing team project
                existing.is_active = True
                db.session.commit()
                return jsonify({'message': 'Project re-added to team successfully'}), 200

        team_project = TeamProject(
            team_id=team_id,
            project_id=project_id
        )

        db.session.add(team_project)
        db.session.commit()

        return jsonify({'team_project': team_project.to_dict()}), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({'message': 'Failed to add project to team', 'error': str(e)}), 500


@teams_bp.route('/<int:team_id>/projects', methods=['GET'])
@jwt_required()
def get_team_projects(team_id):
    """Get all projects for a team"""
    try:
        user_id = int(get_jwt_identity())
        
        # Verify user is member of the team
        team_member = TeamMember.query.filter_by(team_id=team_id, user_id=user_id).first()
        if not team_member or not team_member.is_active:
            return jsonify({'message': 'Not a member of this team'}), 403

        # Get team projects
        team_projects = TeamProject.query.filter_by(team_id=team_id, is_active=True).all()
        project_ids = [tp.project_id for tp in team_projects]
        
        # Get projects
        projects = Project.query.filter(Project.id.in_(project_ids)).all()

        return jsonify({'projects': [p.to_dict() for p in projects]}), 200

    except Exception as e:
        return jsonify({'message': 'Failed to get team projects', 'error': str(e)}), 500