from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import User, CodeReview
import os
from datetime import datetime
from werkzeug.utils import secure_filename
from utils.ai_review import perform_ai_code_review, get_groq_client
from utils.predictive_analytics import predictor

reviews_bp = Blueprint('reviews_bp', __name__)

def allowed_file(filename):
    ALLOWED_EXTENSIONS = {'.py', '.js', '.ts', '.jsx', '.tsx', '.java', '.cpp', '.c', '.h', '.cs', '.php', '.html', '.css', '.sql', '.go', '.rb', '.json', '.yaml', '.yml', '.xml', '.md'}
    return '.' in filename and any(filename.lower().endswith(ext) for ext in ALLOWED_EXTENSIONS)

@reviews_bp.route('/submit', methods=['POST'])
@jwt_required()
def submit_code():
    current_user_id = get_jwt_identity()

    # Check if request contains form data or JSON
    if request.is_json:
        data = request.get_json()
        code = data.get('code', '').strip()
        language = data.get('language', 'python')
        review_type = data.get('review_type', 'quick')  # quick, deep, security, performance, bug_fix
        filename = data.get('filename', f'code_{datetime.now().strftime("%Y%m%d_%H%M%S")}.py')
    else:
        # Handle file upload
        if 'file' not in request.files:
            code = request.form.get('code', '').strip()
            language = request.form.get('language', 'python')
            review_type = request.form.get('review_type', 'quick')
            filename = request.form.get('filename', f'code_{datetime.now().strftime("%Y%m%d_%H%M%S")}.py')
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

    # Create a new code review submission
    new_review = CodeReview(
        user_id=current_user_id,
        code=code,
        language=language,
        review_type=review_type,
        filename=filename,
        status='submitted'
    )

    new_review.save()

    return jsonify({
        'message': 'Code submitted successfully',
        'submission_id': new_review.id,
        'status': new_review.status
    }), 201

@reviews_bp.route('/review/<submission_id>', methods=['POST'])
@jwt_required()
def trigger_ai_review(submission_id):
    current_user_id = get_jwt_identity()

    # Directly fetch the submission by ID from MongoDB to avoid loading all user reviews
    from utils.mongodb_utils import code_reviews_collection
    from bson import ObjectId

    try:
        submission_doc = code_reviews_collection.find_one({
            '_id': ObjectId(submission_id),
            'user_id': ObjectId(current_user_id)
        })
    except:
        return jsonify({'error': 'Invalid submission ID'}), 400

    if not submission_doc:
        return jsonify({'error': 'Review submission not found'}), 404

    # Create a CodeReview object from the document
    review = CodeReview(
        user_id=str(submission_doc['user_id']),
        code=submission_doc.get('code', ''),
        language=submission_doc.get('language', 'python'),
        review_type=submission_doc.get('review_type', 'quick'),
        filename=submission_doc.get('filename', ''),
        status=submission_doc.get('status', 'submitted')
    )
    review.id = str(submission_doc['_id'])
    review.created_at = submission_doc.get('created_at', datetime.utcnow())
    review.project_id = str(submission_doc.get('project_id')) if submission_doc.get('project_id') else None

    if submission_doc.get('status') in ['completed', 'processing']:
        return jsonify({'message': f'Review already {submission_doc.get("status")}'}), 200

    # Update status to processing in the database
    from mongodb_models import CodeReview as MongoCodeReview
    MongoCodeReview.update_status(review.id, 'processing', started_at=datetime.utcnow())

    try:
        # Perform AI code review
        review_result = perform_ai_code_review(review.code, review.language, review.review_type)

        # Ensure the review result has the expected structure for the frontend
        # This ensures compatibility with the ReviewResults.js component
        if not isinstance(review_result, dict):
            review_result = {
                "summary": str(review_result) if review_result else "Review completed successfully",
                "aiSuggestions": [],
                "issues": [],
                "improvedCode": review.code,
                "test_suggestions": [],
                "overall_score": 0,
                "ai_response": str(review_result) if review_result else "No detailed response",
                "review_type": review.review_type,
                "language": review.language,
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

        # Update the review with results in the database
        predictive_analytics = predictor.get_predictive_analytics(review.code)
        MongoCodeReview.update_with_results(review.id, review_result, predictive_analytics)

        return jsonify({
            'message': 'Code review completed successfully',
            'submission_id': review.id,
            'status': 'completed',
            'review_result': review_result
        }), 200

    except Exception as e:
        # Update status to failed in the database
        MongoCodeReview.update_status(review.id, 'failed', completed_at=datetime.utcnow())

        return jsonify({
            'error': f'Failed to perform code review: {str(e)}'
        }), 500

@reviews_bp.route('/submissions', methods=['GET'])
@jwt_required()
def get_submissions():
    try:
        current_user_id = get_jwt_identity()

        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)

        # For MongoDB-based models, we need to fetch from the MongoDB collections directly
        # This is more efficient than loading all reviews through the model
        from utils.mongodb_utils import code_reviews_collection
        from bson import ObjectId

        # Fetch reviews for the user from MongoDB
        skip_count = (page - 1) * per_page
        reviews_cursor = code_reviews_collection.find({'user_id': ObjectId(current_user_id)}).skip(skip_count).limit(per_page)
        reviews_list = list(reviews_cursor)

        # Also get total count for pagination
        total = code_reviews_collection.count_documents({'user_id': ObjectId(current_user_id)})

        # Convert MongoDB documents to response format
        submissions = []
        for review_doc in reviews_list:
            # Create a CodeReview object from the document to use consistent formatting
            review = CodeReview(
                user_id=str(review_doc['user_id']),
                code=review_doc.get('code', ''),
                language=review_doc.get('language', 'python'),
                review_type=review_doc.get('review_type', 'quick'),
                filename=review_doc.get('filename', ''),
                status=review_doc.get('status', 'submitted')
            )
            review.id = str(review_doc['_id'])
            review.created_at = review_doc.get('created_at', datetime.utcnow())
            review.completed_at = review_doc.get('completed_at')
            review.started_at = review_doc.get('started_at')
            review.project_id = str(review_doc.get('project_id')) if review_doc.get('project_id') else None
            review.review_result = review_doc.get('review_result')
            review.predictive_analytics = review_doc.get('predictive_analytics')

            submissions.append({
                'id': review.id,
                'filename': review.filename,
                'language': review.language,
                'review_type': review.review_type,
                'status': review.status,
                'created_at': review.created_at.isoformat() if hasattr(review.created_at, 'isoformat') else str(review.created_at),
                'completed_at': review.completed_at.isoformat() if review.completed_at and hasattr(review.completed_at, 'isoformat') else None
            })

        return jsonify({
            'submissions': submissions,
            'total': total,
            'pages': (total + per_page - 1) // per_page,  # Calculate total pages
            'current_page': page
        }), 200
    except Exception as e:
        return jsonify({'error': f'Failed to retrieve submissions: {str(e)}'}), 500

