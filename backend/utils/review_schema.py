"""
Canonical Review Result Schema Definition (Phase 1)
Defines the one true review_result structure for the AI Code Reviewer application.

All review documents must conform to this schema to ensure consistency
between backend processing, frontend display, and API responses.
"""

from typing import Dict, Any, List, Optional
from dataclasses import dataclass, asdict


@dataclass
class ReviewResultSchema:
    """
    Canonical schema for review_result field in code_reviews collection.

    This is the single source of truth for review result structure.
    All migrations and validations should reference this schema.
    """

    # Summary information
    summary: str

    # AI suggestions (unified list for all feedback types)
    aiSuggestions: List[Dict[str, Any]]

    # Issues list (for backward compatibility)
    issues: List[Dict[str, Any]]

    # Improved code snippet
    improvedCode: str

    # Test suggestions
    test_suggestions: List[Dict[str, Any]]

    # Overall score (0-100)
    overall_score: int

    # Raw AI response for debugging
    ai_response: str

    # Review metadata
    review_type: str
    language: str

    # Detailed scorecard
    scorecard: Dict[str, Any]

    # Detailed explanations by category
    detailed_explanations: Dict[str, Any]

    # Predictive analytics
    predictive_analytics: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary, ensuring all required fields exist."""
        result = asdict(self)
        # Ensure defaults for required lists
        result.setdefault('aiSuggestions', [])
        result.setdefault('issues', [])
        result.setdefault('test_suggestions', [])
        result.setdefault('scorecard', self._default_scorecard())
        result.setdefault('detailed_explanations', self._default_detailed_explanations())
        result.setdefault('predictive_analytics', self._default_predictive_analytics())
        return result

    @staticmethod
    def _default_scorecard() -> Dict[str, Any]:
        """Default scorecard structure."""
        return {
            'code_quality': 0,
            'maintainability': 0,
            'security': 0,
            'performance': 0,
            'readability': 0,
            'best_practices': 0,
            'overall_score': 0
        }

    @staticmethod
    def _default_detailed_explanations() -> Dict[str, Any]:
        """Default detailed_explanations structure."""
        return {
            'code_structure': {'functions_count': 0, 'classes_count': 0, 'explanation': 'No analysis available'},
            'security_considerations': {'issues_count': 0, 'issues': [], 'explanation': 'No analysis available'},
            'performance_notes': {'issues_count': 0, 'issues': [], 'explanation': 'No analysis available'},
            'best_practices': {'issues_count': 0, 'issues': [], 'explanation': 'No analysis available'},
            'readability_assessment': {'issues_count': 0, 'issues': [], 'explanation': 'No analysis available'},
            'maintainability_tips': {'issues_count': 0, 'issues': [], 'explanation': 'No analysis available'}
        }

    @staticmethod
    def _default_predictive_analytics() -> Dict[str, Any]:
        """Default predictive_analytics structure."""
        return {
            'bugAnalysis': {'bugLikelihood': 0.0, 'riskLevel': 'Low'},
            'maintainabilityAnalysis': {'maintainabilityScore': 0.0, 'grade': 'F'},
            'technicalDebtAnalysis': {'technicalDebtRatio': 0.0, 'debtLevel': 'Low'},
            'codeMetrics': {
                'linesOfCode': 0,
                'numFunctions': 0,
                'cyclomaticComplexity': 0,
                'commentRatio': 0.0
            }
        }

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> 'ReviewResultSchema':
        """
        Create ReviewResultSchema from dictionary, filling in missing fields with defaults.

        Args:
            data: Dictionary containing review result data

        Returns:
            ReviewResultSchema instance
        """
        # Ensure we have required fields with defaults
        scorecard = data.get('scorecard', {})
        detailed_explanations = data.get('detailed_explanations', {})
        predictive_analytics = data.get('predictive_analytics', {})

        # Use stored scorecard only if it has at least one positive score.
        # An empty dict {} (stored when the worker had no results) is treated as
        # "not available" and replaced with the default zeros placeholder.
        # This preserves real non-zero scores from the AI while giving the frontend
        # a consistent structure when no scores exist.
        has_real_scores = isinstance(scorecard, dict) and any(
            isinstance(v, (int, float)) and v > 0 for v in scorecard.values()
        )

        return ReviewResultSchema(
            summary=data.get('summary', 'Review not completed'),
            aiSuggestions=data.get('aiSuggestions', []),
            issues=data.get('issues', []),
            improvedCode=data.get('improvedCode', ''),
            test_suggestions=data.get('test_suggestions', []),
            overall_score=data.get('overall_score', 0),
            ai_response=data.get('ai_response', ''),
            review_type=data.get('review_type', 'quick'),
            language=data.get('language', 'python'),
            scorecard=scorecard if has_real_scores else ReviewResultSchema._default_scorecard(),
            detailed_explanations=detailed_explanations if detailed_explanations else ReviewResultSchema._default_detailed_explanations(),
            predictive_analytics=predictive_analytics if predictive_analytics else ReviewResultSchema._default_predictive_analytics()
        )


def validate_review_result(data: Dict[str, Any]) -> tuple[bool, List[str]]:
    """
    Validate that review_result conforms to canonical schema.

    Args:
        data: Dictionary to validate

    Returns:
        Tuple of (is_valid, list_of_errors)
    """
    errors = []

    # Check required top-level fields
    required_fields = [
        'summary', 'aiSuggestions', 'issues', 'improvedCode',
        'test_suggestions', 'overall_score', 'ai_response',
        'review_type', 'language', 'scorecard',
        'detailed_explanations', 'predictive_analytics'
    ]

    for field in required_fields:
        if field not in data:
            errors.append(f"Missing required field: {field}")

    # Validate types
    if 'overall_score' in data and not isinstance(data['overall_score'], (int, float)):
        errors.append("overall_score must be a number")

    if 'aiSuggestions' in data and not isinstance(data['aiSuggestions'], list):
        errors.append("aiSuggestions must be a list")

    if 'scorecard' in data and not isinstance(data['scorecard'], dict):
        errors.append("scorecard must be a dict")

    # Validate aiSuggestions structure if present
    if 'aiSuggestions' in data and isinstance(data['aiSuggestions'], list):
        for i, suggestion in enumerate(data['aiSuggestions']):
            if not isinstance(suggestion, dict):
                errors.append(f"aiSuggestions[{i}] must be a dict")
                continue

            # Check for expected fields (optional but recommended)
            if 'description' not in suggestion:
                # Not an error, but log for improvement
                pass

    # Validate scorecard structure if present
    if 'scorecard' in data and isinstance(data['scorecard'], dict):
        scorecard = data['scorecard']
        if 'overall_score' in scorecard and not isinstance(scorecard['overall_score'], (int, float)):
            errors.append("scorecard.overall_score must be a number")

    return len(errors) == 0, errors


def normalize_legacy_review(doc: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normalize legacy review documents to canonical schema.

    This function handles the migration from old top-level fields
    (bugs, suggestions, etc.) to the canonical review_result structure.

    Args:
        doc: Review document from MongoDB

    Returns:
        Canonical review_result dictionary
    """
    # If already has review_result, ensure it's valid
    if 'review_result' in doc:
        return ReviewResultSchema.from_dict(doc['review_result']).to_dict()

    # Otherwise, build from legacy fields
    scorecard = doc.get('scorecard', {})
    ai_suggestions = []

    # Convert suggestions to aiSuggestions
    for suggestion in doc.get('suggestions', []):
        ai_suggestions.append({
            'type': suggestion.get('category', 'general'),
            'description': suggestion.get('suggestion', ''),
            'explanation': suggestion.get('example', ''),
            'severity': 'info',
            'line_number': None,
            'suggestedFix': suggestion.get('example', '')
        })

    # Convert bugs to aiSuggestions
    for bug in doc.get('bugs', []):
        ai_suggestions.append({
            'type': 'bug',
            'description': bug.get('description', ''),
            'explanation': bug.get('suggestion', ''),
            'severity': bug.get('severity', 'medium'),
            'line_number': bug.get('line_number'),
            'suggestedFix': bug.get('suggestion', '')
        })

    has_real_scores = isinstance(scorecard, dict) and any(
        isinstance(v, (int, float)) and v > 0 for v in scorecard.values()
    )

    return ReviewResultSchema(
        summary='Review completed' if doc.get('status') == 'completed' else 'Review not completed',
        aiSuggestions=ai_suggestions,
        issues=[],
        improvedCode=doc.get('code', ''),
        test_suggestions=[],
        overall_score=scorecard.get('overall_score', 0),
        ai_response=doc.get('raw_ai_response', ''),
        review_type=doc.get('review_type', 'quick'),
        language=doc.get('language', 'python'),
        scorecard=scorecard if has_real_scores else ReviewResultSchema._default_scorecard(),
        detailed_explanations=ReviewResultSchema._default_detailed_explanations(),
        predictive_analytics=doc.get('predictive_analytics', ReviewResultSchema._default_predictive_analytics())
    ).to_dict()
