from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import json
from bson import ObjectId

db = SQLAlchemy()

# Import MongoDB models for user persistence
# Using lazy import to avoid circular import issues during deployment
def get_mongo_user():
    from mongodb_models import User as MongoUser
    return MongoUser

class User:
    """Hybrid User class that uses MongoDB for persistence but maintains compatibility with existing code"""

    def __init__(self, email=None, password_hash=None, first_name=None, last_name=None, role='user', is_active=True, created_at=None, last_login_at=None, theme='light', language_preference='en', total_reviews=0, languages_used=None, improvement_trends=None, bio='', email_notifications=True, push_notifications=False, sms_notifications=False, profile_visibility='public', two_factor_auth=False):
        self.id = None  # Will be set when retrieved from MongoDB
        self.email = email
        self.password_hash = password_hash
        self.first_name = first_name
        self.last_name = last_name
        self.role = role
        self.is_active = is_active
        self.created_at = created_at or datetime.utcnow()
        self.last_login_at = last_login_at
        self.theme = theme
        self.language_preference = language_preference
        self.total_reviews = total_reviews
        self.languages_used = languages_used or []
        self.improvement_trends = improvement_trends or {}

        # Settings fields
        self.bio = bio
        self.email_notifications = email_notifications
        self.push_notifications = push_notifications
        self.sms_notifications = sms_notifications
        self.profile_visibility = profile_visibility
        self.two_factor_auth = two_factor_auth

        # Internal storage for MongoDB document
        self._mongo_doc = None

    @staticmethod
    def query():
        """Provide a way to query users, using MongoDB"""
        MongoUser = get_mongo_user()  # Lazy import
        class UserQuery:
            def filter_by(self, **kwargs):
                # For email filtering
                if 'email' in kwargs:
                    user_doc = MongoUser.find_by_email(kwargs['email'])
                    if user_doc:
                        # Convert MongoDB document to User object
                        user_obj = User(
                            email=user_doc.email,
                            password_hash=user_doc.password_hash,
                            first_name=user_doc.first_name,
                            last_name=user_doc.last_name,
                            role=user_doc.role,
                            is_active=user_doc.is_active,
                            created_at=user_doc.created_at,
                            last_login_at=user_doc.last_login_at,
                            theme=user_doc.theme,
                            language_preference=user_doc.language_preference,
                            total_reviews=user_doc.total_reviews,
                            languages_used=user_doc.languages_used,
                            improvement_trends=user_doc.improvement_trends,
                            bio=getattr(user_doc, 'bio', ''),
                            email_notifications=getattr(user_doc, 'email_notifications', True),
                            push_notifications=getattr(user_doc, 'push_notifications', False),
                            sms_notifications=getattr(user_doc, 'sms_notifications', False),
                            profile_visibility=getattr(user_doc, 'profile_visibility', 'public'),
                            two_factor_auth=getattr(user_doc, 'two_factor_auth', False)
                        )
                        user_obj.id = user_doc.id
                        user_obj._mongo_doc = user_doc.doc
                        return MockQueryResult([user_obj])
                return MockQueryResult([])

            def get(self, user_id):
                user_doc = MongoUser.find_by_id(user_id)
                if user_doc:
                    # Convert MongoDB document to User object
                    user_obj = User(
                        email=user_doc.email,
                        password_hash=user_doc.password_hash,
                        first_name=user_doc.first_name,
                        last_name=user_doc.last_name,
                        role=user_doc.role,
                        is_active=user_doc.is_active,
                        created_at=user_doc.created_at,
                        last_login_at=user_doc.last_login_at,
                        theme=user_doc.theme,
                        language_preference=user_doc.language_preference,
                        total_reviews=user_doc.total_reviews,
                        languages_used=user_doc.languages_used,
                        improvement_trends=user_doc.improvement_trends,
                        bio=getattr(user_doc, 'bio', ''),
                        email_notifications=getattr(user_doc, 'email_notifications', True),
                        push_notifications=getattr(user_doc, 'push_notifications', False),
                        sms_notifications=getattr(user_doc, 'sms_notifications', False),
                        profile_visibility=getattr(user_doc, 'profile_visibility', 'public'),
                        two_factor_auth=getattr(user_doc, 'two_factor_auth', False)
                    )
                    user_obj.id = user_doc.id
                    user_obj._mongo_doc = user_doc.doc
                    return user_obj
                return None

        return UserQuery()

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        if self._mongo_doc:
            # Use the original password hash from MongoDB
            return check_password_hash(self.password_hash, password)
        else:
            return check_password_hash(self.password_hash, password)

    def to_dict(self):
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
            'improvement_trends': self.improvement_trends,
            'bio': self.bio,
            'email_notifications': self.email_notifications,
            'push_notifications': self.push_notifications,
            'sms_notifications': self.sms_notifications,
            'profile_visibility': self.profile_visibility,
            'two_factor_auth': self.two_factor_auth
        }

    def save(self):
        """Save the user to MongoDB"""
        MongoUser = get_mongo_user()  # Lazy import
        user_data = {
            'email': self.email,
            'password_hash': self.password_hash,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'role': self.role,
            'is_active': self.is_active,
            'created_at': self.created_at,
            'last_login_at': self.last_login_at,
            'theme': self.theme,
            'language_preference': self.language_preference,
            'total_reviews': self.total_reviews,
            'languages_used': self.languages_used,
            'improvement_trends': self.improvement_trends,
            'bio': self.bio,
            'email_notifications': self.email_notifications,
            'push_notifications': self.push_notifications,
            'sms_notifications': self.sms_notifications,
            'profile_visibility': self.profile_visibility,
            'two_factor_auth': self.two_factor_auth
        }

        # If this is a new user (no ID), create it
        if self.id is None:
            result = MongoUser.create(user_data)
            # The create function in MongoUser returns a UserDocument object from utils/mongodb_utils.py
            self.id = result.id
            self._mongo_doc = result.doc
        else:
            # Update existing user
            update_data = {k: v for k, v in user_data.items() if k not in ['email', 'created_at']}  # Don't update email or creation date
            MongoUser.update(self.id, update_data)


