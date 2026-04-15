"""
MongoDB Models for the AI Code Reviewer Application
This file contains MongoDB-based models to replace the traditional SQLAlchemy models
for persistent storage of user and admin data.
"""
from utils.mongodb_utils import (
    get_users_collection, get_projects_collection, get_code_submissions_collection,
    get_reviews_collection, get_teams_collection, get_team_members_collection,
    get_team_projects_collection, get_github_repos_collection,
    get_github_integrations_collection, get_code_reviews_collection, get_logs_collection,
    get_tickets_collection, get_notifications_collection, UserDocument, get_db
)
from bson import ObjectId
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
import json
from utils.timezone_utils import get_current_ist_time


class User:
    """MongoDB-based User model"""

    @staticmethod
    def find_by_email(email):
        """Find a user by email - searches both user and admin collections"""
        from utils.mongodb_utils import get_user_by_email
        # First try to find in users collection, then in admins collection
        user_doc = get_user_by_email(email, 'user')
        if user_doc:
            return user_doc
        return get_user_by_email(email, 'admin')

    @staticmethod
    def find_by_id(user_id):
        """Find a user by ID - searches both user and admin collections"""
        from utils.mongodb_utils import get_user_by_id
        # First try to find in users collection, then in admins collection
        user_doc = get_user_by_id(user_id, 'user')
        if user_doc:
            return user_doc
        return get_user_by_id(user_id, 'admin')

    @staticmethod
    def create(data):
        """Create a new user in appropriate collection based on role"""
        from utils.mongodb_utils import create_user
        return create_user(data)
    
    @staticmethod
    def get_all(filter_query=None, pagination=None):
        """Get all users with optional filtering and pagination"""
        from utils.mongodb_utils import get_users
        return get_users(filter_query, pagination)
    
    @staticmethod
    def update(user_id, data):
        """Update a user"""
        from utils.mongodb_utils import update_user
        return update_user(user_id, data)
    
    @staticmethod
    def delete(user_id):
        """Delete a user"""
        from utils.mongodb_utils import delete_user
        return delete_user(user_id)
        
    def set_password(self, password):
        """Hash and set the user's password"""
        self.password_hash = generate_password_hash(password)
    
    @staticmethod
    def check_password_hash(hashed_password, password):
        """Check if the provided password matches the hash"""
        return check_password_hash(hashed_password, password)


class Project:
    """MongoDB-based Project model"""
    
    @staticmethod
    def find_by_id(project_id):
        """Find a project by ID"""
        if isinstance(project_id, str):
            project_doc = get_projects_collection().find_one({'_id': ObjectId(project_id)})
        else:
            project_doc = get_projects_collection().find_one({'_id': project_id})
        return project_doc
    
    @staticmethod
    def find_by_user_id(user_id):
        """Find projects by user ID"""
        if isinstance(user_id, str):
            cursor = get_projects_collection().find({'user_id': ObjectId(user_id)})
        else:
            cursor = get_projects_collection().find({'user_id': user_id})
        return list(cursor)
    
    @staticmethod
    def create(data):
        """Create a new project"""
        # Handle user_id conversion if it's a string
        if 'user_id' in data and isinstance(data['user_id'], str):
            data['user_id'] = ObjectId(data['user_id'])

        data['created_at'] = get_current_ist_time()
        data['updated_at'] = get_current_ist_time()

        inserted_id = get_projects_collection().insert_one(data).inserted_id
        return get_projects_collection().find_one({'_id': inserted_id})
    
    @staticmethod
    def update(project_id, data):
        """Update a project"""
        if isinstance(project_id, str):
            result = get_projects_collection().update_one(
                {'_id': ObjectId(project_id)},
                {'$set': data}
            )
        else:
            result = get_projects_collection().update_one(
                {'_id': project_id},
                {'$set': data}
            )
        return result.modified_count > 0
    
    @staticmethod
    def delete(project_id):
        """Delete a project"""
        if isinstance(project_id, str):
            result = get_projects_collection().delete_one({'_id': ObjectId(project_id)})
        else:
            result = get_projects_collection().delete_one({'_id': project_id})
        return result.deleted_count > 0
        
    @staticmethod
    def to_dict(project_doc):
        """Convert a project document to dictionary"""
        return {
            'id': str(project_doc['_id']),
            'user_id': str(project_doc['user_id']),
            'name': project_doc['name'],
            'description': project_doc.get('description'),
            'is_active': project_doc.get('is_active', True),
            'created_at': project_doc['created_at'].strftime("%d %b %Y, %I:%M %p IST") if hasattr(project_doc['created_at'], 'strftime') else str(project_doc['created_at']),
            'updated_at': project_doc['updated_at'].strftime("%d %b %Y, %I:%M %p IST") if hasattr(project_doc['updated_at'], 'strftime') else str(project_doc['updated_at'])
        }


