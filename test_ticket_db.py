#!/usr/bin/env python3
"""
Test script to verify the ticket collection is properly created in MongoDB
"""
import sys
import os

# Add the backend directory to the path so we can import the modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from utils.mongodb_utils import client, db, tickets_collection
from mongodb_models import Ticket
from bson import ObjectId
from datetime import datetime

def test_ticket_collection():
    print("Testing Ticket Collection Setup...")
    print("="*50)
    
    # Test 1: Check if the database connection is correct
    print(f"Database name: {db.name}")
    print(f"Expected database: ai_code_reviewer")
    print(f"Database connection correct: {db.name == 'ai_code_reviewer'}")
    
    # Test 2: Check if tickets collection exists in the list of collections
    collection_names = db.list_collection_names()
    print(f"Available collections: {collection_names}")
    print(f"Tickets collection exists: {'tickets' in collection_names}")
    
    # Test 3: Try to create a test ticket
    print("\nTesting ticket creation...")
    try:
        test_ticket_data = {
            'user_id': ObjectId(),  # Create a dummy user ID
            'title': 'Test Ticket',
            'category': 'bug',
            'description': 'This is a test ticket to verify the collection works',
            'priority': 'medium',
            'status': 'open',
            'attachments': [],
            'created_at': datetime.utcnow(),
            'updated_at': datetime.utcnow()
        }
        
        # Test using the Ticket model
        created_ticket = Ticket.create(test_ticket_data)
        print(f"✓ Ticket created successfully with ID: {created_ticket['_id']}")
        
        # Test retrieving the ticket
        retrieved_ticket = Ticket.find_by_id(created_ticket['_id'])
        print(f"✓ Ticket retrieved successfully: {retrieved_ticket['title']}")
        
        # Clean up - delete the test ticket
        result = db.tickets.delete_one({'_id': created_ticket['_id']})
        print(f"✓ Test ticket cleaned up: {result.deleted_count > 0}")
        
    except Exception as e:
        print(f"✗ Error during ticket test: {e}")
        import traceback
        traceback.print_exc()
    
    # Test 4: Check the Ticket model methods
    print("\nTesting Ticket model methods...")
    try:
        # Test find_by_user_id with a dummy user ID
        user_id = ObjectId()
        user_tickets = Ticket.find_by_user_id(user_id)
        print(f"✓ find_by_user_id works (found {len(user_tickets)} tickets for dummy user)")
        
        # Test find_all_tickets
        all_tickets = Ticket.find_all_tickets()
        print(f"✓ find_all_tickets works (found {len(all_tickets)} tickets)")
        
        print("✓ All Ticket model methods work correctly")
        
    except Exception as e:
        print(f"✗ Error testing Ticket model methods: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "="*50)
    print("Ticket collection verification completed!")

if __name__ == "__main__":
    test_ticket_collection()