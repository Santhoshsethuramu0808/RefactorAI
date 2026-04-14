from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from mongodb_models import Ticket
from utils.mongodb_utils import tickets_collection
from bson import ObjectId
import os
from werkzeug.utils import secure_filename
from datetime import datetime

tickets_bp = Blueprint('tickets_bp', __name__)

def allowed_file(filename):
    ALLOWED_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.gif', '.pdf', '.txt', '.doc', '.docx', '.py', '.js', '.ts', '.jsx', '.tsx', '.java', '.cpp', '.c', '.h', '.cs', '.php', '.html', '.css', '.sql', '.go', '.rb', '.json', '.yaml', '.yml', '.xml', '.md'}
    return '.' in filename and any(filename.lower().endswith(ext) for ext in ALLOWED_EXTENSIONS)

@tickets_bp.route('/submit', methods=['POST'])
@jwt_required()
def submit_ticket():
    current_user_id = get_jwt_identity()

    # Initialize attachments as empty list for both JSON and form data paths
    attachments = []

    # Check if request contains form data or JSON
    if request.is_json:
        data = request.get_json()
        title = data.get('title', '').strip()
        category = data.get('category', '')
        description = data.get('description', '').strip()
        priority = data.get('priority', 'medium')  # low, medium, high, critical
    else:
        # Handle form data with possible file upload
        title = request.form.get('title', '').strip()
        category = request.form.get('category', '')
        description = request.form.get('description', '').strip()
        priority = request.form.get('priority', 'medium')

        # Handle file uploads
        if 'attachments' in request.files:
            files = request.files.getlist('attachments')
            for file in files:
                if file and file.filename != '' and allowed_file(file.filename):
                    filename = secure_filename(file.filename)
                    # For this implementation, we'll just store the filename
                    # In a real implementation, you might save the file to a specific directory
                    attachments.append({
                        'filename': filename,
                        'original_name': file.filename
                    })

    if not title or not category or not description:
        return jsonify({'error': 'Title, category, and description are required'}), 400

    # Validate priority
    valid_priorities = ['low', 'medium', 'high', 'critical']
    if priority not in valid_priorities:
        priority = 'medium'

    # Validate category
    valid_categories = ['bug', 'feature_request', 'improvement', 'security', 'performance', 'usability', 'other']
    if category not in valid_categories:
        return jsonify({'error': 'Invalid category'}), 400

    # Create a new ticket
    ticket_data = {
        'user_id': ObjectId(current_user_id),
        'title': title,
        'category': category,
        'description': description,
        'priority': priority,
        'status': 'open',
        'attachments': attachments
    }

    new_ticket = Ticket.create(ticket_data)

    return jsonify({
        'message': 'Ticket submitted successfully',
        'ticket_id': str(new_ticket['_id']),
        'status': new_ticket['status']
    }), 201

@tickets_bp.route('/my-tickets', methods=['GET'])
@jwt_required()
def get_user_tickets():
    current_user_id = get_jwt_identity()

    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)

        # Get user's tickets from MongoDB
        skip_count = (page - 1) * per_page
        tickets_cursor = Ticket.find_by_user_id(current_user_id)
        total = len(tickets_cursor)
        tickets_list = tickets_cursor[skip_count:skip_count + per_page]

        # Convert MongoDB documents to response format
        tickets = []
        for ticket_doc in tickets_list:
            ticket = Ticket.to_dict(ticket_doc)
            tickets.append(ticket)

        return jsonify({
            'tickets': tickets,
            'total': total,
            'pages': (total + per_page - 1) // per_page,
            'current_page': page
        }), 200
    except Exception as e:
        return jsonify({'error': f'Failed to retrieve tickets: {str(e)}'}), 500