class CodeSubmission:
    """MongoDB-based Code Submission model"""
    
    @staticmethod
    def find_by_id(submission_id):
        """Find a code submission by ID"""
        if isinstance(submission_id, str):
            submission_doc = get_code_submissions_collection().find_one({'_id': ObjectId(submission_id)})
        else:
            submission_doc = get_code_submissions_collection().find_one({'_id': submission_id})
        return submission_doc
    
    @staticmethod
    def find_by_user_id(user_id):
        """Find code submissions by user ID"""
        if isinstance(user_id, str):
            cursor = get_code_submissions_collection().find({'user_id': ObjectId(user_id)})
        else:
            cursor = get_code_submissions_collection().find({'user_id': user_id})
        return list(cursor)
    
    @staticmethod
    def create(data):
        """Create a new code submission"""
        # Handle user_id and project_id conversions if they're strings
        if 'user_id' in data and isinstance(data['user_id'], str):
            data['user_id'] = ObjectId(data['user_id'])
        if 'project_id' in data and data['project_id'] and isinstance(data['project_id'], str):
            data['project_id'] = ObjectId(data['project_id'])

        data['created_at'] = get_current_ist_time()
        data['updated_at'] = get_current_ist_time()

        inserted_id = get_code_submissions_collection().insert_one(data).inserted_id
        return get_code_submissions_collection().find_one({'_id': inserted_id})
    
    @staticmethod
    def to_dict(submission_doc):
        """Convert a code submission document to dictionary"""
        return {
            'id': str(submission_doc['_id']),
            'user_id': str(submission_doc['user_id']),
            'project_id': str(submission_doc['project_id']) if submission_doc.get('project_id') else None,
            'title': submission_doc['title'],
            'code': submission_doc['code'],
            'language': submission_doc['language'],
            'review_type': submission_doc['review_type'],
            'file_name': submission_doc.get('file_name'),
            'file_path': submission_doc.get('file_path'),
            'version': submission_doc.get('version', 1),
            'parent_submission_id': submission_doc.get('parent_submission_id'),
            'is_draft': submission_doc.get('is_draft', False),
            'created_at': submission_doc['created_at'].strftime("%d %b %Y, %I:%M %p IST") if hasattr(submission_doc['created_at'], 'strftime') else str(submission_doc['created_at']),
            'updated_at': submission_doc['updated_at'].strftime("%d %b %Y, %I:%M %p IST") if hasattr(submission_doc['updated_at'], 'strftime') else str(submission_doc['updated_at'])
        }


