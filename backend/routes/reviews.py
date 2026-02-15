from flask import Blueprint, request, jsonify, Response, stream_with_context
from flask_jwt_extended import jwt_required, get_jwt_identity
from werkzeug.utils import secure_filename
import os
from datetime import datetime

from services.factory import ServiceFactory
from utils.ai_review import perform_ai_code_review, get_groq_client
from utils.predictive_analytics import predictor
from utils.timezone_utils import get_current_ist_time
from exceptions.service_exceptions import (
    ValidationError,
    NotFoundError,
    AIProcessingError
)
from exceptions.base_exception import BaseAIReviewerException

reviews_bp = Blueprint('reviews_bp', __name__)

# Get service instance
review_service = ServiceFactory.get_service('review')

def allowed_file(filename):
    ALLOWED_EXTENSIONS = {'.py', '.js', '.ts', '.jsx', '.tsx', '.java', '.cpp', '.c', '.h', '.cs', '.php', '.html', '.css', '.sql', '.go', '.rb', '.json', '.yaml', '.yml', '.xml', '.md'}
    return '.' in filename and any(filename.lower().endswith(ext) for ext in ALLOWED_EXTENSIONS)

@reviews_bp.route('/submit', methods=['POST'])
@jwt_required()
def submit_code():
    """
    Submit code for review
    POST /api/reviews/submit
    Supports both JSON and multipart/form-data (file upload)
    """
    try:
        current_user_id = get_jwt_identity()

        # Check if request contains form data or JSON
        if request.is_json:
            data = request.get_json()
            code = data.get('code', '').strip()
            language = data.get('language', 'python')
            review_type = data.get('review_type', 'quick')
            filename = data.get('filename', f'code_{get_current_ist_time().strftime("%Y%m%d_%H%M%S")}.py')
        else:
            # Handle file upload
            if 'file' not in request.files:
                code = request.form.get('code', '').strip()
                language = request.form.get('language', 'python')
                review_type = request.form.get('review_type', 'quick')
                filename = request.form.get('filename', f'code_{get_current_ist_time().strftime("%Y%m%d_%H%M%S")}.py')
            else:
                file = request.files['file']
                if file.filename == '':
                    return jsonify({'error': 'No file selected'}), 400
                if file and allowed_file(file.filename):
                    filename = secure_filename(file.filename)
                    code = file.read().decode('utf-8')
                    language = os.path.splitext(filename)[1][1:]  # Get extension without the dot
                    review_type = request.form.get('review_type', 'quick')
                else:
                    return jsonify({'error': 'File type not allowed'}), 400

        if not code:
            return jsonify({'error': 'No code provided'}), 400

        # Use service layer to create submission
        submission_data = {
            'user_id': current_user_id,
            'code': code,
            'language': language,
            'review_type': review_type,
            'filename': filename
        }

        result = review_service.create(submission_data)

        return jsonify({
            'message': 'Code submitted successfully',
            'submission_id': result['data']['submission_id'],
            'status': 'submitted'
        }), 201

    except ValidationError as e:
        return jsonify({'error': str(e)}), 400
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'An unexpected error occurred'}), 500

