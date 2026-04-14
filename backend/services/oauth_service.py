"""
OAuth Service - Handles Google and GitHub OAuth authentication
As per flow.md specification
"""
import os
import secrets
import requests
from datetime import datetime, timedelta, timezone
from bson import ObjectId
from flask import jsonify
from werkzeug.security import generate_password_hash

from utils.mongodb_utils import (
    get_users_collection,
    get_oauth_states_collection,
    get_user_by_email,
    create_user,
    update_user,
    UserDocument
)
from utils.audit_logger import log_auth_action, AuditAction
from exceptions.service_exceptions import AuthenticationError, ValidationError, NotFoundError


class OAuthProvider:
    GOOGLE = 'google'
    GITHUB = 'github'


class OAuthService:
    """Service for handling OAuth 2.0 authentication flows"""

    # Allowed redirect URIs (CSRF protection against open redirect attacks)
    ALLOWED_REDIRECT_URIS = [
        os.getenv('FRONTEND_URL', 'http://localhost:3000'),
        'http://localhost:3000',
        'http://localhost:3000/oauth/callback',
        os.getenv('FRONTEND_URL', 'http://localhost:3000') + '/oauth/callback',
        os.getenv('OAUTH_REDIRECT_URI', ''),
    ]

    @classmethod
    def validate_redirect_uri(cls, redirect_uri):
        """
        Validate redirect_uri against allowlist (CSRF protection)

        Args:
            redirect_uri: The redirect URI to validate

        Raises:
            ValidationError: If redirect_uri is not in allowlist
        """
        if not redirect_uri:
            raise ValidationError('Missing redirect URI')

        # Check exact match
        if redirect_uri in cls.ALLOWED_REDIRECT_URIS:
            return

        # Check if redirect_uri starts with any allowed base URI (for dynamic paths)
        for allowed in cls.ALLOWED_REDIRECT_URIS:
            if allowed and redirect_uri.startswith(allowed.rstrip('/')):
                return

        # Allow absolute backend OAuth callback URLs for provider code exchange
        if (
            redirect_uri.startswith(('http://', 'https://')) and
            (redirect_uri.endswith('/api/oauth/callback/google') or redirect_uri.endswith('/api/oauth/callback/github'))
        ):
            return

        raise ValidationError(f'Invalid redirect URI. Allowed: {cls.ALLOWED_REDIRECT_URIS}')

    # OAuth provider configurations
    PROVIDERS = {
        OAuthProvider.GOOGLE: {
            'auth_url': 'https://accounts.google.com/o/oauth2/v2/auth',
            'token_url': 'https://oauth2.googleapis.com/token',
            'user_info_url': 'https://www.googleapis.com/oauth2/v2/userinfo',
            'scopes': ['openid', 'email', 'profile'],
            'client_id': os.getenv('GOOGLE_OAUTH_CLIENT_ID'),
            'client_secret': os.getenv('GOOGLE_OAUTH_CLIENT_SECRET')
        },
        OAuthProvider.GITHUB: {
            'auth_url': 'https://github.com/login/oauth/authorize',
            'token_url': 'https://github.com/login/oauth/access_token',
            'user_info_url': 'https://api.github.com/user',
            'scopes': ['user:email'],
            'client_id': os.getenv('GITHUB_OAUTH_CLIENT_ID'),
            'client_secret': os.getenv('GITHUB_OAUTH_CLIENT_SECRET')
        }
    }

    @classmethod
    def generate_state(cls, redirect_uri):
        """
        Generate a state parameter for CSRF protection

        Args:
            redirect_uri: The URI to redirect to after OAuth flow

        Returns:
            tuple: (state_string, state_document)
        """
        state = secrets.token_urlsafe(32)

        # Store state in database with 5-minute TTL
        state_doc = {
            'state': state,
            'provider': None,  # Will be set when auth URL is generated
            'redirect_uri': redirect_uri,
            'created_at': datetime.now(timezone.utc),
            'expires_at': datetime.now(timezone.utc) + timedelta(minutes=5)
        }

        get_oauth_states_collection().create_index('expires_at', expireAfterSeconds=300)
        get_oauth_states_collection().insert_one(state_doc)

        return state, state_doc

    @classmethod
    def get_auth_url(cls, provider, redirect_uri):
        """
        Generate the OAuth authorization URL

        Args:
            provider: 'google' or 'github'
            redirect_uri: The URI to redirect to after OAuth flow

        Returns:
            dict: {auth_url, state, provider}
        """
        if provider not in cls.PROVIDERS:
            raise ValidationError(f'Invalid OAuth provider: {provider}')

        config = cls.PROVIDERS[provider]

        # Validate redirect_uri against allowlist (CSRF protection)
        cls.validate_redirect_uri(redirect_uri)

        # Generate state parameter
        state, state_doc = cls.generate_state(redirect_uri)

        # Update state doc with provider
        get_oauth_states_collection().update_one(
            {'state': state},
            {'$set': {'provider': provider}}
        )

        # Build authorization URL
        if provider == OAuthProvider.GOOGLE:
            auth_url = (
                f"{config['auth_url']}"
                f"?client_id={config['client_id']}"
                f"&redirect_uri={redirect_uri}"
                f"&response_type=code"
                f"&scope={' '.join(config['scopes'])}"
                f"&state={state}"
            )
        else:  # GitHub
            auth_url = (
                f"{config['auth_url']}"
                f"?client_id={config['client_id']}"
                f"&redirect_uri={redirect_uri}"
                f"&scope={' '.join(config['scopes'])}"
                f"&state={state}"
            )

        return {
            'auth_url': auth_url,
            'state': state,
            'provider': provider
        }

    @classmethod
    def validate_state(cls, state, provider):
        """
        Validate the state parameter

        Args:
            state: The state parameter from callback
            provider: The OAuth provider

        Returns:
            dict: The state document if valid

        Raises:
            ValidationError: If state is invalid or expired
        """
        state_doc = get_oauth_states_collection().find_one({'state': state})

        if not state_doc:
            raise ValidationError('Invalid OAuth state parameter')

        if state_doc.get('provider') != provider:
            raise ValidationError('State provider mismatch')

        # Check if expired (MongoDB TTL should handle this, but double-check)
        # Both sides must be timezone-aware to avoid TypeError on comparison
        expires_at = state_doc.get('expires_at')
        now_utc = datetime.now(timezone.utc)
        if expires_at is None or (expires_at.replace(tzinfo=timezone.utc) if expires_at.tzinfo is None else expires_at) < now_utc:
            raise ValidationError('OAuth state has expired')

        return state_doc

    @classmethod
    def exchange_code_for_token(cls, provider, code, redirect_uri=None):
        """
        Exchange authorization code for access token

        Args:
            provider: 'google' or 'github'
            code: Authorization code from OAuth callback
            redirect_uri: The redirect_uri used in the auth request (must match!)
                         If not provided, falls back to OAUTH_REDIRECT_URI env var

        Returns:
            dict: Token response with access_token, etc.
        """
        config = cls.PROVIDERS[provider]

        # Use provided redirect_uri, or fall back to env var
        if redirect_uri is None:
            redirect_uri = os.getenv('OAUTH_REDIRECT_URI', 'http://localhost:3000/oauth/callback')

        if provider == OAuthProvider.GOOGLE:
            data = {
                'code': code,
                'client_id': config['client_id'],
                'client_secret': config['client_secret'],
                'redirect_uri': redirect_uri,
                'grant_type': 'authorization_code'
            }
            headers = {'Content-Type': 'application/x-www-form-urlencoded'}
        else:  # GitHub
            data = {
                'code': code,
                'client_id': config['client_id'],
                'client_secret': config['client_secret'],
                'redirect_uri': redirect_uri
            }
            headers = {'Accept': 'application/json'}

        response = requests.post(
            config['token_url'],
            data=data,
            headers=headers
        )

        if response.status_code != 200:
            raise AuthenticationError('Failed to exchange authorization code for token')

        return response.json()

    @classmethod
    def get_user_info(cls, provider, access_token):
        """
        Get user information from OAuth provider

        Args:
            provider: 'google' or 'github'
            access_token: OAuth access token

        Returns:
            dict: User information {email, name, picture, provider_user_id}
        """
        config = cls.PROVIDERS[provider]

        headers = {'Authorization': f'Bearer {access_token}'}

        response = requests.get(
            config['user_info_url'],
            headers=headers
        )

        if response.status_code != 200:
            raise AuthenticationError('Failed to fetch user information')

        user_data = response.json()

        if provider == OAuthProvider.GOOGLE:
            return {
                'email': user_data.get('email'),
                'name': user_data.get('name'),
                'picture': user_data.get('picture'),
                'provider_user_id': str(user_data.get('id'))
            }
        else:  # GitHub
            # GitHub requires separate call to get email
            email_response = requests.get(
                'https://api.github.com/user/emails',
                headers=headers
            )
            emails = email_response.json() if email_response.status_code == 200 else []
            primary_email = next((e.get('email') for e in emails if e.get('primary')), user_data.get('email'))
            return {
                'email': primary_email,
                'name': user_data.get('name') or user_data.get('login'),
                'picture': user_data.get('avatar_url'),
                'provider_user_id': str(user_data.get('id'))
            }

    @classmethod
    def handle_oauth_callback(cls, provider, code, state):
        """
        Handle OAuth callback - exchange code, get user info, create/update user

        Args:
            provider: 'google' or 'github'
            code: Authorization code from OAuth callback
            state: State parameter from callback

        Returns:
            dict: {user_id, email, name, is_new_user}
        """
        # Validate state and get state document (contains redirect_uri)
        state_doc = cls.validate_state(state, provider)
        redirect_uri = state_doc.get('redirect_uri')

        # Exchange code for token using the redirect_uri from state
        token_data = cls.exchange_code_for_token(provider, code, redirect_uri)
        access_token = token_data.get('access_token')

        # Get user info
        user_info = cls.get_user_info(provider, access_token)

        # Check if user exists
        existing_user = get_user_by_email(user_info['email'])

        if existing_user:
            # Update existing user with OAuth info
            update_data = {
                'oauth_provider': provider,
                'provider_user_id': user_info['provider_user_id'],
                'profile_picture': user_info['picture'],
                'last_login_at': datetime.now(timezone.utc),
                'updated_at': datetime.now(timezone.utc)
            }
            update_user(str(existing_user.id), update_data)
            log_auth_action(existing_user.id, AuditAction.OAUTH_LOGIN, True, {'provider': provider})
            return {
                'user_id': existing_user.id,
                'email': existing_user.email,
                'name': f"{existing_user.first_name} {existing_user.last_name}".strip(),
                'is_new_user': False
            }
        else:
            # Create new user
            name_parts = user_info['name'].split(' ', 1) if user_info['name'] else ['', '']
            first_name = name_parts[0] if name_parts[0] else 'User'
            last_name = name_parts[1] if len(name_parts) > 1 else ''

            user_data = {
                'email': user_info['email'],
                # Schema requires password_hash even for OAuth users.
                # Generate a random unusable password hash for OAuth-only accounts.
                'password_hash': generate_password_hash(secrets.token_urlsafe(32)),
                'first_name': first_name,
                'last_name': last_name,
                'role': 'user',
                'oauth_provider': provider,
                'provider_user_id': user_info['provider_user_id'],
                'profile_picture': user_info['picture'],
                'is_active': True,
                'subscription_tier': 'free',
                'token_version': 0,
                'usage_stats': {
                    'reviews_count': 0,
                    'reviews_this_month': 0,
                    'code_gen_count': 0,
                    'last_reset': datetime.now(timezone.utc).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
                }
            }

            new_user = create_user(user_data)
            log_auth_action(new_user.id, AuditAction.AUTH_REGISTER, True, {'provider': provider, 'method': 'oauth'})
            log_auth_action(new_user.id, AuditAction.OAUTH_LOGIN, True, {'provider': provider})
            return {
                'user_id': new_user.id,
                'email': new_user.email,
                'name': f"{new_user.first_name} {new_user.last_name}".strip(),
                'is_new_user': True
            }

    @classmethod
    def link_oauth_account(cls, user_id, provider, code, state):
        """
        Link OAuth account to existing user

        Args:
            user_id: The user's ID
            provider: 'google' or 'github'
            code: Authorization code from OAuth callback
            state: State parameter from callback

        Returns:
            dict: Updated user document
        """
        # Validate state and get state document (contains redirect_uri)
        state_doc = cls.validate_state(state, provider)
        redirect_uri = state_doc.get('redirect_uri')

        # Exchange code for token using the redirect_uri from state
        token_data = cls.exchange_code_for_token(provider, code, redirect_uri)
        access_token = token_data.get('access_token')

        # Get user info
        user_info = cls.get_user_info(provider, access_token)

        # Update user with OAuth info
        update_data = {
            'oauth_provider': provider,
            'provider_user_id': user_info['provider_user_id'],
            'profile_picture': user_info['picture'],
            'updated_at': datetime.now(timezone.utc)
        }

        if provider == OAuthProvider.GITHUB:
            # Store GitHub token for repo access
            update_data['github_access_token'] = access_token

        update_user(user_id, update_data)
        log_auth_action(user_id, AuditAction.OAUTH_LINK, True, {'provider': provider})

        return {'message': f'Account linked to {provider}', 'provider': provider, 'action': 'linked'}

    @classmethod
    def unlink_oauth_account(cls, user_id, provider):
        """
        Unlink OAuth account from user

        Args:
            user_id: The user's ID
            provider: 'google' or 'github'

        Returns:
            dict: Success message
        """
        user = get_user_by_email(user_id)
        if not user:
            raise NotFoundError('User not found')

        if user.oauth_provider != provider:
            raise ValidationError(f'User does not have {provider} linked')

        # Check if user has a password - if not, they can't unlink
        if not user.password_hash:
            raise ValidationError('Cannot unlink OAuth account without a password. Please set a password first.')

        # Update user
        update_data = {
            'oauth_provider': None,
            'provider_user_id': None,
            'updated_at': datetime.now(timezone.utc)
        }

        if provider == OAuthProvider.GITHUB:
            update_data['github_access_token'] = None

        update_user(user_id, update_data)
        log_auth_action(user_id, AuditAction.OAUTH_UNLINK, True, {'provider': provider})

        return {'message': f'{provider} account unlinked', 'provider': provider, 'action': 'unlinked'}

    @classmethod
    def get_linked_providers(cls, user_id):
        """
        Get all linked OAuth providers for a user

        Args:
            user_id: The user's ID

        Returns:
            list: List of linked providers
        """
        user = get_user_by_email(user_id)
        if not user:
            return []

        providers = []
        if user.oauth_provider:
            providers.append({
                'provider': user.oauth_provider,
                'provider_user_id': user.provider_user_id
            })

        return providers


