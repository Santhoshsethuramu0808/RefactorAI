from flask import Blueprint, request, jsonify, Response
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime, timedelta
import queue
import json

from services.factory import ServiceFactory
from exceptions.service_exceptions import (
    ValidationError,
    NotFoundError,
    ForbiddenError
)
from exceptions.base_exception import BaseAIReviewerException

admin_bp = Blueprint('admin_bp', __name__)

# Get service instance
admin_service = ServiceFactory.get_service('admin')

@admin_bp.route('/users', methods=['GET'])
@jwt_required()
def get_all_users():
    """
    Get all users (admin only)
    GET /api/admin/users?page=1&per_page=10&search=
    """
    try:
        current_user_id = get_jwt_identity()

        # Check admin permission (service layer will validate)
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        search = request.args.get('search', '')

        # Calculate skip for pagination
        skip = (page - 1) * per_page

        # Use service layer to get users
        users = admin_service.get_all_users(limit=per_page, skip=skip)

        # Format response
        users_response = []
        for user in users:
            created_at = user.get('created_at')
            last_login_at = user.get('last_login_at')

            users_response.append({
                'id': user.get('id'),
                'email': user.get('email'),
                'first_name': user.get('first_name'),
                'last_name': user.get('last_name'),
                'role': user.get('role', 'user'),
                'is_active': user.get('is_active', True),
                'created_at': created_at.isoformat() if created_at and hasattr(created_at, 'isoformat') else str(created_at) if created_at else None,
                'last_login_at': last_login_at.isoformat() if last_login_at and hasattr(last_login_at, 'isoformat') else None
            })

        # Get total count (would need a separate method or refactor)
        # For now, we'll return the count of users returned
        total = len(users)

        return jsonify({
            'users': users_response,
            'total': total,
            'pages': (total + per_page - 1) // per_page,
            'current_page': page
        }), 200

    except ForbiddenError as e:
        return jsonify({'error': str(e)}), 403
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'An unexpected error occurred'}), 500

@admin_bp.route('/users/<user_id>', methods=['PUT'])
@jwt_required()
def update_user(user_id):
    """
    Update user information (admin only)
    PUT /api/admin/users/<user_id>
    Body: { role?, is_active? }
    """
    try:
        current_user_id = get_jwt_identity()

        # Set current user context for admin check
        admin_service._current_user_id = current_user_id

        data = request.get_json()

        # Build update data
        update_data = {}
        if 'role' in data:
            update_data['role'] = data['role']
        if 'is_active' in data:
            update_data['is_active'] = data['is_active']

        # Use service layer to update user
        result = admin_service.update_user(user_id, update_data)

        return jsonify({
            'message': 'User updated successfully',
            'user': result['data']
        }), 200

    except ForbiddenError as e:
        return jsonify({'error': str(e)}), 403
    except NotFoundError as e:
        return jsonify({'error': str(e)}), 404
    except ValidationError as e:
        return jsonify({'error': str(e)}), 400
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'An unexpected error occurred'}), 500

@admin_bp.route('/users/<user_id>', methods=['DELETE'])
@jwt_required()
def delete_user(user_id):
    """
    Delete user and associated data (admin only)
    DELETE /api/admin/users/<user_id>
    """
    try:
        current_user_id = get_jwt_identity()

        # Set current user context for admin check
        admin_service._current_user_id = current_user_id

        # Use service layer to delete user (will also delete associated reviews)
        admin_service.delete_user(user_id)

        return jsonify({'message': 'User deleted successfully'}), 200

    except ForbiddenError as e:
        return jsonify({'error': str(e)}), 403
    except NotFoundError as e:
        return jsonify({'error': str(e)}), 404
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'An unexpected error occurred'}), 500

@admin_bp.route('/analytics', methods=['GET'])
@jwt_required()
def get_system_analytics():
    """
    Get system analytics (admin only)
    GET /api/admin/analytics
    """
    try:
        current_user_id = get_jwt_identity()

        # Set current user context for admin check
        admin_service._current_user_id = current_user_id

        # Use service layer to get analytics
        analytics = admin_service.get_system_analytics()

        return jsonify(analytics), 200

    except ForbiddenError as e:
        return jsonify({'error': str(e)}), 403
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'An unexpected error occurred'}), 500

