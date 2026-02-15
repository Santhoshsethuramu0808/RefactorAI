"""
Project service for the AI Code Reviewer application
Handles project management operations including CRUD operations and business logic
"""

from typing import Dict, Any, List, Optional
from datetime import datetime

from services.base_service import BaseService
from repositories.project_repository import ProjectRepository
from exceptions.service_exceptions import (
    ValidationError,
    NotFoundError,
    ExternalServiceError,
    ServiceError
)
from utils.mongodb_utils import get_current_ist_time


class ProjectService(BaseService):
    """Service for project operations"""

    def __init__(self, project_repository: ProjectRepository):
        """Initialize project service"""
        super().__init__(project_repository)
        self.max_projects_per_user = 100
        self.max_name_length = 200
        self.max_description_length = 2000

    def _validate_data_format(self, data: Dict[str, Any]) -> None:
        """Validate project data format"""
        super()._validate_data_format(data)

        if 'name' in data:
            self._validate_name(data['name'])

        if 'description' in data and data['description']:
            self._validate_description(data['description'])

    def _validate_name(self, name: str) -> None:
        """Validate project name"""
        if not name or not isinstance(name, str):
            raise ValidationError("Project name is required")

        name = name.strip()
        if len(name) < 2:
            raise ValidationError("Project name must be at least 2 characters long")

        if len(name) > self.max_name_length:
            raise ValidationError(f"Project name must be less than {self.max_name_length} characters long")

        # Check for invalid characters
        invalid_chars = ['<', '>', ':', '"', '/', '\\', '|', '?', '*']
        if any(char in name for char in invalid_chars):
            raise ValidationError("Project name contains invalid characters")

        # Check for offensive language
        offensive_words = ['spam', 'scam', 'fraud', 'hack', 'malware', 'virus']
        if any(word in name.lower() for word in offensive_words):
            raise ValidationError("Project name contains inappropriate content")

    def _validate_description(self, description: str) -> None:
        """Validate project description"""
        if not isinstance(description, str):
            raise ValidationError("Description must be a string")

        if len(description) > self.max_description_length:
            raise ValidationError(f"Description must be less than {self.max_description_length} characters long")

    def create(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new project"""
        self._validate_required_fields(data, ['user_id', 'name'])
        self._validate_data_format(data)

        # Check user project limit
        user_projects = self.repository.find_by_user_id(data['user_id'])
        if len(user_projects) >= self.max_projects_per_user:
            raise ValidationError(f"Maximum projects per user limit ({self.max_projects_per_user}) reached")

        # Sanitize and prepare data
        sanitized_data = self._sanitize_input(data)
        sanitized_data['status'] = 'active'
        sanitized_data['created_at'] = get_current_ist_time()
        sanitized_data['updated_at'] = get_current_ist_time()

        try:
            project_id = self.repository.create(sanitized_data)

            self._log_action("project_created", sanitized_data['user_id'], project_id, {
                'name': sanitized_data['name'],
                'description': sanitized_data['description']
            })

            return self._create_success_response(
                {'project_id': project_id},
                "Project created successfully"
            )
        except Exception as error:
            self._log_action("project_creation_failed", data['user_id'], None, {
                'error': str(error),
                'name': data['name']
            })
            raise error

    def get_by_id(self, entity_id: str) -> Optional[Dict[str, Any]]:
        """Get project by ID"""
        self._validate_entity_id(entity_id)
        project = self.repository.find_by_id(entity_id)
        if not project:
            raise NotFoundError("Project not found")
        return project

    def get_all(self, filters: Optional[Dict[str, Any]] = None,
               limit: int = None, skip: int = None) -> List[Dict[str, Any]]:
        """Get all projects with optional filters"""
        self._validate_pagination(limit, skip)
        return self.repository.find_by_filter(filters or {}, limit, skip)

    def update(self, entity_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Update project information"""
        self._validate_entity_id(entity_id)
        project = self.get_by_id(entity_id)

        # Check authorization
        self._check_authorization(project['user_id'], "update", entity_id)

        # Validate and sanitize data
        sanitized_data = self._sanitize_input(data)
        if 'name' in sanitized_data:
            self._validate_name(sanitized_data['name'])
        if 'description' in sanitized_data:
            self._validate_description(sanitized_data['description'])

        try:
            updated = self.repository.update(entity_id, sanitized_data)
            if not updated:
                raise NotFoundError("Project not found or update failed")

            updated_project = self.get_by_id(entity_id)

            self._log_action("project_updated", project['user_id'], entity_id, {
                'updated_fields': list(sanitized_data.keys()),
                'old_name': project['name'],
                'new_name': updated_project['name']
            })

            return self._create_success_response(
                updated_project,
                "Project updated successfully"
            )
        except Exception as error:
            self._log_action("project_update_failed", project['user_id'], entity_id, {
                'error': str(error)
            })
            raise error

    def delete(self, entity_id: str) -> bool:
        """Delete project"""
        self._validate_entity_id(entity_id)
        project = self.get_by_id(entity_id)

        # Check authorization
        self._check_authorization(project['user_id'], "delete", entity_id)

        try:
            # Delete associated reviews first
            self.repository.delete_project_reviews(entity_id)

            # Delete project
            deleted = self.repository.delete(entity_id)
            if not deleted:
                raise NotFoundError("Project not found or deletion failed")

            self._log_action("project_deleted", project['user_id'], entity_id, {
                'project_name': project['name']
            })

            return True
        except Exception as error:
            self._log_action("project_deletion_failed", project['user_id'], entity_id, {
                'error': str(error)
            })
            raise error

    def get_user_projects(self, user_id: str, limit: int = None, skip: int = None) -> List[Dict[str, Any]]:
        """Get projects for a specific user"""
        self._validate_entity_id(user_id)
        self._validate_pagination(limit, skip)
        return self.repository.find_by_user_id(user_id, limit, skip)

    def get_project_reviews(self, project_id: str, limit: int = None, skip: int = None) -> List[Dict[str, Any]]:
        """Get reviews for a specific project"""
        self._validate_entity_id(project_id)
        self._validate_pagination(limit, skip)
        return self.repository.find_by_project_id(project_id, limit, skip)

    def get_project_stats(self, user_id: str = None) -> Dict[str, Any]:
        """Get project statistics"""
        stats = self.repository.get_project_stats(user_id)

        if user_id:
            return {
                'total_projects': stats.get('total_projects', 0),
                'active_projects': stats.get('active_projects', 0),
                'inactive_projects': stats.get('inactive_projects', 0),
                'avg_reviews_per_project': stats.get('avg_reviews_per_project', 0)
            }
        else:
            return {
                'total_projects': stats.get('total_projects', 0),
                'active_projects': stats.get('active_projects', 0),
                'inactive_projects': stats.get('inactive_projects', 0),
                'top_users': stats.get('top_users', [])
            }

    def get_recent_projects(self, limit: int = 10, user_id: str = None) -> List[Dict[str, Any]]:
        """Get recent projects"""
        self._validate_pagination(limit)
        return self.repository.get_recent_projects(limit, user_id)

    def search_projects(self, search_term: str, user_id: str = None,
                       limit: int = None, skip: int = None) -> List[Dict[str, Any]]:
        """Search projects"""
        self._validate_pagination(limit, skip)
        return self.repository.search_projects(search_term, user_id, limit, skip)

    def archive_project(self, project_id: str) -> Dict[str, Any]:
        """Archive a project"""
        self._validate_entity_id(project_id)
        project = self.get_by_id(project_id)

        # Check authorization
        self._check_authorization(project['user_id'], "archive", project_id)

        try:
            updated = self.repository.update(project_id, {'status': 'archived'})
            if not updated:
                raise NotFoundError("Project not found or archive failed")

            self._log_action("project_archived", project['user_id'], project_id, {
                'project_name': project['name']
            })

            return self._create_success_response(
                None,
                "Project archived successfully"
            )
        except Exception as error:
            self._log_action("project_archive_failed", project['user_id'], project_id, {
                'error': str(error)
            })
            raise error

    def restore_project(self, project_id: str) -> Dict[str, Any]:
        """Restore an archived project"""
        self._validate_entity_id(project_id)
        project = self.get_by_id(project_id)

        # Check authorization
        self._check_authorization(project['user_id'], "restore", project_id)

        try:
            updated = self.repository.update(project_id, {'status': 'active'})
            if not updated:
                raise NotFoundError("Project not found or restore failed")

            self._log_action("project_restored", project['user_id'], project_id, {
                'project_name': project['name']
            })

            return self._create_success_response(
                None,
                "Project restored successfully"
            )
        except Exception as error:
            self._log_action("project_restore_failed", project['user_id'], project_id, {
                'error': str(error)
            })
            raise error