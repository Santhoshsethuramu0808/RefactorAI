"""
Bug Service - Internal bug tracking for code issues
As per flow.md specification
"""
from datetime import datetime, timezone
from bson import ObjectId
from typing import Optional, List, Dict, Any

from utils.mongodb_utils import (
    get_bug_reports_collection,
    get_users_collection,
    get_user_by_email,
)
from utils.audit_logger import log_bug_action, AuditAction
from exceptions.service_exceptions import ValidationError, NotFoundError


class BugSeverity:
    LOW = 'low'
    MEDIUM = 'medium'
    HIGH = 'high'
    CRITICAL = 'critical'


class BugStatus:
    OPEN = 'open'
    IN_PROGRESS = 'in_progress'
    RESOLVED = 'resolved'
    REJECTED = 'rejected'


class BugService:
    """Service for managing internal bug reports"""

    @classmethod
    def create_bug_report(cls, user_id: str, title: str, description: str,
                          severity: str, related_review_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Create a new bug report

        Args:
            user_id: The ID of the user reporting the bug
            title: Bug title
            description: Bug description
            severity: Bug severity (low, medium, high, critical)
            related_review_id: Optional related review ID

        Returns:
            dict: Created bug report
        """
        if severity not in [BugSeverity.LOW, BugSeverity.MEDIUM, BugSeverity.HIGH, BugSeverity.CRITICAL]:
            raise ValidationError(f'Invalid severity: {severity}')

        bug_data = {
            'user_id': ObjectId(user_id) if isinstance(user_id, str) else user_id,
            'title': title,
            'description': description,
            'severity': severity,
            'status': BugStatus.OPEN,
            'assigned_to': None,
            'related_review_id': ObjectId(related_review_id) if related_review_id and isinstance(related_review_id, str) else related_review_id,
            'resolution_notes': None,
            'created_at': datetime.now(timezone.utc),
            'updated_at': datetime.now(timezone.utc)
        }

        # Validate related review exists if provided
        if related_review_id:
            # Could add validation to check if review exists
            pass

        bug_id = get_bug_reports_collection().insert_one(bug_data).inserted_id
        bug = get_bug_reports_collection().find_one({'_id': bug_id})

        log_bug_action(user_id, AuditAction.BUG_CREATE, str(bug_id), {
            'title': title,
            'severity': severity
        })

        return cls._bug_to_dict(bug)

    @classmethod
    def get_bug_by_id(cls, bug_id: str, user_id: Optional[str] = None, user_role: Optional[str] = 'user') -> Dict[str, Any]:
        """
        Get a bug report by ID

        Args:
            bug_id: The bug report ID
            user_id: The requesting user's ID
            user_role: The requesting user's role (user, developer, admin)

        Returns:
            dict: Bug report details

        Raises:
            NotFoundError: If bug not found or user doesn't have access
        """
        bug = get_bug_reports_collection().find_one({
            '_id': ObjectId(bug_id) if isinstance(bug_id, str) else bug_id
        })

        if not bug:
            raise NotFoundError('Bug report not found')

        # Check access permissions
        if not cls._can_access_bug(bug, user_id, user_role):
            raise NotFoundError('Bug report not found')

        return cls._bug_to_dict(bug)

    @classmethod
    def get_bugs(cls, user_id: Optional[str] = None, user_role: str = 'user',
                 status: Optional[str] = None, severity: Optional[str] = None,
                 page: int = 1, per_page: int = 20) -> Dict[str, Any]:
        """
        Get bug reports with filtering and pagination

        Args:
            user_id: The requesting user's ID
            user_role: The requesting user's role (user, developer, admin)
            status: Optional status filter
            severity: Optional severity filter
            page: Page number
            per_page: Items per page

        Returns:
            dict: { bug_reports: [...], total, page, pages }
        """
        # Build query based on role
        query = {}

        if user_role == 'user':
            # Users can only see their own bugs
            query['user_id'] = ObjectId(user_id) if user_id else None
        elif user_role == 'developer':
            # Developers can see assigned bugs
            query['$or'] = [
                {'assigned_to': ObjectId(user_id) if user_id else None},
                {'user_id': ObjectId(user_id) if user_id else None}
            ]
        # Admins can see all bugs (no filter)

        # Add optional filters
        if status:
            query['status'] = status
        if severity:
            query['severity'] = severity

        collection = get_bug_reports_collection()
        total = collection.count_documents(query)
        skip = (page - 1) * per_page

        cursor = collection.find(query).sort('created_at', -1).skip(skip).limit(per_page)
        bugs = [cls._bug_to_dict(bug) for bug in cursor]

        return {
            'bug_reports': bugs,
            'total': total,
            'page': page,
            'pages': (total + per_page - 1) // per_page
        }

    @classmethod
    def update_bug_status(cls, bug_id: str, user_id: str, user_role: str,
                          status: str, resolution_notes: Optional[str] = None) -> Dict[str, Any]:
        """
        Update bug report status

        Args:
            bug_id: The bug report ID
            user_id: The requesting user's ID
            user_role: The requesting user's role
            status: New status
            resolution_notes: Optional resolution notes

        Returns:
            dict: Updated bug report

        Raises:
            ValidationError: If user doesn't have permission
        """
        if status not in [BugStatus.OPEN, BugStatus.IN_PROGRESS, BugStatus.RESOLVED, BugStatus.REJECTED]:
            raise ValidationError(f'Invalid status: {status}')

        bug = get_bug_reports_collection().find_one({
            '_id': ObjectId(bug_id) if isinstance(bug_id, str) else bug_id
        })

        if not bug:
            raise NotFoundError('Bug report not found')

        # Check permissions: developers assigned to the bug, admins, or the bug reporter
        can_update = (
            user_role == 'admin' or
            str(bug.get('user_id')) == user_id or
            (user_role == 'developer' and str(bug.get('assigned_to', '')) == user_id)
        )

        if not can_update:
            raise ValidationError('You do not have permission to update this bug report')

        update_data = {
            'status': status,
            'updated_at': datetime.now(timezone.utc)
        }

        if resolution_notes:
            update_data['resolution_notes'] = resolution_notes

        get_bug_reports_collection().update_one(
            {'_id': bug['_id']},
            {'$set': update_data}
        )

        log_bug_action(user_id, AuditAction.BUG_UPDATE, str(bug['_id']), {
            'status': status,
            'previous_status': bug.get('status')
        })

        return cls.get_bug_by_id(bug_id, user_id, user_role)

    @classmethod
    def assign_bug(cls, bug_id: str, developer_id: str, admin_user_id: str) -> Dict[str, Any]:
        """
        Assign a bug to a developer

        Args:
            bug_id: The bug report ID
            developer_id: The developer's user ID
            admin_user_id: The requesting admin's user ID

        Returns:
            dict: Updated bug report

        Raises:
            ValidationError: If developer is not valid
        """
        # Verify developer exists and has developer role
        developer = get_users_collection().find_one({
            '_id': ObjectId(developer_id) if isinstance(developer_id, str) else developer_id,
            'role': {'$in': ['developer', 'admin']}
        })

        if not developer:
            raise ValidationError('Invalid developer ID')

        bug = get_bug_reports_collection().find_one({
            '_id': ObjectId(bug_id) if isinstance(bug_id, str) else bug_id
        })

        if not bug:
            raise NotFoundError('Bug report not found')

        # Update bug assignment
        get_bug_reports_collection().update_one(
            {'_id': bug['_id']},
            {'$set': {
                'assigned_to': ObjectId(developer_id) if isinstance(developer_id, str) else developer_id,
                'status': BugStatus.IN_PROGRESS,
                'updated_at': datetime.now(timezone.utc)
            }}
        )

        log_bug_action(admin_user_id, AuditAction.BUG_ASSIGN, str(bug['_id']), {
            'assigned_to': developer_id,
            'developer_name': f"{developer.get('first_name', '')} {developer.get('last_name', '')}".strip()
        })

        return cls.get_bug_by_id(bug_id, admin_user_id, 'admin')

    @classmethod
    def delete_bug(cls, bug_id: str, user_id: str, user_role: str) -> bool:
        """
        Delete a bug report (admin only or bug reporter if open)

        Args:
            bug_id: The bug report ID
            user_id: The requesting user's ID
            user_role: The requesting user's role

        Returns:
            bool: True if deleted

        Raises:
            ValidationError: If user doesn't have permission
        """
        bug = get_bug_reports_collection().find_one({
            '_id': ObjectId(bug_id) if isinstance(bug_id, str) else bug_id
        })

        if not bug:
            raise NotFoundError('Bug report not found')

        # Only admins or the original reporter (if bug is still open) can delete
        can_delete = (
            user_role == 'admin' or
            (str(bug.get('user_id')) == user_id and bug.get('status') == BugStatus.OPEN)
        )

        if not can_delete:
            raise ValidationError('You do not have permission to delete this bug report')

        result = get_bug_reports_collection().delete_one({'_id': bug['_id']})

        log_bug_action(user_id, 'bug_delete', str(bug['_id']), {
            'title': bug.get('title'),
            'severity': bug.get('severity')
        })

        return result.deleted_count > 0

    @classmethod
    def _can_access_bug(cls, bug: Dict[str, Any], user_id: Optional[str], user_role: str) -> bool:
        """Check if user can access a bug report"""
        if user_role == 'admin':
            return True
        if user_id and str(bug.get('user_id', '')) == user_id:
            return True
        if user_role == 'developer' and user_id and str(bug.get('assigned_to', '')) == user_id:
            return True
        return False

    @classmethod
    def _bug_to_dict(cls, bug_doc: Dict[str, Any]) -> Dict[str, Any]:
        """Convert bug document to dictionary"""
        return {
            'id': str(bug_doc['_id']),
            'user_id': str(bug_doc['user_id']),
            'title': bug_doc.get('title', ''),
            'description': bug_doc.get('description', ''),
            'severity': bug_doc.get('severity', 'medium'),
            'status': bug_doc.get('status', 'open'),
            'assigned_to': str(bug_doc['assigned_to']) if bug_doc.get('assigned_to') else None,
            'related_review_id': str(bug_doc['related_review_id']) if bug_doc.get('related_review_id') else None,
            'resolution_notes': bug_doc.get('resolution_notes'),
            'created_at': bug_doc['created_at'].strftime("%d %b %Y, %I:%M %p UTC") if hasattr(bug_doc['created_at'], 'strftime') else str(bug_doc['created_at']),
            'updated_at': bug_doc['updated_at'].strftime("%d %b %Y, %I:%M %p UTC") if hasattr(bug_doc['updated_at'], 'strftime') else str(bug_doc['updated_at'])
        }


class BugNotificationService:
    """Service for sending bug notifications via SSE"""

    @classmethod
    def notify_assigned(cls, bug_id: str, developer_id: str):
        """Send notification when bug is assigned to a developer"""
        # This would integrate with the notifications system
        # For now, we'll log it
        from utils.mongodb_utils import get_notifications_collection
        from bson import ObjectId

        notification = {
            'user_id': ObjectId(developer_id) if isinstance(developer_id, str) else developer_id,
            'type': 'bug_assigned',
            'title': 'New Bug Assigned',
            'message': f'A bug has been assigned to you',
            'data': {'bug_id': bug_id},
            'read': False,
            'created_at': datetime.now(timezone.utc)
        }

        get_notifications_collection().insert_one(notification)

    @classmethod
    def notify_status_change(cls, bug_id: str, user_id: str, status: str):
        """Send notification when bug status changes"""
        from utils.mongodb_utils import get_notifications_collection
        from bson import ObjectId

        notification = {
            'user_id': ObjectId(user_id) if isinstance(user_id, str) else user_id,
            'type': 'bug_status_change',
            'title': 'Bug Status Updated',
            'message': f'Bug status changed to {status}',
            'data': {'bug_id': bug_id, 'status': status},
            'read': False,
            'created_at': datetime.now(timezone.utc)
        }

        get_notifications_collection().insert_one(notification)

    @classmethod
    def notify_resolved(cls, bug_id: str, reporter_id: str):
        """Send notification when bug is resolved"""
        from utils.mongodb_utils import get_notifications_collection
        from bson import ObjectId

        notification = {
            'user_id': ObjectId(reporter_id) if isinstance(reporter_id, str) else reporter_id,
            'type': 'bug_resolved',
            'title': 'Bug Resolved',
            'message': f'Your reported bug has been resolved',
            'data': {'bug_id': bug_id},
            'read': False,
            'created_at': datetime.now(timezone.utc)
        }

        get_notifications_collection().insert_one(notification)
