"""
Application Configuration
Centralized configuration management for the application
"""
import os
from typing import List
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Application configuration"""

    # Flask
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')  # must be overridden in production
    DEBUG = os.getenv('DEBUG', 'False') == 'True'
    TESTING = os.getenv('TESTING', 'False') == 'True'

    # Server
    HOST = os.getenv('HOST', '0.0.0.0')
    PORT = int(os.getenv('PORT', 5000))

    # Database
    MONGODB_URI = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/aicode_reviewer_db')
    DATABASE_NAME = os.getenv('DATABASE_NAME', 'aicode_reviewer_db')

    # JWT
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', SECRET_KEY)
    JWT_ACCESS_TOKEN_EXPIRES = int(os.getenv('JWT_ACCESS_TOKEN_EXPIRES', 1800))  # 30 minutes
    JWT_ALGORITHM = 'HS256'

    # Redis
    REDIS_URL = os.getenv('REDIS_URL', 'redis://localhost:6379/0')

    # OpenAI
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', '')
    OPENAI_MODEL = os.getenv('OPENAI_MODEL', 'gpt-4')
    OPENAI_TEMPERATURE = float(os.getenv('OPENAI_TEMPERATURE', '0.3'))
    OPENAI_MAX_TOKENS = int(os.getenv('OPENAI_MAX_TOKENS', 4000))

    # Anthropic
    ANTHROPIC_API_KEY = os.getenv('ANTHROPIC_API_KEY', '')

    # GitHub
    GITHUB_CLIENT_ID = os.getenv('GITHUB_CLIENT_ID', '')
    GITHUB_CLIENT_SECRET = os.getenv('GITHUB_CLIENT_SECRET', '')

    # CORS — never default to wildcard; list explicit origins
    CORS_ORIGINS = [o.strip() for o in os.getenv('CORS_ORIGINS', 'http://localhost:3000').split(',') if o.strip()]

    # File Upload
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB
    ALLOWED_EXTENSIONS = ['py', 'js', 'ts', 'java', 'cpp', 'c', 'h', 'cs', 'go', 'rs']

    # Rate Limiting
    RATE_LIMIT_ENABLED = os.getenv('RATE_LIMIT_ENABLED', 'True') == 'True'
    RATE_LIMIT_DEFAULT = os.getenv('RATE_LIMIT_DEFAULT', '100/hour')

    # Pagination
    DEFAULT_PAGE_SIZE = int(os.getenv('DEFAULT_PAGE_SIZE', 20))
    MAX_PAGE_SIZE = int(os.getenv('MAX_PAGE_SIZE', 100))

    # Admin
    ADMIN_EMAIL = os.getenv('ADMIN_EMAIL', 'admin@codereviewer.com')

    @classmethod
    def validate(cls):
        """Validate required configuration"""
        errors = []

        if not cls.MONGODB_URI:
            errors.append('MONGODB_URI is required')

        if not cls.JWT_SECRET_KEY or len(cls.JWT_SECRET_KEY) < 32:
            errors.append('JWT_SECRET_KEY must be at least 32 characters')

        if errors:
            raise ValueError(f'Configuration errors: {", ".join(errors)}')

        return True


class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True


class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False


class TestingConfig(Config):
    """Testing configuration"""
    TESTING = True
    MONGODB_URI = os.getenv('TEST_MONGODB_URI', 'mongodb://localhost:27017/aicode_reviewer_test')


config_by_env = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig
}


def get_config(env='development') -> Config:
    """Get configuration based on environment"""
    env = os.getenv('FLASK_ENV', env)
    return config_by_env.get(env, DevelopmentConfig)()
