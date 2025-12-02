from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy import func, desc
from models import db, User, CodeSubmission, Review, Log, Project, Team, TeamMember, TeamProject, GitHubIntegration, GitHubRepo
from datetime import datetime, timedelta
import json

admin_bp = Blueprint('admin', __name__)

def admin_check():
    """Check if current user is admin"""
    try:
        user_id = int(get_jwt_identity())
        user = User.query.get(user_id)
        if not user or user.role != 'admin':
            return False
        return True
    except:
        return False

@admin_bp.route('/users', methods=['GET'])
@jwt_required()
def get_users():
    """Get all users"""
    if not admin_check():
        return jsonify({'message': 'Admin access required'}), 403

    try:
        users = User.query.order_by(User.created_at.desc()).all()
        return jsonify({'users': [u.to_dict() for u in users]}), 200
    except Exception as e:
        return jsonify({'message': 'Failed to get users', 'error': str(e)}), 500

@admin_bp.route('/users/<int:user_id>', methods=['PUT'])
@jwt_required()
def update_user(user_id):
    """Update user details"""
    if not admin_check():
        return jsonify({'message': 'Admin access required'}), 403

    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({'message': 'User not found'}), 404

        data = request.get_json()

        # Update allowed fields
        if 'is_active' in data:
            user.is_active = data['is_active']
        if 'role' in data:
            user.role = data['role']
        if 'first_name' in data:
            user.first_name = data['first_name']
        if 'last_name' in data:
            user.last_name = data['last_name']

        db.session.commit()

        # Log admin action
        admin_id = int(get_jwt_identity())
        log = Log(
            user_id=admin_id,
            action='admin_update_user',
            details=json.dumps({
                'target_user_id': user_id,
                'changes': data
            }),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(log)
        db.session.commit()

        return jsonify({'user': user.to_dict()}), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({'message': 'Failed to update user', 'error': str(e)}), 500

@admin_bp.route('/users/<int:user_id>', methods=['DELETE'])
@jwt_required()
def delete_user(user_id):
    """Delete user and related data"""
    if not admin_check():
        return jsonify({'message': 'Admin access required'}), 403

    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({'message': f'User with ID {user_id} not found'}), 404

        # If trying to delete themselves, prevent it for safety
        admin_id = int(get_jwt_identity())
        if admin_id == user_id:
            return jsonify({'message': 'Admin cannot delete their own account'}), 400

        # Delete related data first
        # Handle projects created by this user
        projects = Project.query.filter_by(user_id=user_id).all()
        for project in projects:
            # Delete project associations in team projects
            TeamProject.query.filter_by(project_id=project.id).delete()
            # Delete the project itself
            db.session.delete(project)

        # Delete team memberships for this user
        TeamMember.query.filter_by(user_id=user_id).delete()

        # Delete code submissions and their reviews
        submissions = CodeSubmission.query.filter_by(user_id=user_id).all()
        submission_ids = [s.id for s in submissions]
        Review.query.filter(Review.submission_id.in_(submission_ids)).delete()
        CodeSubmission.query.filter_by(user_id=user_id).delete()

        # Delete reviews where user was reviewed (not where they reviewed)
        Review.query.filter_by(user_id=user_id).delete()

        # Delete user logs
        Log.query.filter_by(user_id=user_id).delete()

        # Delete GitHub integration if exists
        GitHubIntegration.query.filter_by(user_id=user_id).delete()

        # Delete GitHub repos if owned by this user
        GitHubRepo.query.filter_by(user_id=user_id).delete()

        # Finally delete the user
        db.session.delete(user)
        db.session.commit()

        # Log admin action
        log = Log(
            user_id=admin_id,
            action='admin_delete_user',
            details=json.dumps({'deleted_user_id': user_id}),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(log)
        db.session.commit()

        return jsonify({'message': f'User {user.email} deleted successfully'}), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({'message': 'Failed to delete user', 'error': str(e)}), 500

@admin_bp.route('/analytics', methods=['GET'])
@jwt_required()
def get_analytics():
    """Get system analytics"""
    if not admin_check():
        return jsonify({'message': 'Admin access required'}), 403

    try:
        # Basic stats
        total_users = User.query.count()
        active_users = User.query.filter_by(is_active=True).count()
        total_reviews = Review.query.count()
        total_submissions = CodeSubmission.query.count()

        # Language usage
        language_stats = db.session.query(
            CodeSubmission.language,
            func.count(CodeSubmission.id).label('count')
        ).group_by(CodeSubmission.language).order_by(desc('count')).all()

        language_data = [{'_id': lang, 'count': count} for lang, count in language_stats]

        # Recent activity (last 50 logs)
        recent_logs = Log.query.order_by(Log.timestamp.desc()).limit(50).all()

        # Get all users for user reports
        users = User.query.all()

        # Performance metrics
        from datetime import datetime, timedelta
        last_24h = datetime.utcnow() - timedelta(hours=24)
        last_7d = datetime.utcnow() - timedelta(days=7)

        # Activity in last 24 hours
        recent_user_activity = Log.query.filter(Log.timestamp >= last_24h).count()
        recent_reviews_24h = Review.query.filter(Review.created_at >= last_24h).count()

        # Activity in last 7 days
        new_users_7d = User.query.filter(User.created_at >= last_7d).count()
        reviews_7d = Review.query.filter(Review.created_at >= last_7d).count()
        submissions_7d = CodeSubmission.query.filter(CodeSubmission.created_at >= last_7d).count()

        # Error logs (actions that failed)
        error_logs = Log.query.filter(
            Log.action.like('%failed%') | Log.action.like('%error%')
        ).count()

        # User engagement metrics
        users_with_reviews = db.session.query(
            Review.user_id,
            func.count(Review.id)
        ).group_by(Review.user_id).subquery()

        active_reviewers_count = db.session.query(func.count(users_with_reviews.c.user_id)).scalar()

        # Platform health metrics
        inactive_users = User.query.filter_by(is_active=False).count()
        total_projects = Project.query.count() if 'Project' in globals() else 0
        total_teams = Team.query.count() if 'Team' in globals() else 0

        return jsonify({
            'total_users': total_users,
            'active_users': active_users,
            'inactive_users': inactive_users,
            'total_reviews': total_reviews,
            'total_submissions': total_submissions,
            'total_projects': total_projects,
            'total_teams': total_teams,
            'language_stats': language_data,
            'recent_activity': [log.to_dict() for log in recent_logs],
            'users': [u.to_dict() for u in users],
            'engagement_metrics': {
                'users_with_reviews': active_reviewers_count or 0,
                'user_engagement_rate': round((active_users / total_users * 100) if total_users > 0 else 0, 2)
            },
            'performance_metrics': {
                'recent_user_activity_24h': recent_user_activity,
                'recent_reviews_24h': recent_reviews_24h,
                'new_users_7d': new_users_7d,
                'reviews_7d': reviews_7d,
                'submissions_7d': submissions_7d,
                'error_logs_count': error_logs
            }
        }), 200

    except Exception as e:
        return jsonify({'message': 'Failed to get analytics', 'error': str(e)}), 500

@admin_bp.route('/reports/users/<int:user_id>', methods=['GET'])
@jwt_required()
def get_user_report(user_id):
    """Get detailed report for specific user (admin only - viewing, not reviewing)"""
    if not admin_check():
        return jsonify({'message': 'Admin access required'}), 403

    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({'message': 'User not found'}), 404

        submissions = CodeSubmission.query.filter_by(user_id=user_id).all()
        # Just get the reviews where the user was the one being reviewed (not the reviewer)
        reviews = Review.query.filter_by(user_id=user_id).all()
        logs = Log.query.filter_by(user_id=user_id).order_by(Log.timestamp.desc()).all()

        # Calculate user statistics without performing new reviews
        total_reviews_received = len(reviews)
        languages_used = list(set([s.language for s in submissions]))
        total_submissions = len(submissions)

        return jsonify({
            'user': user.to_dict(),
            'user_stats': {
                'total_submissions': total_submissions,
                'total_reviews_received': total_reviews_received,
                'languages_used': languages_used,
                'joined_date': user.created_at.isoformat()
            },
            'submissions': [s.to_dict() for s in submissions],
            'reviews': [r.to_dict() for r in reviews],  # Reviews received by this user
            'activity_logs': [log.to_dict() for log in logs]
        }), 200

    except Exception as e:
        return jsonify({'message': 'Failed to get user report', 'error': str(e)}), 500

@admin_bp.route('/notify', methods=['POST'])
@jwt_required()
def send_notification():
    """Send notification to user (placeholder for future implementation)"""
    if not admin_check():
        return jsonify({'message': 'Admin access required'}), 403

    try:
        data = request.get_json()
        user_id = data.get('user_id')
        message = data.get('message')

        if not user_id or not message:
            return jsonify({'message': 'User ID and message are required'}), 400

        user = User.query.get(user_id)
        if not user:
            return jsonify({'message': 'User not found'}), 404

        # Log notification attempt
        admin_id = int(get_jwt_identity())
        log = Log(
            user_id=admin_id,
            action='admin_send_notification',
            details=json.dumps({
                'target_user_id': user_id,
                'message': message[:100] + '...' if len(message) > 100 else message
            }),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(log)
        db.session.commit()

        # TODO: Implement actual notification system (email, in-app, etc.)

        return jsonify({'message': 'Notification sent successfully'}), 200

    except Exception as e:
        return jsonify({'message': 'Failed to send notification', 'error': str(e)}), 500

@admin_bp.route('/settings', methods=['GET'])
@jwt_required()
def get_settings():
    """Get system settings"""
    if not admin_check():
        return jsonify({'message': 'Admin access required'}), 403

    try:
        # Placeholder for system settings
        settings = {
            'allowed_languages': ['python', 'java', 'cpp', 'javascript', 'php', 'html', 'css', 'sql'],
            'review_types': ['quick', 'deep', 'security', 'performance', 'bugfix'],
            'max_file_size': 5 * 1024 * 1024,  # 5MB
            'ai_model': 'mixtral-8x7b-32768'
        }
        return jsonify({'settings': settings}), 200
    except Exception as e:
        return jsonify({'message': 'Failed to get settings', 'error': str(e)}), 500

@admin_bp.route('/settings', methods=['PUT'])
@jwt_required()
def update_settings():
    """Update system settings (placeholder)"""
    if not admin_check():
        return jsonify({'message': 'Admin access required'}), 403

    try:
        data = request.get_json()

        # Log settings change
        admin_id = int(get_jwt_identity())
        log = Log(
            user_id=admin_id,
            action='admin_update_settings',
            details=json.dumps(data),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(log)
        db.session.commit()

        # TODO: Implement actual settings storage and application

        return jsonify({'message': 'Settings updated successfully'}), 200

    except Exception as e:
        return jsonify({'message': 'Failed to update settings', 'error': str(e)}), 500