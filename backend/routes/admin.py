from flask import Blueprint, request, jsonify, Response
from flask import current_app as app
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import User, CodeReview
from datetime import datetime, timedelta
from bson import ObjectId
import json
import time
import threading
import queue

admin_bp = Blueprint('admin_bp', __name__)

@admin_bp.route('/users', methods=['GET'])
@jwt_required()
def get_all_users():
    current_user_id = get_jwt_identity()

    # Get the user document to check if they have admin role
    from utils.mongodb_utils import get_user_by_id
    user_doc = get_user_by_id(current_user_id)

    if not user_doc or user_doc.role != 'admin':
        return jsonify({'error': 'Admin access required'}), 403

    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    search = request.args.get('search', '')

    # Calculate skip for pagination
    skip_count = (page - 1) * per_page

    # Create a simple filter for search
    if search:
        # MongoDB text search would be more efficient but for now we'll use a simple filter
        filter_query = {
            '$or': [
                {'email': {'$regex': search, '$options': 'i'}},
                {'first_name': {'$regex': search, '$options': 'i'}},
                {'last_name': {'$regex': search, '$options': 'i'}}
            ]
        }
    else:
        filter_query = {}

    # Fetch users with pagination from both users and admins collections
    from utils.mongodb_utils import users_collection, admins_collection

    # Get users from both collections with combined pagination
    # First get all matching documents from both collections
    all_users_cursor = list(users_collection.find(filter_query)) + list(admins_collection.find(filter_query))

    # Sort the combined results (by creation date or ID)
    all_users_docs = sorted(all_users_cursor, key=lambda x: x.get('created_at', x.get('_id', 0)), reverse=True)

    # Apply pagination to the combined results
    start_idx = skip_count
    end_idx = start_idx + per_page
    all_users_docs = all_users_docs[start_idx:end_idx]

    # Calculate total count from both collections
    total_users = users_collection.count_documents(filter_query)
    total_admins = admins_collection.count_documents(filter_query)
    total = total_users + total_admins

    # Convert to response format
    from utils.mongodb_utils import UserDocument
    users_response = []
    for user_doc in all_users_docs:
        user_obj = UserDocument(user_doc)
        users_response.append({
            'id': str(user_obj.id),
            'email': user_obj.email,
            'first_name': user_obj.first_name,
            'last_name': user_obj.last_name,
            'role': user_obj.role,
            'is_active': user_obj.is_active,
            'created_at': user_obj.created_at.isoformat() if hasattr(user_obj.created_at, 'isoformat') else str(user_obj.created_at),
            'last_login_at': user_obj.last_login_at.isoformat() if user_obj.last_login_at and hasattr(user_obj.last_login_at, 'isoformat') else None
        })

    return jsonify({
        'users': users_response,
        'total': total,
        'pages': (total + per_page - 1) // per_page,
        'current_page': page
    }), 200

@admin_bp.route('/users/<user_id>', methods=['PUT'])
@jwt_required()
def update_user(user_id):
    current_user_id = get_jwt_identity()

    # Get the user document to check if they have admin role
    from utils.mongodb_utils import get_user_by_id
    user_doc = get_user_by_id(current_user_id)

    if not user_doc or user_doc.role != 'admin':
        return jsonify({'error': 'Admin access required'}), 403

    from utils.mongodb_utils import get_user_by_id, update_user as update_user_mongo
    user_doc = get_user_by_id(user_id)
    if not user_doc:
        return jsonify({'error': 'User not found'}), 404

    data = request.get_json()

    update_data = {}
    if 'role' in data:
        update_data['role'] = data['role']
    if 'is_active' in data:
        update_data['is_active'] = data['is_active']

    if update_data:
        success = update_user_mongo(user_id, update_data)
        if not success:
            return jsonify({'error': 'Failed to update user'}), 500

    # Return the updated user
    return jsonify({
        'message': 'User updated successfully',
        'user': {
            'id': user_doc.id,
            'email': user_doc.email,
            'first_name': user_doc.first_name,
            'last_name': user_doc.last_name,
            'role': data.get('role', user_doc.role),
            'is_active': data.get('is_active', user_doc.is_active)
        }
    }), 200