class MockQueryResult:
    """Helper class to mimic SQLAlchemy query behavior"""
    def __init__(self, items):
        self.items = items

    def first(self):
        return self.items[0] if self.items else None

# Import MongoDB models with lazy loading to avoid circular imports
def get_mongo_project():
    from mongodb_models import Project as MongoProject
    return MongoProject

def get_mongo_code_submission():
    from mongodb_models import CodeSubmission as MongoCodeSubmission
    return MongoCodeSubmission

def get_mongo_review():
    from mongodb_models import Review as MongoReview
    return MongoReview

def get_mongo_team():
    from mongodb_models import Team as MongoTeam
    return MongoTeam

def get_mongo_team_member():
    from mongodb_models import TeamMember as MongoTeamMember
    return MongoTeamMember

def get_mongo_team_project():
    from mongodb_models import TeamProject as MongoTeamProject
    return MongoTeamProject

def get_mongo_github_repo():
    from mongodb_models import GitHubRepo as MongoGitHubRepo
    return MongoGitHubRepo

def get_mongo_github_integration():
    from mongodb_models import GitHubIntegration as MongoGitHubIntegration
    return MongoGitHubIntegration

def get_mongo_code_review():
    from mongodb_models import CodeReview as MongoCodeReview
    return MongoCodeReview

def get_mongo_log():
    from mongodb_models import Log as MongoLog
    return MongoLog


