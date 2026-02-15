"""
Input Validation and Sanitization Utilities
"""

import re
import html
from typing import Any, Optional, List
from pydantic import BaseModel, validator, EmailStr, Field
from bson import ObjectId


def sanitize_string(input_string: str, max_length: int = 10000) -> str:
    """
    Sanitize string input by removing dangerous characters and limiting length.
    """
    if not isinstance(input_string, str):
        return ""

    # Remove null bytes
    input_string = input_string.replace('\x00', '')

    # Escape HTML entities
    input_string = html.escape(input_string)

    # Limit length
    if len(input_string) > max_length:
        input_string = input_string[:max_length]

    return input_string.strip()


def sanitize_code(code: str, max_length: int = 500000) -> str:
    """
    Sanitize code input while preserving formatting.
    """
    if not isinstance(code, str):
        return ""

    # Remove null bytes
    code = code.replace('\x00', '')

    # Limit code size (500KB)
    if len(code) > max_length:
        raise ValueError(f"Code size exceeds maximum allowed size of {max_length} characters")

    return code


def validate_email(email: str) -> bool:
    """
    Validate email format.
    """
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def validate_username(username: str) -> bool:
    """
    Validate username format (alphanumeric, underscores, hyphens).
    """
    if not username or len(username) < 3 or len(username) > 50:
        return False
    pattern = r'^[a-zA-Z0-9_-]+$'
    return re.match(pattern, username) is not None


def validate_language(language: str) -> bool:
    """
    Validate programming language.
    """
    valid_languages = {
        'python', 'javascript', 'java', 'cpp', 'c', 'csharp', 'php', 'ruby',
        'go', 'rust', 'swift', 'kotlin', 'typescript', 'html', 'css', 'sql',
        'bash', 'scala', 'r', 'perl', 'lua'
    }
    return language.lower() in valid_languages


def validate_review_type(review_type: str) -> bool:
    """
    Validate review type.
    """
    valid_types = {'quick', 'deep', 'security', 'performance', 'bug_fix'}
    return review_type in valid_types


def validate_object_id(id_str: str) -> bool:
    """
    Validate MongoDB ObjectId.
    """
    try:
        ObjectId(id_str)
        return True
    except:
        return False


def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename to prevent path traversal.
    """
    if not isinstance(filename, str):
        return ""

    # Remove path components
    filename = filename.replace('..', '').replace('/', '').replace('\\', '')

    # Keep only safe characters
    filename = re.sub(r'[^\w\s.-]', '', filename)

    # Limit length
    if len(filename) > 255:
        filename = filename[:255]

    return filename.strip()


class UserRegistrationSchema(BaseModel):
    """Schema for user registration validation"""
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=100)
    role: str = Field(default='user')

    @validator('username')
    def validate_username_field(cls, v):
        if not re.match(r'^[a-zA-Z0-9_-]+$', v):
            raise ValueError('Username can only contain letters, numbers, underscores, and hyphens')
        return v

    @validator('role')
    def validate_role_field(cls, v):
        if v not in ['user', 'admin']:
            raise ValueError('Role must be either "user" or "admin"')
        return v


class CodeReviewSchema(BaseModel):
    """Schema for code review validation"""
    code: str = Field(..., max_length=500000)
    language: str
    review_type: str = Field(default='quick')
    filename: Optional[str] = None
    context: Optional[str] = Field(None, max_length=5000)

    @validator('language')
    def validate_language_field(cls, v):
        if not validate_language(v):
            raise ValueError(f'Invalid programming language: {v}')
        return v

    @validator('review_type')
    def validate_review_type_field(cls, v):
        if not validate_review_type(v):
            raise ValueError(f'Invalid review type: {v}')
        return v

    @validator('filename')
    def sanitize_filename_field(cls, v):
        if v:
            return sanitize_filename(v)
        return v


class ProjectSchema(BaseModel):
    """Schema for project validation"""
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=1000)
    team_id: Optional[str] = None

    @validator('name')
    def sanitize_name_field(cls, v):
        return sanitize_string(v, max_length=100)


class TicketSchema(BaseModel):
    """Schema for support ticket validation"""
    subject: str = Field(..., min_length=5, max_length=200)
    message: str = Field(..., min_length=10, max_length=5000)
    priority: str = Field(default='medium')

    @validator('priority')
    def validate_priority_field(cls, v):
        if v not in ['low', 'medium', 'high', 'urgent']:
            raise ValueError('Invalid priority level')
        return v

    @validator('subject')
    def sanitize_subject_field(cls, v):
        return sanitize_string(v, max_length=200)


def validate_json_payload(data: dict, required_fields: List[str]) -> tuple[bool, Optional[str]]:
    """
    Validate JSON payload has required fields.
    """
    if not isinstance(data, dict):
        return False, "Invalid JSON payload"

    missing_fields = [field for field in required_fields if field not in data or not data[field]]
    if missing_fields:
        return False, f"Missing required fields: {', '.join(missing_fields)}"

    return True, None