@tickets_bp.route('/ticket/<ticket_id>', methods=['GET'])
@jwt_required()
def get_ticket(ticket_id):
    current_user_id = get_jwt_identity()

    try:
        ticket_doc = Ticket.find_by_id(ticket_id)
    except Exception:
        return jsonify({'error': 'Invalid ticket ID'}), 400

    if not ticket_doc:
        return jsonify({'error': 'Ticket not found'}), 404

    # Check if the ticket belongs to the current user
    if str(ticket_doc['user_id']) != current_user_id:
        return jsonify({'error': 'Unauthorized'}), 403

    ticket = Ticket.to_dict(ticket_doc)
    return jsonify(ticket), 200

@tickets_bp.route('/admin/tickets', methods=['GET'])
@jwt_required()
def get_all_tickets():
    # This endpoint should be accessible only to admins
    current_user_id = get_jwt_identity()

    # Check if user is admin (in a real implementation, you'd check user roles)
    # For this implementation, we'll assume any user can access this for testing
    # In a real app, you'd have admin-specific checks here

    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        status = request.args.get('status', '')  # Filter by status
        category = request.args.get('category', '')  # Filter by category
        priority = request.args.get('priority', '')  # Filter by priority

        # Build filter query
        filter_query = {}
        if status:
            filter_query['status'] = status
        if category:
            filter_query['category'] = category
        if priority:
            filter_query['priority'] = priority

        # Get all tickets from MongoDB
        skip_count = (page - 1) * per_page
        tickets_cursor = Ticket.find_all_tickets(filter_query)
        total = len(tickets_cursor)
        tickets_list = tickets_cursor[skip_count:skip_count + per_page]

        # Convert MongoDB documents to response format
        tickets = []
        for ticket_doc in tickets_list:
            ticket = Ticket.to_dict(ticket_doc)
            tickets.append(ticket)

        return jsonify({
            'tickets': tickets,
            'total': total,
            'pages': (total + per_page - 1) // per_page,
            'current_page': page
        }), 200
    except Exception as e:
        return jsonify({'error': f'Failed to retrieve tickets: {str(e)}'}), 500

@tickets_bp.route('/admin/ticket/<ticket_id>/update', methods=['PUT'])
@jwt_required()
def update_ticket(ticket_id):
    # This endpoint should be accessible only to admins
    current_user_id = get_jwt_identity()

    # Check if request contains form data or JSON
    if request.is_json:
        data = request.get_json()
    else:
        data = {}
        for key in request.form:
            data[key] = request.form[key]

    # Validate status if provided
    if 'status' in data:
        valid_statuses = ['open', 'in_progress', 'resolved', 'closed']
        if data['status'] not in valid_statuses:
            return jsonify({'error': 'Invalid status'}), 400

    # Get the current ticket before updating to get user information
    current_ticket = Ticket.find_by_id(ticket_id)
    if not current_ticket:
        return jsonify({'error': 'Ticket not found'}), 404

    # Update the ticket
    update_data = {}
    if 'status' in data:
        update_data['status'] = data['status']
    if 'description' in data:
        update_data['description'] = data['description']

    update_data['updated_at'] = datetime.utcnow()

    if data.get('status') == 'resolved':
        update_data['resolved_at'] = datetime.utcnow()

        # Notify the user that their ticket has been resolved
        user_id = str(current_ticket.get('user_id'))
        ticket_object_id = str(current_ticket.get('_id'))
        ticket_title = current_ticket.get('title', 'Unknown')

        from utils.notifications import send_ticket_resolved_notification
        notification_sent = send_ticket_resolved_notification(ticket_object_id, ticket_title, user_id)

        if notification_sent:
            print(f"Notification sent successfully for ticket '{ticket_title}' (ID: {ticket_object_id}) to user ID: {user_id}")
        else:
            print(f"Failed to send notification for ticket '{ticket_title}' (ID: {ticket_object_id}) to user ID: {user_id}")

    success = Ticket.update(ticket_id, update_data)

    if not success:
        return jsonify({'error': 'Ticket not found or update failed'}), 404

    # Return the updated ticket
    ticket_doc = Ticket.find_by_id(ticket_id)
    ticket = Ticket.to_dict(ticket_doc)

    return jsonify({
        'message': 'Ticket updated successfully',
        'ticket': ticket
    }), 200