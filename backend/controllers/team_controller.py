"""
Team controller for the AI Code Reviewer application
Handles team management operations including CRUD operations for teams and team members
"""

from flask import request, jsonify
from controllers.base_controller import BaseController
from services.team_service import TeamService
from repositories.team_repository import TeamRepository
from utils.mongodb_utils import get_db
from exceptions.controller_exceptions import RequestValidationError


class TeamController(BaseController):
    """Controller for team operations"""

    def __init__(self):
        """Initialize team controller"""
        super().__init__('teams', '/api/teams')

    def _register_routes(self):
        """Register all team routes"""
        # Team CRUD routes
        self.blueprint.add_url_rule('/', 'create_team', self.create_team, methods=['POST'])
        self.blueprint.add_url_rule('/', 'get_teams', self.get_teams, methods=['GET'])
        self.blueprint.add_url_rule('/<team_id>', 'get_team', self.get_team, methods=['GET'])
        self.blueprint.add_url_rule('/<team_id>', 'update_team', self.update_team, methods=['PUT'])
        self.blueprint.add_url_rule('/<team_id>', 'delete_team', self.delete_team, methods=['DELETE'])

        # Team member routes
        self.blueprint.add_url_rule('/<team_id>/members', 'add_team_member', self.add_team_member, methods=['POST'])
        self.blueprint.add_url_rule('/<team_id>/members/<user_id>', 'remove_team_member', self.remove_team_member, methods=['DELETE'])
        self.blueprint.add_url_rule('/<team_id>/members', 'get_team_members', self.get_team_members, methods=['GET'])

        # Team project routes
        self.blueprint.add_url_rule('/<team_id>/projects', 'add_team_project', self.add_team_project, methods=['POST'])
        self.blueprint.add_url_rule('/<team_id>/projects/<project_id>', 'remove_team_project', self.remove_team_project, methods=['DELETE'])
        self.blueprint.add_url_rule('/<team_id>/projects', 'get_team_projects', self.get_team_projects, methods=['GET'])

        # Team collaboration routes
        self.blueprint.add_url_rule('/<team_id>/collaborations', 'create_collaboration', self.create_collaboration, methods=['POST'])
        self.blueprint.add_url_rule('/<team_id>/collaborations', 'get_team_collaborations', self.get_team_collaborations, methods=['GET'])
        self.blueprint.add_url_rule('/collaborations/<collab_id>', 'update_collaboration', self.update_collaboration, methods=['PUT'])
        self.blueprint.add_url_rule('/collaborations/<collab_id>', 'delete_collaboration', self.delete_collaboration, methods=['DELETE'])

    def _get_service(self) -> TeamService:
        """Get team service instance"""
        db = get_db()
        team_repository = TeamRepository(db)
        return TeamService(team_repository)

    def _get_user_id_from_request(self) -> str:
        """Get user ID from JWT token"""
        from flask_jwt_extended import get_jwt_identity
        user_id = get_jwt_identity()
        if not user_id:
            raise RequestValidationError("Authentication required")
        return user_id

    def create_team(self):
        """Create a new team"""
        def handler():
            user_id = self._get_user_id_from_request()
            data = self._get_request_data()

            # Validate required fields
            self._validate_required_fields(data, ['name', 'description'])

            # Prepare team data
            team_data = {
                'name': data['name'].strip(),
                'description': data.get('description', ''),
                'owner_id': user_id,
                'created_at': self._get_timestamp(),
                'updated_at': self._get_timestamp(),
                'status': 'active',
                'members': [user_id],  # Creator is automatically a member
                'projects': [],
                'settings': {
                    'allow_invites': data.get('allow_invites', True),
                    'require_approval': data.get('require_approval', False),
                    'max_members': data.get('max_members', 50)
                }
            }

            # Create team
            service = self._get_service()
            result = service.create(team_data)

            return self._success_response(result['data'], "Team created successfully")

        return self._handle_request(handler)

    def get_teams(self):
        """Get user's teams"""
        def handler():
            user_id = self._get_user_id_from_request()
            data = self._get_request_data()

            # Parse pagination parameters
            pagination = self._validate_pagination_params(data)

            # Get teams
            service = self._get_service()
            teams = service.get_user_teams(
                user_id=user_id,
                limit=pagination['limit'],
                skip=pagination['skip']
            )

            return self._success_response({
                'teams': teams,
                'total': len(teams),
                'limit': pagination['limit'],
                'skip': pagination['skip']
            })

        return self._handle_request(handler)

    def get_team(self):
        """Get specific team details"""
        def handler():
            team_id = request.view_args['team_id']
            user_id = self._get_user_id_from_request()

            # Get team
            service = self._get_service()
            team = service.get_by_id(team_id)

            # Check if user is a member
            if user_id not in team['members'] and team['owner_id'] != user_id:
                raise RequestValidationError("Unauthorized access to this team")

            return self._success_response(team)

        return self._handle_request(handler)

    def update_team(self):
        """Update team information"""
        def handler():
            team_id = request.view_args['team_id']
            user_id = self._get_user_id_from_request()
            data = self._get_request_data()

            # Get team to check ownership
            service = self._get_service()
            team = service.get_by_id(team_id)

            # Check if user is owner
            if team['owner_id'] != user_id:
                raise RequestValidationError("Only team owner can update team information")

            # Prepare update data
            update_data = {}
            if 'name' in data:
                update_data['name'] = data['name'].strip()
            if 'description' in data:
                update_data['description'] = data['description']
            if 'settings' in data:
                update_data['settings'] = data['settings']
            update_data['updated_at'] = self._get_timestamp()

            # Update team
            result = service.update(team_id, update_data)

            return self._success_response(result['data'], "Team updated successfully")

        return self._handle_request(handler)

    def delete_team(self):
        """Delete team"""
        def handler():
            team_id = request.view_args['team_id']
            user_id = self._get_user_id_from_request()

            # Get team to check ownership
            service = self._get_service()
            team = service.get_by_id(team_id)

            # Check if user is owner
            if team['owner_id'] != user_id:
                raise RequestValidationError("Only team owner can delete team")

            # Delete team
            service.delete(team_id)

            return self._success_response(None, "Team deleted successfully")

        return self._handle_request(handler)

    def add_team_member(self):
        """Add member to team"""
        def handler():
            team_id = request.view_args['team_id']
            user_id = self._get_user_id_from_request()
            data = self._get_request_data()

            # Get team to check permissions
            service = self._get_service()
            team = service.get_by_id(team_id)

            # Check if user has permission to add members
            if team['owner_id'] != user_id and not team['settings'].get('allow_invites', False):
                raise RequestValidationError("You don't have permission to add members")

            # Prepare member data
            member_email = data.get('email', '').strip()
            member_role = data.get('role', 'member')

            # Add member
            result = service.add_member(team_id, member_email, member_role)

            return self._success_response(result['data'], "Member added successfully")

        return self._handle_request(handler)

    def remove_team_member(self):
        """Remove member from team"""
        def handler():
            team_id = request.view_args['team_id']
            member_id = request.view_args['user_id']
            user_id = self._get_user_id_from_request()

            # Get team to check permissions
            service = self._get_service()
            team = service.get_by_id(team_id)

            # Check if user is owner or removing themselves
            if team['owner_id'] != user_id and user_id != member_id:
                raise RequestValidationError("Only team owner or the member themselves can remove members")

            # Remove member
            service.remove_member(team_id, member_id, user_id)

            return self._success_response(None, "Member removed successfully")

        return self._handle_request(handler)

    def get_team_members(self):
        """Get team members"""
        def handler():
            team_id = request.view_args['team_id']
            user_id = self._get_user_id_from_request()

            # Get team to check access
            service = self._get_service()
            team = service.get_by_id(team_id)

            # Check if user is a member
            if user_id not in team['members'] and team['owner_id'] != user_id:
                raise RequestValidationError("Unauthorized access to this team")

            # Get members
            members = service.get_team_members(team_id)

            return self._success_response({
                'members': members,
                'total': len(members)
            })

        return self._handle_request(handler)

    def add_team_project(self):
        """Add project to team"""
        def handler():
            team_id = request.view_args['team_id']
            user_id = self._get_user_id_from_request()
            data = self._get_request_data()

            # Get team to check permissions
            service = self._get_service()
            team = service.get_by_id(team_id)

            # Check if user is owner
            if team['owner_id'] != user_id:
                raise RequestValidationError("Only team owner can add projects")

            # Add project
            project_id = data.get('project_id')
            result = service.add_project(team_id, project_id)

            return self._success_response(result['data'], "Project added to team successfully")

        return self._handle_request(handler)

    def remove_team_project(self):
        """Remove project from team"""
        def handler():
            team_id = request.view_args['team_id']
            project_id = request.view_args['project_id']
            user_id = self._get_user_id_from_request()

            # Get team to check permissions
            service = self._get_service()
            team = service.get_by_id(team_id)

            # Check if user is owner
            if team['owner_id'] != user_id:
                raise RequestValidationError("Only team owner can remove projects")

            # Remove project
            service.remove_project(team_id, project_id)

            return self._success_response(None, "Project removed from team successfully")

        return self._handle_request(handler)

    def get_team_projects(self):
        """Get team projects"""
        def handler():
            team_id = request.view_args['team_id']
            user_id = self._get_user_id_from_request()

            # Get team to check access
            service = self._get_service()
            team = service.get_by_id(team_id)

            # Check if user is a member
            if user_id not in team['members'] and team['owner_id'] != user_id:
                raise RequestValidationError("Unauthorized access to this team")

            # Get projects
            projects = service.get_team_projects(team_id)

            return self._success_response({
                'projects': projects,
                'total': len(projects)
            })

        return self._handle_request(handler)

    def create_collaboration(self):
        """Create team collaboration"""
        def handler():
            team_id = request.view_args['team_id']
            user_id = self._get_user_id_from_request()
            data = self._get_request_data()

            # Get team to check permissions
            service = self._get_service()
            team = service.get_by_id(team_id)

            # Check if user is owner
            if team['owner_id'] != user_id:
                raise RequestValidationError("Only team owner can create collaborations")

            # Prepare collaboration data
            collab_data = {
                'title': data.get('title', 'Team Collaboration'),
                'description': data.get('description', ''),
                'type': data.get('type', 'code_review'),
                'settings': data.get('settings', {}),
                'created_at': self._get_timestamp(),
                'status': 'active'
            }

            # Create collaboration
            result = service.create_collaboration(team_id, collab_data)

            return self._success_response(result['data'], "Collaboration created successfully")

        return self._handle_request(handler)

    def get_team_collaborations(self):
        """Get team collaborations"""
        def handler():
            team_id = request.view_args['team_id']
            user_id = self._get_user_id_from_request()

            # Get team to check access
            service = self._get_service()
            team = service.get_by_id(team_id)

            # Check if user is a member
            if user_id not in team['members'] and team['owner_id'] != user_id:
                raise RequestValidationError("Unauthorized access to this team")

            # Get collaborations
            collaborations = service.get_team_collaborations(team_id)

            return self._success_response({
                'collaborations': collaborations,
                'total': len(collaborations)
            })

        return self._handle_request(handler)

    def update_collaboration(self):
        """Update collaboration"""
        def handler():
            collab_id = request.view_args['collab_id']
            user_id = self._get_user_id_from_request()
            data = self._get_request_data()

            # Update collaboration
            service = self._get_service()
            result = service.update_collaboration(collab_id, data, user_id)

            return self._success_response(result['data'], "Collaboration updated successfully")

        return self._handle_request(handler)

    def delete_collaboration(self):
        """Delete collaboration"""
        def handler():
            collab_id = request.view_args['collab_id']
            user_id = self._get_user_id_from_request()

            # Delete collaboration
            service = self._get_service()
            service.delete_collaboration(collab_id, user_id)

            return self._success_response(None, "Collaboration deleted successfully")

        return self._handle_request(handler)

    def _log_error(self, error: Exception) -> None:
        """Log team controller errors"""
        # Basic error logging for team operations
        pass