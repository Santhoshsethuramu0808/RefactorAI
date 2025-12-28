import requests
import json

BASE_URL = "http://127.0.0.1:5000/api/auth"

# Test 1: Valid registration
print("=" * 60)
print("Test 1: Valid Registration")
print("=" * 60)
register_data = {
    "email": "newuser@example.com",
    "password": "password123",
    "first_name": "John",
    "last_name": "Doe"
}
print(f"Request data: {json.dumps(register_data, indent=2)}")

try:
    response = requests.post(f"{BASE_URL}/register", json=register_data)
    print(f"\nStatus Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
except Exception as e:
    print(f"Error: {e}")

# Test 2: Duplicate email (should fail with 400)
print("\n" + "=" * 60)
print("Test 2: Duplicate Email (Expected 400)")
print("=" * 60)
try:
    response = requests.post(f"{BASE_URL}/register", json=register_data)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
except Exception as e:
    print(f"Error: {e}")

# Test 3: Missing required field
print("\n" + "=" * 60)
print("Test 3: Missing Required Field (Expected 400)")
print("=" * 60)
incomplete_data = {
    "email": "incomplete@example.com",
    "password": "password123"
    # Missing first_name and last_name
}
print(f"Request data: {json.dumps(incomplete_data, indent=2)}")

try:
    response = requests.post(f"{BASE_URL}/register", json=incomplete_data)
    print(f"\nStatus Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
except Exception as e:
    print(f"Error: {e}")
