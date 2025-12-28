"""
Utility functions for MongoDB connection and operations
"""
from pymongo import MongoClient
from datetime import datetime
import os
from bson import ObjectId
from werkzeug.security import generate_password_hash, check_password_hash
import json

# MongoDB connection setup
MONGODB_URI = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/')
DB_NAME = os.getenv('MONGODB_DB_NAME', 'ai_code_reviewer')

client = MongoClient(MONGODB_URI)
db = client[DB_NAME]

# Collections
users_collection = db.users
admins_collection = db.admins  # New admins collection
projects_collection = db.projects
code_submissions_collection = db.code_submissions
reviews_collection = db.reviews
teams_collection = db.teams
team_members_collection = db.team_members
team_projects_collection = db.team_projects
github_repos_collection = db.github_repos
github_integrations_collection = db.github_integrations
code_reviews_collection = db.code_reviews
logs_collection = db.logs
tickets_collection = db.tickets  # New tickets collection
notifications_collection = db.notifications  # New notifications collection

def get_user_by_email(email, user_type='user'):
    """Find a user by email - user_type can be 'user' or 'admin'"""
    collection = admins_collection if user_type == 'admin' else users_collection
    user_doc = collection.find_one({'email': email})
    if user_doc:
        return UserDocument(user_doc)
    return None

def get_user_by_id(user_id, user_type='both'):
    """Find a user by ID - user_type can be 'user', 'admin', or 'both'"""
    if user_type == 'both':
        # Try users collection first
        if isinstance(user_id, str):
            user_doc = users_collection.find_one({'_id': ObjectId(user_id)})
        else:
            user_doc = users_collection.find_one({'_id': user_id})
        if user_doc:
            return UserDocument(user_doc)

        # If not found in users, try admins collection
        if isinstance(user_id, str):
            user_doc = admins_collection.find_one({'_id': ObjectId(user_id)})
        else:
            user_doc = admins_collection.find_one({'_id': user_id})
        if user_doc:
            return UserDocument(user_doc)

        return None
    else:
        # Specific collection search
        collection = admins_collection if user_type == 'admin' else users_collection
        if isinstance(user_id, str):
            user_doc = collection.find_one({'_id': ObjectId(user_id)})
        else:
            user_doc = collection.find_one({'_id': user_id})
        if user_doc:
            return UserDocument(user_doc)
        return None

def create_user(user_data):
    """Create a new user document - stores in appropriate collection based on role"""
    # Determine which collection to use based on role
    collection = admins_collection if user_data.get('role') == 'admin' else users_collection

    # Hash the password before storing
    if 'password' in user_data:
        user_data['password_hash'] = generate_password_hash(user_data['password'])
        del user_data['password']

    # Set creation timestamp
    user_data['created_at'] = datetime.utcnow()

    # Insert the new user and return it
    inserted_id = collection.insert_one(user_data).inserted_id
    user_doc = collection.find_one({'_id': inserted_id})
    return UserDocument(user_doc)

def get_users(filter_query=None, pagination=None, user_type='both'):
    """Get users with optional filtering and pagination - user_type can be 'user', 'admin', or 'both'"""
    if filter_query is None:
        filter_query = {}

    if user_type == 'both':
        # Get users from both collections
        users_list = []

        # Get users from users collection
        users_cursor = users_collection.find(filter_query)
        if pagination:
            page, per_page = pagination
            users_cursor = users_cursor.skip((page - 1) * per_page).limit(per_page)

        for doc in users_cursor:
            users_list.append(UserDocument(doc))

        # Get users from admins collection
        admins_cursor = admins_collection.find(filter_query)
        if pagination:
            # For admins, we need to adjust pagination if we want to combine results
            # For now, we'll just get all admins and combine
            page, per_page = pagination
            admins_cursor = admins_cursor.skip((page - 1) * per_page).limit(per_page)

        for doc in admins_cursor:
            users_list.append(UserDocument(doc))

        return users_list
    else:
        # Specific collection search
        collection = admins_collection if user_type == 'admin' else users_collection
        cursor = collection.find(filter_query)

        if pagination:
            page, per_page = pagination
            cursor = cursor.skip((page - 1) * per_page).limit(per_page)

        users = []
        for doc in cursor:
            users.append(UserDocument(doc))
        return users

def update_user(user_id, update_data, user_type='user'):
    """Update a user document - user_type can be 'user' or 'admin'"""
    collection = admins_collection if user_type == 'admin' else users_collection
    if isinstance(user_id, str):
        result = collection.update_one({'_id': ObjectId(user_id)}, {'$set': update_data})
    else:
        result = collection.update_one({'_id': user_id}, {'$set': update_data})

    return result.modified_count > 0

def delete_user(user_id, user_type='user'):
    """Delete a user document - user_type can be 'user' or 'admin'"""
    collection = admins_collection if user_type == 'admin' else users_collection
    if isinstance(user_id, str):
        result = collection.delete_one({'_id': ObjectId(user_id)})
    else:
        result = collection.delete_one({'_id': user_id})

    return result.deleted_count > 0


class UserDocument:
    """Wrapper class for user documents from MongoDB"""
    
    def __init__(self, user_doc):
        self.id = str(user_doc['_id'])
        self.email = user_doc.get('email', '')
        self.password_hash = user_doc.get('password_hash', '')
        self.first_name = user_doc.get('first_name', '')
        self.last_name = user_doc.get('last_name', '')
        self.role = user_doc.get('role', 'user')
        self.is_active = user_doc.get('is_active', True)
        self.created_at = user_doc.get('created_at', datetime.utcnow())
        self.last_login_at = user_doc.get('last_login_at', None)
        
        # Preferences and stats
        self.theme = user_doc.get('theme', 'light')
        self.language_preference = user_doc.get('language_preference', 'en')
        self.total_reviews = user_doc.get('total_reviews', 0)
        self.languages_used = user_doc.get('languages_used', [])
        self.improvement_trends = user_doc.get('improvement_trends', {})
        
        # Store the raw document
        self.doc = user_doc
    
    def check_password(self, password):
        """Check if the provided password matches the stored hash"""
        return check_password_hash(self.password_hash, password)
    
    def to_dict(self):
        """Convert the user document to a dictionary"""
        return {
            'id': self.id,
            'email': self.email,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'role': self.role,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if hasattr(self.created_at, 'isoformat') else str(self.created_at),
            'last_login_at': self.last_login_at.isoformat() if self.last_login_at and hasattr(self.last_login_at, 'isoformat') else None,
            'theme': self.theme,
            'language_preference': self.language_preference,
            'total_reviews': self.total_reviews,
            'languages_used': self.languages_used,
            'improvement_trends': self.improvement_trends
        }
    
    def update_last_login(self):
        """Update the last login timestamp"""
        update_data = {'last_login_at': datetime.utcnow()}
        update_user(self.id, update_data)
        self.last_login_at = update_data['last_login_at']