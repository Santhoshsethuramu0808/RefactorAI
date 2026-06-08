from flask import Flask, jsonify, request, g
from middleware.security import add_security_headers, SECURITY_HEADERS_CONFIG
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_compress import Compress
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_caching import Cache
import os
from dotenv import load_dotenv

# Load environment variables FIRST before any imports that depend on them
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env'), override=True)
load_dotenv(override=True)

import logging
import time
import uuid
import json

# Import and register blueprints
from routes.auth import auth_bp
from routes.reviews import reviews_bp
from routes.admin import admin_bp
from routes.projects import projects_bp
from routes.teams import teams_bp
from routes.github import github_bp
from routes.tickets import tickets_bp
from routes.notifications import notifications_bp
from routes.ai_generator import ai_generator_bp
from routes.oauth import oauth_bp
from routes.subscription import subscription_bp
from routes.bugs import bugs_bp
from routes.streaming import streaming_bp
from routes.demo import demo_bp
from routes.ui_generator import ui_generator_bp
from routes.rules import rules_bp
from routes.settings import settings_bp
from routes.schedules import schedules_bp
from routes.comments import comments_bp
from routes.pr_assignment import pr_assignment_bp
from routes.sync import sync_bp
from routes.api_keys import api_keys_bp
from routes.badge import badge_bp
from routes.bulk_review import bulk_review_bp

logger = logging.getLogger("refactorai")

# ── Sentry (optional — only activates when SENTRY_DSN is set) ──────────────
_sentry_dsn = os.getenv('SENTRY_DSN', '').strip()
if _sentry_dsn:
    try:
        import sentry_sdk
        from sentry_sdk.integrations.flask import FlaskIntegration
        sentry_sdk.init(
            dsn=_sentry_dsn,
            integrations=[FlaskIntegration()],
            environment=os.getenv('SENTRY_ENVIRONMENT', 'production'),
            traces_sample_rate=float(os.getenv('SENTRY_TRACES_SAMPLE_RATE', '0.1')),
            send_default_pii=False,
        )
        logger.info("Sentry error tracking initialized")
    except Exception as _sentry_err:
        logger.warning("Sentry init failed (non-fatal): %s", _sentry_err)

def configure_logging():
    """Configure application logging from environment."""
    log_level_name = os.getenv('LOG_LEVEL', 'INFO').upper()
    log_level = getattr(logging, log_level_name, logging.INFO)
    log_file = os.getenv('LOG_FILE', '').strip()

    handlers = [logging.StreamHandler()]

    if log_file:
        try:
            log_path = os.path.abspath(os.path.join(os.path.dirname(os.path.dirname(__file__)), log_file))
            os.makedirs(os.path.dirname(log_path), exist_ok=True)
            handlers.append(logging.FileHandler(log_path, encoding='utf-8'))
        except OSError:
            pass  # Read-only filesystem (e.g. Vercel) — skip file logging

    logging.basicConfig(
        level=log_level,
        format='%(asctime)s %(levelname)s %(name)s %(message)s',
        handlers=handlers,
        force=True
    )


configure_logging()
logger.info("Application logging initialized")

app = Flask(__name__)

# Configure CORS — never default to wildcard when credentials are enabled
cors_origins = [o.strip() for o in os.getenv('CORS_ORIGINS', 'http://localhost:3000').split(',') if o.strip()]
CORS(app, origins=cors_origins, supports_credentials=True)

# Gzip compression — disabled on Vercel (its CDN handles it; Flask-Compress
# wraps responses in a streaming generator that confuses Vercel's WSGI adapter)
# VERCEL_ENV is set at runtime ('production'/'preview'/'development'); VERCEL=1 is build-only
_vercel_env = os.getenv('VERCEL_ENV', '').strip() or os.getenv('VERCEL', '').strip()
if not _vercel_env:
    Compress(app)

# Custom key function that excludes OPTIONS requests from rate limiting
def get_key_if_not_options():
    if request.method == 'OPTIONS':
        return None
    return get_remote_address()

# Initialize rate limiter — skip on Vercel (serverless, stateless per-invocation)
_redis_url = os.getenv('REDIS_URL', '').strip()
if _vercel_env:
    limiter = Limiter(key_func=get_key_if_not_options)  # no app, disabled