class Review:
    """MongoDB-based Review model"""
    
    @staticmethod
    def find_by_id(review_id):
        """Find a review by ID"""
        # Get the actual collection by calling the function
        from utils.mongodb_utils import get_reviews_collection
        reviews_coll = get_reviews_collection()

        if isinstance(review_id, str):
            review_doc = reviews_coll.find_one({'_id': ObjectId(review_id)})
        else:
            review_doc = reviews_coll.find_one({'_id': review_id})
        return review_doc

    @staticmethod
    def find_by_submission_id(submission_id):
        """Find reviews by submission ID"""
        # Get the actual collection by calling the function
        from utils.mongodb_utils import get_reviews_collection
        reviews_coll = get_reviews_collection()

        if isinstance(submission_id, str):
            cursor = reviews_coll.find({'submission_id': ObjectId(submission_id)})
        else:
            cursor = reviews_coll.find({'submission_id': submission_id})
        return list(cursor)

    @staticmethod
    def create(data):
        """Create a new review"""
        # Handle submission_id and user_id conversions if they're strings
        if 'submission_id' in data and isinstance(data['submission_id'], str):
            data['submission_id'] = ObjectId(data['submission_id'])
        if 'user_id' in data and isinstance(data['user_id'], str):
            data['user_id'] = ObjectId(data['user_id'])

        data['created_at'] = datetime.utcnow()

        # Convert JSON strings to objects if needed
        for field in ['ai_suggestions', 'scorecard', 'test_cases', 'plagiarism_check', 'predictive_analytics']:
            if field in data and isinstance(data[field], str):
                try:
                    data[field] = json.loads(data[field])
                except (json.JSONDecodeError, TypeError):
                    data[field] = []

        # Get the actual collection by calling the function
        from utils.mongodb_utils import get_reviews_collection
        reviews_coll = get_reviews_collection()

        inserted_id = reviews_coll.insert_one(data).inserted_id
        return reviews_coll.find_one({'_id': inserted_id})
    
    @staticmethod
    def to_dict(review_doc):
        """Convert a review document to dictionary"""
        ai_suggestions = review_doc.get('ai_suggestions', [])
        if isinstance(ai_suggestions, str):
            try:
                ai_suggestions = json.loads(ai_suggestions)
            except (json.JSONDecodeError, TypeError):
                ai_suggestions = []
        
        scorecard = review_doc.get('scorecard', {})
        if isinstance(scorecard, str):
            try:
                scorecard = json.loads(scorecard)
            except (json.JSONDecodeError, TypeError):
                scorecard = {}
        
        test_cases = review_doc.get('test_cases', [])
        if isinstance(test_cases, str):
            try:
                test_cases = json.loads(test_cases)
            except (json.JSONDecodeError, TypeError):
                test_cases = []
        
        plagiarism_check = review_doc.get('plagiarism_check', {})
        if isinstance(plagiarism_check, str):
            try:
                plagiarism_check = json.loads(plagiarism_check)
            except (json.JSONDecodeError, TypeError):
                plagiarism_check = {}
        
        predictive_analytics = review_doc.get('predictive_analytics', {})
        if isinstance(predictive_analytics, str):
            try:
                predictive_analytics = json.loads(predictive_analytics)
            except (json.JSONDecodeError, TypeError):
                predictive_analytics = {}
        
        return {
            'id': str(review_doc['_id']),
            'submission_id': str(review_doc['submission_id']),
            'user_id': str(review_doc['user_id']),
            'review_type': review_doc['review_type'],
            'ai_suggestions': ai_suggestions,
            'improved_code': review_doc.get('improved_code'),
            'scorecard': scorecard,
            'test_cases': test_cases,
            'plagiarism_check': plagiarism_check,
            'predictive_analytics': predictive_analytics,
            'created_at': review_doc['created_at'].strftime("%d %b %Y, %I:%M %p IST") if hasattr(review_doc['created_at'], 'strftime') else str(review_doc['created_at'])
        }


