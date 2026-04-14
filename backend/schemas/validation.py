"""
Validation Schemas - Pydantic models for input validation
As per flow.md Phase 8 specification

Provides schema validation for all API endpoints to prevent:
- NoSQL injection attacks
- XSS attacks
- Invalid data types
- Missing required fields
"""
from pydantic import BaseModel, Field, EmailStr, validator
from typing import Optional, List
from datetime import datetime
from enum import Enum


class SeverityLevel(str, Enum):
    """Bug severity levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class BugStatus(str, Enum):
    """Bug report statuses"""
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    REJECTED = "rejected"


class ReviewType(str, Enum):
    """Code review types"""
    BASIC = "basic"
    ADVANCED = "advanced"
    SECURITY = "security"
    QUICK = "quick"  # Legacy support


class SubscriptionTier(str, Enum):
    """Subscription tiers"""
    FREE = "free"
    PRO = "pro"
    PREMIUM = "premium"


class UserRole(str, Enum):
    """User roles"""
    USER = "user"
    DEVELOPER = "developer"
    ADMIN = "admin"


# ============================================
# Authentication Schemas
# ============================================

class RegisterSchema(BaseModel):
    """Schema for user registration"""
    email: EmailStr = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)
    first_name: str = Field(..., min_length=1, max_length=50)
    last_name: str = Field(..., min_length=1, max_length=50)

    @validator('password')
    def validate_password_strength(cls, v):
        """Validate password meets security requirements"""
        if not any(c.isupper() for c in v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not any(c.islower() for c in v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not any(c.isdigit() for c in v):
            raise ValueError('Password must contain at least one digit')
        # Optional: special character check
        # if not any(c in '!@#$%^&*()_+-=[]{}|;:,.<>?' for c in v):
        #     raise ValueError('Password must contain at least one special character')
        return v

    class Config:
        json_schema_extra = {
            'example': {
                'email': 'user@example.com',
                'password': 'SecurePass123',
                'first_name': 'John',
                'last_name': 'Doe'
            }
        }


class LoginSchema(BaseModel):
    """Schema for user login"""
    email: EmailStr = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)

    class Config:
        json_schema_extra = {
            'example': {
                'email': 'user@example.com',
                'password': 'SecurePass123'
            }
        }


class ForgotPasswordSchema(BaseModel):
    """Schema for forgot password request"""
    email: EmailStr = Field(..., min_length=5, max_length=255)

    class Config:
        json_schema_extra = {
            'example': {
                'email': 'user@example.com'
            }
        }


class ResetPasswordSchema(BaseModel):
    """Schema for password reset"""
    token: str = Field(..., min_length=32, max_length=255)
    new_password: str = Field(..., min_length=8, max_length=128)

    @validator('new_password')
    def validate_password_strength(cls, v):
        """Validate password meets security requirements"""
        if not any(c.isupper() for c in v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not any(c.islower() for c in v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not any(c.isdigit() for c in v):
            raise ValueError('Password must contain at least one digit')
        return v

    class Config:
        json_schema_extra = {
            'example': {
                'token': 'reset_token_here',
                'new_password': 'NewSecurePass123'
            }
        }


# ============================================
# Code Review Schemas
# ============================================

class CodeReviewSchema(BaseModel):
    """Schema for code review submission"""
    title: str = Field(..., min_length=3, max_length=200)
    code: str = Field(..., min_length=10, max_length=50000)
    language: str = Field(..., min_length=2, max_length=50)
    review_type: ReviewType = Field(default=ReviewType.QUICK)
    project_id: Optional[str] = Field(None, min_length=1, max_length=50)

    @validator('code')
    def validate_code_not_empty(cls, v):
        """Ensure code is not just whitespace"""
        if not v.strip():
            raise ValueError('Code cannot be empty or whitespace only')
        return v

    @validator('language')
    def validate_language_format(cls, v):
        """Validate language format"""
        v = v.lower().strip()
        allowed = ['python', 'javascript', 'typescript', 'java', 'cpp', 'c',
                  'go', 'rust', 'ruby', 'php', 'swift', 'kotlin', 'scala',
                  'html', 'css', 'sql', 'bash', 'powershell', 'json', 'yaml', 'xml']
        if v not in allowed:
            raise ValueError(f'Language must be one of: {", ".join(allowed)}')
        return v

    class Config:
        json_schema_extra = {
            'example': {
                'title': 'Review my authentication function',
                'code': 'def authenticate(user, password):\n    ...',
                'language': 'python',
                'review_type': 'advanced'
            }
        }


# ============================================
# Bug Report Schemas
# ============================================

class BugReportSchema(BaseModel):
    """Schema for bug report creation"""
    title: str = Field(..., min_length=3, max_length=200)
    description: str = Field(..., min_length=10, max_length=5000)
    severity: SeverityLevel = Field(default=SeverityLevel.MEDIUM)
    related_review_id: Optional[str] = Field(None, min_length=1, max_length=50)

    @validator('title')
    def validate_title_not_empty(cls, v):
        if not v.strip():
            raise ValueError('Title cannot be empty')
        return v.strip()

    @validator('description')
    def validate_description_not_empty(cls, v):
        if not v.strip():
            raise ValueError('Description cannot be empty')
        return v.strip()

    class Config:
        json_schema_extra = {
            'example': {
                'title': 'SQL Injection vulnerability',
                'description': 'The login function is vulnerable to SQL injection...',
                'severity': 'high'
            }
        }


class BugUpdateSchema(BaseModel):
    """Schema for bug status update"""
    status: BugStatus
    resolution_notes: Optional[str] = Field(None, max_length=5000)

    class Config:
        json_schema_extra = {
            'example': {
                'status': 'resolved',
                'resolution_notes': 'Fixed by using parameterized queries'
            }
        }


# ============================================
# Subscription Schemas
# ============================================

class SubscriptionUpgradeSchema(BaseModel):
    """Schema for subscription upgrade"""
    plan_name: SubscriptionTier

    class Config:
        json_schema_extra = {
            'example': {
                'plan_name': 'pro'
            }
        }


# ============================================
# User Management Schemas
# ============================================

class UpdateUserRoleSchema(BaseModel):
    """Schema for updating user role (admin only)"""
    role: UserRole

    class Config:
        json_schema_extra = {
            'example': {
                'role': 'developer'
            }
        }


class BulkActionSchema(BaseModel):
    """Schema for bulk user actions (admin only)"""
    user_ids: List[str] = Field(..., min_length=1, max_length=100)
    action: str = Field(..., min_length=1, max_length=50)
    params: Optional[dict] = None

    @validator('action')
    def validate_action_type(cls, v):
        allowed_actions = ['activate', 'deactivate', 'delete', 'change_role', 'reset_quota']
        if v not in allowed_actions:
            raise ValueError(f'Action must be one of: {", ".join(allowed_actions)}')
        return v

    @validator('user_ids')
    def validate_user_ids_not_empty(cls, v):
        if not v or len(v) == 0:
            raise ValueError('At least one user ID is required')
        return v

    class Config:
        json_schema_extra = {
            'example': {
                'user_ids': ['user1', 'user2', 'user3'],
                'action': 'deactivate'
            }
        }


# ============================================
# Project Schemas
# ============================================

class CreateProjectSchema(BaseModel):
    """Schema for project creation"""
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=1000)

    @validator('name')
    def validate_name_not_empty(cls, v):
        if not v.strip():
            raise ValueError('Project name cannot be empty')
        return v.strip()

    class Config:
        json_schema_extra = {
            'example': {
                'name': 'My Awesome Project',
                'description': 'A project for reviewing code'
            }
        }


class UpdateProjectSchema(BaseModel):
    """Schema for project update"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=1000)
    is_active: Optional[bool] = None

    @validator('name')
    def validate_name_not_empty(cls, v):
        if v is not None and not v.strip():
            raise ValueError('Project name cannot be empty')
        return v.strip() if v else v

    class Config:
        json_schema_extra = {
            'example': {
                'name': 'Updated Project Name',
                'description': 'Updated description',
                'is_active': True
            }
        }


