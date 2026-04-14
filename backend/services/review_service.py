"""
Code review service for the AI Code Reviewer application
Handles code review submissions, AI processing, and review results
"""

from typing import Dict, Any, List, Optional, Generator
import json
import re
from datetime import datetime

from services.base_service import BaseService
from repositories.review_repository import ReviewRepository
from utils.ai_review import perform_ai_code_review, get_groq_client
from utils.predictive_analytics import predictor
from exceptions.service_exceptions import (
    ValidationError,
    NotFoundError,
    ExternalServiceError,
    AIProcessingError
)
from exceptions.custom_exceptions import CodeReviewError
from utils.mongodb_utils import get_current_ist_time


class ReviewService(BaseService):
    """Service for code review operations"""

    def __init__(self, review_repository: ReviewRepository):
        """Initialize code review service"""
        super().__init__(review_repository)
        self.max_code_length = 100000  # 100KB max code size
        self.supported_languages = ['python', 'java', 'cpp', 'javascript', 'php', 'html', 'css', 'sql']
        self.supported_review_types = ['quick', 'deep', 'security', 'performance', 'bugfix']

    def _validate_data_format(self, data: Dict[str, Any]) -> None:
        """Validate review data format"""
        super()._validate_data_format(data)

        if 'code' in data:
            self._validate_code(data['code'])

        if 'language' in data:
            self._validate_language(data['language'])

        if 'review_type' in data:
            self._validate_review_type(data['review_type'])

        if 'title' in data and data['title']:
            self._validate_title(data['title'])

    def _validate_code(self, code: str) -> None:
        """Validate code input"""
        if not code or not isinstance(code, str):
            raise ValidationError("Code is required")

        code = code.strip()
        if len(code) == 0:
            raise ValidationError("Code cannot be empty")

        if len(code) > self.max_code_length:
            raise ValidationError(f"Code must be less than {self.max_code_length} characters")

        # Check for basic code structure
        if not re.search(r'[a-zA-Z]', code):
            raise ValidationError("Code must contain at least one letter")

    def _validate_language(self, language: str) -> None:
        """Validate programming language"""
        if not language or not isinstance(language, str):
            raise ValidationError("Language is required")

        language = language.strip().lower()
        if language not in self.supported_languages:
            raise ValidationError(f"Unsupported language: {language}")

    def _validate_review_type(self, review_type: str) -> None:
        """Validate review type"""
        if not review_type or not isinstance(review_type, str):
            raise ValidationError("Review type is required")

        review_type = review_type.strip().lower()
        if review_type not in self.supported_review_types:
            raise ValidationError(f"Unsupported review type: {review_type}")

    def _validate_title(self, title: str) -> None:
        """Validate title"""
        if not title or not isinstance(title, str):
            raise ValidationError("Title is required")

        title = title.strip()
        if len(title) < 3:
            raise ValidationError("Title must be at least 3 characters long")

        if len(title) > 200:
            raise ValidationError("Title must be less than 200 characters long")

        # Check for offensive language
        offensive_words = ['spam', 'scam', 'fraud', 'hack', 'malware', 'virus']
        if any(word in title.lower() for word in offensive_words):
            raise ValidationError("Title contains inappropriate content")

    def create(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new code review submission"""
        self._validate_required_fields(data, ['user_id', 'code', 'language', 'review_type'])
        self._validate_data_format(data)

        # Sanitize and prepare data
        sanitized_data = self._sanitize_input(data)
        sanitized_data['status'] = 'submitted'
        sanitized_data['created_at'] = get_current_ist_time()
        sanitized_data['updated_at'] = get_current_ist_time()

        # Set default values
        if 'is_draft' not in sanitized_data:
            sanitized_data['is_draft'] = False

        try:
            review_id = self.repository.create(sanitized_data)

            self._log_action("review_submitted", sanitized_data['user_id'], review_id, {
                'language': sanitized_data['language'],
                'review_type': sanitized_data['review_type'],
                'is_draft': sanitized_data['is_draft']
            })

            return self._create_success_response(
                {'submission_id': review_id},
                "Code review submitted successfully"
            )
        except Exception as error:
            self._log_action("review_submission_failed", sanitized_data['user_id'], None, {
                'error': str(error),
                'language': sanitized_data['language'],
                'review_type': sanitized_data['review_type']
            })
            raise error

    def get_by_id(self, entity_id: str) -> Optional[Dict[str, Any]]:
        """Get review by ID"""
        self._validate_entity_id(entity_id)
        review = self.repository.find_by_id(entity_id)
        if not review:
            raise NotFoundError("Review not found")
        return review

    def get_all(self, filters: Optional[Dict[str, Any]] = None,
               limit: int = None, skip: int = None) -> List[Dict[str, Any]]:
        """Get all reviews with optional filters"""
        self._validate_pagination(limit, skip)
        return self.repository.find_by_filter(filters or {}, limit, skip)

    def update(self, entity_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Update review information"""
        self._validate_entity_id(entity_id)
        review = self.get_by_id(entity_id)

        # Check authorization
        self._check_authorization(review['user_id'], "update", entity_id)

        # Validate and sanitize data
        sanitized_data = self._sanitize_input(data)
        self._validate_data_format(sanitized_data)

        try:
            updated = self.repository.update(entity_id, sanitized_data)
            if not updated:
                raise NotFoundError("Review not found or update failed")

            updated_review = self.get_by_id(entity_id)

            self._log_action("review_updated", review['user_id'], entity_id, {
                'updated_fields': list(sanitized_data.keys())
            })

            return self._create_success_response(
                updated_review,
                "Review updated successfully"
            )
        except Exception as error:
            self._log_action("review_update_failed", review['user_id'], entity_id, {
                'error': str(error)
            })
            raise error

    def delete(self, entity_id: str) -> bool:
        """Delete review"""
        self._validate_entity_id(entity_id)
        review = self.get_by_id(entity_id)

        # Check authorization
        self._check_authorization(review['user_id'], "delete", entity_id)

        try:
            deleted = self.repository.delete(entity_id)
            if not deleted:
                raise NotFoundError("Review not found or deletion failed")

            self._log_action("review_deleted", review['user_id'], entity_id, {
                'language': review['language'],
                'review_type': review['review_type']
            })

            return True
        except Exception as error:
            self._log_action("review_deletion_failed", review['user_id'], entity_id, {
                'error': str(error)
            })
            raise error

    def get_user_reviews(self, user_id: str, limit: int = None, skip: int = None) -> List[Dict[str, Any]]:
        """Get reviews for a specific user"""
        self._validate_entity_id(user_id)
        self._validate_pagination(limit, skip)
        return self.repository.find_by_user_id(user_id, limit, skip)

    def get_review_stats(self, user_id: str = None) -> Dict[str, Any]:
        """Get review statistics"""
        return self.repository.get_review_stats(user_id)

    def get_user_reviews_with_stats(self, user_id: str, limit: int = None, skip: int = None) -> Dict[str, Any]:
        """
        Get user reviews with stats in single $facet query (Performance Optimization)

        This method combines data retrieval and statistics into a single database operation,
        reducing round-trips from 2 to 1.

        Returns:
            Dict with keys: submissions, total, stats
        """
        self._validate_entity_id(user_id)
        self._validate_pagination(limit, skip)
        return self.repository.get_user_reviews_with_stats(user_id, limit, skip)

    def trigger_ai_review(self, review_id: str) -> Dict[str, Any]:
        """Trigger AI code review for a submission"""
        self._validate_entity_id(review_id)
        review = self.get_by_id(review_id)

        # Check authorization
        self._check_authorization(review['user_id'], "trigger_ai_review", review_id)

        # Check if review is already completed
        if review['status'] == 'completed':
            return self._create_success_response(
                review,
                "Review already completed"
            )

        try:
            # Update status to processing
            self.repository.update_review_status(review_id, 'processing')

            # Perform AI review
            ai_result = self._perform_ai_analysis(review)

            # Save results
            self.repository.save_review_result(review_id, ai_result)

            # Update status to completed
            self.repository.update_review_status(review_id, 'completed')

            self._log_action("ai_review_completed", review['user_id'], review_id, {
                'review_type': review['review_type'],
                'language': review['language']
            })

            return self._create_success_response(
                {
                    'review_id': review_id,
                    'result': ai_result,
                    'status': 'completed'
                },
                "AI review completed successfully"
            )
        except Exception as error:
            # Update status to failed
            self.repository.update_review_status(review_id, 'failed')

            self._log_action("ai_review_failed", review['user_id'], review_id, {
                'error': str(error),
                'review_type': review['review_type'],
                'language': review['language']
            })

            raise AIProcessingError(f"AI review failed: {str(error)}")

    def _perform_ai_analysis(self, review: Dict[str, Any]) -> Dict[str, Any]:
        """Perform AI code analysis"""
        try:
            client = get_groq_client()
            if not client:
                # Fallback to basic analysis
                return self._perform_fallback_analysis(review)

            # Perform AI review
            result = perform_ai_code_review(
                review['code'],
                review['language'],
                review['review_type'],
                stream=False
            )

            # Add predictive analytics
            predictive_result = predictor.get_predictive_analytics(review['code'])

            # Combine results
            combined_result = {
                'review_data': result,
                'predictive_analysis': predictive_result,
                'scorecard': self._generate_scorecard(result, predictive_result),
                'completed_at': get_current_ist_time()
            }

            return combined_result

        except Exception as error:
            raise AIProcessingError(f"AI analysis failed: {str(error)}")

    def _perform_fallback_analysis(self, review: Dict[str, Any]) -> Dict[str, Any]:
        """Perform fallback analysis when AI service is unavailable"""
        basic_issues = self._analyze_basic_issues(review['code'], review['language'])
        predictive_result = predictor.get_predictive_analytics(review['code'])

        return {
            'review_data': {
                'summary': 'Basic analysis performed (AI service unavailable)',
                'issues': basic_issues,
                'suggestions': ['AI service is currently unavailable. Please try again later.']
            },
            'predictive_analysis': predictive_result,
            'scorecard': self._generate_scorecard(basic_issues, predictive_result),
            'completed_at': get_current_ist_time()
        }

    def _analyze_basic_issues(self, code: str, language: str) -> List[Dict[str, Any]]:
        """Perform basic code analysis"""
        issues = []

        # Check for common issues
        lines = code.split('\n')
        for i, line in enumerate(lines, 1):
            line = line.strip()

            # Check for TODO comments
            if 'TODO' in line.upper():
                issues.append({
                    'type': 'todo',
                    'line': i,
                    'message': 'TODO comment found',
                    'severity': 'info'
                })

            # Check for FIXME comments
            if 'FIXME' in line.upper():
                issues.append({
                    'type': 'fixme',
                    'line': i,
                    'message': 'FIXME comment found',
                    'severity': 'warning'
                })

            # Check for debug prints
            if any(debug in line for debug in ['print(', 'console.log(', 'debug(', 'log.']):
                issues.append({
                    'type': 'debug',
                    'line': i,
                    'message': 'Debug statement found',
                    'severity': 'warning'
                })

        # Language-specific checks
        if language == 'python':
            issues.extend(self._check_python_issues(code))
        elif language == 'javascript':
            issues.extend(self._check_javascript_issues(code))

        return issues

    def _check_python_issues(self, code: str) -> List[Dict[str, Any]]:
        """Check Python-specific issues"""
        issues = []
        lines = code.split('\n')

        for i, line in enumerate(lines, 1):
            line = line.strip()

            # Check for unused imports (basic detection)
            if line.startswith('import ') and ' as ' not in line:
                import_name = line.split()[1].split('.')[0]
                if import_name not in code:
                    issues.append({
                        'type': 'unused_import',
                        'line': i,
                        'message': f'Potential unused import: {import_name}',
                        'severity': 'info'
                    })

        return issues

    def _check_javascript_issues(self, code: str) -> List[Dict[str, Any]]:
        """Check JavaScript-specific issues"""
        issues = []
        lines = code.split('\n')

        for i, line in enumerate(lines, 1):
            line = line.strip()

            # Check for var usage (prefer let/const)
            if line.startswith('var '):
                issues.append({
                    'type': 'var_usage',
                    'line': i,
                    'message': 'Consider using let or const instead of var',
                    'severity': 'info'
                })

        return issues

    def _generate_scorecard(self, result: Dict[str, Any], predictive_result: Dict[str, Any]) -> Dict[str, Any]:
        """Generate scorecard for review"""
        scorecard = {}

        # Calculate quality score
        quality_score = 85  # Default
        if 'issues' in result:
            issue_count = len(result['issues'])
            quality_score = max(60, 100 - (issue_count * 5))

        # Calculate maintainability score
        maintainability_score = predictive_result.get('maintainability_analysis', {}).get('maintainability_score', 75) * 100

        # Calculate bug likelihood score
        bug_likelihood = predictive_result.get('bug_analysis', {}).get('bug_likelihood', 0.1) * 100
        bug_score = max(0, 100 - bug_likelihood)

        # Calculate technical debt score
        tech_debt = predictive_result.get('technical_debt_analysis', {}).get('technical_debt_ratio', 0) * 100
        tech_debt_score = max(0, 100 - tech_debt)

        scorecard = {
            'code_quality': int(quality_score),
            'maintainability': int(maintainability_score),
            'bug_likelihood': int(bug_score),
            'technical_debt': int(tech_debt_score),
            'overall_score': int((quality_score + maintainability_score + bug_score + tech_debt_score) / 4)
        }

        # Add grade
        overall_score = scorecard['overall_score']
        if overall_score >= 90:
            scorecard['grade'] = 'A'
        elif overall_score >= 80:
            scorecard['grade'] = 'B'
        elif overall_score >= 70:
            scorecard['grade'] = 'C'
        elif overall_score >= 60:
            scorecard['grade'] = 'D'
        else:
            scorecard['grade'] = 'F'

        return scorecard

    def get_recent_reviews(self, limit: int = 10, user_id: str = None) -> List[Dict[str, Any]]:
        """Get recent reviews"""
        self._validate_pagination(limit)
        return self.repository.get_recent_reviews(limit, user_id)

    def get_draft_reviews(self, user_id: str, limit: int = None, skip: int = None) -> List[Dict[str, Any]]:
        """Get draft reviews for a user"""
        self._validate_entity_id(user_id)
        self._validate_pagination(limit, skip)
        return self.repository.find_draft_reviews(user_id, limit, skip)

    def save_draft(self, user_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Save a draft review"""
        self._validate_entity_id(user_id)
        self._validate_data_format(data)

        sanitized_data = self._sanitize_input(data)
        sanitized_data.update({
            'user_id': user_id,
            'is_draft': True,
            'created_at': get_current_ist_time(),
            'updated_at': get_current_ist_time()
        })

        try:
            draft_id = self.repository.create(sanitized_data)

            self._log_action("draft_saved", user_id, draft_id, {
                'language': sanitized_data['language'],
                'review_type': sanitized_data['review_type']
            })

            return self._create_success_response(
                {'draft_id': draft_id},
                "Draft saved successfully"
            )
        except Exception as error:
            self._log_action("draft_save_failed", user_id, None, {
                'error': str(error)
            })
            raise error

    def search_reviews(self, search_term: str, user_id: str = None,
                     limit: int = None, skip: int = None) -> List[Dict[str, Any]]:
        """Search reviews"""
        self._validate_pagination(limit, skip)
        return self.repository.search_reviews(search_term, user_id, limit, skip)