class Team:
    """MongoDB-based Team model"""
    
    @staticmethod
    def find_by_id(team_id):
        """Find a team by ID"""
        # Get the actual collection by calling the function
        from utils.mongodb_utils import get_teams_collection
        teams_coll = get_teams_collection()

        if isinstance(team_id, str):
            team_doc = teams_coll.find_one({'_id': ObjectId(team_id)})
        else:
            team_doc = teams_coll.find_one({'_id': team_id})
        return team_doc

    @staticmethod
    def find_by_creator(user_id):
        """Find teams by creator ID"""
        # Get the actual collection by calling the function
        from utils.mongodb_utils import get_teams_collection
        teams_coll = get_teams_collection()

        if isinstance(user_id, str):
            cursor = teams_coll.find({'created_by': ObjectId(user_id)})
        else:
            cursor = teams_coll.find({'created_by': user_id})
        return list(cursor)

    @staticmethod
    def create(data):
        """Create a new team"""
        # Handle created_by / owner_id conversion if they're strings
        if 'created_by' in data and isinstance(data['created_by'], str):
            data['created_by'] = ObjectId(data['created_by'])
        if 'owner_id' in data and isinstance(data['owner_id'], str):
            data['owner_id'] = ObjectId(data['owner_id'])

        data['created_at'] = get_current_ist_time()
        data['updated_at'] = get_current_ist_time()

        # Get the actual collection by calling the function
        from utils.mongodb_utils import get_teams_collection
        teams_coll = get_teams_collection()

        inserted_id = teams_coll.insert_one(data).inserted_id
        return teams_coll.find_one({'_id': inserted_id})
    
    @staticmethod
    def to_dict(team_doc):
        """Convert a team document to dictionary"""
        return {
            'id': str(team_doc['_id']),
            'name': team_doc['name'],
            'description': team_doc.get('description'),
            'created_by': str(team_doc['created_by']),
            'is_active': team_doc.get('is_active', True),
            'created_at': team_doc['created_at'].strftime("%d %b %Y, %I:%M %p IST") if hasattr(team_doc['created_at'], 'strftime') else str(team_doc['created_at']),
            'updated_at': team_doc['updated_at'].strftime("%d %b %Y, %I:%M %p IST") if hasattr(team_doc['updated_at'], 'strftime') else str(team_doc['updated_at'])
        }


class TeamMember:
    """MongoDB-based Team Member model"""
    
    @staticmethod
    def find_by_team_id(team_id):
        """Find team members by team ID"""
        # Get the actual collection by calling the function
        from utils.mongodb_utils import get_team_members_collection
        team_members_coll = get_team_members_collection()

        if isinstance(team_id, str):
            cursor = team_members_coll.find({'team_id': ObjectId(team_id)})
        else:
            cursor = team_members_coll.find({'team_id': team_id})
        return list(cursor)

    @staticmethod
    def find_by_user_id(user_id):
        """Find team memberships by user ID"""
        # Get the actual collection by calling the function
        from utils.mongodb_utils import get_team_members_collection
        team_members_coll = get_team_members_collection()

        if isinstance(user_id, str):
            cursor = team_members_coll.find({'user_id': ObjectId(user_id)})
        else:
            cursor = team_members_coll.find({'user_id': user_id})
        return list(cursor)

    @staticmethod
    def create(data):
        """Create a new team member"""
        # Handle team_id and user_id conversions if they're strings
        if 'team_id' in data and isinstance(data['team_id'], str):
            data['team_id'] = ObjectId(data['team_id'])
        if 'user_id' in data and isinstance(data['user_id'], str):
            data['user_id'] = ObjectId(data['user_id'])

        data['joined_at'] = get_current_ist_time()

        # Get the actual collection by calling the function
        from utils.mongodb_utils import get_team_members_collection
        team_members_coll = get_team_members_collection()

        inserted_id = team_members_coll.insert_one(data).inserted_id
        return team_members_coll.find_one({'_id': inserted_id})

    @staticmethod
    def delete(team_id, user_id):
        """Remove a team member"""
        # Get the actual collection by calling the function
        from utils.mongodb_utils import get_team_members_collection
        team_members_coll = get_team_members_collection()

        if isinstance(team_id, str):
            team_id = ObjectId(team_id)
        if isinstance(user_id, str):
            user_id = ObjectId(user_id)

        result = team_members_coll.delete_one({
            'team_id': team_id,
            'user_id': user_id
        })
        return result.deleted_count > 0
    
    @staticmethod
    def to_dict(member_doc):
        """Convert a team member document to dictionary"""
        return {
            'id': str(member_doc['_id']),
            'team_id': str(member_doc['team_id']),
            'user_id': str(member_doc['user_id']),
            'role': member_doc.get('role', 'member'),
            'is_active': member_doc.get('is_active', True),
            'joined_at': member_doc['joined_at'].strftime("%d %b %Y, %I:%M %p IST") if hasattr(member_doc['joined_at'], 'strftime') else str(member_doc['joined_at'])
        }


