#!/usr/bin/env python3
"""
Enhanced test script to debug the code review functionality
"""
import requests
import json
import time

BASE_URL = "http://localhost:5000"

def debug_code_review():
    print("Debugging code review functionality...")

    # Login as the admin user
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
        else:
            print(f"Login failed: {response.text}")
            return
    except Exception as e:
        print(f"Login test failed: {e}")
        return

    headers = {"Authorization": f"Bearer {token}"}

    # Submit code with more obvious issues for better AI response
    print("\n2. Submitting code with clear issues...")
    code_data = {
        'title': 'Test Security Issues',
        'code': '''import os

def insecure_function(user_input):
    # This is a command injection vulnerability
    command = "ls " + user_input
    os.system(command)
    
def sql_injection_example(user_id):
    # This is a SQL injection vulnerability
    query = "SELECT * FROM users WHERE id = " + user_id
    # execute query here
    
def weak_crypto():
    # This uses a weak hash for passwords
    import hashlib
    password = "user_password"
    hash = hashlib.md5(password.encode()).hexdigest()
    
if __name__ == "__main__":
    user_input = input("Enter directory: ")
    insecure_function(user_input)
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

    # Wait for the submission to be processed
    time.sleep(1)

    # Perform the review
    print(f"\n3. Performing detailed review for submission {submission_id}...")
    try:
        response = requests.post(f"{BASE_URL}/api/reviews/review/{submission_id}", 
                                headers=headers)
        print(f"Review request response: {response.status_code}")
        print(f"Response headers: {dict(response.headers)}")
        
        try:
            response_data = response.json()
            print("Full response data:")
            print(json.dumps(response_data, indent=2))
        except:
            print(f"Response text (not JSON): {response.text}")
            
        # Check if it's a fallback response
        if response.status_code in [200, 201]:
            review_data = response_data.get('review', {})
            if 'ai_suggestions' in review_data:
                suggestions = review_data['ai_suggestions']
                if len(suggestions) == 1 and suggestions[0]['description'] == 'Code submitted for review':
                    print("\n⚠️  WARNING: Received fallback response instead of AI analysis!")
                    print("This might indicate an issue with GROQ API communication or response parsing.")
                else:
                    print(f"\n✅ SUCCESS: Received proper AI analysis with {len(suggestions)} suggestions!")
                    for i, suggestion in enumerate(suggestions, 1):
                        print(f"  {i}. [{suggestion['severity']}] {suggestion['type']}: {suggestion['description'][:100]}...")
            else:
                print("No review data found in response")
                
    except Exception as e:
        print(f"Review request test failed with exception: {e}")

if __name__ == "__main__":
    debug_code_review()