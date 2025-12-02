from flask import Blueprint, request, jsonify, send_file
from flask_jwt_extended import jwt_required, get_jwt_identity
from werkzeug.utils import secure_filename
import os
import json
from datetime import datetime
from models import db, User, CodeSubmission, Review, Log, Project
from utils.ai_review import get_ai_reviewer
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
import io

reviews_bp = Blueprint('reviews', __name__)

ALLOWED_EXTENSIONS = {'py', 'java', 'cpp', 'js', 'html', 'css', 'sql'}
UPLOAD_FOLDER = 'uploads'

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@reviews_bp.route('/submit', methods=['POST'])
@jwt_required()
def submit_code():
    """Submit code for review"""
    try:
        user_id = int(get_jwt_identity())

        # Handle file upload if present
        code_content = request.form.get('code', '')
        file = request.files.get('file')

        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(UPLOAD_FOLDER, filename)
            file.save(filepath)
            if not code_content:
                with open(filepath, 'r', encoding='utf-8') as f:
                    code_content = f.read()
        elif not code_content:
            return jsonify({'message': 'Either code or file must be provided'}), 400

        # Create submission
        submission = CodeSubmission(
            user_id=user_id,
            title=request.form.get('title', 'Untitled'),
            code=code_content,
            language=request.form.get('language', 'python'),
            review_type=request.form.get('review_type', 'quick'),
            file_name=file.filename if file else None,
            file_path=filepath if file else None,
            is_draft=request.form.get('is_draft', 'false').lower() == 'true'
        )

        db.session.add(submission)
        db.session.commit()

        # Log submission
        log = Log(
            user_id=user_id,
            action='submit_code',
            details=json.dumps({
                'submission_id': submission.id,
                'language': submission.language,
                'review_type': submission.review_type
            }),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(log)
        db.session.commit()

        return jsonify({'submission': submission.to_dict()}), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({'message': 'Submission failed', 'error': str(e)}), 500

@reviews_bp.route('/submissions', methods=['GET'])
@jwt_required()
def get_submissions():
    """Get user's submissions"""
    try:
        user_id = int(get_jwt_identity())
        submissions = CodeSubmission.query.filter_by(user_id=user_id).order_by(
            CodeSubmission.created_at.desc()
        ).all()

        return jsonify({'submissions': [s.to_dict() for s in submissions]}), 200

    except Exception as e:
        return jsonify({'message': 'Failed to get submissions', 'error': str(e)}), 500

@reviews_bp.route('/submission/<int:submission_id>', methods=['GET'])
@jwt_required()
def get_submission(submission_id):
    """Get specific submission with review"""
    try:
        user_id = int(get_jwt_identity())
        submission = CodeSubmission.query.filter_by(
            id=submission_id, user_id=user_id
        ).first()

        if not submission:
            return jsonify({'message': 'Submission not found'}), 404

        review = Review.query.filter_by(submission_id=submission_id).first()

        return jsonify({
            'submission': submission.to_dict(),
            'review': review.to_dict() if review else None
        }), 200

    except Exception as e:
        return jsonify({'message': 'Failed to get submission', 'error': str(e)}), 500

@reviews_bp.route('/review/<int:submission_id>', methods=['POST'])
@jwt_required()
def perform_review(submission_id):
    """Perform AI review on submission"""
    try:
        user_id = int(get_jwt_identity())
        submission = CodeSubmission.query.filter_by(
            id=submission_id, user_id=user_id
        ).first()

        if not submission:
            return jsonify({'message': 'Submission not found'}), 404

        # Check if review already exists
        existing_review = Review.query.filter_by(submission_id=submission_id).first()
        if existing_review:
            return jsonify({'review': existing_review.to_dict()}), 200

        # Perform AI review
        groq_api_key = os.getenv('GROQ_API_KEY')
        if not groq_api_key or groq_api_key == 'your-groq-api-key-here':
            return jsonify({'message': 'AI service not configured. Please set GROQ_API_KEY in .env file'}), 500

        try:
            ai_reviewer = get_ai_reviewer(groq_api_key)
            review_result = ai_reviewer.perform_code_review(
                submission.code,
                submission.language,
                submission.review_type,
                submission.file_name  # Pass file name for context
            )
        except ValueError as e:
            return jsonify({'message': str(e)}), 500
        except Exception as e:
            return jsonify({'message': f'AI review failed: {str(e)}'}), 500

        # Create review record
        review = Review(
            submission_id=submission_id,
            user_id=user_id,
            review_type=submission.review_type,
            ai_suggestions=json.dumps(review_result.get('ai_suggestions', [])),
            improved_code=review_result.get('improved_code', submission.code),
            scorecard=json.dumps(review_result.get('scorecard', {})),
            test_cases=json.dumps(review_result.get('test_cases', [])),
            plagiarism_check=json.dumps(review_result.get('plagiarism_check', {}))
        )

        db.session.add(review)

        # Update user stats
        user = User.query.get(user_id)
        user.total_reviews += 1

        languages_used = json.loads(user.languages_used)
        if submission.language not in languages_used:
            languages_used.append(submission.language)
        user.languages_used = json.dumps(languages_used)

        db.session.commit()

        # Log review
        log = Log(
            user_id=user_id,
            action='review_code',
            details=json.dumps({
                'submission_id': submission_id,
                'review_type': submission.review_type
            }),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(log)
        db.session.commit()

        return jsonify({'review': review.to_dict()}), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({'message': 'Review failed', 'error': str(e)}), 500


@reviews_bp.route('/project/<int:project_id>', methods=['POST'])
@jwt_required()
def perform_project_review(project_id):
    """Perform AI review on entire project with multiple files"""
    try:
        user_id = int(get_jwt_identity())

        # Get project and verify ownership
        project = Project.query.filter_by(id=project_id, user_id=user_id).first()
        if not project:
            return jsonify({'message': 'Project not found'}), 404

        # Get all files in the project
        project_files = CodeSubmission.query.filter_by(
            project_id=project_id,
            user_id=user_id
        ).all()

        if not project_files:
            return jsonify({'message': 'No files found in project'}), 404

        # Check if a project review already exists (we'll store as a special review type)
        # For now, we'll just do the review

        groq_api_key = os.getenv('GROQ_API_KEY')
        if not groq_api_key or groq_api_key == 'your-groq-api-key-here':
            return jsonify({'message': 'AI service not configured. Please set GROQ_API_KEY in .env file'}), 500

        # Prepare project files data for AI review
        files_data = []
        for file_submission in project_files:
            files_data.append({
                'file_name': file_submission.file_name or f'file_{file_submission.id}',
                'language': file_submission.language,
                'code': file_submission.code
            })

        try:
            ai_reviewer = get_ai_reviewer(groq_api_key)
            review_result = ai_reviewer.perform_project_review(
                files_data,
                'deep'  # Default to deep review for projects, could be parameterized
            )
        except ValueError as e:
            return jsonify({'message': str(e)}), 500
        except Exception as e:
            return jsonify({'message': f'AI project review failed: {str(e)}'}), 500

        # Create a special "project" review that encompasses all files
        # For now, we'll create a summary review with project ID as submission_id reference
        # Note: We're creating a special convention where project reviews use project_id as submission_id
        review = Review(
            submission_id=project_files[0].id,  # Use first file as reference
            user_id=user_id,
            review_type='project',
            ai_suggestions=json.dumps(review_result.get('ai_suggestions', [])),
            improved_code=review_result.get('improved_code', ''),
            scorecard=json.dumps(review_result.get('scorecard', {})),
            test_cases=json.dumps(review_result.get('test_cases', [])),
            plagiarism_check=json.dumps(review_result.get('plagiarism_check', {}))
        )

        db.session.add(review)

        # Update user stats
        user = User.query.get(user_id)
        user.total_reviews += 1

        # Update languages used
        languages_used = json.loads(user.languages_used)
        for file_submission in project_files:
            if file_submission.language not in languages_used:
                languages_used.append(file_submission.language)
        user.languages_used = json.dumps(languages_used)

        db.session.commit()

        # Log review
        log = Log(
            user_id=user_id,
            action='review_project',
            details=json.dumps({
                'project_id': project_id,
                'review_type': 'project',
                'file_count': len(project_files)
            }),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(log)
        db.session.commit()

        return jsonify({
            'review': review.to_dict(),
            'file_reviews': [file_submission.to_dict() for file_submission in project_files]
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({'message': 'Project review failed', 'error': str(e)}), 500

@reviews_bp.route('/analytics', methods=['GET'])
@jwt_required()
def get_user_analytics():
    """Get user-specific analytics and statistics"""
    try:
        user_id = int(get_jwt_identity())

        # Get user's total stats
        total_submissions = CodeSubmission.query.filter_by(user_id=user_id).count()
        total_reviews = Review.query.filter_by(user_id=user_id).count()

        # Get review types breakdown
        review_types = db.session.query(
            Review.review_type,
            db.func.count(Review.id)
        ).filter_by(user_id=user_id).group_by(Review.review_type).all()

        review_types_breakdown = {rt[0]: rt[1] for rt in review_types}

        # Get language usage
        languages = db.session.query(
            CodeSubmission.language,
            db.func.count(CodeSubmission.id)
        ).filter_by(user_id=user_id).group_by(CodeSubmission.language).all()

        language_breakdown = {lang[0]: lang[1] for lang in languages}

        # Get scorecard averages over time
        recent_reviews = Review.query.filter_by(user_id=user_id).order_by(Review.created_at.desc()).limit(10).all()
        avg_scores = {'readability': 0, 'efficiency': 0, 'security': 0, 'structure': 0, 'comments': 0}

        if recent_reviews:
            for review in recent_reviews:
                scorecard = json.loads(review.scorecard)
                for key in avg_scores:
                    if key in scorecard:
                        avg_scores[key] += scorecard[key]

            for key in avg_scores:
                avg_scores[key] = round(avg_scores[key] / len(recent_reviews), 2)

        # Get improvement trends
        all_reviews = Review.query.filter_by(user_id=user_id).order_by(Review.created_at.asc()).all()
        score_trends = []
        for review in all_reviews:
            scorecard = json.loads(review.scorecard)
            overall_score = sum(scorecard.values()) / len(scorecard) if scorecard else 0
            score_trends.append({
                'date': review.created_at.isoformat(),
                'score': overall_score,
                'review_type': review.review_type
            })

        return jsonify({
            'total_submissions': total_submissions,
            'total_reviews': total_reviews,
            'review_types': review_types_breakdown,
            'languages_used': language_breakdown,
            'average_scores': avg_scores,
            'score_trends': score_trends,
            'improvement_trend': len(score_trends) > 1 and score_trends[-1]['score'] > score_trends[0]['score']
        }), 200

    except Exception as e:
        return jsonify({'message': 'Failed to get analytics', 'error': str(e)}), 500


@reviews_bp.route('/report/<int:submission_id>', methods=['GET'])
@jwt_required()
def download_report(submission_id):
    """Generate and download PDF report"""
    try:
        user_id = int(get_jwt_identity())
        review = Review.query.join(CodeSubmission).filter(
            Review.submission_id == submission_id,
            CodeSubmission.user_id == user_id
        ).first()

        if not review:
            return jsonify({'message': 'Review not found'}), 404

        # Generate PDF
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        styles = getSampleStyleSheet()
        story = []

        # Title
        story.append(Paragraph("AI Code Review Report", styles['Title']))
        story.append(Spacer(1, 12))

        # Submission info
        story.append(Paragraph(f"Submission ID: {submission_id}", styles['Normal']))
        story.append(Paragraph(f"Review Type: {review.review_type}", styles['Normal']))
        story.append(Paragraph(f"Date: {review.created_at.strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal']))
        story.append(Spacer(1, 12))

        # Scorecard
        story.append(Paragraph("Scorecard:", styles['Heading2']))
        scorecard = json.loads(review.scorecard)
        for key, value in scorecard.items():
            story.append(Paragraph(f"{key.capitalize()}: {value}/100", styles['Normal']))
        story.append(Spacer(1, 12))

        # AI Suggestions
        story.append(Paragraph("AI Suggestions:", styles['Heading2']))
        suggestions = json.loads(review.ai_suggestions)
        for i, suggestion in enumerate(suggestions, 1):
            story.append(Paragraph(f"{i}. [{suggestion['severity'].upper()}] {suggestion['description']}", styles['Normal']))
            if suggestion.get('suggested_fix'):
                story.append(Paragraph(f"   Fix: {suggestion['suggested_fix']}", styles['Normal']))
            story.append(Spacer(1, 6))

        doc.build(story)
        buffer.seek(0)

        return send_file(
            buffer,
            as_attachment=True,
            download_name=f'review-{submission_id}.pdf',
            mimetype='application/pdf'
        )

    except Exception as e:
        return jsonify({'message': 'Report generation failed', 'error': str(e)}), 500

@reviews_bp.route('/chat', methods=['POST'])
@jwt_required()
def chat_with_ai():
    """Chat with AI assistant"""
    try:
        user_id = int(get_jwt_identity())
        data = request.get_json()
        message = data.get('message', '')
        code_context = data.get('code_context', '')

        if not message:
            return jsonify({'message': 'Message is required'}), 400

        groq_api_key = os.getenv('GROQ_API_KEY')
        if not groq_api_key or groq_api_key == 'your-groq-api-key-here':
            return jsonify({'message': 'AI service not configured. Please set GROQ_API_KEY in .env file'}), 500

        try:
            ai_reviewer = get_ai_reviewer(groq_api_key)
            response = ai_reviewer.chat_with_ai(message, code_context)

            # If we get here, the response should be valid
            # Make sure it's not an error message
            if isinstance(response, str) and response.startswith("Sorry, I encountered an error"):
                # Log the error but return a 200 with the error message
                log = Log(
                    user_id=user_id,
                    action='chat_with_ai_error',
                    details=json.dumps({
                        'message_length': len(message),
                        'error': response
                    }),
                    ip_address=request.remote_addr,
                    user_agent=request.headers.get('User-Agent')
                )
                db.session.add(log)
                db.session.commit()

                return jsonify({'response': response}), 200

        except ValueError as e:
            # Log the error
            log = Log(
                user_id=user_id,
                action='chat_with_ai_error',
                details=json.dumps({
                    'message_length': len(message),
                    'error': str(e)
                }),
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent')
            )
            db.session.add(log)
            db.session.commit()

            return jsonify({'message': str(e)}), 400
        except Exception as e:
            # Log the error
            log = Log(
                user_id=user_id,
                action='chat_with_ai_error',
                details=json.dumps({
                    'message_length': len(message),
                    'error': str(e)
                }),
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent')
            )
            db.session.add(log)
            db.session.commit()

            return jsonify({'message': f'AI chat failed: {str(e)}'}), 500

        # Log successful chat
        log = Log(
            user_id=user_id,
            action='chat_with_ai',
            details=json.dumps({'message_length': len(message)}),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(log)
        db.session.commit()

        return jsonify({'response': response}), 200

    except Exception as e:
        # Log the error
        try:
            user_id = int(get_jwt_identity()) if 'get_jwt_identity' in locals() or 'get_jwt_identity' in globals() else None
            if user_id:
                log = Log(
                    user_id=user_id,
                    action='chat_with_ai_exception',
                    details=json.dumps({
                        'message': message if 'message' in locals() else 'unknown',
                        'error': str(e)
                    }),
                    ip_address=request.remote_addr,
                    user_agent=request.headers.get('User-Agent')
                )
                db.session.add(log)
                db.session.commit()
        except:
            # If there's an error during error logging, just continue
            pass

        return jsonify({'message': 'Chat failed', 'error': str(e)}), 500