from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from datetime import timedelta

from services.factory import ServiceFactory
from exceptions.service_exceptions import (
    AuthenticationError,
    ValidationError,
    NotFoundError,
    ConflictError
)
from exceptions.base_exception import BaseAIReviewerException

auth_bp = Blueprint('auth_bp', __name__)

# Get service instance
auth_service = ServiceFactory.get_service('auth')

@auth_bp.route('/register', methods=['POST'])
def register():
    """
    Register a new user
    POST /api/auth/register
    Body: { email, password, first_name, last_name }
    """
    try:
        data = request.get_json()

        # Force all self-registrations to be regular users
        data['role'] = 'user'

        # Use service layer for business logic
        result = auth_service.create(data)

        return jsonify({
            'message': 'User registered successfully',
            'user_id': result['data']['id'],
            'user': result['data']
        }), 201

    except ConflictError as e:
        return jsonify({'error': str(e)}), 409
    except ValidationError as e:
        return jsonify({'error': str(e)}), 400
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'An unexpected error occurred'}), 500

@auth_bp.route('/login', methods=['POST'])
def login():
    """
    Authenticate user
    POST /api/auth/login
    Body: { email, password }
    """
    try:
        data = request.get_json()

        if 'email' not in data or 'password' not in data:
            return jsonify({'error': 'Email and password are required'}), 400

        email = data['email'].strip().lower()
        password = data['password']

        # Use service layer for authentication
        result = auth_service.authenticate(email, password)

        # Generate JWT token
        access_token = create_access_token(
            identity=result['data']['id'],
            expires_delta=timedelta(hours=24)
        )

        return jsonify({
            'access_token': access_token,
            'user': result['data']
        }), 200

    except AuthenticationError as e:
        return jsonify({'error': str(e)}), 401
    except ValidationError as e:
        return jsonify({'error': str(e)}), 400
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'An unexpected error occurred'}), 500

@auth_bp.route('/profile', methods=['GET'])
@jwt_required()
def get_profile():
    """
    Get user profile
    GET /api/auth/profile
    Headers: Authorization: Bearer <token>
    """
    try:
        current_user_id = get_jwt_identity()

        # Use service layer to get user profile
        result = auth_service.get_user_profile(current_user_id)

        return jsonify(result['data']), 200

    except NotFoundError as e:
        return jsonify({'error': str(e)}), 404
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'An unexpected error occurred'}), 500

@auth_bp.route('/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    """
    Update user profile
    PUT /api/auth/profile
    Headers: Authorization: Bearer <token>
    Body: { first_name?, last_name?, email?, bio?, email_notifications?, push_notifications?,
           sms_notifications?, profile_visibility?, two_factor_auth?, theme?, language_preference?,
           current_password?, new_password? }
    """
    try:
        current_user_id = get_jwt_identity()
        data = request.get_json()

        # Handle password change separately if both passwords are provided
        if 'current_password' in data and 'new_password' in data:
            result = auth_service.change_password(
                current_user_id,
                data['current_password'],
                data['new_password']
            )
            # Remove password fields from update data
            data.pop('current_password', None)
            data.pop('new_password', None)

        # Update profile if there are other fields to update
        if data:
            result = auth_service.update(current_user_id, data)

        return jsonify({
            'message': 'Profile updated successfully',
            'user': result.get('data', {}) if 'result' in locals() else {}
        }), 200

    except AuthenticationError as e:
        return jsonify({'error': str(e)}), 401
    except ValidationError as e:
        return jsonify({'error': str(e)}), 400
    except NotFoundError as e:
        return jsonify({'error': str(e)}), 404
    except ConflictError as e:
        return jsonify({'error': str(e)}), 409
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'An unexpected error occurred'}), 500