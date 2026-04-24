"""
Notification routes for handling user notifications
"""
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity, verify_jwt_in_request
from utils.notifications import get_user_notifications, mark_notification_as_read, mark_all_notifications_as_read
from utils.mongodb_utils import get_notifications_collection
from bson import ObjectId

notifications_bp = Blueprint('notifications_bp', __name__)

@notifications_bp.route('/my-notifications', methods=['GET'])
def get_my_notifications():
    """
    Get all notifications for the current user.
    Returns an empty list (not 401) when unauthenticated, so background
    polling from the frontend does not flood logs with 401 errors.
    """
    try:
        verify_jwt_in_request(optional=True)
        current_user_id = get_jwt_identity()
    except Exception:
        current_user_id = None

    if not current_user_id:
        return jsonify({'notifications': [], 'count': 0}), 200

    try:
        notifications = get_user_notifications(current_user_id)
        
        # Convert ObjectId to string for JSON serialization
        for notification in notifications:
            notification['_id'] = str(notification['_id'])
            notification['user_id'] = str(notification['user_id'])
            if 'related_id' in notification and notification['related_id']:
                notification['related_id'] = str(notification['related_id'])
            # Convert datetime objects to ISO format strings
            if 'created_at' in notification:
                notification['created_at'] = notification['created_at'].isoformat()
            if 'read_at' in notification and notification['read_at']:
                notification['read_at'] = notification['read_at'].isoformat()
            if 'expires_at' in notification and notification['expires_at']:
                notification['expires_at'] = notification['expires_at'].isoformat()
        
        return jsonify({
            'notifications': notifications,
            'count': len(notifications)
        }), 200
    except Exception as e:
        return jsonify({'error': f'Failed to retrieve notifications: {str(e)}'}), 500


@notifications_bp.route('/mark-as-read/<notification_id>', methods=['POST'])
@jwt_required()
def mark_notification_read(notification_id):
    """
    Mark a specific notification as read
    """
    current_user_id = get_jwt_identity()
    
    try:
        from bson import ObjectId
        notification_obj_id = ObjectId(notification_id)
        
        # Verify that the notification belongs to the current user
        notification = get_notifications_collection().find_one({
            '_id': notification_obj_id,
            'user_id': ObjectId(current_user_id)
        })
        
        if not notification:
            return jsonify({'error': 'Notification not found or does not belong to user'}), 404
        
        success = mark_notification_as_read(notification_obj_id)
        
        if success:
            return jsonify({'message': 'Notification marked as read'}), 200
        else:
            return jsonify({'error': 'Failed to mark notification as read'}), 500
    except Exception as e:
        return jsonify({'error': f'Failed to mark notification as read: {str(e)}'}), 500


@notifications_bp.route('/mark-all-as-read', methods=['POST'])
@jwt_required()
def mark_all_notifications_read():
    """
    Mark all notifications for the current user as read
    """
    current_user_id = get_jwt_identity()
    
    try:
        count = mark_all_notifications_as_read(current_user_id)
        return jsonify({
            'message': f'{count} notifications marked as read',
            'count': count
        }), 200
    except Exception as e:
        return jsonify({'error': f'Failed to mark all notifications as read: {str(e)}'}), 500