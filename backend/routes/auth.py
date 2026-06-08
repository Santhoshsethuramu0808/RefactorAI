from flask import Blueprint, request, jsonify, Response
from flask_jwt_extended import create_access_token, create_refresh_token, jwt_required, get_jwt_identity as _get_jwt_identity, get_jwt, set_refresh_cookies, unset_jwt_cookies


def get_jwt_identity():
    """Normalise JWT identity to a plain string regardless of token vintage."""
    identity = _get_jwt_identity()
    return identity['id'] if isinstance(identity, dict) else identity
from datetime import timedelta, datetime, timezone
import logging

from services.factory import ServiceFactory
from exceptions.service_exceptions import (
    AuthenticationError,
    ValidationError as ServiceValidationError,
    NotFoundError,
    ConflictError
)
from exceptions.validation_exceptions import (
    ValidationError,
    InvalidInputError,
    InvalidFormatError,
    LengthValidationError
)
from exceptions.base_exception import BaseAIReviewerException
from utils.audit_logger import log_auth_action, AuditAction
from utils.mongodb_utils import (
    get_user_by_id, update_user,
    get_account_lockout, record_failed_login, clear_failed_logins,
)
from utils.email_service import send_password_reset_email, send_password_change_confirmation_email
from bson import ObjectId
# Use enhanced CSRF protection middleware
from middleware.csrf import CSRFProtection, generate_csrf_token_response, set_csrf_cookie

# Import rate limiter for sensitive auth endpoints
from middleware.rate_limiter import rate_limit

auth_bp = Blueprint('auth_bp', __name__)

# Get service instance
auth_service = ServiceFactory.get_service('auth')


def _is_cookie_secure():
    """Decide cookie secure flag based on request/env."""
    import os
    return request.is_secure or os.getenv('JWT_COOKIE_SECURE', 'false').lower() == 'true'


@auth_bp.route('/register', methods=['POST'])
@rate_limit(max_per_minute=5)
def register():
    """
    Register a new user
    POST /api/auth/register
    Body: { email, password, first_name, last_name }
    """
    try:
        data = request.get_json()

        # Normalise camelCase keys sent by the frontend (firstName → first_name)
        if 'firstName' in data and 'first_name' not in data:
            data['first_name'] = data.pop('firstName')
        if 'lastName' in data and 'last_name' not in data:
            data['last_name'] = data.pop('lastName')

        # Validate required fields
        required_fields = ['email', 'password', 'first_name']
        missing_fields = [field for field in required_fields if not data.get(field)]
        if missing_fields:
            return jsonify({'error': f'Missing required fields: {", ".join(missing_fields)}'}), 400

        # Validate email format
        email = data.get('email', '').strip()
        if not email or '@' not in email or '.' not in email:
            return jsonify({'error': 'Invalid email format'}), 400

        # Validate first_name and last_name length
        first_name = data.get('first_name', '').strip()
        last_name = data.get('last_name', '').strip()
        if len(first_name) < 1 or len(first_name) > 50:
            return jsonify({'error': 'First name must be between 1 and 50 characters'}), 400
        if len(last_name) > 50:
            return jsonify({'error': 'Last name must be less than 50 characters'}), 400

        # Force all self-registrations to be regular users
        data['role'] = 'user'

        # Use service layer for business logic
        result = auth_service.create(data)

        # In-app welcome notification (no email quota used)
        try:
            from utils.notifications import store_user_notification
            new_user_id = result['data']['id']
            first_name = data.get('first_name', 'there')
            store_user_notification(
                user_id=str(new_user_id),
                title="Welcome to ReFactorAI!",
                message=f"Hi {first_name}, your account is ready. Submit your first code review to get started.",
                notification_type="welcome",
            )
        except Exception as notif_error:
            logging.warning(f"Failed to store welcome notification: {notif_error}")

        return jsonify({
            'message': 'User registered successfully',
            'user_id': result['data']['id'],
            'user': result['data']
        }), 201

    except ConflictError as e:
        return jsonify({'error': str(e)}), 409
    except (ValidationError, InvalidInputError, InvalidFormatError, LengthValidationError, ServiceValidationError) as e:
        return jsonify({'error': str(e)}), 400
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'An unexpected error occurred'}), 500