# ============================================
# Team Schemas
# ============================================

class CreateTeamSchema(BaseModel):
    """Schema for team creation"""
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=1000)

    @validator('name')
    def validate_name_not_empty(cls, v):
        if not v.strip():
            raise ValueError('Team name cannot be empty')
        return v.strip()

    class Config:
        json_schema_extra = {
            'example': {
                'name': 'Engineering Team',
                'description': 'Main development team'
            }
        }


class UpdateTeamSchema(BaseModel):
    """Schema for team update"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=1000)

    @validator('name')
    def validate_name_not_empty(cls, v):
        if v is not None and not v.strip():
            raise ValueError('Team name cannot be empty')
        return v.strip() if v else v

    class Config:
        json_schema_extra = {
            'example': {
                'name': 'Updated Team Name',
                'description': 'Updated description'
            }
        }


class AddTeamMemberSchema(BaseModel):
    """Schema for adding team member"""
    user_id: str = Field(..., min_length=1, max_length=50)
    role: str = Field(default='member', min_length=1, max_length=50)

    @validator('role')
    def validate_role(cls, v):
        allowed_roles = ['owner', 'admin', 'member', 'viewer']
        v = v.lower()
        if v not in allowed_roles:
            raise ValueError(f'Role must be one of: {", ".join(allowed_roles)}')
        return v

    class Config:
        json_schema_extra = {
            'example': {
                'user_id': 'user123',
                'role': 'member'
            }
        }


# ============================================
# GitHub Schemas
# ============================================

class GitHubLinkRepoSchema(BaseModel):
    """Schema for linking GitHub repository"""
    repo_id: int
    repo_name: str = Field(..., min_length=1, max_length=255)
    repo_owner: str = Field(..., min_length=1, max_length=100)
    is_private: bool = False

    @validator('repo_name')
    def validate_repo_name(cls, v):
        if not v.strip():
            raise ValueError('Repository name cannot be empty')
        return v.strip()

    class Config:
        json_schema_extra = {
            'example': {
                'repo_id': 123456789,
                'repo_name': 'my-awesome-repo',
                'repo_owner': 'octocat',
                'is_private': False
            }
        }


class GitHubWebhookSchema(BaseModel):
    """Schema for GitHub webhook validation"""
    repository: dict
    sender: dict
    action: Optional[str] = None
    pull_request: Optional[dict] = None

    class Config:
        json_schema_extra = {
            'example': {
                'repository': {
                    'id': 123456789,
                    'name': 'my-repo',
                    'full_name': 'octocat/my-repo',
                    'private': False
                },
                'sender': {
                    'id': 12345,
                    'login': 'octocat'
                },
                'action': 'opened'
            }
        }


# ============================================
# Ticket/Support Schemas
# ============================================

class CreateTicketSchema(BaseModel):
    """Schema for creating support ticket"""
    subject: str = Field(..., min_length=3, max_length=200)
    message: str = Field(..., min_length=10, max_length=5000)
    category: str = Field(default='general', min_length=1, max_length=50)
    priority: str = Field(default='medium', min_length=1, max_length=20)

    @validator('subject')
    def validate_subject_not_empty(cls, v):
        if not v.strip():
            raise ValueError('Subject cannot be empty')
        return v.strip()

    @validator('message')
    def validate_message_not_empty(cls, v):
        if not v.strip():
            raise ValueError('Message cannot be empty')
        return v.strip()

    @validator('category')
    def validate_category(cls, v):
        allowed_categories = ['general', 'technical', 'billing', 'feature_request', 'bug_report']
        v = v.lower().replace(' ', '_')
        if v not in allowed_categories:
            raise ValueError(f'Category must be one of: {", ".join(allowed_categories)}')
        return v

    @validator('priority')
    def validate_priority(cls, v):
        allowed_priorities = ['low', 'medium', 'high', 'urgent']
        v = v.lower()
        if v not in allowed_priorities:
            raise ValueError(f'Priority must be one of: {", ".join(allowed_priorities)}')
        return v

    class Config:
        json_schema_extra = {
            'example': {
                'subject': 'Need help with code review',
                'message': 'I am having trouble with...',
                'category': 'technical',
                'priority': 'medium'
            }
        }


class UpdateTicketSchema(BaseModel):
    """Schema for updating support ticket"""
    status: Optional[str] = Field(None, min_length=1, max_length=50)
    priority: Optional[str] = Field(None, min_length=1, max_length=20)
    resolution_notes: Optional[str] = Field(None, max_length=5000)

    @validator('status')
    def validate_status(cls, v):
        if v is not None:
            allowed_statuses = ['open', 'in_progress', 'pending', 'resolved', 'closed']
            v = v.lower().replace(' ', '_')
            if v not in allowed_statuses:
                raise ValueError(f'Status must be one of: {", ".join(allowed_statuses)}')
        return v

    @validator('priority')
    def validate_priority(cls, v):
        if v is not None:
            allowed_priorities = ['low', 'medium', 'high', 'urgent']
            v = v.lower()
            if v not in allowed_priorities:
                raise ValueError(f'Priority must be one of: {", ".join(allowed_priorities)}')
        return v

    class Config:
        json_schema_extra = {
            'example': {
                'status': 'resolved',
                'priority': 'low',
                'resolution_notes': 'Issue has been resolved'
            }
        }


class TicketReplySchema(BaseModel):
    """Schema for replying to support ticket"""
    message: str = Field(..., min_length=1, max_length=5000)

    @validator('message')
    def validate_message_not_empty(cls, v):
        if not v.strip():
            raise ValueError('Message cannot be empty')
        return v.strip()

    class Config:
        json_schema_extra = {
            'example': {
                'message': 'Thank you for your help!'
            }
        }


# ============================================
# Notification Schemas
# ============================================

class CreateNotificationSchema(BaseModel):
    """Schema for creating notification (internal use)"""
    user_id: str = Field(..., min_length=1, max_length=50)
    title: str = Field(..., min_length=1, max_length=200)
    message: str = Field(..., min_length=1, max_length=1000)
    type: str = Field(default='info', min_length=1, max_length=50)
    action_url: Optional[str] = Field(None, max_length=500)

    @validator('type')
    def validate_type(cls, v):
        allowed_types = ['info', 'success', 'warning', 'error', 'review_complete',
                        'bug_assigned', 'subscription_updated', 'team_invited']
        v = v.lower()
        if v not in allowed_types:
            raise ValueError(f'Type must be one of: {", ".join(allowed_types)}')
        return v

    class Config:
        json_schema_extra = {
            'example': {
                'user_id': 'user123',
                'title': 'Review Complete',
                'message': 'Your code review has been completed',
                'type': 'review_complete',
                'action_url': '/reviews/123'
            }
        }


class UpdateNotificationSchema(BaseModel):
    """Schema for updating notification"""
    is_read: Optional[bool] = None
    is_archived: Optional[bool] = None

    class Config:
        json_schema_extra = {
            'example': {
                'is_read': True,
                'is_archived': False
            }
        }


# ============================================
# Additional Code Review Schemas
# ============================================

class ChatRequestSchema(BaseModel):
    """Schema for chat with AI about code review"""
    message: str = Field(..., min_length=1, max_length=2000)
    review_id: str = Field(..., min_length=1, max_length=50)

    @validator('message')
    def validate_message_not_empty(cls, v):
        if not v.strip():
            raise ValueError('Message cannot be empty')
        return v.strip()

    class Config:
        json_schema_extra = {
            'example': {
                'message': 'Can you explain the security issue in more detail?',
                'review_id': 'review123'
            }
        }


# ============================================
# AI Generator Schemas
# ============================================

class AIGeneratorRequestSchema(BaseModel):
    """Schema for AI code generation request"""
    prompt: str = Field(..., min_length=5, max_length=2000)
    language: str = Field(default='python', min_length=2, max_length=50)
    max_tokens: Optional[int] = Field(default=1000, ge=1, le=4000)

    @validator('prompt')
    def validate_prompt_not_empty(cls, v):
        if not v.strip():
            raise ValueError('Prompt cannot be empty')
        return v.strip()

    @validator('language')
    def validate_language_format(cls, v):
        v = v.lower().strip()
        allowed = ['python', 'javascript', 'typescript', 'java', 'cpp', 'c',
                  'go', 'rust', 'ruby', 'php', 'swift', 'kotlin', 'scala',
                  'html', 'css', 'sql', 'bash', 'json', 'yaml']
        if v not in allowed:
            raise ValueError(f'Language must be one of: {", ".join(allowed)}')
        return v

    class Config:
        json_schema_extra = {
            'example': {
                'prompt': 'Create a function to validate email addresses',
                'language': 'python',
                'max_tokens': 500
            }
        }


# ============================================
# OAuth Schemas
# ============================================

class OAuthLinkSchema(BaseModel):
    """Schema for linking OAuth account"""
    code: str = Field(..., min_length=1, max_length=255)
    state: str = Field(..., min_length=1, max_length=255)

    class Config:
        json_schema_extra = {
            'example': {
                'code': 'oauth_code_from_provider',
                'state': 'state_parameter_from_callback'
            }
        }


# ============================================
# Security Utilities
# ============================================

def sanitize_input(text: str, max_length: int = None) -> str:
    """
    Sanitize user input to prevent XSS attacks

    Args:
        text: The input text to sanitize
        max_length: Optional maximum length

    Returns:
        Sanitized text
    """
    if not text:
        return ""

    # Remove potentially dangerous HTML/JS characters
    dangerous_chars = ['<', '>', '"', "'", '&', '\x00', '\n', '\r']
    for char in dangerous_chars:
        text = text.replace(char, '')

    # Truncate if max_length specified
    if max_length and len(text) > max_length:
        text = text[:max_length]

    return text.strip()


def validate_object_id(value: str) -> bool:
    """
    Validate MongoDB ObjectId format

    Args:
        value: The value to validate

    Returns:
        True if valid ObjectId format
    """
    import re
    pattern = r'^[0-9a-fA-F]{24}$'
    return bool(re.match(pattern, str(value)))


def escape_regex(pattern: str) -> str:
    """
    Escape special regex characters to prevent ReDoS attacks

    Args:
        pattern: The regex pattern to escape

    Returns:
        Escaped pattern safe for use in regex queries
    """
    special_chars = r'.^$*+?{}[]\|()'
    for char in special_chars:
        pattern = pattern.replace(char, '\\' + char)
    return pattern


# ============================================
# NoSQL Injection Prevention
# ============================================

class NoSQLInjectionPrevention:
    """Utilities to prevent NoSQL injection attacks"""

    # Fields that are safe to query directly (whitelist)
    SAFE_USER_FIELDS = {
        '_id', 'email', 'first_name', 'last_name', 'role', 'is_active',
        'subscription_tier', 'created_at', 'updated_at', 'last_login_at'
    }

    # Fields that are safe for sorting
    SAFE_SORT_FIELDS = {
        'created_at', 'updated_at', 'email', 'first_name', 'last_name',
        'last_login_at', 'subscription_tier', 'role'
    }

    @staticmethod
    def is_safe_field(field_name: str) -> bool:
        """Check if a field name is in the whitelist"""
        return field_name in NoSQLInjectionPrevention.SAFE_USER_FIELDS

    @staticmethod
    def is_safe_sort_field(field_name: str) -> bool:
        """Check if a field is safe for sorting"""
        return field_name in NoSQLInjectionPrevention.SAFE_SORT_FIELDS

    @staticmethod
    def sanitize_query_filter(filter_dict: dict, allowed_fields: set) -> dict:
        """
        Sanitize a MongoDB query filter to prevent injection

        Args:
            filter_dict: The filter dictionary to sanitize
            allowed_fields: Set of allowed field names

        Returns:
            Sanitized filter dictionary
        """
        sanitized = {}

        for key, value in filter_dict.items():
            # Only allow whitelisted fields
            if key in allowed_fields:
                # For string values, escape regex patterns
                if isinstance(value, str) and key.endswith(('_id', 'email')):
                    # Validate ObjectId or email format
                    if key.endswith('_id'):
                        if not validate_object_id(value):
                            continue
                    else:
                        # Basic email validation
                        if '@' not in value:
                            continue
                sanitized[key] = value

        return sanitized

    @staticmethod
    def sanitize_sort(sort_string: str) -> tuple:
        """
        Sanitize a sort parameter (e.g., "created_at" or "-created_at")

        Args:
            sort_string: The sort string

        Returns:
            Tuple of (field_name, direction)
        """
        direction = 1  # Default ascending

        if sort_string.startswith('-'):
            direction = -1
            field_name = sort_string[1:]
        else:
            field_name = sort_string

        # Validate field name
        if not NoSQLInjectionPrevention.is_safe_sort_field(field_name):
            # Return safe default
            return 'created_at', -1

        return field_name, direction