@admin_bp.route('/users/<user_id>', methods=['DELETE'])
@jwt_required()
def delete_user(user_id):
    current_user_id = get_jwt_identity()

    # Get the user document to check if they have admin role
    from utils.mongodb_utils import get_user_by_id
    admin_user_doc = get_user_by_id(current_user_id)

    if not admin_user_doc or admin_user_doc.role != 'admin':
        return jsonify({'error': 'Admin access required'}), 403

    from utils.mongodb_utils import get_user_by_id, delete_user as delete_user_mongo
    user_doc = get_user_by_id(user_id)
    if not user_doc:
        return jsonify({'error': 'User not found'}), 404

    # Delete associated reviews first
    # In MongoDB, we'll need to delete associated records manually
    from mongodb_models import CodeReview as MongoCodeReview
    from bson import ObjectId

    # Delete code reviews by this user
    from utils.mongodb_utils import code_reviews_collection
    code_reviews_collection.delete_many({'user_id': ObjectId(user_id)})

    # Delete the user
    success = delete_user_mongo(user_id)
    if not success:
        return jsonify({'error': 'Failed to delete user'}), 500

    return jsonify({'message': 'User deleted successfully'}), 200

@admin_bp.route('/analytics', methods=['GET'])
@jwt_required()
def get_system_analytics():
    try:
        current_user_id = get_jwt_identity()

        # Get the user document to check if they have admin role
        from utils.mongodb_utils import get_user_by_id
        user_doc = get_user_by_id(current_user_id)

        if not user_doc or user_doc.role != 'admin':
            return jsonify({'message': 'Admin access required'}), 403

        # Calculate various analytics using MongoDB
        from utils.mongodb_utils import users_collection, admins_collection, code_reviews_collection

        # Count total users from both collections (users + admins)
        total_users = users_collection.count_documents({}) + admins_collection.count_documents({})
        total_reviews = code_reviews_collection.count_documents({})

        # Count of completed reviews in last 30 days
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        recent_reviews = code_reviews_collection.count_documents({
            'completed_at': {'$gte': thirty_days_ago}
        })

        # Count of active users from both collections
        active_users_in_users = users_collection.count_documents({'is_active': True})
        active_users_in_admins = admins_collection.count_documents({'is_active': True})
        active_users = active_users_in_users + active_users_in_admins

        # Review types distribution - using a more compatible approach
        all_reviews = list(code_reviews_collection.find({}, {'review_type': 1, '_id': 0}))
        review_types = {}
        for review in all_reviews:
            review_type = review.get('review_type', 'unknown')
            review_types[review_type] = review_types.get(review_type, 0) + 1

        # Top languages - using a more compatible approach
        all_reviews_with_language = list(code_reviews_collection.find({}, {'language': 1, '_id': 0}))
        languages = {}
        for review in all_reviews_with_language:
            language = review.get('language', 'unknown')
            languages[language] = languages.get(language, 0) + 1

        # Sort and limit to top 10 languages
        sorted_languages = dict(sorted(languages.items(), key=lambda x: x[1], reverse=True)[:10])

        # Add recent activity (last 10 reviews)
        recent_reviews_list = list(code_reviews_collection.find({}).sort('created_at', -1).limit(10))
        recent_activity = []
        for review in recent_reviews_list:
            # Get user info for the review
            from utils.mongodb_utils import get_user_by_id
            user_info = get_user_by_id(str(review.get('user_id')))
            recent_activity.append({
                'user': {'email': user_info.email if user_info else 'Unknown'} if user_info else {'email': 'Unknown'},
                'action': f"Submitted {review.get('language', 'code')} review",
                'timestamp': review.get('created_at', datetime.utcnow()).isoformat()
            })

        response_data = {
            'total_users': total_users,
            'total_reviews': total_reviews,
            'recent_reviews': recent_reviews,
            'active_users': active_users,
            'review_types': review_types,
            'top_languages': sorted_languages,
            'recentActivity': recent_activity
        }

        return jsonify(response_data), 200
    except Exception as e:
        print(f"Error in analytics endpoint: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'error': 'An error occurred while fetching analytics',
            'message': 'Server error'
        }), 500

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
    from utils.mongodb_utils import code_reviews_collection
    from bson import ObjectId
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

# Add sample logs for initial testing
add_sample_logs()