# One-time token exchange storage (flow.md v1.3.0 - MongoDB backed)
# Uses MongoDB for reliable cross-worker token storage
# TTL index automatically cleans up expired codes


def store_oauth_tokens(user_id, access_token, refresh_token=None):
    """
    Store OAuth tokens for one-time exchange (flow.md v1.3.0)

    Tokens are stored in MongoDB with a 5-minute TTL.
    After exchange, the token document is deleted (single-use).

    Args:
        user_id: The user's ID
        access_token: JWT access token
        refresh_token: JWT refresh token (optional)

    Returns:
        str: One-time exchange code (32 bytes, URL-safe)
    """
    one_time_code = secrets.token_urlsafe(32)

    # Normalize user ID for storage
    normalized_user_id = user_id
    if isinstance(user_id, str):
        try:
            normalized_user_id = ObjectId(user_id)
        except Exception:
            # Fallback to raw value if not a valid ObjectId string
            normalized_user_id = user_id

    # Store in MongoDB with TTL
    token_doc = {
        'code': one_time_code,
        'user_id': normalized_user_id,
        'access_token': access_token,
        'refresh_token': refresh_token,
        'created_at': datetime.now(timezone.utc),
        'expires_at': datetime.now(timezone.utc) + timedelta(minutes=5),
        'is_consumed': False  # For single-use tracking
    }

    # Create TTL index on expires_at if not exists
    db = get_oauth_states_collection().database
    oauth_tokens = db.get_collection('oauth_tokens')

    # Create indexes (ignore errors if they already exist)
    try:
        oauth_tokens.create_index([('expires_at', 1)], expireAfterSeconds=300)
    except:
        pass
    try:
        oauth_tokens.create_index([('code', 1)], unique=True)
    except:
        pass
    try:
        oauth_tokens.create_index([('is_consumed', 1)])
    except:
        pass

    oauth_tokens.insert_one(token_doc)

    return one_time_code


