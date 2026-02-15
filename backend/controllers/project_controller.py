"""
Project controller for the AI Code Reviewer application
Handles project management operations including CRUD operations for projects
"""

from flask import request, jsonify
from controllers.base_controller import BaseController
from services.project_service import ProjectService
from repositories.project_repository import ProjectRepository
from utils.mongodb_utils import get_db
from exceptions.controller_exceptions import RequestValidationError


class ProjectController(BaseController):
    """Controller for project operations"""

    def __init__(self):
        """Initialize project controller"""
        super().__init__('projects', '/api/projects')

    def _register_routes(self):
        """Register all project routes"""
        # Public routes
        self.blueprint.add_url_rule('/', 'create_project', self.create_project, methods=['POST'])
        self.blueprint.add_url_rule('/', 'get_projects', self.get_projects, methods=['GET'])
        self.blueprint.add_url_rule('/<project_id>', 'get_project', self.get_project, methods=['GET'])
        self.blueprint.add_url_rule('/<project_id>', 'update_project', self.update_project, methods=['PUT'])
        self.blueprint.add_url_rule('/<project_id>', 'delete_project', self.delete_project, methods=['DELETE'])
        self.blueprint.add_url_rule('/<project_id>/reviews', 'get_project_reviews', self.get_project_reviews, methods=['GET'])

    def _get_service(self) -> ProjectService:
        """Get project service instance"""
        db = get_db()
        project_repository = ProjectRepository(db)
        return ProjectService(project_repository)

    def _get_user_id_from_request(self) -> str:
        """Get user ID from JWT token"""
        from flask_jwt_extended import get_jwt_identity
        user_id = get_jwt_identity()
        if not user_id:
            raise RequestValidationError("Authentication required")
        return user_id

    def create_project(self):
        """Create a new project"""
        def handler():
            user_id = self._get_user_id_from_request()
            data = self._get_request_data()

            # Validate required fields
            self._validate_required_fields(data, ['name'])

            # Prepare project data
            project_data = {
                'user_id': user_id,
                'name': data['name'].strip(),
                'description': data.get('description', ''),
                'created_at': self._get_timestamp(),
                'updated_at': self._get_timestamp()
            }

            # Create project
            service = self._get_service()
            result = service.create(project_data)

            return self._success_response(result['data'], "Project created successfully")

        return self._handle_request(handler)

    def get_projects(self):
        """Get user's projects"""
        def handler():
            user_id = self._get_user_id_from_request()
            data = self._get_request_data()

            # Parse pagination parameters
            pagination = self._validate_pagination_params(data)

            # Get projects
            service = self._get_service()
            projects = service.get_user_projects(
                user_id=user_id,
                limit=pagination['limit'],
                skip=pagination['skip']
            )

            return self._success_response({
                'projects': projects,
                'total': len(projects),
                'limit': pagination['limit'],
                'skip': pagination['skip']
            })

        return self._handle_request(handler)

    def get_project(self):
        """Get specific project"""
        def handler():
            project_id = request.view_args['project_id']
            user_id = self._get_user_id_from_request()

            # Get project
            service = self._get_service()
            project = service.get_by_id(project_id)

            # Check authorization
            if project['user_id'] != user_id:
                raise RequestValidationError("Unauthorized access to this project")

            return self._success_response(project)

        return self._handle_request(handler)

    def update_project(self):
        """Update project information"""
        def handler():
            project_id = request.view_args['project_id']
            user_id = self._get_user_id_from_request()
            data = self._get_request_data()

            # Get project to check ownership
            service = self._get_service()
            project = service.get_by_id(project_id)

            # Check authorization
            if project['user_id'] != user_id:
                raise RequestValidationError("Unauthorized access to this project")

            # Prepare update data
            update_data = {}
            if 'name' in data:
                update_data['name'] = data['name'].strip()
            if 'description' in data:
                update_data['description'] = data['description']
            update_data['updated_at'] = self._get_timestamp()

            # Update project
            result = service.update(project_id, update_data)

            return self._success_response(result['data'], "Project updated successfully")

        return self._handle_request(handler)

    def delete_project(self):
        """Delete project"""
        def handler():
            project_id = request.view_args['project_id']
            user_id = self._get_user_id_from_request()

            # Get project to check ownership
            service = self._get_service()
            project = service.get_by_id(project_id)

            # Check authorization
            if project['user_id'] != user_id:
                raise RequestValidationError("Unauthorized access to this project")

            # Delete project
            service.delete(project_id)

            return self._success_response(None, "Project deleted successfully")

        return self._handle_request(handler)

    def get_project_reviews(self):
        """Get reviews for a specific project"""
        def handler():
            project_id = request.view_args['project_id']
            user_id = self._get_user_id_from_request()
            data = self._get_request_data()

            # Get project to check ownership
            service = self._get_service()
            project = service.get_by_id(project_id)

            # Check authorization
            if project['user_id'] != user_id:
                raise RequestValidationError("Unauthorized access to this project")

            # Parse pagination parameters
            pagination = self._validate_pagination_params(data)

            # Get project reviews
            reviews = service.get_project_reviews(
                project_id=project_id,
                limit=pagination['limit'],
                skip=pagination['skip']
            )

            return self._success_response({
                'reviews': reviews,
                'total': len(reviews),
                'limit': pagination['limit'],
                'skip': pagination['skip']
            })

        return self._handle_request(handler)

    def _log_error(self, error: Exception) -> None:
        """Log project controller errors"""
        # Basic error logging for project operations
        pass