#!/usr/bin/env python3
"""
Test script to verify the ticket system with a proper authentication flow
"""
import requests
import json

# Base URL for the API
BASE_URL = "http://localhost:5000/api"

def test_ticket_system():
    print("Testing Ticket System with Authentication...")
    print("="*60)
    
    # First, let's try to register a test user
    print("1. Testing user registration/login...")
    try:
        # Try to login with default admin credentials
        login_data = {
            "email": "admin@example.com",
            "password": "password123"
        }
        response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
        if response.status_code == 200:
            auth_data = response.json()
            token = auth_data.get('access_token')
            print(f"   ✓ Admin login successful")
            headers = {"Authorization": f"Bearer {token}"}
        else:
            print(f"   ⚠ Admin login failed: {response.status_code}")
            print(f"   Response: {response.text}")
            # If admin login fails, let's try to register a new user
            register_data = {
                "email": "test@example.com",
                "password": "password123",
                "first_name": "Test",
                "last_name": "User"
            }
            reg_response = requests.post(f"{BASE_URL}/auth/register", json=register_data)
            if reg_response.status_code == 201:
                print("   ✓ Test user registered")
                # Now try to login
                response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
                if response.status_code == 200:
                    auth_data = response.json()
                    token = auth_data.get('access_token')
                    headers = {"Authorization": f"Bearer {token}"}
                    print("   ✓ Test user login successful")
                else:
                    print("   ✗ Login failed")
                    return
            else:
                print("   ✗ Registration failed")
                return
    except Exception as e:
        print(f"   ✗ Login/registration error: {e}")
        return
    
    print("\n2. Testing ticket submission...")
    try:
        # Test ticket submission
        ticket_data = {
            "title": "Test Ticket",
            "category": "bug",
            "description": "This is a test ticket to verify the system is working",
            "priority": "medium"
        }
        response = requests.post(f"{BASE_URL}/tickets/submit", json=ticket_data, headers=headers)
        print(f"   POST /tickets/submit: {response.status_code}")
        if response.status_code == 201:
            print("   ✓ Ticket submitted successfully")
            ticket_response = response.json()
            ticket_id = ticket_response.get('ticket_id')
            print(f"   Ticket ID: {ticket_id}")
        else:
            print(f"   ✗ Ticket submission failed: {response.text}")
    except Exception as e:
        print(f"   ✗ Ticket submission error: {e}")
    
    print("\n3. Testing user's tickets retrieval...")
    try:
        # Test getting user's tickets
        response = requests.get(f"{BASE_URL}/tickets/my-tickets", headers=headers)
        print(f"   GET /tickets/my-tickets: {response.status_code}")
        if response.status_code == 200:
            tickets_data = response.json()
            print(f"   ✓ Retrieved {len(tickets_data.get('tickets', []))} tickets")
        else:
            print(f"   ✗ Ticket retrieval failed: {response.text}")
    except Exception as e:
        print(f"   ✗ Ticket retrieval error: {e}")
    
    print("\n4. Testing admin tickets retrieval...")
    try:
        # Test getting all tickets (admin only)
        response = requests.get(f"{BASE_URL}/tickets/admin/tickets", headers=headers)
        print(f"   GET /tickets/admin/tickets: {response.status_code}")
        if response.status_code in [200, 403]:  # 403 is expected if not admin
            if response.status_code == 200:
                tickets_data = response.json()
                print(f"   ✓ Admin ticket retrieval attempted (status: {response.status_code})")
            else:
                print(f"   ✓ Admin access properly restricted (status: {response.status_code})")
        else:
            print(f"   ✗ Admin ticket retrieval unexpected response: {response.status_code}")
    except Exception as e:
        print(f"   ✗ Admin ticket retrieval error: {e}")
    
    print("\n5. Testing ticket update (if admin)...")
    try:
        # Test updating a ticket (admin only)
        if ticket_id:
            update_data = {"status": "in_progress"}
            response = requests.put(f"{BASE_URL}/tickets/admin/ticket/{ticket_id}/update", 
                                  json=update_data, headers=headers)
            print(f"   PUT /tickets/admin/ticket/{ticket_id}/update: {response.status_code}")
            if response.status_code in [200, 403, 404]:  # 403 if not admin, 404 if not found
                print(f"   ✓ Ticket update attempted appropriately (status: {response.status_code})")
            else:
                print(f"   ✗ Ticket update unexpected response: {response.status_code}")
    except Exception as e:
        print(f"   ✗ Ticket update error: {e}")
    
    print("\n" + "="*60)
    print("Ticket system testing completed!")

if __name__ == "__main__":
    test_ticket_system()