class CodeReview:
    """MongoDB-based Code Review model"""
    
    @staticmethod
    def find_by_id(review_id):
        """Find a code review by ID"""
        # Get the actual collection by calling the function
        from utils.mongodb_utils import get_code_reviews_collection
        code_reviews_coll = get_code_reviews_collection()

        if isinstance(review_id, str):
            review_doc = code_reviews_coll.find_one({'_id': ObjectId(review_id)})
        else:
            review_doc = code_reviews_coll.find_one({'_id': review_id})
        return review_doc

    @staticmethod
    def find_by_user_id(user_id):
        """Find code reviews by user ID"""
        # Get the actual collection by calling the function
        from utils.mongodb_utils import get_code_reviews_collection
        code_reviews_coll = get_code_reviews_collection()

        if isinstance(user_id, str):
            cursor = code_reviews_coll.find({'user_id': ObjectId(user_id)})
        else:
            cursor = code_reviews_coll.find({'user_id': user_id})
        return list(cursor)

    @staticmethod
    def create(data):
        """Create a new code review"""
        # Handle user_id and project_id conversions if they're strings
        if 'user_id' in data and isinstance(data['user_id'], str):
            data['user_id'] = ObjectId(data['user_id'])
        if 'project_id' in data and data['project_id'] and isinstance(data['project_id'], str):
            data['project_id'] = ObjectId(data['project_id'])

        data['created_at'] = get_current_ist_time()

        # Convert JSON strings to objects if needed
        for field in ['review_result', 'predictive_analytics']:
            if field in data and isinstance(data[field], str):
                try:
                    data[field] = json.loads(data[field])
                except (json.JSONDecodeError, TypeError):
                    data[field] = None

        # Get the actual collection by calling the function
        from utils.mongodb_utils import get_code_reviews_collection
        code_reviews_coll = get_code_reviews_collection()

        inserted_id = code_reviews_coll.insert_one(data).inserted_id
        return code_reviews_coll.find_one({'_id': inserted_id})

    @staticmethod
    def update_status(review_id, status, started_at=None, completed_at=None):
        """Update the status of a code review"""
        # Get the actual collection by calling the function
        from utils.mongodb_utils import get_code_reviews_collection
        code_reviews_coll = get_code_reviews_collection()

        update_data = {'status': status}
        if started_at:
            update_data['started_at'] = started_at
        if completed_at:
            update_data['completed_at'] = completed_at

        if isinstance(review_id, str):
            result = code_reviews_coll.update_one(
                {'_id': ObjectId(review_id)},
                {'$set': update_data}
            )
        else:
            result = code_reviews_coll.update_one(
                {'_id': review_id},
                {'$set': update_data}
            )
        return result.modified_count > 0

    @staticmethod
    def update_with_results(review_id, review_result, predictive_analytics):
        """Update a code review with results and predictive analytics"""
        # Get the actual collection by calling the function
        from utils.mongodb_utils import get_code_reviews_collection
        code_reviews_coll = get_code_reviews_collection()

        update_data = {
            'review_result': review_result,
            'predictive_analytics': predictive_analytics,
            'status': 'completed',
            'completed_at': get_current_ist_time()
        }

        if isinstance(review_id, str):
            result = code_reviews_coll.update_one(
                {'_id': ObjectId(review_id)},
                {'$set': update_data}
            )
        else:
            result = code_reviews_coll.update_one(
                {'_id': review_id},
                {'$set': update_data}
            )
        return result.modified_count > 0

    @staticmethod
    def to_dict(review_doc):
        """Convert a code review document to dictionary"""
        review_result = review_doc.get('review_result')
        if isinstance(review_result, str):
            try:
                review_result = json.loads(review_result)
            except (json.JSONDecodeError, TypeError):
                review_result = None
        
        predictive_analytics = review_doc.get('predictive_analytics')
        if isinstance(predictive_analytics, str):
            try:
                predictive_analytics = json.loads(predictive_analytics)
            except (json.JSONDecodeError, TypeError):
                predictive_analytics = None
        
        return {
            'id': str(review_doc['_id']),
            'user_id': str(review_doc['user_id']),
            'project_id': str(review_doc['project_id']) if review_doc.get('project_id') else None,
            'language': review_doc.get('language', 'python'),
            'review_type': review_doc.get('review_type', 'quick'),
            'filename': review_doc.get('filename', ''),
            'status': review_doc.get('status', 'submitted'),
            'review_result': review_result,
            'predictive_analytics': predictive_analytics,
            'created_at': review_doc['created_at'].strftime("%d %b %Y, %I:%M %p IST") if review_doc.get('created_at') and hasattr(review_doc['created_at'], 'strftime') else str(review_doc['created_at']) if review_doc.get('created_at') else None,
            'started_at': review_doc.get('started_at').strftime("%d %b %Y, %I:%M %p IST") if review_doc.get('started_at') and hasattr(review_doc['started_at'], 'strftime') else str(review_doc['started_at']) if review_doc.get('started_at') else None,
            'completed_at': review_doc.get('completed_at').strftime("%d %b %Y, %I:%M %p IST") if review_doc.get('completed_at') and hasattr(review_doc['completed_at'], 'strftime') else str(review_doc['completed_at']) if review_doc.get('completed_at') else None
        }


