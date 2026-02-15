"""
Team repository for the AI Code Reviewer application
Handles data access operations for teams and team collaborations
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
from bson import ObjectId

from repositories.base_repository import BaseRepository
from exceptions.repository_exceptions import RepositoryError, DataValidationError
from utils.mongodb_utils import get_db


class TeamRepository(BaseRepository):
    """Repository for team data operations"""

    def __init__(self, db):
        """Initialize team repository"""
        super().__init__(db, 'teams')
        self.required_fields = ['name', 'description', 'owner_id', 'members', 'status']

    def _get_object_id(self, entity_id: str) -> ObjectId:
        """Convert string ID to ObjectId"""
        if isinstance(entity_id, ObjectId):
            return entity_id
        try:
            return ObjectId(entity_id)
        except Exception:
            raise RepositoryError(f"Invalid ID format: {entity_id}")

    def _validate_required_fields(self, data: Dict[str, Any]) -> None:
        """Validate required fields are present"""
        missing_fields = [field for field in self.required_fields if field not in data or data[field] is None]
        if missing_fields:
            raise DataValidationError(f"Required fields are missing: {', '.join(missing_fields)}")

    def _validate_entity_id(self, entity_id: str) -> None:
        """Validate entity ID format"""
        if not entity_id or not isinstance(entity_id, str):
            raise DataValidationError("Invalid entity ID")

    def create(self, data: Dict[str, Any]) -> str:
        """Create a new team"""
        try:
            self._validate_required_fields(data)
            self._validate_data_format(data)

            # Insert team
            result = self.collection.insert_one(data)
            if not result.acknowledged:
                raise RepositoryError("Failed to create team")

            return str(result.inserted_id)
        except Exception as error:
            raise RepositoryError(f"Team creation failed: {str(error)}")

    def find_by_id(self, entity_id: str) -> Optional[Dict[str, Any]]:
        """Find team by ID"""
        try:
            team = self.collection.find_one({'_id': self._get_object_id(entity_id)})
            if team:
                # Convert ObjectId to string for consistency
                team['_id'] = str(team['_id'])
                # Convert member IDs to strings
                team['members'] = [str(member_id) if isinstance(member_id, str) else str(member_id) for member_id in team['members']]
                # Convert project IDs to strings
                team['projects'] = [str(project_id) if isinstance(project_id, str) else str(project_id) for project_id in team['projects']]
                return team
            return None
        except Exception as error:
            raise RepositoryError(f"Team lookup failed: {str(error)}")

    def find_by_filter(self, filters: Dict[str, Any], limit: int = None, skip: int = None, sort: List[tuple] = None) -> List[Dict[str, Any]]:
        """Find teams by filter criteria"""
        try:
            query = {}
            if 'owner_id' in filters:
                query['owner_id'] = filters['owner_id']
            if 'status' in filters:
                query['status'] = filters['status']
            if 'members' in filters:
                query['members'] = {'$in': filters['members']}

            cursor = self.collection.find(query)

            # Apply sorting
            if sort:
                cursor = cursor.sort(sort)
            else:
                cursor = cursor.sort([('created_at', -1)])

            # Apply pagination
            if skip is not None:
                cursor = cursor.skip(skip)
            if limit is not None:
                cursor = cursor.limit(limit)

            teams = list(cursor)

            # Convert ObjectIds to strings
            for team in teams:
                team['_id'] = str(team['_id'])
                team['members'] = [str(member_id) if isinstance(member_id, str) else str(member_id) for member_id in team['members']]
                team['projects'] = [str(project_id) if isinstance(project_id, str) else str(project_id) for project_id in team['projects']]

            return teams
        except Exception as error:
            raise RepositoryError(f"Team filter query failed: {str(error)}")

    def update(self, entity_id: str, data: Dict[str, Any]) -> bool:
        """Update team data"""
        try:
            self._validate_entity_id(entity_id)

            # Remove _id from update data if present
            if '_id' in data:
                del data['_id']

            result = self.collection.update_one(
                {'_id': self._get_object_id(entity_id)},
                {'$set': data}
            )

            return result.modified_count > 0
        except Exception as error:
            raise RepositoryError(f"Team update failed: {str(error)}")

    def delete(self, entity_id: str) -> bool:
        """Delete team"""
        try:
            self._validate_entity_id(entity_id)
            result = self.collection.delete_one({'_id': self._get_object_id(entity_id)})
            return result.deleted_count > 0
        except Exception as error:
            raise RepositoryError(f"Team deletion failed: {str(error)}")

    def find_by_owner_id(self, owner_id: str) -> List[Dict[str, Any]]:
        """Find teams by owner ID"""
        try:
            query = {'owner_id': owner_id}
            cursor = self.collection.find(query).sort('created_at', -1)
            teams = list(cursor)

            # Convert ObjectIds to strings
            for team in teams:
                team['_id'] = str(team['_id'])
                team['members'] = [str(member_id) if isinstance(member_id, str) else str(member_id) for member_id in team['members']]
                team['projects'] = [str(project_id) if isinstance(project_id, str) else str(project_id) for project_id in team['projects']]

            return teams
        except Exception as error:
            raise RepositoryError(f"Owner teams lookup failed: {str(error)}")

    def find_by_user_id(self, user_id: str, limit: int = None, skip: int = None) -> List[Dict[str, Any]]:
        """Find teams by user ID (member or owner)"""
        try:
            query = {'members': user_id}

            cursor = self.collection.find(query).sort('created_at', -1)

            # Apply pagination
            if skip is not None:
                cursor = cursor.skip(skip)
            if limit is not None:
                cursor = cursor.limit(limit)

            teams = list(cursor)

            # Convert ObjectIds to strings
            for team in teams:
                team['_id'] = str(team['_id'])
                team['members'] = [str(member_id) if isinstance(member_id, str) else str(member_id) for member_id in team['members']]
                team['projects'] = [str(project_id) if isinstance(project_id, str) else str(project_id) for project_id in team['projects']]

            return teams
        except Exception as error:
            raise RepositoryError(f"User teams lookup failed: {str(error)}")

    def add_member(self, team_id: str, member_id: str, role: str = 'member') -> bool:
        """Add member to team"""
        try:
            self._validate_entity_id(team_id)

            result = self.collection.update_one(
                {'_id': self._get_object_id(team_id)},
                {'$addToSet': {'members': member_id}, '$set': {'updated_at': datetime.utcnow()}}
            )

            return result.modified_count > 0
        except Exception as error:
            raise RepositoryError(f"Add member failed: {str(error)}")

    def remove_member(self, team_id: str, member_id: str) -> bool:
        """Remove member from team"""
        try:
            self._validate_entity_id(team_id)

            result = self.collection.update_one(
                {'_id': self._get_object_id(team_id)},
                {'$pull': {'members': member_id}, '$set': {'updated_at': datetime.utcnow()}}
            )

            return result.modified_count > 0
        except Exception as error:
            raise RepositoryError(f"Remove member failed: {str(error)}")

    def get_team_members(self, team_id: str) -> List[Dict[str, Any]]:
        """Get team members"""
        try:
            team = self.find_by_id(team_id)
            if not team:
                raise RepositoryError("Team not found")

            # Get user details for each member
            from repositories.user_repository import UserRepository

            user_repo = UserRepository(get_db())
            members = []

            for member_id in team['members']:
                user = user_repo.find_by_id(member_id)
                if user:
                    members.append(user)

            return members
        except Exception as error:
            raise RepositoryError(f"Get team members failed: {str(error)}")

    def add_project(self, team_id: str, project_id: str) -> bool:
        """Add project to team"""
        try:
            self._validate_entity_id(team_id)

            result = self.collection.update_one(
                {'_id': self._get_object_id(team_id)},
                {'$addToSet': {'projects': project_id}, '$set': {'updated_at': datetime.utcnow()}}
            )

            return result.modified_count > 0
        except Exception as error:
            raise RepositoryError(f"Add project failed: {str(error)}")

    def remove_project(self, team_id: str, project_id: str) -> bool:
        """Remove project from team"""
        try:
            self._validate_entity_id(team_id)

            result = self.collection.update_one(
                {'_id': self._get_object_id(team_id)},
                {'$pull': {'projects': project_id}, '$set': {'updated_at': datetime.utcnow()}}
            )

            return result.modified_count > 0
        except Exception as error:
            raise RepositoryError(f"Remove project failed: {str(error)}")

    def get_team_projects(self, team_id: str) -> List[Dict[str, Any]]:
        """Get team projects"""
        try:
            team = self.find_by_id(team_id)
            if not team:
                raise RepositoryError("Team not found")

            return team.get('projects', [])
        except Exception as error:
            raise RepositoryError(f"Get team projects failed: {str(error)}")

    def create_collaboration(self, team_id: str, data: Dict[str, Any]) -> str:
        """Create team collaboration"""
        try:
            self._validate_entity_id(team_id)

            collaboration_data = {
                'team_id': team_id,
                'title': data['title'],
                'description': data.get('description', ''),
                'type': data['type'],
                'settings': data.get('settings', {}),
                'created_at': datetime.utcnow(),
                'updated_at': datetime.utcnow(),
                'status': 'active'
            }

            # Insert collaboration
            result = self.db['collaborations'].insert_one(collaboration_data)
            if not result.acknowledged:
                raise RepositoryError("Failed to create collaboration")

            return str(result.inserted_id)
        except Exception as error:
            raise RepositoryError(f"Collaboration creation failed: {str(error)}")

    def get_team_collaborations(self, team_id: str) -> List[Dict[str, Any]]:
        """Get team collaborations"""
        try:
            query = {'team_id': team_id}
            cursor = self.db['collaborations'].find(query).sort('created_at', -1)
            collaborations = list(cursor)

            # Convert ObjectIds to strings
            for collab in collaborations:
                collab['_id'] = str(collab['_id'])

            return collaborations
        except Exception as error:
            raise RepositoryError(f"Get team collaborations failed: {str(error)}")

    def find_collaboration_by_id(self, collab_id: str) -> Optional[Dict[str, Any]]:
        """Find collaboration by ID"""
        try:
            collaboration = self.db['collaborations'].find_one({'_id': self._get_object_id(collab_id)})
            if collaboration:
                collaboration['_id'] = str(collaboration['_id'])
                return collaboration
            return None
        except Exception as error:
            raise RepositoryError(f"Collaboration lookup failed: {str(error)}")

    def update_collaboration(self, collab_id: str, data: Dict[str, Any]) -> bool:
        """Update collaboration"""
        try:
            self._validate_entity_id(collab_id)

            # Remove _id from update data if present
            if '_id' in data:
                del data['_id']

            result = self.db['collaborations'].update_one(
                {'_id': self._get_object_id(collab_id)},
                {'$set': data}
            )

            return result.modified_count > 0
        except Exception as error:
            raise RepositoryError(f"Collaboration update failed: {str(error)}")

    def delete_collaboration(self, collab_id: str) -> bool:
        """Delete collaboration"""
        try:
            self._validate_entity_id(collab_id)
            result = self.db['collaborations'].delete_one({'_id': self._get_object_id(collab_id)})
            return result.deleted_count > 0
        except Exception as error:
            raise RepositoryError(f"Collaboration deletion failed: {str(error)}")

    def delete_team_collaborations(self, team_id: str) -> bool:
        """Delete all collaborations for a team"""
        try:
            self._validate_entity_id(team_id)
            result = self.db['collaborations'].delete_many({'team_id': team_id})
            return result.deleted_count > 0
        except Exception as error:
            raise RepositoryError(f"Delete team collaborations failed: {str(error)}")

    def get_team_activity(self, team_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent team activity"""
        try:
            # This would typically involve a separate activity log collection
            # For now, return an empty list
            return []
        except Exception as error:
            raise RepositoryError(f"Get team activity failed: {str(error)}")