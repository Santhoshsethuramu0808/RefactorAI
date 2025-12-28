#!/usr/bin/env python3
"""
Test script to verify the API endpoints are working correctly
"""
import requests
import json

BASE_URL = "http://localhost:5000"

def test_api():
    print("Testing API endpoints...")
    
    # Test registration
    print("\n1. Testing registration...")
    try:
        register_data = {
            "email": "test@example.com",
            "password": "testpassword123",
            "first_name": "Test",
            "last_name": "User"
        }
        response = requests.post(f"{BASE_URL}/api/auth/register", json=register_data)
        print(f"Registration response: {response.status_code}")
        print(f"Registration data: {response.json()}")
    except Exception as e:
        print(f"Registration test failed: {e}")
        
    # Test login
    print("\n2. Testing login...")
    try:
        login_data = {
            "email": "admin@code-reviewer.com",  # Default admin user from init_db.py
            "password": "admin123"
        }
        response = requests.post(f"{BASE_URL}/api/auth/login", json=login_data)
        print(f"Login response: {response.status_code}")
        if response.status_code == 200:
            token = response.json().get('token')
            print("Login successful!")
            print(f"Token received: {token[:20]}..." if token else "No token received")
            
            # Test profile endpoint with auth
            print("\n3. Testing profile endpoint...")
            headers = {"Authorization": f"Bearer {token}"}
            response = requests.get(f"{BASE_URL}/api/auth/profile", headers=headers)
            print(f"Profile response: {response.status_code}")
            if response.status_code == 200:
                print("Profile data retrieved successfully")
            else:
                print(f"Profile request failed: {response.text}")
        else:
            print(f"Login failed: {response.text}")
    except Exception as e:
        print(f"Login test failed: {e}")

if __name__ == "__main__":
    test_api()