@admin_bp.route('/reports/users/<user_id>', methods=['GET'])
@jwt_required()
def get_user_report(user_id):
    current_user_id = get_jwt_identity()

    # Get the user document to check if they have admin role
    from utils.mongodb_utils import get_user_by_id
    user_doc = get_user_by_id(current_user_id)

    if not user_doc or user_doc.role != 'admin':
        return jsonify({'error': 'Admin access required'}), 403

    # Get user using the User model's query method
    user_from_model = User.query().get(user_id)
    if not user_from_model:
        return jsonify({'error': 'User not found'}), 404

    # Get reviews by this user from MongoDB
    from utils.mongodb_utils import get_code_reviews_collection
    from bson import ObjectId
    code_reviews_collection = get_code_reviews_collection()
    reviews = list(code_reviews_collection.find({'user_id': ObjectId(user_id)}))

    # Analyze user's review history
    review_stats = {
        'total_reviews': len(reviews),
        'completed_reviews': len([r for r in reviews if r.get('status') == 'completed']),
        'by_type': {},
        'by_language': {}
    }

    for review in reviews:
        # Count by review type
        review_type = review.get('review_type', 'unknown')
        if review_type not in review_stats['by_type']:
            review_stats['by_type'][review_type] = 0
        review_stats['by_type'][review_type] += 1

        # Count by language
        language = review.get('language', 'unknown')
        if language not in review_stats['by_language']:
            review_stats['by_language'][language] = 0
        review_stats['by_language'][language] += 1

    return jsonify({
        'user': {
            'id': user_from_model.id,
            'email': user_from_model.email,
            'first_name': user_from_model.first_name,
            'last_name': user_from_model.last_name,
            'role': user_from_model.role
        },
        'review_stats': review_stats
    }), 200

# Global queue to store log events
log_queue = queue.Queue(maxsize=1000)  # Limit queue size to prevent memory issues

def log_generator():
    """Generator function that yields log events as they come in"""
    while True:
        try:
            # Get log event from queue with timeout
            log_event = log_queue.get(timeout=30)  # 30 second timeout
            yield f"data: {json.dumps(log_event)}\n\n"
        except queue.Empty:
            # Send a ping to keep the connection alive
            yield ": ping\n\n"

@admin_bp.route('/logs/stream', methods=['GET'])
@jwt_required()
def stream_logs():
    current_user_id = get_jwt_identity()

    # Get the user document to check if they have admin role
    from utils.mongodb_utils import get_user_by_id
    user_doc = get_user_by_id(current_user_id)

    # Check if user is admin and has the specific email admin@codereviewer.com
    if not user_doc or user_doc.role != 'admin' or user_doc.email != 'admin@codereviewer.com':
        return jsonify({'error': 'Access denied. Only admin@codereviewer.com can access logs'}), 403

    # Set up the response for SSE
    return Response(
        log_generator(),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'Connection': 'keep-alive',
            'Access-Control-Allow-Origin': '*',
            'X-Accel-Buffering': 'no'  # Disable buffering for nginx
        }
    )

def add_log_event(event_type, message, user_id=None, details=None):
    """
    Add a log event to the queue for SSE streaming
    This can be called from anywhere in the application to log events
    """
    log_event = {
        'timestamp': datetime.utcnow().isoformat(),
        'event_type': event_type,
        'message': message,
        'user_id': user_id,
        'details': details or {}
    }

    # Add to queue, remove oldest if queue is full
    try:
        log_queue.put(log_event, block=False)
    except queue.Full:
        # Remove oldest item and add new one
        try:
            log_queue.get_nowait()  # Remove oldest
            log_queue.put(log_event, block=False)  # Add new
        except queue.Empty:
            # This shouldn't happen, but just in case
            log_queue.put(log_event, block=False)

# Example: Add some sample log events for testing
def add_sample_logs():
    """Add some sample logs for testing purposes"""
    add_log_event('info', 'System started', details={'version': '1.0.0'})
    add_log_event('user_action', 'User logged in', user_id='test_user_123', details={'email': 'admin@example.com'})
    add_log_event('review_submitted', 'Code review submitted', user_id='test_user_123', details={'language': 'javascript', 'file': 'app.js'})

# Removed the WhatsApp reporting endpoint since we're using frontend click-to-chat feature
# The frontend now opens WhatsApp directly with pre-filled messages


# Add sample logs for initial testing
add_sample_logs()