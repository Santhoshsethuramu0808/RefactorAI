"""
Code review controller for the AI Code Reviewer application
Handles code review submissions and AI review operations
"""

from flask import request, jsonify
from controllers.base_controller import BaseController
from services.review_service import ReviewService
from repositories.review_repository import ReviewRepository
from utils.mongodb_utils import get_db
from exceptions.controller_exceptions import RequestValidationError


class ReviewController(BaseController):
    """Controller for code review operations"""

    def __init__(self):
        """Initialize review controller"""
        super().__init__('reviews', '/api/reviews')

    def _register_routes(self):
        """Register all review routes"""
        # Public routes (would need authentication decorator)
        self.blueprint.add_url_rule('/submit', 'submit', self.submit_review, methods=['POST'])
        self.blueprint.add_url_rule('/submissions', 'get_submissions', self.get_submissions, methods=['GET'])
        self.blueprint.add_url_rule('/submission/<submission_id>', 'get_submission', self.get_submission, methods=['GET'])
        self.blueprint.add_url_rule('/review/<review_id>', 'trigger_review', self.trigger_review, methods=['POST'])
        self.blueprint.add_url_rule('/review/<review_id>/stream', 'stream_review', self.stream_review, methods=['GET'])
        self.blueprint.add_url_rule('/report/<review_id>', 'download_report', self.download_report, methods=['GET'])

        # Protected routes
        self.blueprint.add_url_rule('/drafts', 'get_drafts', self.get_drafts, methods=['GET'])
        self.blueprint.add_url_rule('/drafts', 'save_draft', self.save_draft, methods=['POST'])

    def _get_service(self) -> ReviewService:
        """Get review service instance"""
        db = get_db()
        review_repository = ReviewRepository(db)
        return ReviewService(review_repository)

    def _get_user_id_from_request(self) -> str:
        """Get user ID from JWT token"""
        from flask_jwt_extended import get_jwt_identity
        user_id = get_jwt_identity()
        if not user_id:
            raise RequestValidationError("Authentication required")
        return user_id

    def submit_review(self):
        """Submit code for review"""
        def handler():
            user_id = self._get_user_id_from_request()

            # Handle file uploads or JSON data
            content_type = request.content_type or request.mimetype
            if content_type.startswith('multipart/form-data'):
                # Handle file upload
                data = self._get_request_data()
                file_info = self._handle_file_upload(request)

                # Read file content
                file = request.files['file']
                code = file.read().decode('utf-8')
                language = file_info['filename'].split('.')[-1] if '.' in file_info['filename'] else 'unknown'

                # Prepare submission data
                submission_data = {
                    'user_id': user_id,
                    'code': code,
                    'language': language,
                    'review_type': data.get('review_type', 'quick'),
                    'filename': file_info['filename'],
                    'is_draft': data.get('is_draft', False),
                    'title': data.get('title', file_info['filename'])
                }
            else:
                # Handle JSON data
                data = self._get_request_data()
                submission_data = {
                    'user_id': user_id,
                    'code': data.get('code', ''),
                    'language': data.get('language', 'python'),
                    'review_type': data.get('review_type', 'quick'),
                    'filename': data.get('filename', f'code_{user_id}_{len(data)}'),
                    'is_draft': data.get('is_draft', False),
                    'title': data.get('title', 'Untitled Code Review')
                }

            # Validate required fields
            self._validate_required_fields(submission_data, ['user_id', 'code', 'language', 'review_type'])

            # Submit review
            service = self._get_service()
            result = service.create(submission_data)

            return self._success_response(result['data'], "Code review submitted successfully")

        return self._handle_request(handler)

    def get_submissions(self):
        """Get user's review submissions"""
        def handler():
            user_id = self._get_user_id_from_request()
            data = self._get_request_data()

            # Parse pagination parameters
            pagination = self._validate_pagination_params(data)

            # Get submissions
            service = self._get_service()
            submissions = service.get_user_reviews(
                user_id=user_id,
                limit=pagination['limit'],
                skip=pagination['skip']
            )

            return self._success_response({
                'submissions': submissions,
                'total': len(submissions),
                'limit': pagination['limit'],
                'skip': pagination['skip']
            })

        return self._handle_request(handler)

    def get_submission(self):
        """Get specific review submission"""
        def handler():
            from flask import request
            review_id = request.view_args['submission_id']

            user_id = self._get_user_id_from_request()

            # Get submission
            service = self._get_service()
            submission = service.get_by_id(review_id)

            # Check authorization
            if submission['user_id'] != user_id:
                raise RequestValidationError("Unauthorized access to this submission")

            return self._success_response(submission)

        return self._handle_request(handler)

    def trigger_review(self):
        """Trigger AI review for a submission"""
        def handler():
            from flask import request
            review_id = request.view_args['review_id']

            user_id = self._get_user_id_from_request()

            # Get submission to check ownership
            service = self._get_service()
            submission = service.get_by_id(review_id)

            # Check authorization
            if submission['user_id'] != user_id:
                raise RequestValidationError("Unauthorized access to this submission")

            # Trigger AI review
            result = service.trigger_ai_review(review_id)

            return self._success_response(result['data'], "AI review triggered successfully")

        return self._handle_request(handler)

    def stream_review(self):
        """Stream AI review results (SSE)"""
        def handler():
            from flask import request, Response
            from flask_jwt_extended import get_jwt_identity

            review_id = request.view_args['review_id']
            user_id = get_jwt_identity()

            if not user_id:
                raise RequestValidationError("Authentication required")

            # Get submission to check ownership
            service = self._get_service()
            submission = service.get_by_id(review_id)

            # Check authorization
            if submission['user_id'] != user_id:
                raise RequestValidationError("Unauthorized access to this submission")

            # Check if review is already completed
            if submission['status'] == 'completed':
                def generate():
                    from datetime import datetime
                    import json
                    from utils.mongodb_utils import get_current_ist_time

                    # Send existing result
                    result = service.get_by_id(review_id)
                    data = {
                        'event': 'review_complete',
                        'data': json.dumps({
                            'review_id': review_id,
                            'result': result,
                            'completed_at': get_current_ist_time().isoformat()
                        })
                    }
                    yield f"data: {json.dumps(data)}\n\n"
                return Response(generate(), mimetype='text/event-stream')

            # Start streaming (simplified - would need async processing)
            def generate():
                from datetime import datetime
                import json
                from utils.mongodb_utils import get_current_ist_time

                # Simulate streaming results
                yield f"event: start\ndata: {json.dumps({'review_id': review_id})}\n\n"

                yield f"event: progress\ndata: {json.dumps({'progress': 25})}\n\n"

                yield f"event: progress\ndata: {json.dumps({'progress': 50})}\n\n"

                yield f"event: progress\ndata: {json.dumps({'progress': 75})}\n\n"

                # Get actual result
                result = service.trigger_ai_review(review_id)
                complete_data = {
                    'review_id': review_id,
                    'result': result['data'],
                    'completed_at': get_current_ist_time().isoformat()
                }
                yield f"event: review_complete\ndata: {json.dumps(complete_data)}\n\n"

                yield f"event: done\ndata: {json.dumps({'review_id': review_id})}\n\n"

            return Response(generate(), mimetype='text/event-stream')

        return self._handle_request(handler)

    def download_report(self):
        """Download review report as PDF"""
        def handler():
            from flask import request, send_file, Response
            from flask_jwt_extended import get_jwt_identity

            review_id = request.view_args['review_id']
            user_id = get_jwt_identity()

            if not user_id:
                raise RequestValidationError("Authentication required")

            # Get submission to check ownership
            service = self._get_service()
            submission = service.get_by_id(review_id)

            # Check authorization
            if submission['user_id'] != user_id:
                raise RequestValidationError("Unauthorized access to this submission")

            # Check if review is completed
            if submission['status'] != 'completed':
                raise RequestValidationError("Review not completed yet")

            # Generate PDF report (simplified - would need actual PDF generation)
            try:
                from reportlab.lib.pagesizes import letter
                from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
                from reportlab.lib.styles import getSampleStyleSheet
                from reportlab.lib.units import inch
                import io

                # Create PDF buffer
                buffer = io.BytesIO()
                doc = SimpleDocTemplate(buffer, pagesize=letter)
                styles = getSampleStyleSheet()
                story = []

                # Add title
                story.append(Paragraph("Code Review Report", styles['Title']))
                story.append(Spacer(1, 0.25*inch))

                # Add review details
                story.append(Paragraph(f"Submission ID: {review_id}", styles['Normal']))
                story.append(Paragraph(f"Language: {submission['language']}", styles['Normal']))
                story.append(Paragraph(f"Review Type: {submission['review_type']}", styles['Normal']))
                story.append(Paragraph(f"Status: {submission['status']}", styles['Normal']))
                story.append(Spacer(1, 0.25*inch))

                # Add review results
                if 'review_data' in submission:
                    story.append(Paragraph("Review Results:", styles['Heading1']))
                    story.append(Paragraph(str(submission['review_data']), styles['Normal']))

                # Build PDF
                doc.build(story)

                # Send response
                buffer.seek(0)
                return send_file(
                    buffer,
                    mimetype='application/pdf',
                    as_attachment=True,
                    download_name=f'code_review_{review_id}.pdf'
                )

            except Exception as e:
                # Return JSON error if PDF generation fails
                return self._error_response(e, "Failed to generate PDF report")

        return self._handle_request(handler)

    def get_drafts(self):
        """Get user's draft reviews"""
        def handler():
            user_id = self._get_user_id_from_request()
            data = self._get_request_data()

            # Parse pagination parameters
            pagination = self._validate_pagination_params(data)

            # Get drafts
            service = self._get_service()
            drafts = service.get_draft_reviews(
                user_id=user_id,
                limit=pagination['limit'],
                skip=pagination['skip']
            )

            return self._success_response({
                'drafts': drafts,
                'total': len(drafts),
                'limit': pagination['limit'],
                'skip': pagination['skip']
            })

        return self._handle_request(handler)

    def save_draft(self):
        """Save a draft review"""
        def handler():
            user_id = self._get_user_id_from_request()
            data = self._get_request_data()

            # Add user_id to draft data
            draft_data = {
                'user_id': user_id,
                **data
            }

            # Validate required fields
            self._validate_required_fields(draft_data, ['user_id', 'code', 'language', 'review_type'])

            # Save draft
            service = self._get_service()
            result = service.save_draft(user_id, draft_data)

            return self._success_response(result['data'], "Draft saved successfully")

        return self._handle_request(handler)

    def _log_error(self, error: Exception) -> None:
        """Log review controller errors"""
        # Basic error logging for review operations
        pass