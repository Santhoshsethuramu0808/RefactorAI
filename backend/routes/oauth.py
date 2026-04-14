"""
OAuth Routes - Google and GitHub OAuth authentication endpoints
As per flow.md specification
"""
from flask import Blueprint, request, jsonify, redirect
from flask_jwt_extended import jwt_required, get_jwt_identity, create_access_token, create_refresh_token
from datetime import timedelta
import os

from services.oauth_service import OAuthService, OAuthProvider, exchange_one_time_code, store_oauth_tokens
from utils.audit_logger import log_auth_action, AuditAction
from middleware.csrf import CSRFProtection, set_csrf_cookie
from exceptions.service_exceptions import (
    ValidationError as ServiceValidationError,
    AuthenticationError
)
from exceptions.validation_exceptions import (
    ValidationError,
    InvalidInputError,
    InvalidFormatError,
    LengthValidationError
)

oauth_bp = Blueprint('oauth_bp', __name__)


def _is_cookie_secure():
    return request.is_secure or os.getenv('JWT_COOKIE_SECURE', 'false').lower() == 'true'


@oauth_bp.route('/auth/<provider>', methods=['GET'])
def initiate_oauth(provider):
    """
    Initiate OAuth flow for Google or GitHub
    GET /api/oauth/auth/<provider>?redirect_uri=...
    Rate Limit: 10 requests per minute per IP

    Response: { auth_url, state, provider }
    """
    try:
        if provider not in ['google', 'github']:
            return jsonify({'error': 'Invalid OAuth provider'}), 400

        redirect_uri = request.args.get('redirect_uri', os.getenv('OAUTH_REDIRECT_URI', 'http://localhost:3000/oauth/callback'))

        result = OAuthService.get_auth_url(provider, redirect_uri)

        return jsonify(result), 200

    except (ValidationError, InvalidInputError, InvalidFormatError, LengthValidationError, ServiceValidationError) as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to initiate OAuth flow'}), 500


@oauth_bp.route('/callback/<provider>', methods=['GET'])
def oauth_callback(provider):
    """
    Handle OAuth callback from provider
    GET /api/oauth/callback/<provider>?code=...&state=...
    Rate Limit: 10 requests per minute per IP

    Redirects to frontend with one-time code
    """
    try:
        if provider not in ['google', 'github']:
            return jsonify({'error': 'Invalid OAuth provider'}), 400

        code = request.args.get('code')
        state = request.args.get('state')

        if not code or not state:
            return jsonify({'error': 'Missing code or state parameter'}), 400

        # Handle the OAuth callback
        result = OAuthService.handle_oauth_callback(provider, code, state)
        user_id = str(result['user_id'])

        # Generate JWT tokens
        access_token = create_access_token(
            identity=user_id,
            expires_delta=timedelta(hours=1)
        )
        refresh_token = create_refresh_token(
            identity=user_id,
            expires_delta=timedelta(days=30)
        )

        # Store tokens for one-time exchange
        one_time_code = store_oauth_tokens(user_id, access_token, refresh_token)

        # Get frontend redirect URI from state doc or use default
        frontend_url = os.getenv('FRONTEND_URL', 'http://localhost:3000')

        # Redirect to frontend with one-time code
        action = 'register' if result['is_new_user'] else 'login'
        redirect_url = f"{frontend_url}/oauth/callback?code={one_time_code}&action={action}"

        return redirect(redirect_url)

    except (ValidationError, InvalidInputError, InvalidFormatError, LengthValidationError, ServiceValidationError) as e:
        import traceback
        print(f"OAuth validation error: {e}")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 400
    except AuthenticationError as e:
        import traceback
        print(f"OAuth authentication error: {e}")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 401
    except Exception as e:
        import traceback
        print(f"OAuth callback error: {e}")
        traceback.print_exc()
        if os.getenv('FLASK_ENV', '').lower() == 'development':
            return jsonify({'error': 'OAuth callback failed', 'details': str(e)}), 500
        return jsonify({'error': 'OAuth callback failed'}), 500


@oauth_bp.route('/exchange-token', methods=['POST'])
def exchange_token():
    """
    Exchange one-time code for JWT tokens
    POST /api/oauth/exchange-token
    Body: { code }

    Response: { access_token, refresh_token }
    """
    try:
        data = request.get_json()
        code = data.get('code')

        if not code:
            return jsonify({'error': 'Missing code parameter'}), 400

        # Exchange one-time code for tokens
        tokens = exchange_one_time_code(code)

        csrf_token = CSRFProtection.generate_token(tokens['user_id'])
        response = jsonify({
            'access_token': tokens['access_token'],
            'refresh_token': tokens['refresh_token'],
            'csrf_token': csrf_token
        })
        set_csrf_cookie(response, csrf_token)
        response.set_cookie(
            'refresh_token',
            tokens['refresh_token'],
            httponly=True,
            secure=_is_cookie_secure(),
            samesite='Lax',
            path='/api/auth/refresh',
            max_age=30 * 24 * 60 * 60
        )
        return response, 200

    except (ValidationError, InvalidInputError, InvalidFormatError, LengthValidationError, ServiceValidationError) as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        if os.getenv('FLASK_ENV', '').lower() == 'development':
            return jsonify({'error': 'Token exchange failed', 'details': str(e)}), 500
        return jsonify({'error': 'Token exchange failed'}), 500


@oauth_bp.route('/link/<provider>', methods=['POST'])
@jwt_required()
def link_oauth_account(provider):
    """
    Link OAuth account to existing user
    POST /api/oauth/link/<provider>
    Headers: Authorization: Bearer <access_token>
    Body: { code, state }

    Response: { message, provider, action }
    """
    try:
        if provider not in ['google', 'github']:
            return jsonify({'error': 'Invalid OAuth provider'}), 400

        current_user_id = get_jwt_identity()
        data = request.get_json()

        code = data.get('code')
        state = data.get('state')

        if not code or not state:
            return jsonify({'error': 'Missing code or state parameter'}), 400

        result = OAuthService.link_oauth_account(current_user_id, provider, code, state)

        return jsonify(result), 200

    except (ValidationError, InvalidInputError, InvalidFormatError, LengthValidationError, ServiceValidationError) as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to link OAuth account'}), 500


@oauth_bp.route('/unlink/<provider>', methods=['DELETE'])
@jwt_required()
def unlink_oauth_account(provider):
    """
    Unlink OAuth account from user
    DELETE /api/oauth/unlink/<provider>
    Headers: Authorization: Bearer <access_token>

    Response: { message }
    """
    try:
        if provider not in ['google', 'github']:
            return jsonify({'error': 'Invalid OAuth provider'}), 400

        current_user_id = get_jwt_identity()

        result = OAuthService.unlink_oauth_account(current_user_id, provider)

        return jsonify(result), 200

    except (ValidationError, InvalidInputError, InvalidFormatError, LengthValidationError, ServiceValidationError) as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to unlink OAuth account'}), 500


@oauth_bp.route('/providers', methods=['GET'])
@jwt_required()
def get_linked_providers():
    """
    Get all linked OAuth providers for current user
    GET /api/oauth/providers
    Headers: Authorization: Bearer <access_token>

    Response: { providers: [...] }
    """
    try:
        current_user_id = get_jwt_identity()

        providers = OAuthService.get_linked_providers(current_user_id)

        return jsonify({'providers': providers}), 200

    except Exception as e:
        return jsonify({'error': 'Failed to fetch linked providers'}), 500