class Project:
    """Project class using MongoDB"""
    def __init__(self, user_id=None, name=None, description=None, is_active=True, created_at=None, updated_at=None):
        self.id = None
        self.user_id = user_id
        self.name = name
        self.description = description
        self.is_active = is_active
        self.created_at = created_at or datetime.utcnow()
        self.updated_at = updated_at or datetime.utcnow()

    @staticmethod
    def query():
        MongoProject = get_mongo_project()  # Lazy import
        class ProjectQuery:
            def filter_by(self, **kwargs):
                # For user_id filtering
                if 'user_id' in kwargs:
                    projects_docs = MongoProject.find_by_user_id(kwargs['user_id'])
                    projects = []
                    for doc in projects_docs:
                        proj = Project(
                            user_id=str(doc['user_id']),
                            name=doc['name'],
                            description=doc.get('description'),
                            is_active=doc.get('is_active', True),
                            created_at=doc['created_at'],
                            updated_at=doc['updated_at']
                        )
                        proj.id = str(doc['_id'])
                        projects.append(proj)
                    return MockQueryResult(projects)
                return MockQueryResult([])

            def get(self, proj_id):
                doc = MongoProject.find_by_id(proj_id)
                if doc:
                    proj = Project(
                        user_id=str(doc['user_id']),
                        name=doc['name'],
                        description=doc.get('description'),
                        is_active=doc.get('is_active', True),
                        created_at=doc['created_at'],
                        updated_at=doc['updated_at']
                    )
                    proj.id = str(doc['_id'])
                    return proj
                return None
        return ProjectQuery()

    def save(self):
        """Save the project to MongoDB"""
        MongoProject = get_mongo_project()  # Lazy import
        project_data = {
            'user_id': self.user_id,
            'name': self.name,
            'description': self.description,
            'is_active': self.is_active
        }

        if self.id is None:
            result = MongoProject.create(project_data)
            self.id = str(result['_id'])
        else:
            update_data = {k: v for k, v in project_data.items() if k != 'user_id'}  # Don't update user_id
            MongoProject.update(self.id, update_data)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'name': self.name,
            'description': self.description,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if hasattr(self.created_at, 'isoformat') else str(self.created_at),
            'updated_at': self.updated_at.isoformat() if hasattr(self.updated_at, 'isoformat') else str(self.updated_at)
        }


class CodeSubmission:
    """CodeSubmission class using MongoDB"""
    def __init__(self, user_id=None, project_id=None, title=None, code=None, language=None, review_type=None,
                 file_name=None, file_path=None, version=1, parent_submission_id=None, is_draft=False,
                 created_at=None, updated_at=None):
        self.id = None
        self.user_id = user_id
        self.project_id = project_id
        self.title = title
        self.code = code
        self.language = language
        self.review_type = review_type
        self.file_name = file_name
        self.file_path = file_path
        self.version = version
        self.parent_submission_id = parent_submission_id
        self.is_draft = is_draft
        self.created_at = created_at or datetime.utcnow()
        self.updated_at = updated_at or datetime.utcnow()

    @staticmethod
    def query():
        MongoCodeSubmission = get_mongo_code_submission()  # Lazy import
        class CodeSubmissionQuery:
            def filter_by(self, **kwargs):
                # For user_id filtering
                if 'user_id' in kwargs:
                    submissions_docs = MongoCodeSubmission.find_by_user_id(kwargs['user_id'])
                    submissions = []
                    for doc in submissions_docs:
                        sub = CodeSubmission(
                            user_id=str(doc['user_id']),
                            project_id=str(doc.get('project_id')) if doc.get('project_id') else None,
                            title=doc['title'],
                            code=doc['code'],
                            language=doc['language'],
                            review_type=doc['review_type'],
                            file_name=doc.get('file_name'),
                            file_path=doc.get('file_path'),
                            version=doc.get('version', 1),
                            parent_submission_id=doc.get('parent_submission_id'),
                            is_draft=doc.get('is_draft', False),
                            created_at=doc['created_at'],
                            updated_at=doc['updated_at']
                        )
                        sub.id = str(doc['_id'])
                        submissions.append(sub)
                    return MockQueryResult(submissions)
                return MockQueryResult([])

            def get(self, sub_id):
                doc = MongoCodeSubmission.find_by_id(sub_id)
                if doc:
                    sub = CodeSubmission(
                        user_id=str(doc['user_id']),
                        project_id=str(doc.get('project_id')) if doc.get('project_id') else None,
                        title=doc['title'],
                        code=doc['code'],
                        language=doc['language'],
                        review_type=doc['review_type'],
                        file_name=doc.get('file_name'),
                        file_path=doc.get('file_path'),
                        version=doc.get('version', 1),
                        parent_submission_id=doc.get('parent_submission_id'),
                        is_draft=doc.get('is_draft', False),
                        created_at=doc['created_at'],
                        updated_at=doc['updated_at']
                    )
                    sub.id = str(doc['_id'])
                    return sub
                return None
        return CodeSubmissionQuery()

    def save(self):
        """Save the code submission to MongoDB"""
        MongoCodeSubmission = get_mongo_code_submission()  # Lazy import
        submission_data = {
            'user_id': self.user_id,
            'project_id': ObjectId(self.project_id) if self.project_id else None,
            'title': self.title,
            'code': self.code,
            'language': self.language,
            'review_type': self.review_type,
            'file_name': self.file_name,
            'file_path': self.file_path,
            'version': self.version,
            'parent_submission_id': self.parent_submission_id,
            'is_draft': self.is_draft
        }

        if self.id is None:
            result = MongoCodeSubmission.create(submission_data)
            self.id = str(result['_id'])
        else:
            update_data = {k: v for k, v in submission_data.items() if k != 'user_id'}  # Don't update user_id
            # Update updated_at timestamp
            update_data['updated_at'] = datetime.utcnow()
            MongoCodeSubmission.update(self.id, update_data)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'project_id': self.project_id,
            'title': self.title,
            'code': self.code,
            'language': self.language,
            'review_type': self.review_type,
            'file_name': self.file_name,
            'file_path': self.file_path,
            'version': self.version,
            'parent_submission_id': self.parent_submission_id,
            'is_draft': self.is_draft,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }


