"""
Request/Response DTOs (Data Transfer Objects)
Validation schemas for API requests and responses
"""
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field, validator


class PaginationParams(BaseModel):
    """Pagination parameters"""
    page: int = Field(1, ge=1, description="Page number")
    per_page: int = Field(20, ge=1, le=100, description="Items per page")

    @property
    def skip(self) -> int:
        """Calculate skip value for pagination"""
        return (self.page - 1) * self.per_page


class PaginatedResponse(BaseModel):
    """Generic paginated response"""
    items: List
    total: int
    page: int
    per_page: int
    pages: int

    class Config:
        arbitrary_types_allowed = True


# ==================== User Schemas ====================

class UserBaseSchema(BaseModel):
    """Base user schema"""
    email: EmailStr
    first_name: str = Field(..., min_length=1, max_length=50)
    last_name: str = Field(..., min_length=1, max_length=50)
    role: str = 'user'

    class Config:
        json_encoders = {
            str: lambda v: v.strip()
        }


class UserCreateSchema(UserBaseSchema):
    """User registration schema"""
    password: str = Field(..., min_length=6, max_length=128)

    @validator('password')
    def validate_password_strength(cls, v):
        """Validate password strength"""
        if len(v) < 6:
            raise ValueError('Password must be at least 6 characters long')
        # Can add more password validation here
        return v


class UserUpdateSchema(BaseModel):
    """User profile update schema"""
    first_name: Optional[str] = Field(None, min_length=1, max_length=50)
    last_name: Optional[str] = Field(None, min_length=1, max_length=50)
    email: Optional[EmailStr] = None
    bio: Optional[str] = None
    email_notifications: Optional[bool] = None
    push_notifications: Optional[bool] = None
    sms_notifications: Optional[bool] = None
    profile_visibility: Optional[str] = 'public'
    two_factor_auth: Optional[bool] = False
    theme: Optional[str] = 'light'
    language_preference: Optional[str] = 'en'
    current_password: Optional[str] = None
    new_password: Optional[str] = None

    @validator('profile_visibility')
    def validate_visibility(cls, v):
        """Validate profile visibility"""
        if v and v not in ['public', 'private', 'friends']:
            raise ValueError('profile_visibility must be one of: public, private, friends')
        return v

    @validator('theme')
    def validate_theme(cls, v):
        """Validate theme preference"""
        if v and v not in ['light', 'dark', 'auto']:
            raise ValueError('theme must be one of: light, dark, auto')
        return v

    @validator('new_password')
    def validate_new_password(cls, v, values):
        """Validate new password"""
        if v and len(v) < 6:
            raise ValueError('New password must be at least 6 characters long')
        return v


class UserResponseSchema(BaseModel):
    """User response schema"""
    id: str
    email: str
    first_name: str
    last_name: str
    role: str
    bio: str = ''
    email_notifications: bool = True
    push_notifications: bool = False
    sms_notifications: bool = False
    profile_visibility: str = 'public'
    two_factor_auth: bool = False
    theme: str = 'light'
    language_preference: str = 'en'
    created_at: Optional[str] = None
    last_login_at: Optional[str] = None

    class Config:
        orm_mode = True


class LoginSchema(BaseModel):
    """Login request schema"""
    email: EmailStr
    password: str


class LoginResponseSchema(BaseModel):
    """Login response schema"""
    access_token: str
    user: UserResponseSchema


# ==================== Code Review Schemas ====================

class CodeSubmissionCreateSchema(BaseModel):
    """Code submission creation schema"""
    project_id: Optional[str] = None
    title: str = Field(..., min_length=1, max_length=200)
    code: str = Field(..., min_length=1)
    language: str = Field('python', description="Programming language")
    review_type: str = 'quick'
    file_name: Optional[str] = None
    file_path: Optional[str] = None
    is_draft: bool = False


class CodeSubmissionResponseSchema(BaseModel):
    """Code submission response schema"""
    id: str
    user_id: str
    project_id: Optional[str]
    title: str
    code: str
    language: str
    review_type: str
    status: str
    created_at: str
    updated_at: Optional[str] = None
    completed_at: Optional[str] = None

    class Config:
        orm_mode = True


class ReviewRequestSchema(BaseModel):
    """AI review request schema"""
    code: str = Field(..., min_length=1)
    language: str = Field('python')
    review_type: str = Field('quick', description="Type of review: quick, full, security")
    context: Optional[str] = None


class ReviewResponseSchema(BaseModel):
    """Review response schema"""
    id: str
    submission_id: str
    review_type: str
    ai_suggestions: List[dict]
    improved_code: Optional[str]
    scorecard: dict
    created_at: str

    class Config:
        orm_mode = True


# ==================== Project Schemas ====================

class ProjectCreateSchema(BaseModel):
    """Project creation schema"""
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None


class ProjectUpdateSchema(BaseModel):
    """Project update schema"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    is_active: Optional[bool] = None


class ProjectResponseSchema(BaseModel):
    """Project response schema"""
    id: str
    user_id: str
    name: str
    description: Optional[str]
    is_active: bool
    created_at: str
    updated_at: str

    class Config:
        orm_mode = True


# ==================== GitHub Schemas ====================

class GitHubConnectSchema(BaseModel):
    """GitHub connection schema"""
    token: str = Field(..., pattern=r'^ghp_', description="GitHub personal access token")


class GitHubRepoResponseSchema(BaseModel):
    """GitHub repository response schema"""
    id: str
    name: str
    full_name: str
    private: bool
    language: Optional[str]
    description: Optional[str]
    url: str


# ==================== Common Schemas ====================

class MessageResponseSchema(BaseModel):
    """Generic message response"""
    message: str
    success: bool = True


class ErrorResponseSchema(BaseModel):
    """Error response schema"""
    error: str
    detail: Optional[str] = None


class ValidationErrorResponseSchema(BaseModel):
    """Validation error response schema"""
    errors: dict