@reviews_bp.route('/review/<submission_id>', methods=['POST'])
@jwt_required()
def trigger_ai_review(submission_id):
    """
    Trigger AI code review for a submission
    POST /api/reviews/review/<submission_id>
    """
    try:
        current_user_id = get_jwt_identity()

        # Get the review first to verify ownership
        review = review_service.get_by_id(submission_id)

        # Check if user owns this review
        if str(review.get('user_id', '')) != current_user_id:
            return jsonify({'error': 'Unauthorized'}), 403

        # Check if review is already completed
        if review.get('status') in ['completed', 'processing']:
            return jsonify({'message': f'Review already {review.get("status")}'}), 200

        # Use service layer to trigger AI review
        result = review_service.trigger_ai_review(submission_id)

        return jsonify({
            'message': 'Code review completed successfully',
            'submission_id': submission_id,
            'status': result['data']['status'],
            'review_result': result['data'].get('result', {})
        }), 200

    except NotFoundError as e:
        return jsonify({'error': str(e)}), 404
    except AIProcessingError as e:
        return jsonify({'error': str(e)}), 500
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'An unexpected error occurred'}), 500
@reviews_bp.route('/review/<submission_id>/stream', methods=['GET'])
@jwt_required()
def stream_review(submission_id):
    current_user_id = get_jwt_identity()
    
    # Directly fetch the submission by ID from MongoDB
    from utils.mongodb_utils import code_reviews_collection
    from bson import ObjectId
    
    try:
        submission_doc = code_reviews_collection().find_one({
            '_id': ObjectId(submission_id),
            'user_id': ObjectId(current_user_id)
        })
    except:
        return jsonify({'error': 'Invalid submission ID'}), 400
    
    if not submission_doc:
        return jsonify({'error': 'Review submission not found'}), 404
    
    if submission_doc.get('status') in ['completed', 'processing']:
        # If already done, we can't really stream the past. 
        # But we could return the result if completed.
        if submission_doc.get('status') == 'completed':
             return jsonify({'message': 'Review already completed', 'status': 'completed'}), 200
    
    # Update status to processing
    # We use a try/except block to handle DB updates safely
    try:
        MongoCodeReview.update_status(str(submission_doc['_id']), 'processing', started_at=get_current_ist_time())
    except Exception as e:
        return jsonify({'error': f'Database error: {str(e)}'}), 500

    def generate_review_stream():
        try:
            code = submission_doc.get('code', '')
            language = submission_doc.get('language', 'python')
            review_type = submission_doc.get('review_type', 'quick')
            
            # Start the streaming review
            # perform_ai_code_review returns a generator when stream=True
            stream_gen = perform_ai_code_review(code, language, review_type, stream=True)
            
            full_response = ""
            
            for chunk in stream_gen:
                if chunk:
                    full_response += chunk
                    # Send chunk as SSE
                    # Replace newlines to avoid breaking SSE format
                    safe_chunk = chunk.replace('\n', '\\n')
                    yield f"data: {safe_chunk}\n\n"
            
            # After streaming is done, process the full response
            # We need to extract structured data similar to the non-streaming version
            from utils.ai_review import (
                extract_summary, extract_suggestions, extract_issues, 
                extract_improved_code, generate_test_suggestions, 
                calculate_overall_score, extract_scorecard, generate_detailed_explanations
            )
            
            scorecard = extract_scorecard(full_response, code, language)
            
            final_result = {
                "summary": extract_summary(full_response),
                "aiSuggestions": extract_suggestions(full_response),
                "issues": extract_issues(full_response),
                "improvedCode": extract_improved_code(full_response, code),
                "test_suggestions": generate_test_suggestions(code, language),
                "overall_score": calculate_overall_score(full_response),
                "ai_response": full_response,
                "review_type": review_type,
                "language": language,
                "scorecard": scorecard,
                "detailed_explanations": generate_detailed_explanations(full_response, code, language)
            }
            
            # Save to database
            predictive_analytics = predictor.get_predictive_analytics(code)
            MongoCodeReview.update_with_results(str(submission_doc['_id']), final_result, predictive_analytics)
            
            # Send a specific event to signal completion
            import json
            yield f"event: done\ndata: {json.dumps({'status': 'completed', 'review_result': final_result})}\n\n"
            
        except Exception as e:
            # Handle errors during streaming
            MongoCodeReview.update_status(str(submission_doc['_id']), 'failed', completed_at=get_current_ist_time())
            yield f"event: error\ndata: {str(e)}\n\n"

    return Response(stream_with_context(generate_review_stream()), mimetype='text/event-stream')