class Review:
    """Review class using MongoDB"""
    def __init__(self, submission_id=None, user_id=None, review_type=None,
                 ai_suggestions=None, improved_code=None, scorecard=None,
                 test_cases=None, plagiarism_check=None, predictive_analytics=None,
                 created_at=None):
        self.id = None
        self.submission_id = submission_id
        self.user_id = user_id
        self.review_type = review_type
        self.ai_suggestions = ai_suggestions or []
        self.improved_code = improved_code
        self.scorecard = scorecard or {}
        self.test_cases = test_cases or []
        self.plagiarism_check = plagiarism_check or {}
        self.predictive_analytics = predictive_analytics or {}
        self.created_at = created_at or datetime.utcnow()

    @staticmethod
    def query():
        MongoReview = get_mongo_review()  # Lazy import
        class ReviewQuery:
            def filter_by(self, **kwargs):
                # For submission_id filtering
                if 'submission_id' in kwargs:
                    reviews_docs = MongoReview.find_by_submission_id(kwargs['submission_id'])
                    reviews = []
                    for doc in reviews_docs:
                        rev = Review(
                            submission_id=str(doc['submission_id']),
                            user_id=str(doc['user_id']),
                            review_type=doc['review_type'],
                            ai_suggestions=doc.get('ai_suggestions', []),
                            improved_code=doc.get('improved_code'),
                            scorecard=doc.get('scorecard', {}),
                            test_cases=doc.get('test_cases', []),
                            plagiarism_check=doc.get('plagiarism_check', {}),
                            predictive_analytics=doc.get('predictive_analytics', {}),
                            created_at=doc['created_at']
                        )
                        rev.id = str(doc['_id'])
                        reviews.append(rev)
                    return MockQueryResult(reviews)
                return MockQueryResult([])

            def get(self, review_id):
                doc = MongoReview.find_by_id(review_id)
                if doc:
                    rev = Review(
                        submission_id=str(doc['submission_id']),
                        user_id=str(doc['user_id']),
                        review_type=doc['review_type'],
                        ai_suggestions=doc.get('ai_suggestions', []),
                        improved_code=doc.get('improved_code'),
                        scorecard=doc.get('scorecard', {}),
                        test_cases=doc.get('test_cases', []),
                        plagiarism_check=doc.get('plagiarism_check', {}),
                        predictive_analytics=doc.get('predictive_analytics', {}),
                        created_at=doc['created_at']
                    )
                    rev.id = str(doc['_id'])
                    return rev
                return None
        return ReviewQuery()

    def save(self):
        """Save the review to MongoDB"""
        MongoReview = get_mongo_review()  # Lazy import
        review_data = {
            'submission_id': self.submission_id,
            'user_id': self.user_id,
            'review_type': self.review_type,
            'ai_suggestions': self.ai_suggestions,
            'improved_code': self.improved_code,
            'scorecard': self.scorecard,
            'test_cases': self.test_cases,
            'plagiarism_check': self.plagiarism_check,
            'predictive_analytics': self.predictive_analytics
        }

        if self.id is None:
            result = MongoReview.create(review_data)
            self.id = str(result['_id'])
        else:
            # For updates, we typically don't update the core fields
            pass

    def to_dict(self):
        return {
            'id': self.id,
            'submission_id': self.submission_id,
            'user_id': self.user_id,
            'review_type': self.review_type,
            'ai_suggestions': self.ai_suggestions,
            'improved_code': self.improved_code,
            'scorecard': self.scorecard,
            'test_cases': self.test_cases,
            'plagiarism_check': self.plagiarism_check,
            'predictive_analytics': self.predictive_analytics,
            'created_at': self.created_at.isoformat()
        }


