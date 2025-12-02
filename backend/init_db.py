from app import app, db
from models import User
import os

def init_database():
    """Initialize database and create admin user"""
    with app.app_context():
        # Create all tables
        db.create_all()

        # Create default admin user if it doesn't exist
        admin = User.query.filter_by(email='admin@code-reviewer.com').first()
        if not admin:
            admin = User(
                email='admin@code-reviewer.com',
                first_name='Admin',
                last_name='User',
                role='admin'
            )
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()
            print("Default admin user created: admin@code-reviewer.com / admin123")

        print("Database initialized successfully!")

if __name__ == '__main__':
    init_database()