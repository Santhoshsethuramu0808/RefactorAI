from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import json

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    first_name = db.Column(db.String(50))
    last_name = db.Column(db.String(50))
    role = db.Column(db.String(20), default='user')  # 'user' or 'admin'
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)

    # Preferences and stats
    theme = db.Column(db.String(20), default='light')
    language_preference = db.Column(db.String(10), default='en')
    total_reviews = db.Column(db.Integer, default=0)
    languages_used = db.Column(db.Text, default='[]')  # JSON array
    improvement_trends = db.Column(db.Text)  # JSON object

    # Relationships
    submissions = db.relationship('CodeSubmission', backref='user', lazy=True)
    reviews = db.relationship('Review', backref='reviewer', lazy=True)
    logs = db.relationship('Log', backref='user', lazy=True)
    projects = db.relationship('Project', backref='owner', lazy=True)
    teams_created = db.relationship('Team', backref='creator', lazy=True, foreign_keys='Team.created_by')
    team_memberships = db.relationship('TeamMember', backref='member', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            'id': self.id,
            'email': self.email,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'role': self.role,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat(),
            'last_login': self.last_login.isoformat() if self.last_login else None,
            'theme': self.theme,
            'language_preference': self.language_preference,
            'total_reviews': self.total_reviews,
            'languages_used': json.loads(self.languages_used),
            'improvement_trends': json.loads(self.improvement_trends) if self.improvement_trends else None
        }

class Project(db.Model):
    __tablename__ = 'projects'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    code_submissions = db.relationship('CodeSubmission', backref='project', lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'name': self.name,
            'description': self.description,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }


class CodeSubmission(db.Model):
    __tablename__ = 'code_submissions'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=True)  # New field for multi-file projects
    title = db.Column(db.String(200), nullable=False)
    code = db.Column(db.Text, nullable=False)
    language = db.Column(db.String(20), nullable=False)
    review_type = db.Column(db.String(20), nullable=False)  # 'quick', 'deep', 'security', 'performance', 'bugfix'
    file_name = db.Column(db.String(255))
    file_path = db.Column(db.String(500))
    version = db.Column(db.Integer, default=1)
    parent_submission_id = db.Column(db.Integer, db.ForeignKey('code_submissions.id'))
    is_draft = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    reviews = db.relationship('Review', backref='submission', lazy=True)
    child_submissions = db.relationship('CodeSubmission', backref=db.backref('parent_submission', remote_side=[id]))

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

class Review(db.Model):
    __tablename__ = 'reviews'

    id = db.Column(db.Integer, primary_key=True)
    submission_id = db.Column(db.Integer, db.ForeignKey('code_submissions.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    review_type = db.Column(db.String(20), nullable=False)

    # AI suggestions stored as JSON
    ai_suggestions = db.Column(db.Text, default='[]')  # JSON array
    improved_code = db.Column(db.Text)
    scorecard = db.Column(db.Text, default='{}')  # JSON object
    test_cases = db.Column(db.Text, default='[]')  # JSON array
    plagiarism_check = db.Column(db.Text, default='{}')  # JSON object

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'submission_id': self.submission_id,
            'user_id': self.user_id,
            'review_type': self.review_type,
            'ai_suggestions': json.loads(self.ai_suggestions),
            'improved_code': self.improved_code,
            'scorecard': json.loads(self.scorecard),
            'test_cases': json.loads(self.test_cases),
            'plagiarism_check': json.loads(self.plagiarism_check),
            'created_at': self.created_at.isoformat()
        }

class Team(db.Model):
    __tablename__ = 'teams'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)  # Team admin/creator
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    members = db.relationship('TeamMember', backref='team', lazy=True)
    team_projects = db.relationship('TeamProject', backref='team', lazy=True)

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


class TeamMember(db.Model):
    __tablename__ = 'team_members'

    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    role = db.Column(db.String(20), default='member')  # 'member', 'admin', 'viewer'
    is_active = db.Column(db.Boolean, default=True)
    joined_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Ensure unique user-team combination
    __table_args__ = (db.UniqueConstraint('team_id', 'user_id'),)

    def to_dict(self):
        return {
            'id': self.id,
            'team_id': self.team_id,
            'user_id': self.user_id,
            'role': self.role,
            'is_active': self.is_active,
            'joined_at': self.joined_at.isoformat()
        }


class TeamProject(db.Model):
    __tablename__ = 'team_projects'

    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'team_id': self.team_id,
            'project_id': self.project_id,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat()
        }


class GitHubRepo(db.Model):
    __tablename__ = 'github_repos'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=True)  # Optional: can be assigned to a team
    name = db.Column(db.String(200), nullable=False)  # Repo name
    full_name = db.Column(db.String(300), nullable=False)  # Owner/repo
    owner = db.Column(db.String(100), nullable=False)  # Repository owner
    github_id = db.Column(db.String(50), nullable=False, unique=True)  # GitHub's repo ID
    url = db.Column(db.Text)  # Repository URL
    description = db.Column(db.Text)
    is_private = db.Column(db.Boolean, default=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'team_id': self.team_id,
            'name': self.name,
            'full_name': self.full_name,
            'owner': self.owner,
            'github_id': self.github_id,
            'url': self.url,
            'description': self.description,
            'is_private': self.is_private,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }


class GitHubIntegration(db.Model):
    __tablename__ = 'github_integrations'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    access_token = db.Column(db.Text, nullable=False)  # Encrypted access token
    refresh_token = db.Column(db.Text)  # Refresh token if applicable
    github_user_id = db.Column(db.String(50))  # GitHub user ID
    github_username = db.Column(db.String(100))  # GitHub username
    scopes = db.Column(db.Text, default='[]')  # JSON array of authorized scopes
    token_expires_at = db.Column(db.DateTime)  # Token expiration time
    is_active = db.Column(db.Boolean, default=True)
    connected_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'github_user_id': self.github_user_id,
            'github_username': self.github_username,
            'scopes': json.loads(self.scopes) if self.scopes else [],
            'is_active': self.is_active,
            'connected_at': self.connected_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }


class Log(db.Model):
    __tablename__ = 'logs'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    action = db.Column(db.String(100), nullable=False)
    details = db.Column(db.Text, default='{}')  # JSON object
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.Text)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'action': self.action,
            'details': json.loads(self.details),
            'ip_address': self.ip_address,
            'user_agent': self.user_agent,
            'timestamp': self.timestamp.isoformat()
        }