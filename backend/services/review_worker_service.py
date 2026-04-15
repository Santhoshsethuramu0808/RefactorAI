"""
Background Worker Service for AI Code Reviews (flow.md v1.3.0 specification)

Handles asynchronous AI code review processing with:
- Groq API integration with 60s timeout
- Exponential backoff retry (max 3 retries: 1s, 2s, 4s)
- Phase tracking for SSE updates
- Malformed JSON handling
- Worker monitoring (watchdog integration)
- DEMO MODE: Fast mock responses for demonstration
"""

import json
import time
import os
from datetime import datetime, timedelta, timezone
from bson import ObjectId
import threading
from queue import Queue
import logging

# Groq API
from groq import Groq
from groq.types.chat import ChatCompletion

# MongoDB utilities
from utils.mongodb_utils import (
    get_code_reviews_collection,
    update_code_review_status,
    rollback_quota_atomic
)

# Demo mode check
DEMO_MODE = os.getenv('DEMO_MODE', 'false').lower() == 'true'

# Import demo config if available
if DEMO_MODE:
    try:
        from config.demo import (
            get_demo_review_result,
            get_demo_code_sample
        )
    except ImportError:
        DEMO_MODE = False


# Configuration from flow.md
GROQ_TIMEOUT = 60  # 60 seconds per request
MAX_RETRIES = 3
RETRY_DELAYS = [1, 2, 4]  # Exponential backoff: 1s, 2s, 4s
WORKER_TIMEOUT_MINUTES = 2  # 2 minutes before watchdog fails the review

# Review phases
REVIEW_PHASES = [
    ("initializing", "Initializing AI review..."),
    ("structure_analysis", "Analyzing code structure..."),
    ("bug_detection", "Detecting potential bugs..."),
    ("security_scan", "Scanning for security issues..."),
    ("performance_analysis", "Analyzing performance..."),
    ("generating_suggestions", "Generating improvement suggestions..."),
    ("calculating_score", "Calculating quality score..."),
    ("finalizing", "Finalizing review...")
]


