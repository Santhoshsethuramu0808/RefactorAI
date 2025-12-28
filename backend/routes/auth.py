from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from werkzeug.security import generate_password_hash, check_password_hash
from models import User
from datetime import timedelta
import re

auth_bp = Blueprint('auth_bp', __name__)

@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json()

    # Validate input
    required_fields = ['email', 'password', 'first_name', 'last_name']
    for field in required_fields:
        if field not in data:
            return jsonify({'error': f'{field} is required'}), 400

    email = data['email'].strip().lower()
    password = data['password']
    first_name = data['first_name'].strip()
    last_name = data['last_name'].strip()
    # Force all self-registrations to be regular users
    role = 'user'

    # Validate email format
    if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
        return jsonify({'error': 'Invalid email format'}), 400

    # Validate password strength
    if len(password) < 6:
        return jsonify({'error': 'Password must be at least 6 characters long'}), 400

    # Check if user already exists using MongoDB
    existing_user = User.query().filter_by(email=email)
    existing_user = existing_user.first() if hasattr(existing_user, 'first') else existing_user
    if existing_user:
        return jsonify({'error': 'User with this email already exists'}), 409

    # Create new user in MongoDB
    new_user = User(
        email=email,
        first_name=first_name,
        last_name=last_name,
        role=role
    )
    new_user.set_password(password)
    new_user.save()

    return jsonify({
        'message': 'User registered successfully',
        'user_id': new_user.id
    }), 201

@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()

    if 'email' not in data or 'password' not in data:
        return jsonify({'error': 'Email and password are required'}), 400

    email = data['email'].strip().lower()
    password = data['password']

    # Get user from MongoDB
    user = User.query().filter_by(email=email)
    user = user.first() if hasattr(user, 'first') else user

    if not user or not user.check_password(password):
        return jsonify({'error': 'Invalid email or password'}), 401

    # Update last login timestamp using MongoDB
    from utils.mongodb_utils import update_user
    from datetime import datetime
    update_user(user.id, {'last_login_at': datetime.utcnow()})  # Update last login in MongoDB

    # Update the user object in memory
    user.last_login_at = datetime.utcnow()  # Update in memory too

    access_token = create_access_token(
        identity=user.id,
        expires_delta=timedelta(hours=24)
    )

    return jsonify({
        'access_token': access_token,
        'user': {
            'id': user.id,
            'email': user.email,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'role': user.role
        }
    }), 200

@auth_bp.route('/profile', methods=['GET'])
@jwt_required()
def get_profile():
    try:
        current_user_id = get_jwt_identity()

        user = User.query().get(current_user_id)
        if not user:
            # Try to find user by ID in both user and admin collections
            from utils.mongodb_utils import get_user_by_id
            user_doc = get_user_by_id(current_user_id)
            if user_doc:
                # Create a User object from the document
                user = User(
                    email=user_doc.email,
                    first_name=user_doc.first_name,
                    last_name=user_doc.last_name,
                    role=user_doc.role
                )
                user.id = user_doc.id
                user.password_hash = user_doc.password_hash
                user.is_active = user_doc.is_active
                user.created_at = user_doc.created_at
                user.last_login_at = user_doc.last_login_at
                user.theme = user_doc.theme
                user.language_preference = user_doc.language_preference
                user.total_reviews = user_doc.total_reviews
                user.languages_used = user_doc.languages_used
                user.improvement_trends = user_doc.improvement_trends

        if not user:
            return jsonify({'message': 'User not found'}), 404

        return jsonify({
            'id': user.id,
            'email': user.email,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'role': user.role,
            'created_at': user.created_at.isoformat() if hasattr(user.created_at, 'isoformat') else str(user.created_at),
            'last_login_at': user.last_login_at.isoformat() if user.last_login_at and hasattr(user.last_login_at, 'isoformat') else None
        }), 200
    except Exception as e:
        print(f"Error in get_profile: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'message': 'Authentication required'}), 401

@auth_bp.route('/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    try:
        current_user_id = get_jwt_identity()

        user = User.query().get(current_user_id)
        if not user:
            # Try to find user by ID in both user and admin collections
            from utils.mongodb_utils import get_user_by_id
            user_doc = get_user_by_id(current_user_id)
            if user_doc:
                # Create a User object from the document
                user = User(
                    email=user_doc.email,
                    first_name=user_doc.first_name,
                    last_name=user_doc.last_name,
                    role=user_doc.role
                )
                user.id = user_doc.id
                user.password_hash = user_doc.password_hash
                user.is_active = user_doc.is_active
                user.created_at = user_doc.created_at
                user.last_login_at = user_doc.last_login_at
                user.theme = user_doc.theme
                user.language_preference = user_doc.language_preference
                user.total_reviews = user_doc.total_reviews
                user.languages_used = user_doc.languages_used
                user.improvement_trends = user_doc.improvement_trends

        if not user:
            return jsonify({'message': 'User not found'}), 404

        data = request.get_json()

        update_needed = False
        if 'first_name' in data:
            user.first_name = data['first_name'].strip()
            update_needed = True
        if 'last_name' in data:
            user.last_name = data['last_name'].strip()
            update_needed = True
        if 'email' in data:
            new_email = data['email'].strip().lower()
            if new_email != user.email:
                # Check if new email is already taken using MongoDB
                existing_user = User.query().filter_by(email=new_email)
                existing_user = existing_user.first() if hasattr(existing_user, 'first') else existing_user
                if existing_user:
                    return jsonify({'message': 'Email already in use'}), 409
                user.email = new_email
                update_needed = True
        if 'current_password' in data and 'new_password' in data:
            if not user.check_password(data['current_password']):
                return jsonify({'message': 'Current password is incorrect'}), 400
            if len(data['new_password']) < 6:
                return jsonify({'message': 'New password must be at least 6 characters long'}), 400
            user.set_password(data['new_password'])
            update_needed = True

        if update_needed:
            user.save()  # Save to MongoDB

        return jsonify({
            'message': 'Profile updated successfully',
            'user': {
                'id': user.id,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'role': user.role
            }
        }), 200
    except Exception as e:
        print(f"Error in update_profile: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'message': 'Authentication required'}), 401