class Log:
    """MongoDB-based Log model"""

    @staticmethod
    def create(data):
        """Create a new log entry"""
        # Handle user_id conversion if it's a string
        if 'user_id' in data and data['user_id'] and isinstance(data['user_id'], str):
            data['user_id'] = ObjectId(data['user_id'])

        data['timestamp'] = get_current_ist_time()

        # Convert JSON strings to objects if needed
        if 'details' in data and isinstance(data['details'], str):
            try:
                data['details'] = json.loads(data['details'])
            except (json.JSONDecodeError, TypeError):
                data['details'] = {}

        # Get the actual collection by calling the function
        from utils.mongodb_utils import get_logs_collection
        logs_coll = get_logs_collection()

        inserted_id = logs_coll.insert_one(data).inserted_id
        return logs_coll.find_one({'_id': inserted_id})

    @staticmethod
    def to_dict(log_doc):
        """Convert a log document to dictionary"""
        details = log_doc.get('details', {})
        if isinstance(details, str):
            try:
                details = json.loads(details)
            except (json.JSONDecodeError, TypeError):
                details = {}

        return {
            'id': str(log_doc['_id']),
            'user_id': str(log_doc['user_id']) if log_doc.get('user_id') else None,
            'action': log_doc.get('action', ''),
            'details': details,
            'ip_address': log_doc.get('ip_address'),
            'user_agent': log_doc.get('user_agent'),
            'timestamp': log_doc['timestamp'].strftime("%d %b %Y, %I:%M %p IST") if log_doc.get('timestamp') and hasattr(log_doc['timestamp'], 'strftime') else str(log_doc['timestamp']) if log_doc.get('timestamp') else None
        }


class TeamProject:
    """MongoDB-based TeamProject model"""

    @staticmethod
    def create(data):
        """Create a new team project"""
        # Handle team_id and project_id conversions if they're strings
        if 'team_id' in data and isinstance(data['team_id'], str):
            data['team_id'] = ObjectId(data['team_id'])
        if 'project_id' in data and isinstance(data['project_id'], str):
            data['project_id'] = ObjectId(data['project_id'])

        data['created_at'] = get_current_ist_time()

        # Get the actual collection by calling the function
        from utils.mongodb_utils import get_team_projects_collection
        team_projects_coll = get_team_projects_collection()

        inserted_id = team_projects_coll.insert_one(data).inserted_id
        return team_projects_coll.find_one({'_id': inserted_id})

    @staticmethod
    def to_dict(team_project_doc):
        """Convert a team project document to dictionary"""
        return {
            'id': str(team_project_doc['_id']),
            'team_id': str(team_project_doc['team_id']),
            'project_id': str(team_project_doc['project_id']),
            'is_active': team_project_doc.get('is_active', True),
            'created_at': team_project_doc['created_at'].strftime("%d %b %Y, %I:%M %p IST") if hasattr(team_project_doc['created_at'], 'strftime') else str(team_project_doc['created_at'])
        }


