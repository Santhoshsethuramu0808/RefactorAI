"""
Test to verify that user data is being stored in the correct MongoDB instance
"""
import sys
import os

# Add the backend directory to the path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from models import User
from utils.mongodb_utils import get_user_by_email, users_collection
from werkzeug.security import generate_password_hash

def test_mongodb_connection():
    print("Testing MongoDB connection and user storage...")
    
    # Test creating a user
    print("\n1. Creating test user...")
    test_email = f"test_{os.urandom(4).hex()}@example.com"  # Unique email each test
    user = User(
        email=test_email,
        first_name='Test',
        last_name='Connection',
        role='user',
        is_active=True
    )
    user.set_password('password123')
    user.save()
    
    print(f"   User created: {user.email} with ID: {user.id}")
    
    # Test retrieving user using the model
    print("\n2. Retrieving user using model...")
    retrieved_user = User.query().filter_by(email=test_email).first()
    if retrieved_user:
        print(f"   Found user via model: {retrieved_user.email}")
        print(f"   Role: {retrieved_user.role}")
    else:
        print("   ERROR: User not found via model!")
        return False
    
    # Test direct MongoDB lookup
    print("\n3. Direct MongoDB lookup...")
    direct_result = users_collection.find_one({'email': test_email})
    if direct_result:
        print(f"   Found user in MongoDB: {direct_result['email']}")
        print(f"   Database: {users_collection.database.name}")
        print(f"   Collection: {users_collection.name}")
    else:
        print("   ERROR: User not found in MongoDB collection!")
        return False
    
    # Test updating user
    print("\n4. Updating user...")
    retrieved_user.first_name = 'UpdatedTest'
    retrieved_user.role = 'admin'
    retrieved_user.save()
    
    # Verify update in DB
    updated_result = users_collection.find_one({'email': test_email})
    if updated_result and updated_result['first_name'] == 'UpdatedTest' and updated_result['role'] == 'admin':
        print(f"   User updated successfully. New role: {updated_result['role']}")
    else:
        print("   ERROR: User update failed!")
        return False
    
    # Clean up
    print("\n5. Cleaning up test user...")
    from utils.mongodb_utils import delete_user
    delete_user(retrieved_user.id)
    print("   Test user cleaned up")
    
    print("\n✅ MongoDB connection test passed successfully!")
    print("User data is being stored in the configured MongoDB instance.")
    
    return True

if __name__ == '__main__':
    success = test_mongodb_connection()
    if not success:
        print("\n❌ MongoDB connection test failed!")
        sys.exit(1)
    else:
        print("\n✅ All MongoDB connection tests passed!")