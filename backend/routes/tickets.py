from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from utils.mongodb_utils import get_tickets_collection
from bson import ObjectId
from werkzeug.utils import secure_filename
from datetime import datetime

tickets_bp = Blueprint('tickets_bp', __name__)

ALLOWED_EXTENSIONS = {
    '.png', '.jpg', '.jpeg', '.gif', '.pdf', '.txt',
    '.doc', '.docx', '.py', '.js', '.ts', '.jsx', '.tsx',
    '.java', '.cpp', '.c', '.h', '.cs', '.php', '.html',
    '.css', '.sql', '.go', '.rb', '.json', '.yaml', '.yml', '.xml', '.md'
}
VALID_PRIORITIES = ['low', 'medium', 'high', 'urgent']
VALID_CATEGORIES = ['bug', 'feature_request', 'improvement', 'security', 'performance', 'usability', 'other']
VALID_STATUSES = ['open', 'in_progress', 'resolved', 'closed']


def allowed_file(filename):
    return '.' in filename and any(filename.lower().endswith(ext) for ext in ALLOWED_EXTENSIONS)


def _serialize_ticket(doc):
    """Convert a MongoDB ticket document to a JSON-safe dict."""
    if not doc:
        return None
    return {
        'id': str(doc['_id']),
        'user_id': str(doc.get('user_id', '')),
        'title': doc.get('title', ''),
        'category': doc.get('category', ''),
        'description': doc.get('description', ''),
        'priority': doc.get('priority', 'medium'),
        'status': doc.get('status', 'open'),
        'attachments': doc.get('attachments', []),
        'created_at': doc['created_at'].isoformat() if doc.get('created_at') else None,
        'updated_at': doc['updated_at'].isoformat() if doc.get('updated_at') else None,
        'resolved_at': doc['resolved_at'].isoformat() if doc.get('resolved_at') else None,
    }


@tickets_bp.route('/submit', methods=['POST'])
@jwt_required()
def submit_ticket():
    current_user_id = get_jwt_identity()
    attachments = []

    if request.is_json:
        data = request.get_json() or {}
        title = data.get('title', '').strip()
        category = data.get('category', '')
        description = data.get('description', '').strip()
        priority = data.get('priority', 'medium')
    else:
        title = request.form.get('title', '').strip()
        category = request.form.get('category', '')
        description = request.form.get('description', '').strip()
        priority = request.form.get('priority', 'medium')

        if 'attachments' in request.files:
            for file in request.files.getlist('attachments'):
                if file and file.filename and allowed_file(file.filename):
                    attachments.append({
                        'filename': secure_filename(file.filename),
                        'original_name': file.filename
                    })

    if not title or not category or not description:
        return jsonify({'error': 'Title, category, and description are required'}), 400

    if priority not in VALID_PRIORITIES:
        priority = 'medium'

    if category not in VALID_CATEGORIES:
        return jsonify({'error': f'Invalid category. Must be one of: {", ".join(VALID_CATEGORIES)}'}), 400

    now = datetime.utcnow()
    doc = {
        'user_id': ObjectId(current_user_id),
        'title': title,
        'category': category,
        'description': description,
        'priority': priority,
        'status': 'open',
        'attachments': attachments,
        'created_at': now,
        'updated_at': now,
        'resolved_at': None,
    }

    try:
        result = get_tickets_collection().insert_one(doc)
        doc['_id'] = result.inserted_id
        return jsonify({
            'message': 'Ticket submitted successfully',
            'ticket_id': str(result.inserted_id),
            'status': 'open'
        }), 201
    except Exception as e:
        return jsonify({'error': f'Failed to submit ticket: {str(e)}'}), 500


@tickets_bp.route('/my-tickets', methods=['GET'])
@jwt_required()
def get_user_tickets():
    current_user_id = get_jwt_identity()
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        skip = (page - 1) * per_page

        col = get_tickets_collection()
        query = {'user_id': ObjectId(current_user_id)}
        total = col.count_documents(query)
        docs = list(col.find(query).sort('created_at', -1).skip(skip).limit(per_page))

        return jsonify({
            'tickets': [_serialize_ticket(d) for d in docs],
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
        oid = ObjectId(ticket_id)
    except Exception:
        return jsonify({'error': 'Invalid ticket ID'}), 400

    doc = get_tickets_collection().find_one({'_id': oid})
    if not doc:
        return jsonify({'error': 'Ticket not found'}), 404
    if str(doc['user_id']) != current_user_id:
        return jsonify({'error': 'Unauthorized'}), 403

    return jsonify(_serialize_ticket(doc)), 200


@tickets_bp.route('/admin/tickets', methods=['GET'])
@jwt_required()
def get_all_tickets():
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        skip = (page - 1) * per_page

        query = {}
        for field in ('status', 'category', 'priority'):
            val = request.args.get(field, '')
            if val:
                query[field] = val

        col = get_tickets_collection()
        total = col.count_documents(query)
        docs = list(col.find(query).sort('created_at', -1).skip(skip).limit(per_page))

        return jsonify({
            'tickets': [_serialize_ticket(d) for d in docs],
            'total': total,
            'pages': (total + per_page - 1) // per_page,
            'current_page': page
        }), 200
    except Exception as e:
        return jsonify({'error': f'Failed to retrieve tickets: {str(e)}'}), 500


@tickets_bp.route('/admin/ticket/<ticket_id>/update', methods=['PUT'])
@jwt_required()
def update_ticket(ticket_id):
    try:
        oid = ObjectId(ticket_id)
    except Exception:
        return jsonify({'error': 'Invalid ticket ID'}), 400

    data = request.get_json() or {} if request.is_json else {k: v for k, v in request.form.items()}

    col = get_tickets_collection()
    doc = col.find_one({'_id': oid})
    if not doc:
        return jsonify({'error': 'Ticket not found'}), 404

    update = {'updated_at': datetime.utcnow()}

    if 'status' in data:
        if data['status'] not in VALID_STATUSES:
            return jsonify({'error': f'Invalid status. Must be one of: {", ".join(VALID_STATUSES)}'}), 400
        update['status'] = data['status']

    if 'description' in data:
        update['description'] = data['description']

    if data.get('status') == 'resolved':
        update['resolved_at'] = datetime.utcnow()
        user_id = str(doc.get('user_id', ''))
        ticket_title = doc.get('title', 'Unknown')
        try:
            from utils.notifications import send_ticket_resolved_notification
            send_ticket_resolved_notification(ticket_id, ticket_title, user_id)
        except Exception:
            pass  # Notification failure should not block ticket update

    col.update_one({'_id': oid}, {'$set': update})
    updated = col.find_one({'_id': oid})
    return jsonify({
        'message': 'Ticket updated successfully',
        'ticket': _serialize_ticket(updated)
    }), 200