class Team:
    """Team class using MongoDB"""
    def __init__(self, name=None, description=None, created_by=None, is_active=True,
                 created_at=None, updated_at=None):
        self.id = None
        self.name = name
        self.description = description
        self.created_by = created_by
        self.is_active = is_active
        self.created_at = created_at or datetime.utcnow()
        self.updated_at = updated_at or datetime.utcnow()

    @staticmethod
    def query():
        MongoTeam = get_mongo_team()  # Lazy import
        class TeamQuery:
            def filter_by(self, **kwargs):
                # For created_by filtering
                if 'created_by' in kwargs:
                    teams_docs = MongoTeam.find_by_creator(kwargs['created_by'])
                    teams = []
                    for doc in teams_docs:
                        team = Team(
                            name=doc['name'],
                            description=doc.get('description'),
                            created_by=str(doc['created_by']),
                            is_active=doc.get('is_active', True),
                            created_at=doc['created_at'],
                            updated_at=doc['updated_at']
                        )
                        team.id = str(doc['_id'])
                        teams.append(team)
                    return MockQueryResult(teams)
                return MockQueryResult([])

            def get(self, team_id):
                doc = MongoTeam.find_by_id(team_id)
                if doc:
                    team = Team(
                        name=doc['name'],
                        description=doc.get('description'),
                        created_by=str(doc['created_by']),
                        is_active=doc.get('is_active', True),
                        created_at=doc['created_at'],
                        updated_at=doc['updated_at']
                    )
                    team.id = str(doc['_id'])
                    return team
                return None
        return TeamQuery()

    def save(self):
        """Save the team to MongoDB"""
        MongoTeam = get_mongo_team()  # Lazy import
        owner_oid = ObjectId(self.created_by) if isinstance(self.created_by, str) else self.created_by
        team_data = {
            'name': self.name,
            'description': self.description,
            'created_by': owner_oid,
            'owner_id': owner_oid,
            'is_active': self.is_active
        }

        if self.id is None:
            result = MongoTeam.create(team_data)
            self.id = str(result['_id'])
        else:
            update_data = {k: v for k, v in team_data.items() if k != 'created_by'}  # Don't update creator
            MongoTeam.update(self.id, update_data)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'created_by': self.created_by,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }


