#!/usr/bin/env python3
"""
Comprehensive test script to verify the full functionality of the AI Code Reviewer backend
"""
import requests
import json

BASE_URL = "http://localhost:5000"

def test_full_flow():
    print("Testing full application flow...")
    
    # Test login to get token
    print("\n1. Logging in as admin...")
    try:
        login_data = {
            "email": "admin@code-reviewer.com",  # Default admin user from init_db.py
            "password": "admin123"
        }
        response = requests.post(f"{BASE_URL}/api/auth/login", json=login_data)
        if response.status_code == 200:
            token = response.json().get('token')
            print("✓ Login successful")
            headers = {"Authorization": f"Bearer {token}"}
        else:
            print(f"✗ Login failed: {response.text}")
            return
    except Exception as e:
        print(f"✗ Login test failed: {e}")
        return

    # Test profile endpoint
    print("\n2. Testing profile endpoint...")
    try:
        response = requests.get(f"{BASE_URL}/api/auth/profile", headers=headers)
        if response.status_code == 200:
            print("✓ Profile endpoint working")
        else:
            print(f"✗ Profile request failed: {response.text}")
            return
    except Exception as e:
        print(f"✗ Profile test failed: {e}")
        return

    # Test submitting code for review
    print("\n3. Testing code submission...")
    try:
        # Sample code to submit
        test_code = """
def hello_world():
    print("Hello, World!")
    return "Hello, World!"

# This is a simple function
hello_world()
"""
        
        files = {
            'title': (None, 'Test Submission'),
            'code': (None, test_code),
            'language': (None, 'python'),
            'review_type': (None, 'quick'),
            'is_draft': (None, 'false')
        }
        
        response = requests.post(f"{BASE_URL}/api/reviews/submit", files=files, headers=headers)
        if response.status_code == 201:
            submission_data = response.json()
            submission_id = submission_data['submission']['id']
            print(f"✓ Code submitted successfully with ID: {submission_id}")
        else:
            print(f"✗ Code submission failed: {response.text}")
            return
    except Exception as e:
        print(f"✗ Code submission test failed: {e}")
        return

    # Test getting submissions
    print("\n4. Testing getting submissions...")
    try:
        response = requests.get(f"{BASE_URL}/api/reviews/submissions", headers=headers)
        if response.status_code == 200:
            submissions = response.json().get('submissions', [])
            print(f"✓ Retrieved {len(submissions)} submissions")
        else:
            print(f"✗ Getting submissions failed: {response.text}")
            return
    except Exception as e:
        print(f"✗ Getting submissions test failed: {e}")
        return

    # Test performing review
    print(f"\n5. Testing review for submission {submission_id}...")
    try:
        response = requests.post(f"{BASE_URL}/api/reviews/review/{submission_id}", headers=headers)
        if response.status_code in [200, 201]:
            print(f"✓ Review completed for submission {submission_id}")
        elif response.status_code == 400 and "AI service not configured" in response.text:
            print(f"⚠ Review skipped (no API key): {response.json()['message']}")
        else:
            print(f"✗ Review failed: {response.text}")
            return
    except Exception as e:
        print(f"✗ Review test failed: {e}")
        return

    print("\n🎉 All tests passed! The backend is working correctly.")
    print("\nBackend server is running on http://localhost:5000")
    print("Frontend server should be running on http://localhost:3000")
    print("\nDefault admin credentials:")
    print("  Email: admin@code-reviewer.com")
    print("  Password: admin123")

if __name__ == "__main__":
    test_full_flow()