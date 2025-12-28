#!/usr/bin/env python3
"""
Test script to verify the ticket system endpoints are working
"""
import requests
import json

# Base URL for the API
BASE_URL = "http://localhost:5000/api"

def test_endpoints():
    print("Testing Ticket System Endpoints...")
    print("="*50)
    
    # Test 1: Check if tickets endpoint exists
    try:
        response = requests.get(f"{BASE_URL}/tickets")
        print(f"GET /tickets: {response.status_code} - {response.reason}")
    except requests.exceptions.RequestException as e:
        print(f"GET /tickets: Error - {e}")
    
    # Test 2: Check if tickets/submit endpoint exists (should fail without auth)
    try:
        response = requests.post(f"{BASE_URL}/tickets/submit", json={})
        print(f"POST /tickets/submit: {response.status_code} - {response.reason}")
    except requests.exceptions.RequestException as e:
        print(f"POST /tickets/submit: Error - {e}")
    
    # Test 3: Check if tickets/my-tickets endpoint exists (should fail without auth)
    try:
        response = requests.get(f"{BASE_URL}/tickets/my-tickets")
        print(f"GET /tickets/my-tickets: {response.status_code} - {response.reason}")
    except requests.exceptions.RequestException as e:
        print(f"GET /tickets/my-tickets: Error - {e}")
    
    # Test 4: Check if admin tickets endpoint exists (should fail without auth)
    try:
        response = requests.get(f"{BASE_URL}/tickets/admin/tickets")
        print(f"GET /tickets/admin/tickets: {response.status_code} - {response.reason}")
    except requests.exceptions.RequestException as e:
        print(f"GET /tickets/admin/tickets: Error - {e}")
    
    print("\nNote: 401/405 errors are expected without proper authentication")
    print("The important thing is that the endpoints exist and return proper HTTP codes")

if __name__ == "__main__":
    test_endpoints()