else:
    limiter = Limiter(
        app=app,
        key_func=get_key_if_not_options,
        storage_uri=_redis_url if _redis_url else "memory://",
        strategy="fixed-window"
    )

# Exempt OPTIONS requests globally
@app.before_request
def exempt_options_from_rate_limit():
    if request.method == 'OPTIONS':
        return None

@app.before_request
def set_request_context():
    g.request_id = request.headers.get('X-Request-ID') or str(uuid.uuid4())
    g.request_start = time.time()

# Cache configuration
cache_config = {
    'CACHE_TYPE': 'SimpleCache',
    'CACHE_DEFAULT_TIMEOUT': 300,
    'CACHE_KEY_PREFIX': 'ai_reviewer_',
    'CACHE_NO_NULL_WARNING': True
}
app.config.from_mapping(cache_config)
cache = Cache(app)

# JWT configuration
app.config['JWT_TOKEN_LOCATION'] = ['headers', 'cookies']
app.config['JWT_HEADER_NAME'] = 'Authorization'
app.config['JWT_HEADER_TYPE'] = 'Bearer'
_is_production = os.getenv('FLASK_ENV', 'production') == 'production' or os.getenv('VERCEL_ENV', '') == 'production'
app.config['JWT_COOKIE_SECURE'] = os.getenv('JWT_COOKIE_SECURE', 'true' if _is_production else 'false').lower() == 'true'
app.config['JWT_COOKIE_SAMESITE'] = 'Lax'
app.config['JWT_REFRESH_COOKIE_PATH'] = '/api/auth/refresh'
app.config['JWT_REFRESH_CSRF_PROTECTED'] = True

# Secrets — crash on startup if unset in production rather than using insecure defaults
_flask_env = os.getenv('FLASK_ENV', 'production')
_secret_key = os.getenv('SECRET_KEY', '')
_jwt_secret = os.getenv('JWT_SECRET_KEY', '')
if _flask_env == 'production' and (not _secret_key or not _jwt_secret):
    raise RuntimeError('SECRET_KEY and JWT_SECRET_KEY must be set in production')
app.config['SECRET_KEY'] = _secret_key or 'dev-secret-key'
app.config['JWT_SECRET_KEY'] = _jwt_secret or 'dev-jwt-secret-key'

# MongoDB
MONGODB_URI = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/')
MONGODB_DB_NAME = os.getenv('MONGODB_DB_NAME', 'ai_code_reviewer')

logger.debug("MongoDB database: %s", MONGODB_DB_NAME)

app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024
try:
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
except OSError:
    pass  # Read-only filesystem (e.g. Vercel) — uploads not supported

# JWT utilities
jwt = JWTManager(app)

@jwt.expired_token_loader
def expired_token_callback(jwt_header, jwt_payload):
    return jsonify({'message': 'Token has expired'}), 401

@jwt.invalid_token_loader
def invalid_token_callback(error):
    return jsonify({'message': 'Invalid token'}), 401

@jwt.unauthorized_loader
def missing_token_callback(error):
    return jsonify({'message': 'Request does not contain an access token'}), 401

# Security headers & Logging
@app.after_request
def security_headers(response):
    response.headers['X-Request-ID'] = getattr(g, 'request_id', '')
    try:
        elapsed_ms = int((time.time() - getattr(g, 'request_start', time.time())) * 1000)
        log_payload = {
            'request_id': getattr(g, 'request_id', None),
            'method': request.method,
            'path': request.path,
            'status': response.status_code,
            'elapsed_ms': elapsed_ms,
            'ip': request.remote_addr
        }
        logger.info(f"request {json.dumps(log_payload, default=str)}")
    except Exception:
        logger.exception("Failed to write request log")
    return add_security_headers(response)

# Import and register blueprints
app.register_blueprint(auth_bp, url_prefix='/api/auth')
app.register_blueprint(reviews_bp, url_prefix='/api/reviews')
app.register_blueprint(admin_bp, url_prefix='/api/admin')
app.register_blueprint(projects_bp, url_prefix='/api/projects')
app.register_blueprint(teams_bp, url_prefix='/api/teams')
app.register_blueprint(github_bp, url_prefix='/api/github')
app.register_blueprint(tickets_bp, url_prefix='/api/tickets')
app.register_blueprint(notifications_bp, url_prefix='/api/notifications')
app.register_blueprint(ai_generator_bp, url_prefix='/api/ai-generator')
app.register_blueprint(oauth_bp, url_prefix='/api/oauth')
app.register_blueprint(subscription_bp, url_prefix='/api/subscription')
app.register_blueprint(bugs_bp, url_prefix='/api/bugs')
app.register_blueprint(streaming_bp, url_prefix='/api/streaming')

