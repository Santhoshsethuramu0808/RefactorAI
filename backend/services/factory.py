"""
Service factory for the AI Code Reviewer application
Provides centralized service instance creation and management
"""

from typing import Dict, Any, Optional
from services.auth_service import AuthService
from services.review_service import ReviewService
from services.project_service import ProjectService
from services.team_service import TeamService
from services.admin_service import AdminService
from repositories.user_repository import UserRepository
from repositories.review_repository import ReviewRepository
from repositories.project_repository import ProjectRepository
from repositories.team_repository import TeamRepository
from utils.mongodb_utils import get_db


class ServiceFactory:
    """Factory class for creating and managing service instances"""

    _instances: Dict[str, Any] = {}

    @classmethod
    def create_service(cls, service_type: str) -> Any:
        """
        Create a service instance

        Args:
            service_type: Type of service to create ('auth', 'review', 'project', 'team', 'admin')

        Returns:
            Service instance

        Raises:
            ValueError: If service type is invalid
        """
        if service_type in cls._instances:
            return cls._instances[service_type]

        db = get_db()

        if service_type == 'auth':
            repository = UserRepository(db)
            service = AuthService(repository)
        elif service_type == 'review':
            repository = ReviewRepository(db)
            service = ReviewService(repository)
        elif service_type == 'project':
            repository = ProjectRepository(db)
            service = ProjectService(repository)
        elif service_type == 'team':
            repository = TeamRepository(db)
            service = TeamService(repository)
        elif service_type == 'admin':
            user_repository = UserRepository(db)
            review_repository = ReviewRepository(db)
            service = AdminService(user_repository, review_repository)
        else:
            raise ValueError(f"Invalid service type: {service_type}")

        cls._instances[service_type] = service
        return service

    @classmethod
    def get_service(cls, service_type: str) -> Any:
        """
        Get a service instance (creates if not exists)

        Args:
            service_type: Type of service to get

        Returns:
            Service instance
        """
        return cls.create_service(service_type)

    @classmethod
    def reset(cls) -> None:
        """Reset all service instances (mainly for testing)"""
        cls._instances.clear()

    @classmethod
    def get_available_services(cls) -> Dict[str, type]:
        """Get available service types and their classes"""
        return {
            'auth': AuthService,
            'review': ReviewService,
            'project': ProjectService,
            'team': TeamService,
            'admin': AdminService
        }

    @classmethod
    def create_all_services(cls) -> Dict[str, Any]:
        """Create all available services"""
        services = {}
        for service_type in cls.get_available_services().keys():
            services[service_type] = cls.create_service(service_type)
        return services

    @classmethod
    def get_service_info(cls, service_type: str) -> Dict[str, Any]:
        """
        Get information about a service

        Args:
            service_type: Type of service to get info for

        Returns:
            Service information
        """
        service_info = {
            'auth': {
                'class': AuthService,
                'repository': UserRepository,
                'description': 'Handles user authentication, registration, and profile management'
            },
            'review': {
                'class': ReviewService,
                'repository': ReviewRepository,
                'description': 'Handles code review submissions, AI processing, and review results'
            },
            'project': {
                'class': ProjectService,
                'repository': ProjectRepository,
                'description': 'Handles project management operations including CRUD operations'
            },
            'team': {
                'class': TeamService,
                'repository': TeamRepository,
                'description': 'Handles team management operations and team collaboration'
            },
            'admin': {
                'class': AdminService,
                'repositories': [UserRepository, ReviewRepository],
                'description': 'Handles administrative operations and system management'
            }
        }

        return service_info.get(service_type, {})

    @classmethod
    def validate_service_dependencies(cls, service_type: str) -> bool:
        """
        Validate service dependencies

        Args:
            service_type: Type of service to validate

        Returns:
            True if dependencies are satisfied
        """
        try:
            # Try to create the service
            cls.create_service(service_type)
            return True
        except Exception:
            return False

    @classmethod
    def get_service_health(cls, service_type: str) -> Dict[str, Any]:
        """
        Get service health status

        Args:
            service_type: Type of service to check

        Returns:
            Health status information
        """
        try:
            service = cls.get_service(service_type)

            # Check if service has health check method
            if hasattr(service, '_check_health'):
                health_status = service._check_health()
            else:
                health_status = {'status': 'unknown'}

            return {
                'service_type': service_type,
                'status': 'healthy',
                'instance': service,
                'health_check': health_status,
                'last_checked': str(service.__class__) + '-' + str(id(service))
            }
        except Exception as e:
            return {
                'service_type': service_type,
                'status': 'unhealthy',
                'error': str(e),
                'last_checked': 'unknown'
            }

    @classmethod
    def get_all_services_health(cls) -> Dict[str, Any]:
        """Get health status for all services"""
        health_status = {}
        for service_type in cls.get_available_services().keys():
            health_status[service_type] = cls.get_service_health(service_type)
        return health_status