class GitHubRepo:
    """MongoDB-based GitHubRepo model"""

    @staticmethod
    def create(data):
        """Create a new GitHub repo entry"""
        # Handle user_id and team_id conversions if they're strings
        if 'user_id' in data and isinstance(data['user_id'], str):
            data['user_id'] = ObjectId(data['user_id'])
        if 'team_id' in data and data['team_id'] and isinstance(data['team_id'], str):
            data['team_id'] = ObjectId(data['team_id'])

        data['created_at'] = get_current_ist_time()
        data['updated_at'] = get_current_ist_time()

        # Get the actual collection by calling the function
        from utils.mongodb_utils import get_github_repos_collection
        github_repos_coll = get_github_repos_collection()

        inserted_id = github_repos_coll.insert_one(data).inserted_id
        return github_repos_coll.find_one({'_id': inserted_id})

    @staticmethod
    def to_dict(repo_doc):
        """Convert a GitHub repo document to dictionary"""
        return {
            'id': str(repo_doc['_id']),
            'user_id': str(repo_doc['user_id']),
            'team_id': str(repo_doc['team_id']) if repo_doc.get('team_id') else None,
            'name': repo_doc['name'],
            'full_name': repo_doc['full_name'],
            'owner': repo_doc['owner'],
            'github_id': repo_doc['github_id'],
            'url': repo_doc.get('url'),
            'description': repo_doc.get('description'),
            'is_private': repo_doc.get('is_private', False),
            'is_active': repo_doc.get('is_active', True),
            'created_at': repo_doc['created_at'].strftime("%d %b %Y, %I:%M %p IST") if hasattr(repo_doc['created_at'], 'strftime') else str(repo_doc['created_at']),
            'updated_at': repo_doc['updated_at'].strftime("%d %b %Y, %I:%M %p IST") if hasattr(repo_doc['updated_at'], 'strftime') else str(repo_doc['updated_at'])
        }


class GitHubIntegration:
    """MongoDB-based GitHubIntegration model"""

    @staticmethod
    def create(data):
        """Create a new GitHub integration"""
        # Handle user_id conversion if it's a string
        if 'user_id' in data and isinstance(data['user_id'], str):
            data['user_id'] = ObjectId(data['user_id'])

        data['connected_at'] = get_current_ist_time()
        data['updated_at'] = get_current_ist_time()

        # Convert scopes to JSON if it's a list
        if 'scopes' in data and isinstance(data['scopes'], list):
            data['scopes'] = json.dumps(data['scopes'])

        # Get the actual collection by calling the function
        from utils.mongodb_utils import get_github_integrations_collection
        github_integrations_coll = get_github_integrations_collection()

        inserted_id = github_integrations_coll.insert_one(data).inserted_id
        return github_integrations_coll.find_one({'_id': inserted_id})

    @staticmethod
    def to_dict(integration_doc):
        """Convert a GitHub integration document to dictionary"""
        scopes = integration_doc.get('scopes', '[]')
        if isinstance(scopes, str):
            try:
                scopes = json.loads(scopes)
            except (json.JSONDecodeError, TypeError):
                scopes = []

        return {
            'id': str(integration_doc['_id']),
            'user_id': str(integration_doc['user_id']),
            'github_user_id': integration_doc.get('github_user_id'),
            'github_username': integration_doc.get('github_username'),
            'scopes': scopes,
            'is_active': integration_doc.get('is_active', True),
            'connected_at': integration_doc['connected_at'].strftime("%d %b %Y, %I:%M %p IST") if hasattr(integration_doc['connected_at'], 'strftime') else str(integration_doc['connected_at']),
            'updated_at': integration_doc['updated_at'].strftime("%d %b %Y, %I:%M %p IST") if hasattr(integration_doc['updated_at'], 'strftime') else str(integration_doc['updated_at']),
            'access_token': integration_doc.get('access_token')  # Be careful returning this
        }


