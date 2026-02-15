"""
Team service for the AI Code Reviewer application
Handles team management operations including CRUD operations and team collaboration
"""

from typing import Dict, Any, List, Optional
from datetime import datetime

from services.base_service import BaseService
from repositories.team_repository import TeamRepository
from repositories.user_repository import UserRepository
from exceptions.service_exceptions import (
    ValidationError,
    NotFoundError,
    ExternalServiceError,
    ServiceError,
    ConflictError
)
from utils.mongodb_utils import get_current_ist_time


class TeamService(BaseService):
    """Service for team operations"""

    def __init__(self, team_repository: TeamRepository):
        """Initialize team service"""
        super().__init__(team_repository)
        self.max_teams_per_user = 50
        self.max_members_per_team = 50
        self.max_projects_per_team = 100

    def _validate_data_format(self, data: Dict[str, Any]) -> None:
        """Validate team data format"""
        super()._validate_data_format(data)

        if 'name' in data:
            self._validate_name(data['name'])

        if 'description' in data and data['description']:
            self._validate_description(data['description'])

        if 'settings' in data:
            self._validate_settings(data['settings'])

    def _validate_name(self, name: str) -> None:
        """Validate team name"""
        if not name or not isinstance(name, str):
            raise ValidationError("Team name is required")

        name = name.strip()
        if len(name) < 2:
            raise ValidationError("Team name must be at least 2 characters long")

        if len(name) > 100:
            raise ValidationError("Team name must be less than 100 characters long")

        # Check for invalid characters
        invalid_chars = ['<', '>', ':', '"', '/', '\\', '|', '?', '*']
        if any(char in name for char in invalid_chars):
            raise ValidationError("Team name contains invalid characters")

    def _validate_description(self, description: str) -> None:
        """Validate team description"""
        if not isinstance(description, str):
            raise ValidationError("Description must be a string")

        if len(description) > 2000:
            raise ValidationError("Description must be less than 2000 characters long")

    def _validate_settings(self, settings: Dict[str, Any]) -> None:
        """Validate team settings"""
        if not isinstance(settings, dict):
            raise ValidationError("Settings must be a dictionary")

        # Validate specific settings
        if 'max_members' in settings:
            if not isinstance(settings['max_members'], int) or settings['max_members'] < 1 or settings['max_members'] > 100:
                raise ValidationError("Max members must be between 1 and 100")

        if 'require_approval' in settings:
            if not isinstance(settings['require_approval'], bool):
                raise ValidationError("Require approval must be a boolean")

        if 'allow_invites' in settings:
            if not isinstance(settings['allow_invites'], bool):
                raise ValidationError("Allow invites must be a boolean")

    def create(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new team"""
        self._validate_required_fields(data, ['name', 'description', 'owner_id'])
        self._validate_data_format(data)

        # Check user team limit
        user_teams = self.repository.find_by_owner_id(data['owner_id'])
        if len(user_teams) >= self.max_teams_per_user:
            raise ValidationError(f"Maximum teams per user limit ({self.max_teams_per_user}) reached")

        # Sanitize and prepare data
        sanitized_data = self._sanitize_input(data)
        sanitized_data['status'] = 'active'
        sanitized_data['created_at'] = get_current_ist_time()
        sanitized_data['updated_at'] = get_current_ist_time()

        try:
            team_id = self.repository.create(sanitized_data)

            self._log_action("team_created", sanitized_data['owner_id'], team_id, {
                'team_name': sanitized_data['name'],
                'member_count': 1,
                'description': sanitized_data['description']
            })

            return self._create_success_response(
                {'team_id': team_id},
                "Team created successfully"
            )
        except Exception as error:
            self._log_action("team_creation_failed", data['owner_id'], None, {
                'error': str(error),
                'team_name': data['name']
            })
            raise error

    def get_by_id(self, entity_id: str) -> Optional[Dict[str, Any]]:
        """Get team by ID"""
        self._validate_entity_id(entity_id)
        team = self.repository.find_by_id(entity_id)
        if not team:
            raise NotFoundError("Team not found")
        return team

    def get_all(self, filters: Optional[Dict[str, Any]] = None,
               limit: int = None, skip: int = None) -> List[Dict[str, Any]]:
        """Get all teams with optional filters"""
        self._validate_pagination(limit, skip)
        return self.repository.find_by_filter(filters or {}, limit, skip)

    def update(self, entity_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Update team information"""
        self._validate_entity_id(entity_id)
        team = self.get_by_id(entity_id)

        # Check ownership
        self._check_authorization(team['owner_id'], "update", entity_id)

        # Validate and sanitize data
        sanitized_data = self._sanitize_input(data)
        if 'name' in sanitized_data:
            self._validate_name(sanitized_data['name'])
        if 'description' in sanitized_data:
            self._validate_description(sanitized_data['description'])
        if 'settings' in sanitized_data:
            self._validate_settings(sanitized_data['settings'])

        try:
            updated = self.repository.update(entity_id, sanitized_data)
            if not updated:
                raise NotFoundError("Team not found or update failed")

            updated_team = self.get_by_id(entity_id)

            self._log_action("team_updated", team['owner_id'], entity_id, {
                'updated_fields': list(sanitized_data.keys()),
                'old_name': team['name'],
                'new_name': updated_team['name']
            })

            return self._create_success_response(
                updated_team,
                "Team updated successfully"
            )
        except Exception as error:
            self._log_action("team_update_failed", team['owner_id'], entity_id, {
                'error': str(error)
            })
            raise error

    def delete(self, entity_id: str) -> bool:
        """Delete team"""
        self._validate_entity_id(entity_id)
        team = self.get_by_id(entity_id)

        # Check ownership
        self._check_authorization(team['owner_id'], "delete", entity_id)

        try:
            # Delete team collaborations first
            self.repository.delete_team_collaborations(entity_id)

            # Delete team
            deleted = self.repository.delete(entity_id)
            if not deleted:
                raise NotFoundError("Team not found or deletion failed")

            self._log_action("team_deleted", team['owner_id'], entity_id, {
                'team_name': team['name'],
                'member_count': len(team['members'])
            })

            return True
        except Exception as error:
            self._log_action("team_deletion_failed", team['owner_id'], entity_id, {
                'error': str(error)
            })
            raise error

    def get_user_teams(self, user_id: str, limit: int = None, skip: int = None) -> List[Dict[str, Any]]:
        """Get teams for a specific user"""
        self._validate_entity_id(user_id)
        self._validate_pagination(limit, skip)
        return self.repository.find_by_user_id(user_id, limit, skip)

    def add_member(self, team_id: str, email: str, role: str = 'member') -> Dict[str, Any]:
        """Add member to team"""
        self._validate_entity_id(team_id)

        team = self.get_by_id(team_id)

        # Find user by email
        from repositories.user_repository import UserRepository
        from utils.mongodb_utils import get_db

        user_repo = UserRepository(get_db())
        user = user_repo.find_by_email(email)

        if not user:
            raise NotFoundError(f"User with email {email} not found")

        if user['_id'] in team['members']:
            raise ConflictError("User is already a team member")

        # Check member limit
        if len(team['members']) >= team['settings'].get('max_members', self.max_members_per_team):
            raise ValidationError(f"Team member limit ({team['settings']['max_members']}) reached")

        try:
            # Add member to team
            updated = self.repository.add_member(team_id, user['_id'], role)
            if not updated:
                raise NotFoundError("Team not found or update failed")

            self._log_action("team_member_added", team['owner_id'], team_id, {
                'member_email': email,
                'team_name': team['name'],
                'member_role': role
            })

            return self._create_success_response(
                None,
                "Member added successfully"
            )
        except Exception as error:
            self._log_action("team_member_add_failed", team['owner_id'], team_id, {
                'error': str(error),
                'member_email': email
            })
            raise error

    def remove_member(self, team_id: str, member_id: str, requester_id: str) -> bool:
        """Remove member from team"""
        self._validate_entity_id(team_id)

        team = self.get_by_id(team_id)

        # Check if requester is owner or removing themselves
        if team['owner_id'] != requester_id and requester_id != member_id:
            raise ValidationError("Only team owner or the member themselves can remove members")

        # Cannot remove team owner
        if team['owner_id'] == member_id:
            raise ValidationError("Cannot remove team owner")

        try:
            # Remove member from team
            updated = self.repository.remove_member(team_id, member_id)
            if not updated:
                raise NotFoundError("Team not found or member not found")

            self._log_action("team_member_removed", team['owner_id'], team_id, {
                'member_id': member_id,
                'team_name': team['name']
            })

            return True
        except Exception as error:
            self._log_action("team_member_remove_failed", team['owner_id'], team_id, {
                'error': str(error),
                'member_id': member_id
            })
            raise error

    def get_team_members(self, team_id: str) -> List[Dict[str, Any]]:
        """Get team members"""
        self._validate_entity_id(team_id)
        return self.repository.get_team_members(team_id)

    def add_project(self, team_id: str, project_id: str) -> Dict[str, Any]:
        """Add project to team"""
        self._validate_entity_id(team_id)

        team = self.get_by_id(team_id)

        # Check project limit
        if len(team['projects']) >= team['settings'].get('max_projects', self.max_projects_per_team):
            raise ValidationError(f"Team project limit ({team['settings']['max_projects']}) reached")

        # Check if project already exists
        if project_id in team['projects']:
            raise ConflictError("Project is already in the team")

        try:
            # Add project to team
            updated = self.repository.add_project(team_id, project_id)
            if not updated:
                raise NotFoundError("Team not found or project add failed")

            self._log_action("team_project_added", team['owner_id'], team_id, {
                'project_id': project_id,
                'team_name': team['name']
            })

            return self._create_success_response(
                None,
                "Project added successfully"
            )
        except Exception as error:
            self._log_action("team_project_add_failed", team['owner_id'], team_id, {
                'error': str(error),
                'project_id': project_id
            })
            raise error

    def remove_project(self, team_id: str, project_id: str) -> bool:
        """Remove project from team"""
        self._validate_entity_id(team_id)

        team = self.get_by_id(team_id)

        try:
            # Remove project from team
            updated = self.repository.remove_project(team_id, project_id)
            if not updated:
                raise NotFoundError("Team not found or project not found")

            self._log_action("team_project_removed", team['owner_id'], team_id, {
                'project_id': project_id,
                'team_name': team['name']
            })

            return True
        except Exception as error:
            self._log_action("team_project_remove_failed", team['owner_id'], team_id, {
                'error': str(error),
                'project_id': project_id
            })
            raise error

    def get_team_projects(self, team_id: str) -> List[Dict[str, Any]]:
        """Get team projects"""
        self._validate_entity_id(team_id)
        return self.repository.get_team_projects(team_id)

    def create_collaboration(self, team_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create team collaboration"""
        self._validate_entity_id(team_id)

        team = self.get_by_id(team_id)

        # Check ownership
        self._check_authorization(team['owner_id'], "create_collaboration", team_id)

        # Validate collaboration data
        if 'title' not in data or 'type' not in data:
            raise ValidationError("Title and type are required for collaboration")

        try:
            collaboration_id = self.repository.create_collaboration(team_id, data)

            self._log_action("team_collaboration_created", team['owner_id'], team_id, {
                'collaboration_title': data['title'],
                'collaboration_type': data['type'],
                'team_name': team['name']
            })

            return self._create_success_response(
                {'collaboration_id': collaboration_id},
                "Collaboration created successfully"
            )
        except Exception as error:
            self._log_action("team_collaboration_create_failed", team['owner_id'], team_id, {
                'error': str(error),
                'collaboration_title': data.get('title', 'Unknown')
            })
            raise error

    def get_team_collaborations(self, team_id: str) -> List[Dict[str, Any]]:
        """Get team collaborations"""
        self._validate_entity_id(team_id)
        return self.repository.get_team_collaborations(team_id)

    def update_collaboration(self, collab_id: str, data: Dict[str, Any], requester_id: str) -> Dict[str, Any]:
        """Update collaboration"""
        self._validate_entity_id(collab_id)

        collaboration = self.repository.find_collaboration_by_id(collab_id)
        if not collaboration:
            raise NotFoundError("Collaboration not found")

        # Check permissions
        if collaboration['team_id'] in [t['id'] for t in self.get_user_teams(requester_id)]:
            team = self.get_by_id(collaboration['team_id'])
            if team['owner_id'] != requester_id:
                raise ValidationError("Only team owner can update collaboration")
        else:
            raise ValidationError("You don't have permission to update this collaboration")

        try:
            updated = self.repository.update_collaboration(collab_id, data)
            if not updated:
                raise NotFoundError("Collaboration not found or update failed")

            self._log_action("team_collaboration_updated", requester_id, collaboration['team_id'], {
                'collaboration_id': collab_id,
                'updated_fields': list(data.keys())
            })

            return self._create_success_response(
                None,
                "Collaboration updated successfully"
            )
        except Exception as error:
            self._log_action("team_collaboration_update_failed", requester_id, collaboration['team_id'], {
                'error': str(error),
                'collaboration_id': collab_id
            })
            raise error

    def delete_collaboration(self, collab_id: str, requester_id: str) -> bool:
        """Delete collaboration"""
        self._validate_entity_id(collab_id)

        collaboration = self.repository.find_collaboration_by_id(collab_id)
        if not collaboration:
            raise NotFoundError("Collaboration not found")

        # Check permissions
        if collaboration['team_id'] in [t['id'] for t in self.get_user_teams(requester_id)]:
            team = self.get_by_id(collaboration['team_id'])
            if team['owner_id'] != requester_id:
                raise ValidationError("Only team owner can delete collaboration")
        else:
            raise ValidationError("You don't have permission to delete this collaboration")

        try:
            deleted = self.repository.delete_collaboration(collab_id)
            if not deleted:
                raise NotFoundError("Collaboration not found or deletion failed")

            self._log_action("team_collaboration_deleted", requester_id, collaboration['team_id'], {
                'collaboration_id': collab_id
            })

            return True
        except Exception as error:
            self._log_action("team_collaboration_delete_failed", requester_id, collaboration['team_id'], {
                'error': str(error),
                'collaboration_id': collab_id
            })
            raise error

    def get_team_activity(self, team_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent team activity"""
        self._validate_entity_id(team_id)
        return self.repository.get_team_activity(team_id, limit)