class TeamMember:
    """TeamMember class using MongoDB"""
    def __init__(self, team_id=None, user_id=None, role='member', is_active=True, joined_at=None):
        self.id = None
        self.team_id = team_id
        self.user_id = user_id
        self.role = role
        self.is_active = is_active
        self.joined_at = joined_at or datetime.utcnow()

    @staticmethod
    def query():
        MongoTeamMember = get_mongo_team_member()  # Lazy import
        class TeamMemberQuery:
            def filter_by(self, **kwargs):
                docs = []
                # For team_id filtering
                if 'team_id' in kwargs and 'user_id' not in kwargs:
                    docs = MongoTeamMember.find_by_team_id(kwargs['team_id'])
                elif 'user_id' in kwargs and 'team_id' not in kwargs:
                    docs = MongoTeamMember.find_by_user_id(kwargs['user_id'])
                elif 'team_id' in kwargs and 'user_id' in kwargs:
                    # Filter by both — get by team then filter by user
                    all_docs = MongoTeamMember.find_by_team_id(kwargs['team_id'])
                    from bson import ObjectId as BsonObjectId
                    uid = kwargs['user_id']
                    uid_str = str(uid)
                    docs = [d for d in all_docs if str(d.get('user_id', '')) == uid_str]

                members = []
                for doc in docs:
                    member = TeamMember(
                        team_id=str(doc['team_id']),
                        user_id=str(doc['user_id']),
                        role=doc.get('role', 'member'),
                        is_active=doc.get('is_active', True),
                        joined_at=doc.get('joined_at', datetime.utcnow())
                    )
                    member.id = str(doc['_id'])
                    members.append(member)
                return MockQueryResult(members)
        return TeamMemberQuery()

    def save(self):
        """Save the team member to MongoDB"""
        MongoTeamMember = get_mongo_team_member()  # Lazy import
        member_data = {
            'team_id': self.team_id,
            'user_id': self.user_id,
            'role': self.role,
            'is_active': self.is_active
        }

        if self.id is None:
            result = MongoTeamMember.create(member_data)
            self.id = str(result['_id'])
        else:
            # Update fields as needed
            MongoTeamMember.update(self.id, {'role': self.role, 'is_active': self.is_active})

    def delete(self):
        """Remove the team member from MongoDB"""
        MongoTeamMember = get_mongo_team_member()  # Lazy import
        if self.id and self.team_id and self.user_id:
            return MongoTeamMember.delete(self.team_id, self.user_id)
        return False

    def to_dict(self):
        return {
            'id': self.id,
            'team_id': self.team_id,
            'user_id': self.user_id,
            'role': self.role,
            'is_active': self.is_active,
            'joined_at': self.joined_at.isoformat()
        }


class TeamProject:
    """TeamProject class using MongoDB"""
    def __init__(self, team_id=None, project_id=None, is_active=True, created_at=None):
        self.id = None
        self.team_id = team_id
        self.project_id = project_id
        self.is_active = is_active
        self.created_at = created_at or datetime.utcnow()

    def to_dict(self):
        return {
            'id': self.id,
            'team_id': self.team_id,
            'project_id': self.project_id,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat()
        }


class GitHubRepo:
    """GitHubRepo class using MongoDB"""
    def to_dict(self):
        # Placeholder for GitHubRepo
        return {}


class GitHubIntegration:
    """GitHubIntegration class using MongoDB"""
    def to_dict(self):
        # Placeholder for GitHubIntegration
        return {}


