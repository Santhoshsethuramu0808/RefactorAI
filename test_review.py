#!/usr/bin/env python3
"""
Test script to verify the code review functionality
"""
import requests
import json
import time

BASE_URL = "http://localhost:5000"

def test_code_review():
    print("Testing code review functionality...")

    # First, try to login as the admin user created during init
    print("\n1. Logging in as admin user...")
    login_data = {
        "email": "admin@code-reviewer.com",
        "password": "admin123"
    }
    try:
        response = requests.post(f"{BASE_URL}/api/auth/login", json=login_data)
        print(f"Login response: {response.status_code}")
        if response.status_code == 200:
            token = response.json().get('token')
            print("Login successful!")
            print(f"Token received: {token[:20]}..." if token else "No token received")
        else:
            print(f"Login failed: {response.text}")
            return
    except Exception as e:
        print(f"Login test failed: {e}")
        return

    # Define headers for authenticated requests
    headers = {"Authorization": f"Bearer {token}"}

    # Test submitting code for review
    print("\n2. Submitting code for review...")
    try:
        code_data = {
            'title': 'Test Code Review',
            'code': '''def hello_world():
    name = input("Enter your name: ")
    print("Hello, " + name + "!")
    return name

# This function has some issues:
# 1. No input validation
# 2. Potential security issue with string concatenation
# 3. No error handling
''',
            'language': 'python',
            'review_type': 'security'
        }
        
        response = requests.post(f"{BASE_URL}/api/reviews/submit", 
                                data=code_data,
                                headers=headers)
        print(f"Code submission response: {response.status_code}")
        if response.status_code == 201:
            submission_data = response.json()
            submission_id = submission_data['submission']['id']
            print(f"Code submitted successfully! Submission ID: {submission_id}")
        else:
            print(f"Code submission failed: {response.text}")
            return
    except Exception as e:
        print(f"Code submission test failed: {e}")
        return

    # Wait a moment for the submission to be fully processed
    time.sleep(2)

    # Test performing the review
    print(f"\n3. Performing review for submission {submission_id}...")
    try:
        response = requests.post(f"{BASE_URL}/api/reviews/review/{submission_id}", 
                                headers=headers)
        print(f"Review request response: {response.status_code}")
        if response.status_code == 201 or response.status_code == 200:
            review_data = response.json()
            print("Review completed successfully!")
            print(f"Review data keys: {list(review_data['review'].keys())}")
            
            # Show some of the review results
            ai_suggestions = review_data['review']['ai_suggestions']
            if ai_suggestions:
                print(f"Found {len(ai_suggestions)} AI suggestions")
                for i, suggestion in enumerate(ai_suggestions[:2]):  # Show first 2 suggestions
                    print(f"  - Suggestion {i+1}: {suggestion['description'][:100]}...")
            else:
                print("No AI suggestions provided")
                
        else:
            print(f"Review request failed: {response.text}")
            return
    except Exception as e:
        print(f"Review request test failed: {e}")
        return

    print("\nTest completed successfully!")

if __name__ == "__main__":
    test_code_review()