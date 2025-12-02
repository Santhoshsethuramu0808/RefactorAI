#!/usr/bin/env python3
"""
Test script to verify database connection and basic functionality
without requiring AI API keys.
"""

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'test-secret-key')
# Try PostgreSQL first, fallback to SQLite for easier testing
db_url = os.getenv('DATABASE_URL')
if not db_url:
    # Use SQLite for easier setup during development/testing
    db_url = 'sqlite:///ai_code_reviewer.db'
    print("No DATABASE_URL found, using SQLite for testing...")
    print("For production, set DATABASE_URL to your PostgreSQL connection string")

app.config['SQLALCHEMY_DATABASE_URI'] = db_url
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    first_name = db.Column(db.String(50))
    last_name = db.Column(db.String(50))
    role = db.Column(db.String(20), default='user')
    is_active = db.Column(db.Boolean, default=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

def test_database():
    """Test database connection and create tables"""
    print("Testing database connection...")

    try:
        with app.app_context():
            # Create all tables
            db.create_all()
            print("✅ Database tables created successfully!")

            # Check if admin user exists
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
                print("✅ Default admin user created!")
                print("   Email: admin@code-reviewer.com")
                print("   Password: admin123")
            else:
                print("✅ Admin user already exists!")

            # Test basic query
            user_count = User.query.count()
            print(f"✅ Database working! Total users: {user_count}")

    except Exception as e:
        print(f"❌ Database error: {e}")
        print("Make sure PostgreSQL is running and DATABASE_URL is correct in .env")
        return False

    return True

if __name__ == '__main__':
    success = test_database()
    if success:
        print("\n🎉 Database setup complete!")
        print("You can now run: python app.py")
    else:
        print("\n❌ Database setup failed. Please check your configuration.")