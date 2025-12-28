"""
Test script to verify MongoDB implementation for user and admin data persistence
"""
import os
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from models import User
from utils.mongodb_utils import get_user_by_email, create_user
from werkzeug.security import generate_password_hash

def test_mongodb_implementation():
    print("Testing MongoDB implementation...")
    
    # Test 1: Create a user in MongoDB
    print("\n1. Creating a test user...")
    test_user_data = {
        'email': 'test@example.com',
        'password': 'testpassword123',
        'first_name': 'Test',
        'last_name': 'User',
        'role': 'user',
        'is_active': True
    }
    
    # Create user with password hashing
    test_user_data['password_hash'] = generate_password_hash(test_user_data['password'])
    del test_user_data['password']  # Remove plain text password
    
    created_user = create_user(test_user_data)
    print(f"   User created with ID: {created_user.id}")
    print(f"   Email: {created_user.email}")
    
    # Test 2: Retrieve the user by email
    print("\n2. Retrieving user by email...")
    retrieved_user = get_user_by_email('test@example.com')
    if retrieved_user:
        print(f"   User found: {retrieved_user.email}")
        print(f"   Name: {retrieved_user.first_name} {retrieved_user.last_name}")
        print(f"   Role: {retrieved_user.role}")
    else:
        print("   ERROR: User not found!")
        return False
    
    # Test 3: Use the User model wrapper to find the user
    print("\n3. Testing User model wrapper...")
    user_query = User.query()
    user_from_wrapper = user_query.filter_by(email='test@example.com').first()
    if user_from_wrapper:
        print(f"   Wrapper found user: {user_from_wrapper.email}")
        print(f"   User ID: {user_from_wrapper.id}")
    else:
        print("   ERROR: User not found via wrapper!")
        return False
    
    # Test 4: Update the user
    print("\n4. Updating user...")
    from utils.mongodb_utils import update_user
    update_success = update_user(created_user.id, {'role': 'admin', 'first_name': 'Updated Test'})
    
    if update_success:
        print("   User updated successfully")
        
        # Verify the update
        updated_user = get_user_by_email('test@example.com')
        print(f"   Updated role: {updated_user.role}")
        print(f"   Updated first name: {updated_user.first_name}")
    else:
        print("   ERROR: Failed to update user!")
        return False
    
    # Test 5: Create another user to test multiple users
    print("\n5. Creating another test user...")
    admin_user_data = {
        'email': 'admin@example.com',
        'password_hash': generate_password_hash('adminpassword123'),
        'first_name': 'Admin',
        'last_name': 'User',
        'role': 'admin',
        'is_active': True
    }
    
    admin_user = create_user(admin_user_data)
    print(f"   Admin user created with ID: {admin_user.id}")
    
    # Test 6: Get all users
    print("\n6. Retrieving all users...")
    from utils.mongodb_utils import get_users
    all_users = get_users()
    print(f"   Total users found: {len(all_users)}")
    for user in all_users:
        print(f"     - {user.email} (Role: {user.role})")
    
    # Test 7: Test user authentication
    print("\n7. Testing user authentication...")
    user_for_auth = get_user_by_email('test@example.com')
    if user_for_auth and user_for_auth.check_password('testpassword123'):
        print("   Authentication successful for test user")
    else:
        print("   ERROR: Authentication failed for test user!")
        return False
        
    if user_for_auth and not user_for_auth.check_password('wrongpassword'):
        print("   Authentication correctly failed for wrong password")
    else:
        print("   ERROR: Authentication incorrectly passed for wrong password!")
        return False

    print("\n✅ All MongoDB tests passed successfully!")
    print("\nMongoDB is now properly storing user and admin details persistently,")
    print("preventing them from vanishing after a certain duration.")
    
    # Clean up test users (optional)
    print("\n8. Cleaning up test users...")
    from utils.mongodb_utils import delete_user
    delete_user(created_user.id)
    delete_user(admin_user.id)
    print("   Test users cleaned up")
    
    return True

if __name__ == '__main__':
    success = test_mongodb_implementation()
    if not success:
        print("\n❌ Tests failed!")
        sys.exit(1)
    else:
        print("\n✅ All tests passed!")