@reviews_bp.route('/submission/<submission_id>', methods=['GET'])
@jwt_required()
def get_submission(submission_id):
    current_user_id = get_jwt_identity()

    # Directly fetch the submission by ID from MongoDB
    from utils.mongodb_utils import code_reviews_collection
    from bson import ObjectId

    try:
        submission_doc = code_reviews_collection.find_one({
            '_id': ObjectId(submission_id),
            'user_id': ObjectId(current_user_id)
        })
    except:
        return jsonify({'error': 'Invalid submission ID'}), 400

    if not submission_doc:
        return jsonify({'error': 'Submission not found'}), 404

    # Create response from MongoDB document
    review_result = submission_doc.get('review_result')
    predictive_analytics = submission_doc.get('predictive_analytics')

    # Ensure review_result has the expected structure even if empty
    if not review_result:
        review_result = {
            "summary": "Review not completed yet",
            "aiSuggestions": [],
            "issues": [],
            "improvedCode": submission_doc.get('code', ''),
            "test_suggestions": [],
            "overall_score": 0,
            "ai_response": "No review available yet",
            "review_type": submission_doc.get('review_type', 'quick'),
            "language": submission_doc.get('language', 'python'),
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

    # Ensure predictive_analytics has the expected structure even if empty
    if not predictive_analytics:
        predictive_analytics = {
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

    return jsonify({
        'id': str(submission_doc['_id']),
        'filename': submission_doc.get('filename', ''),
        'language': submission_doc.get('language', 'python'),
        'review_type': submission_doc.get('review_type', 'quick'),
        'status': submission_doc.get('status', 'submitted'),
        'code': submission_doc.get('code', ''),
        'review_result': review_result,
        'predictive_analytics': predictive_analytics,
        'created_at': submission_doc['created_at'].isoformat() if hasattr(submission_doc['created_at'], 'isoformat') else str(submission_doc['created_at']),
        'completed_at': submission_doc.get('completed_at').isoformat() if submission_doc.get('completed_at') and hasattr(submission_doc.get('completed_at'), 'isoformat') else None
    }), 200

@reviews_bp.route('/report/<submission_id>', methods=['GET'])
@jwt_required()
def download_report(submission_id):
    current_user_id = get_jwt_identity()

    # Directly fetch the submission by ID from MongoDB
    from utils.mongodb_utils import code_reviews_collection
    from bson import ObjectId

    try:
        submission_doc = code_reviews_collection.find_one({
            '_id': ObjectId(submission_id),
            'user_id': ObjectId(current_user_id)
        })
    except:
        return jsonify({'error': 'Invalid submission ID'}), 400

    if not submission_doc:
        return jsonify({'error': 'Submission not found'}), 404

    if submission_doc.get('status') != 'completed':
        return jsonify({'error': 'Review not completed yet'}), 400

    # This would generate and return a PDF report
    # For now, we'll return the review data that would go into the report

    return jsonify({
        'submission_id': str(submission_doc['_id']),
        'filename': submission_doc.get('filename', ''),
        'language': submission_doc.get('language', 'python'),
        'review_type': submission_doc.get('review_type', 'quick'),
        'review_result': submission_doc.get('review_result'),
        'predictive_analytics': submission_doc.get('predictive_analytics'),
        'created_at': submission_doc['created_at'].isoformat() if hasattr(submission_doc['created_at'], 'isoformat') else str(submission_doc['created_at']),
        'completed_at': submission_doc.get('completed_at').isoformat() if submission_doc.get('completed_at') and hasattr(submission_doc.get('completed_at'), 'isoformat') else None
    }), 200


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