# Demo blueprint (only available in demo mode)
app.register_blueprint(demo_bp, url_prefix='/api/demo')

# UI Generator blueprint (Stitch-inspired features)
app.register_blueprint(ui_generator_bp, url_prefix='/api/ui-generator')

# Custom review rules
app.register_blueprint(rules_bp, url_prefix='/api/rules')

# New features
app.register_blueprint(settings_bp, url_prefix='/api/settings')
app.register_blueprint(schedules_bp, url_prefix='/api/schedules')
app.register_blueprint(comments_bp, url_prefix='/api/comments')
app.register_blueprint(pr_assignment_bp, url_prefix='/api/pr-assignment')
app.register_blueprint(sync_bp, url_prefix='/api/sync')
app.register_blueprint(api_keys_bp, url_prefix='/api/api-keys')
app.register_blueprint(badge_bp, url_prefix='/api/badge')
app.register_blueprint(bulk_review_bp, url_prefix='/api/bulk-review')

# Start background scheduler for scheduled reviews
# Guard against Werkzeug's reloader spawning a duplicate scheduler in the child process.
# When Flask debug mode is on, WERKZEUG_RUN_MAIN='true' in the child process — we start
# the scheduler only in the child (or in any non-reloader production environment).
_werkzeug_child = os.environ.get('WERKZEUG_RUN_MAIN') == 'true'
_flask_debug = os.environ.get('FLASK_DEBUG', '0') in ('1', 'true')
# Vercel serverless: skip the background scheduler — daemon threads don't persist
# between invocations and spawning one during cold-start destabilises the runtime.
if not _vercel_env and (_werkzeug_child or not _flask_debug):
    try:
        from services.scheduler_service import scheduler_service
        scheduler_service.start()
    except Exception as _sched_err:
        logger.warning(f"Failed to start scheduler: {_sched_err}")

# Exemptions (only meaningful when limiter is attached to app)
if not _vercel_env:
    limiter.exempt(ai_generator_bp)
    limiter.exempt(github_bp)

# Error handlers
@app.errorhandler(400)
def bad_request(error):
    return jsonify({'error': 'Bad request', 'message': str(error)}), 400

@app.errorhandler(500)
def internal_error(error):
    import traceback
    tb = traceback.format_exc()
    logging.error(f"Internal server error: {error}, traceback: {tb}")
    return jsonify({'error': 'Internal server error', 'message': str(error)}), 500

@app.errorhandler(Exception)
def handle_unexpected_error(error):
    import traceback
    # Use environment variable or fallback to backend directory
    error_log_path = os.getenv('ERROR_LOG_PATH') or os.path.join(os.path.dirname(__file__), 'error_trace.log')
    try:
        with open(error_log_path, 'w') as f:
            f.write(traceback.format_exc())
    except Exception as log_error:
        logging.error(f"Failed to write error log: {log_error}")
    logging.critical(f"Unexpected error: {error}")
    return jsonify({'error': 'Internal server error', 'message': 'An unexpected error occurred'}), 500

# ============================================
# Health Check Endpoint
# ============================================

@app.route('/')
def health_check():
    return jsonify({"status": "healthy", "message": "Refactor AI API is running"}), 200

if __name__ == "__main__":
    print("Starting Refactor AI server...")
    port = int(os.getenv('PORT', 5000))
    debug_mode = os.getenv('FLASK_DEBUG', 'False').lower() == 'true' or os.getenv('FLASK_ENV', 'production') == 'development'
    # On Windows, Werkzeug's debug reloader can intermittently raise WinError 10038.
    # Keep debug mode, but disable the auto-reloader for a stable local server process.
    use_reloader = debug_mode and os.name != 'nt'
    app.run(debug=debug_mode, host='0.0.0.0', port=port, use_reloader=use_reloader)
