import requests
import json

BASE_URL = "http://127.0.0.1:5000/api/auth"

# Test registration
print("=" * 50)
print("Testing Registration")
print("=" * 50)
register_data = {
    "email": "test@example.com",
    "password": "testpassword123",
    "first_name": "Test",
    "last_name": "User"
}

try:
    response = requests.post(f"{BASE_URL}/register", json=register_data)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
except Exception as e:
    print(f"Error: {e}")
    print(f"Response text: {response.text if 'response' in locals() else 'No response'}")

print("\n" + "=" * 50)
print("Testing Login")
print("=" * 50)
login_data = {
    "email": "test@example.com",
    "password": "testpassword123"
}

try:
    response = requests.post(f"{BASE_URL}/login", json=login_data)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
except Exception as e:
    print(f"Error: {e}")
    print(f"Response text: {response.text if 'response' in locals() else 'No response'}")