class ReviewWorkerService:
    """Service for processing AI code reviews in background threads"""

    def __init__(self):
        self.workers = {}  # Track active workers
        self.worker_queue = Queue()
        self.logger = logging.getLogger("refactorai.review_worker")

    def get_groq_client(self):
        """Get Groq API client"""
        import os
        api_key = os.getenv('GROQ_API_KEY')
        if not api_key:
            return None
        return Groq(api_key=api_key)

    def start_review_worker(self, review_id):
        """
        Start a background worker for a code review

        Args:
            review_id: MongoDB ObjectId or string ID of the review

        Returns:
            bool: True if worker started successfully
        """
        # Convert to ObjectId if needed
        if isinstance(review_id, str):
            try:
                review_id = ObjectId(review_id)
            except Exception:
                self.logger.warning(f"Invalid review_id passed to start_review_worker: {review_id}")
                return False

        # Check if review exists and is in processing state
        review = get_code_reviews_collection().find_one({'_id': review_id})
        if not review or review.get('status') != 'processing':
            self.logger.warning(f"Review not eligible for worker start: id={review_id}, status={review.get('status') if review else None}")
            return False

        # Set worker timeout (for watchdog)
        timeout_at = datetime.now(timezone.utc) + timedelta(minutes=WORKER_TIMEOUT_MINUTES)
        update_code_review_status(
            str(review_id),
            'processing',
            worker_started_at=datetime.now(timezone.utc),
            worker_timeout_at=timeout_at
        )

        # Start worker thread
        thread = threading.Thread(
            target=self._process_review,
            args=(str(review_id),),
            daemon=True
        )
        thread.start()
        self.workers[str(review_id)] = {
            'thread': thread,
            'started_at': datetime.now(timezone.utc)
        }

        return True

    def _process_review(self, review_id):
        """
        Main worker processing function

        Handles:
        - Phase updates
        - Demo mode: Returns fast mock results
        - Production mode: Calls Groq API with retry logic
        - Malformed JSON handling
        - Status updates
        """
        review_id_str = review_id
        review = get_code_reviews_collection().find_one({'_id': ObjectId(review_id_str)})

        if not review:
            self.logger.warning(f"Review not found in worker processing: id={review_id_str}")
            return

        code = review.get('code', '')
        language = review.get('language', 'python')
        review_type = review.get('review_type', 'basic')
        user_id = review.get('user_id')  # needed for quota rollback on failure

        # ============================================
        # DEMO MODE: Fast mock response
        # ============================================
        if DEMO_MODE:
            try:
                # Import demo config for mock results
                from config.demo import get_demo_review_result

                # Get demo results based on review type
                demo_result = get_demo_review_result(review_type)

                # Phase 1: Initializing
                self._update_phase(review_id_str, 'initializing')

                # Fast progress simulation
                import time
                time.sleep(0.5)  # Simulate "initializing"

                # Phase 2: Structure Analysis
                self._update_phase(review_id_str, 'structure_analysis')
                time.sleep(0.8)

                # Phase 3: Bug Detection
                self._update_phase(review_id_str, 'bug_detection')
                time.sleep(1.0)

                # Phase 4: Security Scan
                self._update_phase(review_id_str, 'security_scan')
                time.sleep(1.0)

                # Phase 5: Performance Analysis
                self._update_phase(review_id_str, 'performance_analysis')
                time.sleep(0.8)

                # Phase 6: Generating Suggestions
                self._update_phase(review_id_str, 'generating_suggestions')
                time.sleep(1.0)

                # Phase 7: Calculating Score
                self._update_phase(review_id_str, 'calculating_score')
                time.sleep(0.5)

                # Phase 8: Finalizing
                self._update_phase(review_id_str, 'finalizing')
                time.sleep(0.3)

                # Store demo results
                self.logger.info(f"DEMO MODE: Using mock results for review_id={review_id_str}")
                update_code_review_status(
                    review_id_str,
                    'completed',
                    model_used='demo-model-v1.0',
                    ai_prompt_version='demo-prompt-v1.0',
                    results=demo_result
                )
                self._send_review_ready_email(review_id_str, user_id, language, demo_result)

                # In-app notification for demo mode
                try:
                    from utils.notifications import store_user_notification
                    score = demo_result.get('scorecard', {}).get('overall_score', 0) if isinstance(demo_result, dict) else 0
                    store_user_notification(
                        user_id=str(user_id),
                        title="Review Complete",
                        message=f"Your code review is ready! Overall score: {score}/100.",
                        notification_type="review_completed",
                        related_id=review_id_str,
                    )
                except Exception:
                    pass
                return
            except Exception as demo_error:
                self.logger.exception(f"Demo mode error for review_id={review_id_str}: {str(demo_error)}")
                update_code_review_status(
                    review_id_str,
                    'failed',
                    error_message=f'Demo processing failed: {str(demo_error)}'
                )
                if user_id:
                    rollback_quota_atomic(str(user_id))
                return

        # ============================================
        # PRODUCTION MODE: Real Groq API calls
        # ============================================
        try:
            # Phase 1: Initializing
            self._update_phase(review_id_str, 'initializing')

            # Phase 2: Structure Analysis
            self._update_phase(review_id_str, 'structure_analysis')

            # Call Groq API with retry logic
            ai_response = self._call_groq_with_retry(code, language, review_type, review_id_str, user_id=str(user_id) if user_id else None)

            if not ai_response:
                # All retries failed
                update_code_review_status(
                    review_id_str,
                    'failed',
                    error_message='AI service unavailable after multiple retries'
                )
                if user_id:
                    rollback_quota_atomic(str(user_id))
                return

            # Phase 3: Parse and validate response
            self._update_phase(review_id_str, 'finalizing')

            # Try to parse JSON response
            try:
                parsed_response = self._parse_ai_response(ai_response)
            except Exception as e:
                # Malformed JSON - handle as per flow.md
                self.logger.exception(f"Failed to parse AI response for review_id={review_id_str}: {str(e)}")
                update_code_review_status(
                    review_id_str,
                    'failed',
                    error_message=f'Invalid AI response format: {str(e)}',
                    raw_ai_response=ai_response
                )
                if user_id:
                    rollback_quota_atomic(str(user_id))
                return

            # Phase 4: Store results
            self._update_phase(review_id_str, 'calculating_score')

            # Extract structured data from parsed response
            results = self._extract_results(parsed_response, code, language)

            # Compute predictive analytics (code metrics, bug likelihood, etc.)
            results['predictive_analytics'] = self._compute_predictive_analytics(code)

            # Compute detailed explanations from the code directly (no AI needed)
            results['detailed_explanations'] = self._compute_detailed_explanations(code, language)

            # Mark as completed
            update_code_review_status(
                review_id_str,
                'completed',
                raw_ai_response=ai_response,
                results=results
            )

            # In-app notification
            try:
                from utils.notifications import store_user_notification
                score = results.get('scorecard', {}).get('overall_score', 0)
                store_user_notification(
                    user_id=str(user_id),
                    title="Review Complete",
                    message=f"Your code review is ready! Overall score: {score}/100.",
                    notification_type="review_completed",
                    related_id=review_id_str,
                )
            except Exception:
                pass

            # Send "review ready" email notification
            self._send_review_ready_email(review_id_str, user_id, language, results)

        except Exception as e:
            # Unexpected error
            self.logger.exception(f"Unexpected worker error for review_id={review_id_str}: {str(e)}")
            update_code_review_status(
                review_id_str,
                'failed',
                error_message=f'Worker error: {str(e)}'
            )
            if user_id:
                rollback_quota_atomic(str(user_id))
        finally:
            # Clean up worker tracking
            if review_id_str in self.workers:
                del self.workers[review_id_str]

    def _send_review_ready_email(self, review_id, user_id, language, results):
        """Send review-ready email + in-app notification (non-blocking, best-effort)."""
        try:
            from utils.mongodb_utils import get_users_collection, get_admins_collection
            from utils.email_service import get_email_service
            from utils.notifications import store_user_notification
            from bson import ObjectId

            uid = ObjectId(str(user_id)) if user_id else None
            if not uid:
                return

            user_doc = get_users_collection().find_one({'_id': uid}, {'email': 1, 'first_name': 1})
            if not user_doc:
                user_doc = get_admins_collection().find_one({'_id': uid}, {'email': 1, 'first_name': 1})

            score = 0
            if isinstance(results, dict):
                sc = results.get('scorecard', {})
                if sc:
                    vals = [v for v in sc.values() if isinstance(v, (int, float))]
                    score = int(sum(vals) / len(vals)) if vals else results.get('overall_score', 0)
                else:
                    score = results.get('overall_score', 0)

            lang_display = (language or 'code').title()

            # In-app notification (always)
            store_user_notification(
                user_id=str(user_id),
                title="Review Complete",
                message=f"Your {lang_display} review is ready. Score: {score}/100.",
                notification_type="review_ready",
                related_id=str(review_id),
            )

            # Email notification (best-effort)
            if user_doc and user_doc.get('email'):
                get_email_service().send_review_ready(
                    to_email=user_doc['email'],
                    review_id=review_id,
                    language=language or 'unknown',
                    score=score,
                    user_name=user_doc.get('first_name'),
                )
        except Exception as exc:
            self.logger.warning("Failed to send review-ready notification: %s", exc)

    def _update_phase(self, review_id, phase):
        """Update the processing phase for SSE tracking"""
        update_code_review_status(review_id, 'processing', phase=phase)

    def _get_model_config(self, review_type):
        """
        Select Groq model and token limit based on review type.
        - quick/basic: fast 8B model, fewer tokens
        - deep/advanced/security: powerful 70B model, more tokens
        """
        normalized = {
            'quick': 'basic', 'basic': 'basic',
            'deep': 'advanced', 'advanced': 'advanced',
            'security': 'security', 'performance': 'advanced',
            'bugfix': 'advanced', 'bug_fix': 'advanced'
        }.get((review_type or '').lower(), 'basic')

        if normalized == 'basic':
            return 'llama-3.1-8b-instant', 1500
        else:
            return os.getenv('GROQ_MODEL', 'llama-3.1-8b-instant'), 2000

    def _get_user_custom_rules(self, user_id: str) -> list:
        """Fetch enabled custom rules for a user."""
        from utils.mongodb_utils import get_custom_rules_collection
        from bson import ObjectId
        try:
            rules = list(get_custom_rules_collection().find({
                'user_id': ObjectId(user_id),
                'enabled': True
            }))
            return [
                {
                    'name': r['name'],
                    'description': r['description'],
                    'severity': r['severity'],
                    'category': r['category']
                }
                for r in rules
            ]
        except Exception:
            return []

    def _call_groq_with_retry(self, code, language, review_type, review_id, user_id=None):
        """
        Call Groq API with exponential backoff retry (flow.md)

        Returns:
            str: AI response text or None if all retries failed
        """
        client = self.get_groq_client()
        if not client:
            return None

        # Fetch user's custom rules and build prompt based on review type
        custom_rules = self._get_user_custom_rules(user_id) if user_id else []
        prompt = self._build_prompt(code, language, review_type, custom_rules=custom_rules)
        model, max_tokens = self._get_model_config(review_type)

        for attempt in range(MAX_RETRIES):
            try:
                # Update phase to show we're calling AI
                if attempt == 0:
                    self._update_phase(review_id, 'bug_detection')
                else:
                    # Retrying...
                    time.sleep(RETRY_DELAYS[attempt - 1])

                # Call Groq API with timeout
                response = client.chat.completions.create(
                    messages=[
                        {
                            "role": "system",
                            "content": "You are an expert code reviewer. Analyze the code and provide detailed feedback in JSON format."
                        },
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    model=model,
                    temperature=0.3,
                    max_tokens=max_tokens,
                    timeout=GROQ_TIMEOUT
                )

                # Extract response content
                ai_content = response.choices[0].message.content

                # Update AI tracking fields
                get_code_reviews_collection().update_one(
                    {'_id': ObjectId(review_id)},
                    {'$set': {
                        'model_used': model,
                        'ai_prompt_version': 'v1.0'
                    }}
                )

                return ai_content

            except Exception as e:
                error_str = str(e)

                # Authentication errors — fail immediately, no retries
                if "401" in error_str or "authentication" in error_str.lower() or "invalid_api_key" in error_str.lower():
                    update_code_review_status(
                        review_id,
                        'failed',
                        error_message='AI service authentication failed: invalid or missing GROQ_API_KEY. Please contact the administrator.'
                    )
                    return None

                if attempt == MAX_RETRIES - 1:
                    # Last retry failed - give up
                    update_code_review_status(
                        review_id,
                        'processing',
                        error_message=f'All retries failed: {error_str}'
                    )
                    return None
                else:
                    # Will retry
                    continue

        return None

    def _build_prompt(self, code, language, review_type, custom_rules=None):
        """Build the AI prompt for code review"""
        # Truncate code before building any prompt — Groq 413s on large payloads.
        # 8 000 chars ≈ 2 000 tokens, leaving headroom for the system prompt + JSON output.
        MAX_CODE_CHARS = int(os.getenv('MAX_CODE_CHARS_PER_CHUNK', '8000'))
        if len(code) > MAX_CODE_CHARS:
            code = code[:MAX_CODE_CHARS] + f"\n\n# ... [truncated {len(code) - MAX_CODE_CHARS} chars — review the visible portion]"

        # Normalize frontend review types to worker prompt templates
        review_type_map = {
            'quick': 'basic',
            'deep': 'advanced',
            'security': 'security',
            'performance': 'advanced',
            'bugfix': 'advanced',
            'bug_fix': 'advanced',
            'basic': 'basic',
            'advanced': 'advanced'
        }
        normalized_review_type = review_type_map.get((review_type or '').lower(), 'basic')

        prompts = {
            'basic': f"""You are a code reviewer. Analyze the {language} code below. Reply with ONLY valid JSON, no extra text.

```{language}
{code}
```

JSON format:
{{
    "summary": "2-3 sentence summary",
    "overall_score": 80,
    "code_quality": 80,
    "security": 80,
    "performance": 80,
    "maintainability": 80,
    "bugs": [{{"line_number": 1, "severity": "medium", "description": "issue", "suggestion": "fix"}}],
    "security_issues": [],
    "performance_issues": [],
    "suggestions": [{{"category": "style", "suggestion": "improvement", "example": "code"}}]
}}""",

            'advanced': f"""Perform a thorough analysis of this {language} code.

Code:
```{language}
{code}
```

Provide a detailed JSON response:
{{
    "summary": "Comprehensive summary",
    "overall_score": 85,
    "code_quality": 80,
    "maintainability": 75,
    "security": 90,
    "performance": 85,
    "bugs": [
        {{"line_number": 10, "severity": "medium", "description": "...", "suggestion": "..."}}
    ],
    "security_issues": [
        {{"type": "...", "severity": "low", "description": "...", "fix_recommendation": "..."}}
    ],
    "performance_issues": [
        {{"type": "...", "impact": "low", "description": "...", "optimization": "..."}}
    ],
    "suggestions": [
        {{"category": "readability", "suggestion": "...", "example": "..."}}
    ]
}}""",

            'security': f"""Perform a security-focused analysis of this {language} code.

Code:
```{language}
{code}
```

Provide a JSON response focusing on security:
{{
    "summary": "Security assessment summary",
    "overall_score": 75,
    "security": 70,
    "bugs": [],
    "security_issues": [
        {{"type": "SQL Injection", "severity": "high", "description": "...", "fix_recommendation": "..."}}
    ],
    "performance_issues": [],
    "suggestions": [
        {{"category": "security", "suggestion": "...", "example": "..."}}
    ]
}}"""
        }

        base_prompt = prompts.get(normalized_review_type, prompts['basic'])

        # Append user-defined custom rules if any are enabled
        if custom_rules:
            base_prompt += f"\n\nCustom Review Rules (user-defined, apply these specifically):\n{json.dumps(custom_rules, indent=2)}"

        return base_prompt

    def _parse_ai_response(self, ai_response):
        """
        Parse AI JSON response with error handling

        Raises:
            ValueError: If response is not valid JSON
        """
        # Try to extract JSON from response
        response_text = ai_response.strip()

        # Look for JSON blocks
        if '```json' in response_text:
            # Extract JSON from code block
            start = response_text.find('```json') + 7
            end = response_text.find('```', start)
            response_text = response_text[start:end].strip()
        elif '```' in response_text:
            # Try extracting from generic code block
            start = response_text.find('```') + 3
            end = response_text.find('```', start)
            response_text = response_text[start:end].strip()

        # Parse JSON
        try:
            return json.loads(response_text)
        except json.JSONDecodeError as e:
            # Try json-repair as fallback
            try:
                import json_repair
                repaired = json_repair.repair_json(response_text, return_objects=True)
                if isinstance(repaired, dict):
                    return repaired
                if isinstance(repaired, str):
                    return json.loads(repaired)
                raise ValueError("json_repair returned unsupported response type")
            except ImportError:
                raise ValueError(f"Invalid JSON: {str(e)}")

    def _extract_results(self, parsed_response, code, language):
        """Extract structured results from parsed AI response"""

        def _safe_score(value, fallback=75):
            """Return a valid 1–100 score; fall back to fallback if missing/zero/invalid."""
            if isinstance(value, (int, float)) and 1 <= value <= 100:
                return int(value)
            return fallback

        # Use overall_score from AI; default to 75 if missing or 0
        overall_score = _safe_score(parsed_response.get('overall_score'), fallback=75)

        scorecard = {
            'overall_score': overall_score,
            'code_quality': _safe_score(parsed_response.get('code_quality'), fallback=overall_score),
            'security': _safe_score(
                parsed_response.get('security', parsed_response.get('security_score')),
                fallback=overall_score
            ),
            'performance': _safe_score(
                parsed_response.get('performance', parsed_response.get('performance_score')),
                fallback=overall_score
            ),
            'maintainability': _safe_score(parsed_response.get('maintainability'), fallback=overall_score),
        }
        self.logger.info(
            f"[worker] scorecard built: {scorecard} | raw overall_score={parsed_response.get('overall_score')}"
        )

        # Extract bugs with severity validation
        bugs = parsed_response.get('bugs', [])
        for bug in bugs:
            if 'severity' not in bug:
                bug['severity'] = 'medium'
            if 'line_number' not in bug:
                bug['line_number'] = 0

        # Extract security issues
        security_issues = parsed_response.get('security_issues', [])
        for issue in security_issues:
            if 'severity' not in issue:
                issue['severity'] = 'medium'

        # Extract performance issues
        performance_issues = parsed_response.get('performance_issues', [])
        for issue in performance_issues:
            if 'impact' not in issue:
                issue['impact'] = 'low'

        # Extract suggestions
        suggestions = parsed_response.get('suggestions', [])
        for suggestion in suggestions:
            if 'category' not in suggestion:
                suggestion['category'] = 'general'

        return {
            'scorecard': scorecard,
            'bugs': bugs[:50],  # Limit to 50 as per flow.md (prevent 16MB doc limit)
            'security_issues': security_issues[:50],
            'performance_issues': performance_issues[:50],
            'suggestions': suggestions[:50]
        }

    def _compute_predictive_analytics(self, code: str) -> dict:
        """
        Compute predictive analytics for the code and return them in the
        camelCase structure expected by the frontend PredictiveAnalytics component.

        The ML predictor returns 0-1 floats; we multiply by 100 for display.
        """
        try:
            from utils.predictive_analytics import predictor
            raw = predictor.get_predictive_analytics(code)

            bug_data = raw.get('bug_analysis', {})
            maintain_data = raw.get('maintainability_analysis', {})
            debt_data = raw.get('technical_debt_analysis', {})
            metrics_data = raw.get('code_metrics', {})

            def pct(value, default=0):
                """Convert 0-1 float → rounded integer 0-100."""
                try:
                    v = float(value)
                    return round(v * 100) if v <= 1.0 else round(v)
                except (TypeError, ValueError):
                    return default

            bug_likelihood = pct(bug_data.get('bug_likelihood', 0))
            maintain_score = pct(maintain_data.get('maintainability_score', 0))
            debt_ratio = pct(debt_data.get('technical_debt_ratio', 0))

            # Derive grade from maintainability score (0-100 scale)
            if maintain_score >= 80:
                grade = 'A'
            elif maintain_score >= 60:
                grade = 'B'
            elif maintain_score >= 40:
                grade = 'C'
            elif maintain_score >= 20:
                grade = 'D'
            else:
                grade = 'F'

            return {
                'bugAnalysis': {
                    'bugLikelihood': bug_likelihood,
                    'riskLevel': bug_data.get('risk_level', 'Low').capitalize(),
                },
                'maintainabilityAnalysis': {
                    'maintainabilityScore': maintain_score,
                    'grade': grade,
                },
                'technicalDebtAnalysis': {
                    'technicalDebtRatio': debt_ratio,
                    'debtLevel': debt_data.get('debt_level', 'Low').capitalize(),
                },
                'codeMetrics': {
                    'linesOfCode': int(metrics_data.get('lines_of_code', 0)),
                    'numFunctions': int(metrics_data.get('num_functions', 0)),
                    'cyclomaticComplexity': int(metrics_data.get('cyclomatic_complexity', 0)),
                    'commentRatio': round(float(metrics_data.get('comment_ratio', 0)) * 100, 1),
                },
            }
        except Exception as exc:
            self.logger.warning(f"[worker] predictive analytics failed: {exc}")
            # Return a neutral default so the frontend still renders
            return {
                'bugAnalysis': {'bugLikelihood': 0, 'riskLevel': 'Low'},
                'maintainabilityAnalysis': {'maintainabilityScore': 0, 'grade': 'F'},
                'technicalDebtAnalysis': {'technicalDebtRatio': 0, 'debtLevel': 'Low'},
                'codeMetrics': {'linesOfCode': 0, 'numFunctions': 0, 'cyclomaticComplexity': 0, 'commentRatio': 0},
            }

    def _compute_detailed_explanations(self, code: str, language: str) -> dict:
        """
        Generate detailed code explanations using the existing static analysis
        functions from utils/ai_review.py (no API call required).
        """
        try:
            from utils.ai_review import generate_detailed_explanations
            return generate_detailed_explanations('', code, language)
        except Exception as exc:
            self.logger.warning(f"[worker] detailed explanations failed: {exc}")
            return {
                'code_structure': {'functions_count': 0, 'classes_count': 0, 'explanation': 'Analysis not available'},
                'security_considerations': {'issues_count': 0, 'issues': [], 'explanation': 'Analysis not available'},
                'performance_notes': {'issues_count': 0, 'issues': [], 'explanation': 'Analysis not available'},
                'best_practices': {'issues_count': 0, 'issues': [], 'explanation': 'Analysis not available'},
                'readability_assessment': {'issues_count': 0, 'issues': [], 'explanation': 'Analysis not available'},
                'maintainability_tips': {'issues_count': 0, 'issues': [], 'explanation': 'Analysis not available'},
            }


# Singleton instance
review_worker_service = ReviewWorkerService()


def start_review_worker(review_id):
    """Convenience function to start a review worker"""
    return review_worker_service.start_review_worker(review_id)