class Ticket:
    """MongoDB-based Ticket model"""

    @staticmethod
    def find_by_id(ticket_id):
        """Find a ticket by ID"""
        # Get the actual collection by calling the function
        from utils.mongodb_utils import get_tickets_collection
        tickets_coll = get_tickets_collection()

        if isinstance(ticket_id, str):
            ticket_doc = tickets_coll.find_one({'_id': ObjectId(ticket_id)})
        else:
            ticket_doc = tickets_coll.find_one({'_id': ticket_id})
        return ticket_doc

    @staticmethod
    def find_by_user_id(user_id):
        """Find tickets by user ID"""
        # Get the actual collection by calling the function
        from utils.mongodb_utils import get_tickets_collection
        tickets_coll = get_tickets_collection()

        if isinstance(user_id, str):
            cursor = tickets_coll.find({'user_id': ObjectId(user_id)}).sort('created_at', -1)
        else:
            cursor = tickets_coll.find({'user_id': user_id}).sort('created_at', -1)
        return list(cursor)

    @staticmethod
    def find_all_tickets(filter_query=None, pagination=None):
        """Find all tickets with optional filtering and pagination"""
        if filter_query is None:
            filter_query = {}

        # Get the actual collection by calling the function
        from utils.mongodb_utils import get_tickets_collection
        tickets_coll = get_tickets_collection()

        cursor = tickets_coll.find(filter_query).sort('created_at', -1)

        if pagination:
            page, per_page = pagination
            cursor = cursor.skip((page - 1) * per_page).limit(per_page)

        return list(cursor)

    @staticmethod
    def create(data):
        """Create a new ticket"""
        # Handle user_id conversion if it's a string
        if 'user_id' in data and isinstance(data['user_id'], str):
            data['user_id'] = ObjectId(data['user_id'])

        data['created_at'] = get_current_ist_time()
        data['updated_at'] = get_current_ist_time()
        data['status'] = data.get('status', 'open')  # Default status is 'open'

        # Get the actual collection by calling the function
        from utils.mongodb_utils import get_tickets_collection
        tickets_coll = get_tickets_collection()

        inserted_id = tickets_coll.insert_one(data).inserted_id
        return tickets_coll.find_one({'_id': inserted_id})

    @staticmethod
    def update(ticket_id, data):
        """Update a ticket"""
        # Get the actual collection by calling the function
        from utils.mongodb_utils import get_tickets_collection
        tickets_coll = get_tickets_collection()

        if isinstance(ticket_id, str):
            result = tickets_coll.update_one(
                {'_id': ObjectId(ticket_id)},
                {'$set': data}
            )
        else:
            result = tickets_coll.update_one(
                {'_id': ticket_id},
                {'$set': data}
            )
        return result.modified_count > 0

    @staticmethod
    def to_dict(ticket_doc):
        """Convert a ticket document to dictionary"""
        return {
            'id': str(ticket_doc['_id']),
            'user_id': str(ticket_doc['user_id']),
            'title': ticket_doc.get('title', ''),
            'category': ticket_doc.get('category', ''),
            'description': ticket_doc.get('description', ''),
            'priority': ticket_doc.get('priority', 'medium'),
            'status': ticket_doc.get('status', 'open'),
            'attachments': ticket_doc.get('attachments', []),
            'created_at': ticket_doc['created_at'].strftime("%d %b %Y, %I:%M %p IST") if hasattr(ticket_doc['created_at'], 'strftime') else str(ticket_doc['created_at']),
            'updated_at': ticket_doc['updated_at'].strftime("%d %b %Y, %I:%M %p IST") if hasattr(ticket_doc['updated_at'], 'strftime') else str(ticket_doc['updated_at']),
            'resolved_at': ticket_doc.get('resolved_at').strftime("%d %b %Y, %I:%M %p IST") if ticket_doc.get('resolved_at') and hasattr(ticket_doc['resolved_at'], 'strftime') else str(ticket_doc['resolved_at']) if ticket_doc.get('resolved_at') else None
        }