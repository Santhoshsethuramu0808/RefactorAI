from app import app, db
from models import User
from utils.mongodb_utils import get_user_by_email, create_user
from werkzeug.security import generate_password_hash
import os

def init_database():
    """Initialize database and create admin user"""
    with app.app_context():
        # Create all tables (for non-user models still using SQL)
        db.create_all()

        # Create default admin user in MongoDB if it doesn't exist
        # Use direct MongoDB lookup for the admin user
        admin = get_user_by_email('admin@codereviewer.com')
        if not admin:
            admin_data = {
                'email': 'admin@codereviewer.com',
                'first_name': 'Admin',
                'last_name': 'User',
                'role': 'admin',  # This will ensure it goes to admins collection
                'is_active': True,
                'password': 'admin123'
            }
            created_admin = create_user(admin_data)
            print("Default admin user created: admin@codereviewer.com / admin123")

        print("Database initialized successfully!")

        
if __name__ == '__main__':
    init_database()