class CodeReview:
    """CodeReview class using MongoDB"""
    def __init__(self, user_id=None, project_id=None, code=None, language='python', review_type='quick',
                 filename='', status='submitted', review_result=None, predictive_analytics=None,
                 created_at=None, started_at=None, completed_at=None):
        self.id = None
        self.user_id = user_id
        self.project_id = project_id
        self.code = code
        self.language = language
        self.review_type = review_type
        self.filename = filename
        self.status = status
        self.review_result = review_result
        self.predictive_analytics = predictive_analytics
        self.created_at = created_at or datetime.utcnow()
        self.started_at = started_at
        self.completed_at = completed_at

    @staticmethod
    def query():
        class CodeReviewQuery:
            def filter_by(self, **kwargs):
                # For user_id filtering
                if 'user_id' in kwargs:
                    reviews_docs = MongoCodeReview.find_by_user_id(kwargs['user_id'])
                    reviews = []
                    for doc in reviews_docs:
                        review = CodeReview(
                            user_id=str(doc['user_id']),
                            project_id=str(doc['project_id']) if doc.get('project_id') else None,
                            code=doc['code'],
                            language=doc.get('language', 'python'),
                            review_type=doc.get('review_type', 'quick'),
                            filename=doc.get('filename', ''),
                            status=doc.get('status', 'submitted'),
                            review_result=doc.get('review_result'),
                            predictive_analytics=doc.get('predictive_analytics'),
                            created_at=doc.get('created_at')
                        )
                        review.id = str(doc['_id'])
                        reviews.append(review)
                    return MockQueryResult(reviews)
                return MockQueryResult([])

            def get(self, review_id):
                doc = MongoCodeReview.find_by_id(review_id)
                if doc:
                    review = CodeReview(
                        user_id=str(doc['user_id']),
                        project_id=str(doc['project_id']) if doc.get('project_id') else None,
                        code=doc['code'],
                        language=doc.get('language', 'python'),
                        review_type=doc.get('review_type', 'quick'),
                        filename=doc.get('filename', ''),
                        status=doc.get('status', 'submitted'),
                        review_result=doc.get('review_result'),
                        predictive_analytics=doc.get('predictive_analytics'),
                        created_at=doc.get('created_at'),
                        started_at=doc.get('started_at'),
                        completed_at=doc.get('completed_at')
                    )
                    review.id = str(doc['_id'])
                    return review
                return None
        return CodeReviewQuery()

    def save(self):
        """Save the code review to MongoDB"""
        MongoCodeReview = get_mongo_code_review()  # Lazy import
        review_data = {
            'user_id': self.user_id,
            'project_id': self.project_id,
            'code': self.code,
            'language': self.language,
            'review_type': self.review_type,
            'filename': self.filename,
            'status': self.status,
            'review_result': self.review_result,
            'predictive_analytics': self.predictive_analytics
        }

        if self.id is None:
            result = MongoCodeReview.create(review_data)
            self.id = str(result['_id'])
            self.created_at = result['created_at']  # Update created_at from the DB result
        else:
            # Update the existing document
            MongoCodeReview.update_status(self.id, self.status, self.started_at, self.completed_at)
            # Update other fields as needed
            # We'll update status separately using the dedicated method

    def update_status(self, status, started_at=None, completed_at=None):
        """Update the status of the code review"""
        MongoCodeReview = get_mongo_code_review()  # Lazy import
        self.status = status
        self.started_at = started_at
        self.completed_at = completed_at
        return MongoCodeReview.update_status(self.id, status, started_at, completed_at)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'project_id': self.project_id,
            'code': self.code,
            'language': self.language,
            'review_type': self.review_type,
            'filename': self.filename,
            'status': self.status,
            'review_result': self.review_result,
            'predictive_analytics': self.predictive_analytics,
            'created_at': self.created_at.isoformat() if self.created_at and hasattr(self.created_at, 'isoformat') else str(self.created_at) if self.created_at else None,
            'started_at': self.started_at.isoformat() if self.started_at and hasattr(self.started_at, 'isoformat') else str(self.started_at) if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at and hasattr(self.completed_at, 'isoformat') else str(self.completed_at) if self.completed_at else None
        }


class Log:
    """Log class using MongoDB"""
    def __init__(self, user_id=None, action=None, details=None, ip_address=None, user_agent=None, timestamp=None):
        self.id = None
        self.user_id = user_id
        self.action = action
        self.details = details or {}
        self.ip_address = ip_address
        self.user_agent = user_agent
        self.timestamp = timestamp or datetime.utcnow()

    def save(self):
        """Save the log to MongoDB"""
        MongoLog = get_mongo_log()  # Lazy import
        log_data = {
            'user_id': self.user_id,
            'action': self.action,
            'details': self.details,
            'ip_address': self.ip_address,
            'user_agent': self.user_agent
        }
        result = MongoLog.create(log_data)
        self.id = str(result['_id'])

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'action': self.action,
            'details': self.details,
            'ip_address': self.ip_address,
            'user_agent': self.user_agent,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None
        }
