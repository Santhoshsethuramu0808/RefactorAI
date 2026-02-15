from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_compress import Compress
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_caching import Cache
import os
from dotenv import load_dotenv
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
import io

# Load environment variables with override to ensure .env file takes precedence
load_dotenv(override=True)

app = Flask(__name__)

# Configure CORS with proper origins and headers
cors_origins = os.getenv('CORS_ORIGINS', '*').split(',')
CORS(app, origins=cors_origins, supports_credentials=True)

# Enable gzip compression for all responses
Compress(app)

# Custom key function that excludes OPTIONS requests from rate limiting
def get_key_if_not_options():
    """Skip rate limiting for OPTIONS requests (CORS preflight)"""
    if request.method == 'OPTIONS':
        return None  # This exempts OPTIONS from rate limiting
    return get_remote_address()

# Initialize rate limiter with OPTIONS exemption
limiter = Limiter(
    app=app,
    key_func=get_key_if_not_options,
    default_limits=["1000 per day", "100 per hour"],  # Increased limits
    storage_uri=os.getenv('REDIS_URL', 'memory://'),
    strategy="fixed-window",
    auto_check=False  # Don't auto-check, we'll exempt routes manually
)

# Exempt OPTIONS requests globally
@app.before_request
def exempt_options_from_rate_limit():
    """Exempt OPTIONS requests from all rate limiting"""
    if request.method == 'OPTIONS':
        return None

# Initialize caching
cache_config = {
    'CACHE_TYPE': 'SimpleCache',
    'CACHE_DEFAULT_TIMEOUT': 300,
    'CACHE_KEY_PREFIX': 'ai_reviewer_'
}
app.config.from_mapping(cache_config)
cache = Cache(app)

# Configure JWT to work properly with CORS
app.config['JWT_TOKEN_LOCATION'] = ['headers']
app.config['JWT_HEADER_NAME'] = 'Authorization'
app.config['JWT_HEADER_TYPE'] = 'Bearer'

# Configuration
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'your-secret-key')
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'jwt-secret-key')

# MongoDB configuration for all data (user, projects, reviews, etc.)
MONGODB_URI = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/')
MONGODB_DB_NAME = os.getenv('MONGODB_DB_NAME', 'ai_code_reviewer')

# Only print in development
if os.getenv('VERCEL_ENV') != 'production':
    print(f"✅ Using MongoDB URI: {MONGODB_URI}")
    print(f"✅ Using MongoDB Database: {MONGODB_DB_NAME}")

app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Security headers
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 31536000  # 1 year
app.config['SESSION_COOKIE_SECURE'] = os.getenv('SESSION_COOKIE_SECURE', 'False').lower() == 'true'
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'

# Initialize JWT extension
jwt = JWTManager(app)

# Configure JWT to skip adding headers to OPTIONS requests to avoid CORS issues
@jwt.expired_token_loader
def expired_token_callback(jwt_header, jwt_payload):
    return jsonify({'message': 'Token has expired'}), 401

# Security headers middleware
@app.after_request
def add_security_headers(response):
    # Prevent clickjacking
    response.headers['X-Frame-Options'] = 'SAMEORIGIN'
    # Prevent MIME type sniffing
    response.headers['X-Content-Type-Options'] = 'nosniff'
    # Enable XSS filter
    response.headers['X-XSS-Protection'] = '1; mode=block'
    # Referrer policy
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    # Content security policy (basic)
    response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; font-src 'self' data:; connect-src 'self' https://api.groq.com"
    return response

@jwt.invalid_token_loader
def invalid_token_callback(error):
    return jsonify({'message': 'Invalid token'}), 401

@jwt.unauthorized_loader
def missing_token_callback(error):
    return jsonify({'message': 'Request does not contain an access token'}), 401

# Groq client will be initialized in utils/ai_review.py when needed

# Create upload folder if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Import routes
from routes.auth import auth_bp
from routes.reviews import reviews_bp
from routes.admin import admin_bp
from routes.projects import projects_bp
from routes.teams import teams_bp
from routes.github import github_bp
from routes.tickets import tickets_bp
from routes.notifications import notifications_bp
from routes.ai_generator import ai_generator_bp

# Register blueprints
# For local development and proper routing
app.register_blueprint(auth_bp, url_prefix='/api/auth')
app.register_blueprint(reviews_bp, url_prefix='/api/reviews')
app.register_blueprint(admin_bp, url_prefix='/api/admin')
app.register_blueprint(projects_bp, url_prefix='/api/projects')
app.register_blueprint(teams_bp, url_prefix='/api/teams')
app.register_blueprint(github_bp, url_prefix='/api/github')
app.register_blueprint(tickets_bp, url_prefix='/api/tickets')
app.register_blueprint(notifications_bp, url_prefix='/api/notifications')
app.register_blueprint(ai_generator_bp, url_prefix='/api/ai-generator')

# Exempt specific routes from rate limiting
# AI generator models endpoint (called frequently on page load)
limiter.exempt(ai_generator_bp)

# GitHub repositories endpoint (called frequently on page load)
limiter.exempt(github_bp)

# Error handlers
@app.errorhandler(400)
def bad_request(error):
    return jsonify({'error': 'Bad request', 'message': str(error)}), 400

@app.errorhandler(401)
def unauthorized(error):
    return jsonify({'error': 'Unauthorized', 'message': str(error)}), 401

@app.errorhandler(403)
def forbidden(error):
    return jsonify({'error': 'Forbidden', 'message': str(error)}), 403

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Not found', 'message': str(error)}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error', 'message': str(error)}), 500

# Health check route
@app.route('/')
def health_check():
    return jsonify({"status": "healthy", "message": "AI Code Reviewer API is running"}), 200

# For Vercel serverless functions
if __name__ == "__main__":
    # Skip db.create_all() since we're using MongoDB instead of SQLAlchemy
    print("Starting AI Code Reviewer server...")
    port = int(os.getenv('PORT', 5000))
    print(f"Server running on http://0.0.0.0:{port}")
    app.run(debug=True, host='0.0.0.0', port=port)


