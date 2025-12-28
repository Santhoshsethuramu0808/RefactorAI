from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager
import os
from dotenv import load_dotenv
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
import io

# Load environment variables with override to ensure .env file takes precedence
load_dotenv(override=True)

app = Flask(__name__)
CORS(app)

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

print(f"✅ Using MongoDB URI: {MONGODB_URI}")
print(f"✅ Using MongoDB Database: {MONGODB_DB_NAME}")

app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Initialize JWT extension
jwt = JWTManager(app)

# Configure JWT to skip adding headers to OPTIONS requests to avoid CORS issues
@jwt.expired_token_loader
def expired_token_callback(jwt_header, jwt_payload):
    return jsonify({'message': 'Token has expired'}), 401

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

# Register blueprints
app.register_blueprint(auth_bp, url_prefix='/api/auth')
app.register_blueprint(reviews_bp, url_prefix='/api/reviews')
app.register_blueprint(admin_bp, url_prefix='/api/admin')
app.register_blueprint(projects_bp, url_prefix='/api/projects')
app.register_blueprint(teams_bp, url_prefix='/api/teams')
app.register_blueprint(github_bp, url_prefix='/api/github')
app.register_blueprint(tickets_bp, url_prefix='/api/tickets')
app.register_blueprint(notifications_bp, url_prefix='/api/notifications')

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

if __name__ == '__main__':
    # Skip db.create_all() since we're using MongoDB instead of SQLAlchemy
    print("Starting AI Code Reviewer server...")
    port = int(os.getenv('PORT', 5000))
    print(f"Server running on http://0.0.0.0:{port}")
    app.run(debug=True, host='0.0.0.0', port=port)