def exchange_one_time_code(code):
    """
    Exchange one-time code for tokens (flow.md v1.3.0)

    This is a single-use operation - after successful exchange,
    the code is marked as consumed and cannot be used again.

    Args:
        code: One-time exchange code

    Returns:
        dict: {access_token, refresh_token, user_id}

    Raises:
        ValidationError: If code is invalid, expired, or already consumed
    """
    oauth_tokens = get_oauth_states_collection().database.oauth_tokens

    # Find the token document
    token_doc = oauth_tokens.find_one({'code': code, 'is_consumed': False})

    if not token_doc:
        raise ValidationError('Invalid or expired exchange code')

    # Check expiration (MongoDB TTL should handle this, but double-check)
    # Both sides must be timezone-aware to avoid TypeError on comparison
    expires_at = token_doc.get('expires_at')
    now_utc = datetime.now(timezone.utc)
    if expires_at is None or (expires_at.replace(tzinfo=timezone.utc) if expires_at.tzinfo is None else expires_at) < now_utc:
        oauth_tokens.delete_one({'code': code})
        raise ValidationError('Exchange code has expired')

    # Mark as consumed (atomic operation)
    result = oauth_tokens.update_one(
        {'code': code, 'is_consumed': False},
        {'$set': {'is_consumed': True, 'consumed_at': datetime.now(timezone.utc)}}
    )

    if result.modified_count == 0:
        # Code was already consumed
        raise ValidationError('Exchange code has already been used')

    # Clean up consumed document (optional, TTL will handle it)
    oauth_tokens.delete_one({'code': code})

    return {
        'access_token': token_doc['access_token'],
        'refresh_token': token_doc['refresh_token'],
        'user_id': str(token_doc['user_id'])
    }