@auth_bp.route('/login', methods=['POST'])
@rate_limit(max_per_minute=10)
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

        # Validate email format
        if '@' not in email or '.' not in email or len(email) < 5 or len(email) > 100:
            return jsonify({'error': 'Invalid email format'}), 400

        # Validate password length
        if len(password) < 12:
            return jsonify({'error': 'Password must be at least 12 characters'}), 400
        if len(password) > 100:
            return jsonify({'error': 'Password is too long (max 100 characters)'}), 400

        # ── Brute-force lockout check ──────────────────────────────────────
        lockout = get_account_lockout(email)
        if lockout['locked']:
            import math
            from datetime import datetime, timezone
            remaining = math.ceil(
                (lockout['until'] - datetime.now(timezone.utc)).total_seconds() / 60
            )
            return jsonify({
                'error': 'Account temporarily locked due to too many failed login attempts.',
                'retry_after_minutes': remaining,
            }), 429

        # Use service layer for authentication
        result = auth_service.authenticate(email, password)

        user_id = result['data']['id']

        # Generate JWT tokens
        access_token = create_access_token(
            identity=user_id,
            expires_delta=timedelta(hours=1)
        )
        refresh_token = create_refresh_token(
            identity=user_id,
            expires_delta=timedelta(days=30)
        )

        # Clear any failed-login counter on success
        clear_failed_logins(email)

        # Log successful login
        log_auth_action(user_id, AuditAction.AUTH_LOGIN, True, {'method': 'password'})

        # Create response with access token
        csrf_token = CSRFProtection.generate_token(user_id)
        response = jsonify({
            'access_token': access_token,
            'user': result['data'],
            'csrf_token': csrf_token
        })
        set_csrf_cookie(response, csrf_token)

        # Set refresh token as HttpOnly cookie
        response.set_cookie(
            'refresh_token',
            refresh_token,
            httponly=True,
            secure=_is_cookie_secure(),
            samesite='Lax',
            path='/api/auth/refresh',
            max_age=30 * 24 * 60 * 60  # 30 days
        )

        return response, 200

    except AuthenticationError as e:
        # Record failure and possibly lock the account
        _failed = record_failed_login(data.get('email', ''))
        log_auth_action(None, AuditAction.AUTH_LOGIN, False, {'email': data.get('email', ''), 'reason': str(e)})
        # Send lockout email on the triggering attempt
        if _failed.get('locked'):
            try:
                from utils.email_service import get_email_service
                from utils.mongodb_utils import get_user_by_email
                _u = get_user_by_email(data.get('email', ''))
                if _u:
                    get_email_service().send_account_locked(_u.email, _u.first_name, _failed['lockout_until'])
            except Exception:
                pass
        return jsonify({'error': str(e)}), 401
    except (ValidationError, InvalidInputError, InvalidFormatError, LengthValidationError, ServiceValidationError) as e:
        return jsonify({'error': str(e)}), 400
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        import traceback
        traceback.print_exc()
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
        data = request.get_json() or {}
        result = None

        # Handle password change separately if both passwords are provided
        if 'current_password' in data and 'new_password' in data:
            result = auth_service.change_password(
                current_user_id,
                data['current_password'],
                data['new_password']
            )
            data.pop('current_password', None)
            data.pop('new_password', None)

        # Update profile if there are other fields to update
        if data:
            result = auth_service.update(current_user_id, data)

        return jsonify({
            'message': 'Profile updated successfully',
            'user': result.get('data', {}) if result else {}
        }), 200

    except AuthenticationError as e:
        return jsonify({'error': str(e)}), 401
    except (ValidationError, InvalidInputError, InvalidFormatError, LengthValidationError, ServiceValidationError) as e:
        return jsonify({'error': str(e)}), 400
    except NotFoundError as e:
        return jsonify({'error': str(e)}), 404
    except ConflictError as e:
        return jsonify({'error': str(e)}), 409
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'An unexpected error occurred'}), 500