@reviews_bp.route('/submissions', methods=['GET'])
@jwt_required()
def get_submissions():
    """
    Get user's code review submissions with pagination
    GET /api/reviews/submissions?page=1&per_page=10
    """
    try:
        current_user_id = get_jwt_identity()

        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)

        # Calculate skip value for pagination
        skip = (page - 1) * per_page

        # Use service layer to get user reviews
        reviews = review_service.get_user_reviews(current_user_id, limit=per_page, skip=skip)

        # Format submissions for response
        submissions = []
        for review in reviews:
            created_at = review.get('created_at')
            completed_at = review.get('completed_at')

            submissions.append({
                'id': review.get('id'),
                'filename': review.get('filename', ''),
                'language': review.get('language', 'python'),
                'review_type': review.get('review_type', 'quick'),
                'status': review.get('status', 'submitted'),
                'created_at': created_at.strftime("%d %b %Y, %I:%M %p IST") if created_at and hasattr(created_at, 'strftime') else str(created_at) if created_at else None,
                'completed_at': completed_at.strftime("%d %b %Y, %I:%M %p IST") if completed_at and hasattr(completed_at, 'strftime') else str(completed_at) if completed_at else None
            })

        # Get total count for pagination
        stats = review_service.get_review_stats(current_user_id)
        total = stats.get('total_reviews', 0)

        return jsonify({
            'submissions': submissions,
            'total': total,
            'pages': (total + per_page - 1) // per_page,
            'current_page': page
        }), 200

    except Exception as e:
        return jsonify({'error': f'Failed to retrieve submissions: {str(e)}'}), 500

@reviews_bp.route('/submission/<submission_id>', methods=['GET'])
@jwt_required()
def get_submission(submission_id):
    """
    Get a specific submission by ID
    GET /api/reviews/submission/<submission_id>
    """
    try:
        current_user_id = get_jwt_identity()

        # Use service layer to get review
        review = review_service.get_by_id(submission_id)

        # Check if user owns this review
        if str(review.get('user_id', '')) != current_user_id:
            return jsonify({'error': 'Unauthorized'}), 403

        # Get review result and predictive analytics
        review_result = review.get('review_result') or {
            "summary": "Review not completed yet",
            "aiSuggestions": [],
            "issues": [],
            "improvedCode": review.get('code', ''),
            "test_suggestions": [],
            "overall_score": 0,
            "ai_response": "No review available yet",
            "review_type": review.get('review_type', 'quick'),
            "language": review.get('language', 'python'),
            "scorecard": {
                "code_quality": 0,
                "maintainability": 0,
                "security": 0,
                "performance": 0,
                "readability": 0,
                "best_practices": 0
            },
            "detailed_explanations": {
                "code_structure": {"functions_count": 0, "classes_count": 0, "explanation": "No analysis available"},
                "security_considerations": {"issues_count": 0, "issues": [], "explanation": "No analysis available"},
                "performance_notes": {"issues_count": 0, "issues": [], "explanation": "No analysis available"},
                "best_practices": {"issues_count": 0, "issues": [], "explanation": "No analysis available"},
                "readability_assessment": {"issues_count": 0, "issues": [], "explanation": "No analysis available"},
                "maintainability_tips": {"issues_count": 0, "issues": [], "explanation": "No analysis available"}
            }
        }

        predictive_analytics = review.get('predictive_analytics') or {
            "bugAnalysis": {"bugLikelihood": 0.0, "riskLevel": "Low"},
            "maintainabilityAnalysis": {"maintainabilityScore": 0.0, "grade": "F"},
            "technicalDebtAnalysis": {"technicalDebtRatio": 0.0, "debtLevel": "Low"},
            "codeMetrics": {
                "linesOfCode": 0,
                "numFunctions": 0,
                "cyclomaticComplexity": 0,
                "commentRatio": 0.0
            }
        }

        # Format dates
        created_at = review.get('created_at')
        completed_at = review.get('completed_at')

        return jsonify({
            'id': review.get('id'),
            'filename': review.get('filename', ''),
            'language': review.get('language', 'python'),
            'review_type': review.get('review_type', 'quick'),
            'status': review.get('status', 'submitted'),
            'code': review.get('code', ''),
            'review_result': review_result,
            'predictive_analytics': predictive_analytics,
            'created_at': created_at.strftime("%d %b %Y, %I:%M %p IST") if created_at and hasattr(created_at, 'strftime') else str(created_at) if created_at else None,
            'completed_at': completed_at.strftime("%d %b %Y, %I:%M %p IST") if completed_at and hasattr(completed_at, 'strftime') else str(completed_at) if completed_at else None
        }), 200

    except NotFoundError as e:
        return jsonify({'error': str(e)}), 404
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'An unexpected error occurred'}), 500

