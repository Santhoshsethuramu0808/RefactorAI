#!/usr/bin/env python3
"""Recreate the database with the correct schema"""
from app import app, db

with app.app_context():
    # Drop all tables
    db.drop_all()
    print("✓ Dropped all existing tables")
    
    # Create all tables with current schema
    db.create_all()
    print("✓ Created all tables with updated schema")
    
    print("\nDatabase recreated successfully!")
