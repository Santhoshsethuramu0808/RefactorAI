"""
Bug Routes - Internal bug tracking endpoints
As per flow.md specification
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
import html

# HTML sanitization for XSS prevention
def sanitize_html(text):
    """Remove potentially dangerous HTML tags from user input"""
    if not text:
        return ''
    # Remove script tags and dangerous elements
    import re
    text = re.sub(r'<script[^>]*>.*?</script>', '', text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r'<iframe[^>]*>.*?</iframe>', '', text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r'<object[^>]*>.*?</object>', '', text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r'<embed[^>]*>.*?</embed>', '', text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r'on\w+\s*=', '', text, flags=re.IGNORECASE)  # Remove on* attributes
    # Escape HTML entities
    return html.escape(text)

from services.bug_service import BugService, BugSeverity, BugStatus, BugNotificationService
from utils.audit_logger import AuditAction
from middleware.rate_limiter import rate_limit
from exceptions.service_exceptions import (
    ValidationError as ServiceValidationError,
    NotFoundError
)
from exceptions.validation_exceptions import (
    ValidationError,
    InvalidInputError,
    InvalidFormatError,
    LengthValidationError
)
from exceptions.base_exception import BaseAIReviewerException

bugs_bp = Blueprint('bugs_bp', __name__)


@bugs_bp.route('', methods=['POST'])
@rate_limit(max_per_minute=10)
@jwt_required()
def create_bug_report():
    """
    Create a new bug report
    POST /api/bugs
    Headers: Authorization: Bearer <access_token>
    Body: { title, description, severity, related_review_id? }

    Response: { bug_report }
    """
    try:
        current_user_id = get_jwt_identity()
        data = request.get_json()

        # Sanitize user input to prevent XSS
        title = sanitize_html(data.get('title', '').strip())
        description = sanitize_html(data.get('description', '').strip())
        severity = data.get('severity', 'medium').lower()
        related_review_id = data.get('related_review_id')

        if not title:
            return jsonify({'error': 'Title is required'}), 400
        if len(title) < 3 or len(title) > 200:
            return jsonify({'error': 'Title must be between 3 and 200 characters'}), 400
        if not description:
            return jsonify({'error': 'Description is required'}), 400
        if len(description) < 10 or len(description) > 5000:
            return jsonify({'error': 'Description must be between 10 and 5000 characters'}), 400

        result = BugService.create_bug_report(
            current_user_id,
            title,
            description,
            severity,
            related_review_id
        )

        return jsonify({'bug_report': result}), 201

    except (ValidationError, InvalidInputError, InvalidFormatError, LengthValidationError, ServiceValidationError) as e:
        return jsonify({'error': str(e)}), 400
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'Failed to create bug report'}), 500


@bugs_bp.route('', methods=['GET'])
@jwt_required()
def get_bug_reports():
    """
    Get bug reports (filtered by role)
    GET /api/bugs?status=open&severity=high&page=1&per_page=20
    Headers: Authorization: Bearer <access_token>

    Response: { bug_reports: [...], total, page, pages }
    """
    try:
        current_user_id = get_jwt_identity()
        current_user = _get_user_role(current_user_id)

        status = request.args.get('status')
        severity = request.args.get('severity')
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)

        # Validate filters
        if status and status not in ['open', 'in_progress', 'resolved', 'rejected']:
            status = None
        if severity and severity not in ['low', 'medium', 'high', 'critical']:
            severity = None

        # Validate pagination
        if page < 1:
            page = 1
        if per_page < 1 or per_page > 100:
            per_page = 20

        result = BugService.get_bugs(
            user_id=current_user_id,
            user_role=current_user['role'],
            status=status,
            severity=severity,
            page=page,
            per_page=per_page
        )

        return jsonify(result), 200

    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'Failed to fetch bug reports'}), 500


@bugs_bp.route('/<bug_id>', methods=['GET'])
@jwt_required()
def get_bug_report(bug_id):
    """
    Get a specific bug report
    GET /api/bugs/:id
    Headers: Authorization: Bearer <access_token>

    Response: { bug_report }
    """
    try:
        current_user_id = get_jwt_identity()
        current_user = _get_user_role(current_user_id)

        result = BugService.get_bug_by_id(
            bug_id,
            user_id=current_user_id,
            user_role=current_user['role']
        )

        return jsonify({'bug_report': result}), 200

    except NotFoundError as e:
        return jsonify({'error': str(e)}), 404
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'Failed to fetch bug report'}), 500


@bugs_bp.route('/<bug_id>/status', methods=['PUT'])
@jwt_required()
def update_bug_status(bug_id):
    """
    Update bug report status (developer/admin only)
    PUT /api/bugs/:id/status
    Headers: Authorization: Bearer <access_token>
    Body: { status, resolution_notes? }

    Response: { bug_report }
    """
    try:
        current_user_id = get_jwt_identity()
        current_user = _get_user_role(current_user_id)

        data = request.get_json()
        status = data.get('status', '').lower()
        resolution_notes = data.get('resolution_notes', '').strip()

        if not status:
            return jsonify({'error': 'Status is required'}), 400

        if status not in ['open', 'in_progress', 'resolved', 'rejected']:
            return jsonify({'error': 'Invalid status'}), 400

        # Only developers and admins can update status
        if current_user['role'] not in ['developer', 'admin']:
            return jsonify({'error': 'Insufficient permissions'}), 403

        result = BugService.update_bug_status(
            bug_id,
            current_user_id,
            current_user['role'],
            status,
            resolution_notes or None
        )

        # Send notifications
        if status == 'resolved':
            bug = result
            BugNotificationService.notify_resolved(bug_id, bug.get('user_id'))

        return jsonify({'bug_report': result}), 200

    except (ValidationError, InvalidInputError, InvalidFormatError, LengthValidationError, ServiceValidationError) as e:
        return jsonify({'error': str(e)}), 400
    except NotFoundError as e:
        return jsonify({'error': str(e)}), 404
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'Failed to update bug status'}), 500


@bugs_bp.route('/<bug_id>/assign', methods=['PUT'])
@jwt_required()
def assign_bug(bug_id):
    """
    Assign bug to a developer (admin only)
    PUT /api/bugs/:id/assign
    Headers: Authorization: Bearer <access_token>
    Body: { developer_id }

    Response: { bug_report }
    """
    try:
        current_user_id = get_jwt_identity()
        current_user = _get_user_role(current_user_id)

        if current_user['role'] != 'admin':
            return jsonify({'error': 'Only admins can assign bugs'}), 403

        data = request.get_json()
        developer_id = data.get('developer_id')

        if not developer_id:
            return jsonify({'error': 'developer_id is required'}), 400

        result = BugService.assign_bug(bug_id, developer_id, current_user_id)

        # Send notification to developer
        BugNotificationService.notify_assigned(bug_id, developer_id)

        return jsonify({'bug_report': result}), 200

    except (ValidationError, InvalidInputError, InvalidFormatError, LengthValidationError, ServiceValidationError) as e:
        return jsonify({'error': str(e)}), 400
    except NotFoundError as e:
        return jsonify({'error': str(e)}), 404
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'Failed to assign bug'}), 500


@bugs_bp.route('/<bug_id>', methods=['DELETE'])
@jwt_required()
def delete_bug_report(bug_id):
    """
    Delete a bug report (admin only or reporter if open)
    DELETE /api/bugs/:id
    Headers: Authorization: Bearer <access_token>

    Response: { message }
    """
    try:
        current_user_id = get_jwt_identity()
        current_user = _get_user_role(current_user_id)

        result = BugService.delete_bug_report(
            bug_id,
            current_user_id,
            current_user['role']
        )

        return jsonify({'message': 'Bug report deleted successfully'}), 200

    except (ValidationError, InvalidInputError, InvalidFormatError, LengthValidationError, ServiceValidationError) as e:
        return jsonify({'error': str(e)}), 400
    except NotFoundError as e:
        return jsonify({'error': str(e)}), 404
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'Failed to delete bug report'}), 500


@bugs_bp.route('/severities', methods=['GET'])
def get_severities():
    """Get all available severity levels"""
    return jsonify({
        'severities': [
            {'value': 'low', 'label': 'Low', 'color': 'green'},
            {'value': 'medium', 'label': 'Medium', 'color': 'yellow'},
            {'value': 'high', 'label': 'High', 'color': 'orange'},
            {'value': 'critical', 'label': 'Critical', 'color': 'red'}
        ]
    }), 200


@bugs_bp.route('/statuses', methods=['GET'])
def get_statuses():
    """Get all available status values"""
    return jsonify({
        'statuses': [
            {'value': 'open', 'label': 'Open'},
            {'value': 'in_progress', 'label': 'In Progress'},
            {'value': 'resolved', 'label': 'Resolved'},
            {'value': 'rejected', 'label': 'Rejected'}
        ]
    }), 200


def _get_user_role(user_id):
    """Helper to get user role"""
    from utils.mongodb_utils import get_user_by_id
    user = get_user_by_id(user_id)
    if user:
        return {'role': user.role}
    return {'role': 'user'}