@reviews_bp.route('/report/<submission_id>', methods=['GET'])
@jwt_required()
def download_report(submission_id):
    """
    Download review report (returns JSON data for now, PDF generation to be implemented)
    GET /api/reviews/report/<submission_id>
    """
    try:
        current_user_id = get_jwt_identity()

        # Use service layer to get review
        review = review_service.get_by_id(submission_id)

        # Check if user owns this review
        if str(review.get('user_id', '')) != current_user_id:
            return jsonify({'error': 'Unauthorized'}), 403

        if review.get('status') != 'completed':
            return jsonify({'error': 'Review not completed yet'}), 400

        # Format dates
        created_at = review.get('created_at')
        completed_at = review.get('completed_at')

        return jsonify({
            'submission_id': review.get('id'),
            'filename': review.get('filename', ''),
            'language': review.get('language', 'python'),
            'review_type': review.get('review_type', 'quick'),
            'review_result': review.get('review_result'),
            'predictive_analytics': review.get('predictive_analytics'),
            'created_at': created_at.strftime("%d %b %Y, %I:%M %p IST") if created_at and hasattr(created_at, 'strftime') else str(created_at) if created_at else None,
            'completed_at': completed_at.strftime("%d %b %Y, %I:%M %p IST") if completed_at and hasattr(completed_at, 'strftime') else str(completed_at) if completed_at else None
        }), 200

    except NotFoundError as e:
        return jsonify({'error': str(e)}), 404
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'An unexpected error occurred'}), 500


@reviews_bp.route('/chat', methods=['POST'])
@jwt_required()
def chat_with_ai():
    """Generic AI chat endpoint used by the frontend Chat component."""
    _current_user_id = get_jwt_identity()  # kept for future personalization/auditing

    data = request.get_json() or {}
    message = (data.get('message') or '').strip()
    code_context = (data.get('code_context') or '').strip()

    if not message:
        return jsonify({'error': 'Message is required'}), 400

    client = get_groq_client()
    if not client:
        # Graceful fallback if GROQ_API_KEY is not configured
        fallback = (
            "AI chat is not configured on the server (missing GROQ_API_KEY). "
            "Please contact the administrator to enable AI chat."
        )
        return jsonify({'response': fallback}), 200

    # Build a prompt that includes optional code context
    prompt_parts = [
        "You are an experienced senior software engineer helping a developer.",
        "Answer clearly and precisely. When relevant, suggest concrete code changes.",
    ]

    if code_context:
        prompt_parts.append(
            "Here is some code context provided by the user. Use it when answering, "
            "but do not repeat it verbatim unless necessary."
        )
        prompt_parts.append(f"Code context:\n```\n{code_context}\n```")

    prompt_parts.append("User question:")
    prompt_parts.append(message)

    full_prompt = "\n\n".join(prompt_parts)

    try:
        chat_completion = client.chat.completions.create(
            messages=[
                {
                    "role": "user",
                    "content": full_prompt,
                }
            ],
            model="qwen/qwen3-32b",
            temperature=0.4,
            max_tokens=1024,
        )

        answer = chat_completion.choices[0].message.content
        return jsonify({'response': answer}), 200
    except Exception as e:
        # Log for debugging, but return a friendly message to the client
        print(f"Error in /api/reviews/chat: {str(e)}")
        fallback = "Sorry, I couldn't process your request right now. Please try again later."
        return jsonify({'response': fallback}), 200