@auth_bp.route('/refresh', methods=['POST'])
def refresh():
    """
    Refresh access token using refresh token from HttpOnly cookie
    POST /api/auth/refresh
    Cookies: refresh_token (HttpOnly)
    Response: { access_token }, sets new refresh_token cookie
    """
    try:
        # Get refresh token from cookie
        refresh_token = request.cookies.get('refresh_token')

        if not refresh_token:
            return jsonify({'error': 'Refresh token not found'}), 401

        # Verify refresh token and get user identity
        from flask_jwt_extended import decode_token
        try:
            decoded = decode_token(refresh_token)
            user_id = decoded['sub']
        except Exception:
            return jsonify({'error': 'Invalid refresh token'}), 401

        # Verify user exists and check token_version
        user = get_user_by_id(user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404

        # Check token version (if stored in token matches user's current version)
        # This allows immediate token invalidation by incrementing token_version
        token_version = decoded.get('token_version', 0)
        if user.token_version is not None and user.token_version > token_version:
            return jsonify({'error': 'Token has been revoked'}), 401

        # Generate new tokens
        new_access_token = create_access_token(
            identity=user_id,
            additional_claims={'token_version': user.token_version or 0},
            expires_delta=timedelta(hours=1)
        )
        new_refresh_token = create_refresh_token(
            identity=user_id,
            additional_claims={'token_version': user.token_version or 0},
            expires_delta=timedelta(days=30)
        )

        log_auth_action(user_id, AuditAction.AUTH_REFRESH_TOKEN, True)

        # Create response with new access token
        csrf_token = CSRFProtection.generate_token(user_id)
        response = jsonify({'access_token': new_access_token, 'csrf_token': csrf_token})
        set_csrf_cookie(response, csrf_token)

        # Set new refresh token cookie (rotation)
        response.set_cookie(
            'refresh_token',
            new_refresh_token,
            httponly=True,
            secure=_is_cookie_secure(),
            samesite='Lax',
            path='/api/auth/refresh',
            max_age=30 * 24 * 60 * 60
        )

        return response, 200

    except Exception as e:
        return jsonify({'error': 'Token refresh failed'}), 401


@auth_bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    """
    Logout user and invalidate tokens
    POST /api/auth/logout
    Headers: Authorization: Bearer <access_token>
    """
    try:
        current_user_id = get_jwt_identity()

        # Increment token_version to invalidate all existing tokens
        user = get_user_by_id(current_user_id)
        if user:
            new_token_version = (user.token_version or 0) + 1
            update_user(current_user_id, {'token_version': new_token_version})

        log_auth_action(current_user_id, AuditAction.AUTH_LOGOUT, True)

        # Clear refresh token cookie
        response = jsonify({'message': 'Logged out successfully'})
        response.delete_cookie('refresh_token', path='/api/auth/refresh')
        unset_jwt_cookies(response)

        return response, 200

    except Exception as e:
        return jsonify({'error': 'Logout failed'}), 500


@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def get_current_user():
    """
    Get current user profile with subscription and usage info
    GET /api/auth/me
    Headers: Authorization: Bearer <access_token>

    Response: { user, subscription, usage }
    """
    try:
        current_user_id = get_jwt_identity()

        # Get user with full details
        user = get_user_by_id(current_user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404

        user_dict = user.to_dict()

        # Get subscription info
        from services.subscription_service import SubscriptionService
        subscription_info = SubscriptionService.get_current_subscription(current_user_id)

        return jsonify({
            'user': user_dict,
            'subscription': subscription_info.get('subscription'),
            'plan_details': subscription_info.get('plan_details'),
            'usage': subscription_info.get('usage')
        }), 200

    except Exception as e:
        return jsonify({'error': 'Failed to fetch user info'}), 500


@auth_bp.route('/csrf-token', methods=['GET'])
def get_csrf_token():
    """
    Issue CSRF token cookie for double-submit protection.

    GET /api/auth/csrf-token

    Public endpoint — must be callable before login so the login form can
    include a CSRF token. When the caller is already authenticated, the token
    is scoped to their user ID; otherwise it is scoped to an anonymous
    session cookie so it stays consistent across the unauthenticated flow.
    """
    import secrets as _secrets
    from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity as _gji

    # Try to read an existing JWT without requiring one
    session_id = None
    try:
        verify_jwt_in_request(optional=True)
        session_id = _gji()
    except Exception:
        pass

    # Unauthenticated callers get a stable anonymous session backed by a cookie
    new_anon_cookie = None
    if not session_id:
        anon_id = request.cookies.get('_anon_session')
        if not anon_id:
            anon_id = 'anon_' + _secrets.token_hex(16)
            new_anon_cookie = anon_id
        session_id = anon_id

    response = generate_csrf_token_response(session_id)

    if new_anon_cookie:
        response.set_cookie(
            '_anon_session', new_anon_cookie,
            httponly=True, samesite='Lax',
            max_age=3600, secure=_is_cookie_secure()
        )

    return response


@auth_bp.route('/forgot-password', methods=['POST'])
@rate_limit(max_per_minute=3)
def forgot_password():
    """
    Initiate password reset flow
    POST /api/auth/forgot-password
    Body: { email }

    Sends a password reset email with a time-limited token
    """
    try:
        data = request.get_json()
        email = data.get('email', '').strip().lower()

        if not email:
            return jsonify({'error': 'Email is required'}), 400

        # Find user by email in users or admins collections
        from utils.mongodb_utils import get_user_by_email, get_users_collection, get_admins_collection
        user = get_user_by_email(email, 'user') or get_user_by_email(email, 'admin')

        if not user:
            # Don't reveal if email exists or not (security best practice)
            return jsonify({
                'message': 'If an account exists with this email, a password reset link has been sent.'
            }), 200

        # Generate reset token (valid for 1 hour)
        import secrets
        from werkzeug.security import generate_password_hash
        reset_token = secrets.token_urlsafe(32)
        expires_at = datetime.now(timezone.utc) + timedelta(hours=1)

        # Hash reset token before storage (security best practice)
        reset_token_hash = generate_password_hash(reset_token)

        # Store hashed reset token in the correct collection
        update_payload = {
            'password_reset_token': reset_token_hash,
            'password_reset_expires': expires_at
        }
        update_result = get_users_collection().update_one({'email': email}, {'$set': update_payload})
        if update_result.modified_count == 0:
            get_admins_collection().update_one({'email': email}, {'$set': update_payload})

        # Send password reset email
        try:
            email_sent = send_password_reset_email(user.email, reset_token, user.first_name)
            log_auth_action(user.id, AuditAction.AUTH_PASSWORD_RESET, True, {'initiated': True, 'email_sent': bool(email_sent)})
            if not email_sent:
                logging.warning(f"Password reset email send failed for user_id={user.id}, email={user.email}")
        except Exception as email_error:
            logging.exception(f"Failed to send password reset email for user_id={user.id}: {email_error}")
            log_auth_action(user.id, AuditAction.AUTH_PASSWORD_RESET, True, {'initiated': True, 'email_sent': False})

        return jsonify({
            'message': 'If an account exists with this email, a password reset link has been sent.'
        }), 200

    except Exception as e:
        return jsonify({'error': 'Failed to process request'}), 500


@auth_bp.route('/reset-password', methods=['POST'])
def reset_password():
    """
    Reset password using token from email
    POST /api/auth/reset-password
    Body: { token, new_password }

    Validates the reset token and updates the password
    """
    try:
        data = request.get_json()
        token = data.get('token', '').strip()
        new_password = data.get('new_password', '')

        if not token:
            return jsonify({'error': 'Reset token is required'}), 400

        if not new_password:
            return jsonify({'error': 'New password is required'}), 400

        # Validate password strength (same as auth_service)
        if len(new_password) < 12:
            return jsonify({'error': 'Password must be at least 12 characters long'}), 400

        # Check for password strength (at least 2 of 4 categories)
        has_uppercase = any(c.isupper() for c in new_password)
        has_lowercase = any(c.islower() for c in new_password)
        has_digit = any(c.isdigit() for c in new_password)
        has_special = any(not c.isalnum() for c in new_password)

        strength_score = sum([has_uppercase, has_lowercase, has_digit, has_special])

        if strength_score < 2:
            return jsonify({
                'error': 'Password must contain at least 2 of: uppercase letters, lowercase letters, numbers, or special characters'
            }), 400

        # Find user with valid reset token and verify hash across users/admins
        from utils.mongodb_utils import get_users_collection, get_admins_collection
        from werkzeug.security import check_password_hash

        users_coll = get_users_collection()
        admins_coll = get_admins_collection()

        # Get all accounts with valid reset expiry and verify token hash
        user_docs = list(users_coll.find({
            'password_reset_expires': {'$gt': datetime.utcnow()}
        })) + list(admins_coll.find({
            'password_reset_expires': {'$gt': datetime.utcnow()}
        }))

        user_doc = None
        for doc in user_docs:
            if doc.get('password_reset_token') and check_password_hash(doc['password_reset_token'], token):
                user_doc = doc
                break

        if not user_doc:
            return jsonify({'error': 'Invalid or expired reset token'}), 400

        # Hash new password and update user
        from werkzeug.security import generate_password_hash
        password_hash = generate_password_hash(new_password)

        # Update password and clear reset token - write to matching collection by _id
        users_update = users_coll.update_one(
            {'_id': user_doc['_id']},
            {'$set': {
                'password_hash': password_hash,
                'password_reset_token': None,
                'password_reset_expires': None,
                'token_version': (user_doc.get('token_version', 0) + 1),
                'updated_at': datetime.utcnow()
            }}
        )
        if users_update.modified_count == 0:
            admins_coll.update_one(
                {'_id': user_doc['_id']},
                {'$set': {
                    'password_hash': password_hash,
                    'password_reset_token': None,
                    'password_reset_expires': None,
                    'token_version': (user_doc.get('token_version', 0) + 1),
                    'updated_at': datetime.utcnow()
                }}
            )

        log_auth_action(str(user_doc['_id']), AuditAction.AUTH_PASSWORD_RESET, True, {'method': 'email_link'})

        return jsonify({
            'message': 'Password reset successfully. Please login with your new password.'
        }), 200

    except Exception as e:
        return jsonify({'error': 'Password reset failed'}), 500


@auth_bp.route('/verify-reset-token', methods=['POST'])
def verify_reset_token():
    """
    Verify if a password reset token is valid
    POST /api/auth/verify-reset-token
    Body: { token }

    Returns user email if token is valid
    """
    try:
        data = request.get_json()
        token = data.get('token', '').strip()

        if not token:
            return jsonify({'error': 'Token is required'}), 400

        from utils.mongodb_utils import get_users_collection, get_admins_collection
        from werkzeug.security import check_password_hash

        user_docs = list(get_users_collection().find({
            'password_reset_expires': {'$gt': datetime.utcnow()}
        })) + list(get_admins_collection().find({
            'password_reset_expires': {'$gt': datetime.utcnow()}
        }))

        user_doc = None
        for doc in user_docs:
            if doc.get('password_reset_token') and check_password_hash(doc['password_reset_token'], token):
                user_doc = doc
                break

        if not user_doc:
            return jsonify({'error': 'Invalid or expired token'}), 400

        return jsonify({
            'valid': True,
            'email': user_doc.get('email')
        }), 200

    except Exception as e:
        return jsonify({'error': 'Token verification failed'}), 500


@auth_bp.route('/change-password', methods=['POST'])
@jwt_required()
def change_password():
    """
    Change password for authenticated user
    POST /api/auth/change-password
    Headers: Authorization: Bearer <access_token>
    Body: { current_password, new_password }

    Requires current password for verification
    """
    try:
        current_user_id = get_jwt_identity()
        data = request.get_json()

        current_password = data.get('current_password', '')
        new_password = data.get('new_password', '')

        if not current_password:
            return jsonify({'error': 'Current password is required'}), 400

        if not new_password:
            return jsonify({'error': 'New password is required'}), 400

        # Validate new password strength
        password_errors = []
        if len(new_password) < 8:
            password_errors.append('Password must be at least 8 characters')
        if not any(c.isupper() for c in new_password):
            password_errors.append('Password must contain at least one uppercase letter')
        if not any(c.islower() for c in new_password):
            password_errors.append('Password must contain at least one lowercase letter')
        if not any(c.isdigit() for c in new_password):
            password_errors.append('Password must contain at least one digit')

        if password_errors:
            return jsonify({'error': 'Password validation failed', 'details': password_errors}), 400

        # Get user and verify current password
        user = get_user_by_id(current_user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404

        # Check current password
        from werkzeug.security import check_password_hash
        if not check_password_hash(user.password_hash, current_password):
            return jsonify({'error': 'Current password is incorrect'}), 401

        # Hash new password
        from werkzeug.security import generate_password_hash
        password_hash = generate_password_hash(new_password)

        # Update password and increment token_version (invalidates all existing tokens)
        new_token_version = (user.token_version or 0) + 1
        update_user(current_user_id, {
            'password_hash': password_hash,
            'token_version': new_token_version
        })

        log_auth_action(current_user_id, AuditAction.AUTH_PASSWORD_CHANGE, True)

        # Send password change confirmation email
        try:
            send_password_change_confirmation_email(user.email, user.first_name)
        except Exception as email_error:
            logging.warning(f"Failed to send password change confirmation email: {email_error}")

        return jsonify({
            'message': 'Password changed successfully. Please login again.'
        }), 200

    except Exception as e:
        return jsonify({'error': 'Password change failed'}), 500
