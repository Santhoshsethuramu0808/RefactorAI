from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import User, Team, TeamMember
from datetime import datetime

teams_bp = Blueprint('teams_bp', __name__)


@teams_bp.route('/<team_id>/invite', methods=['POST'])
@jwt_required()
def invite_member_by_email(team_id):
    """
    Invite a user to a team by email.
    If the user already has an account they are added immediately.
    If not, an invitation email is sent with a register link.
    POST /api/teams/:id/invite
    Body: { email, role }
    """
    identity = get_jwt_identity()
    current_user_id = identity['id'] if isinstance(identity, dict) else identity

    team = Team.query().get(team_id)
    if not team or team.created_by != current_user_id:
        return jsonify({'error': 'Only team creator can invite members'}), 403

    data = request.get_json() or {}
    email = (data.get('email') or '').strip().lower()
    role = data.get('role', 'member')

    if not email:
        return jsonify({'error': 'email is required'}), 400
    if role not in ('member', 'viewer', 'owner'):
        role = 'member'

    # Try to find existing user
    user_query = User.query().filter_by(email=email)
    user_list = user_query if not hasattr(user_query, 'items') else user_query.items
    existing_user = next((u for u in user_list if u.email == email), None)

    if existing_user:
        # Check already a member
        member_query = TeamMember.query().filter_by(user_id=existing_user.id, team_id=team_id)
        members = member_query if not hasattr(member_query, 'items') else member_query.items
        already = next((m for m in members if str(m.user_id) == str(existing_user.id) and str(m.team_id) == str(team_id)), None)
        if already:
            return jsonify({'error': 'User is already a team member'}), 409

        tm = TeamMember(user_id=existing_user.id, team_id=team_id, role=role)
        tm.save()

        # In-app notification — no email needed, user already has an account
        try:
            from utils.notifications import store_user_notification
            store_user_notification(
                user_id=str(existing_user.id),
                title="Added to a Team",
                message=f"You've been added to the team '{team.name}' as {role}.",
                notification_type="team_added",
                related_id=str(team_id),
            )
        except Exception:
            pass

        return jsonify({'message': f'{email} added to team', 'status': 'added'}), 201

    else:
        # User does not have an account yet — store pending invite and send email
        try:
            from utils.mongodb_utils import get_team_invites_collection
            from bson import ObjectId
            import os
            from datetime import timezone, timedelta

            col = get_team_invites_collection()
            now = datetime.now(timezone.utc)
            col.update_one(
                {'email': email, 'team_id': team_id, 'status': 'pending'},
                {'$set': {
                    'email': email,
                    'team_id': team_id,
                    'team_name': team.name,
                    'role': role,
                    'invited_by': current_user_id,
                    'status': 'pending',
                    'expires_at': now + timedelta(days=7),
                    'created_at': now,
                }},
                upsert=True,
            )

            base_url = os.getenv('FRONTEND_URL', 'http://localhost:3000')
            from utils.email_service import get_email_service
            svc = get_email_service()
            svc.send_email(
                to_email=email,
                subject=f"You're invited to join team '{team.name}' on ReFactorAI",
                html_content=f"""
                <div style="font-family:sans-serif;max-width:520px;margin:0 auto;">
                  <h2 style="color:#6366f1">Team Invitation</h2>
                  <p>You have been invited to join the team <strong>{team.name}</strong> on ReFactorAI as <strong>{role}</strong>.</p>
                  <p>Create a free account to accept the invitation:</p>
                  <p><a href="{base_url}/register?invite_email={email}&team={team_id}" style="background:#6366f1;color:#fff;padding:10px 20px;border-radius:6px;text-decoration:none;">Accept Invitation</a></p>
                  <p style="color:#888;font-size:12px;">This invitation expires in 7 days.</p>
                </div>""",
            )
        except Exception:
            pass

        return jsonify({'message': f'Invitation sent to {email}', 'status': 'invited'}), 200

@teams_bp.route('', methods=['POST'])
@jwt_required()
def create_team():
    identity = get_jwt_identity()
    if isinstance(identity, dict):
        current_user_id = identity['id']
    else:
        current_user_id = identity

    data = request.get_json()

    required_fields = ['name']
    for field in required_fields:
        if field not in data:
            return jsonify({'error': f'{field} is required'}), 400

    try:
        team = Team(
            name=data['name'].strip(),
            description=data.get('description', ''),
            created_by=current_user_id
        )

        team.save()

        # Add the creator as the first member
        team_member = TeamMember(
            team_id=team.id,
            user_id=current_user_id,
            role='owner'
        )
        team_member.save()
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

    return jsonify({
        'message': 'Team created successfully',
        'team': {
            'id': team.id,
            'name': team.name,
            'description': team.description,
            'created_by': team.created_by,
            'created_at': team.created_at.isoformat() if hasattr(team.created_at, 'isoformat') else str(team.created_at),
            'updated_at': team.updated_at.isoformat() if hasattr(team.updated_at, 'isoformat') else str(team.updated_at)
        }
    }), 201

@teams_bp.route('', methods=['GET'])
@jwt_required()
def get_teams():
    identity = get_jwt_identity()
    if isinstance(identity, dict):
        current_user_id = identity['id']
    else:
        current_user_id = identity

    # Get teams the user is a member of
    team_memberships = TeamMember.query().filter_by(user_id=current_user_id)
    membership_list = team_memberships.items if hasattr(team_memberships, 'items') else []
    if not hasattr(team_memberships, 'items'):  # Direct list from MongoDB
        membership_list = team_memberships

    # Extract team IDs from memberships
    team_ids = []
    for tm in membership_list:
        team_ids.append(tm.team_id)

    # For now, since there's no way to get all teams in MongoDB, we'll return teams directly from memberships
    # Need to get each team individually
    user_teams = []
    for team_id in team_ids:
        team = Team.query().get(team_id)
        if team:
            user_teams.append(team)

    # For now, we'll skip member_count as it requires additional query
    return jsonify({
        'teams': [{
            'id': team.id,
            'name': team.name,
            'description': team.description,
            'created_by': team.created_by,
            'created_at': team.created_at.isoformat() if hasattr(team.created_at, 'isoformat') else str(team.created_at),
            'updated_at': team.updated_at.isoformat() if hasattr(team.updated_at, 'isoformat') else str(team.updated_at)
        } for team in user_teams]
    }), 200

@teams_bp.route('/<team_id>', methods=['GET'])
@jwt_required()
def get_team(team_id):
    identity = get_jwt_identity()
    if isinstance(identity, dict):
        current_user_id = identity['id']
    else:
        current_user_id = identity

    # Check if user is a member of the team
    membership_query = TeamMember.query().filter_by(user_id=current_user_id, team_id=team_id)
    membership = None
    membership_list = membership_query.items if hasattr(membership_query, 'items') else []
    if not hasattr(membership_query, 'items'):  # Direct list from MongoDB
        membership_list = membership_query

    for m in membership_list:
        if str(m.team_id) == str(team_id) and str(m.user_id) == str(current_user_id):
            membership = m
            break

    if not membership:
        return jsonify({'error': 'Not a member of this team'}), 403

    team = Team.query().get(team_id)
    if not team:
        return jsonify({'error': 'Team not found'}), 404

    # Get team members
    team_members = TeamMember.query().filter_by(team_id=team_id)
    members_list = []
    for tm in (team_members.items if hasattr(team_members, 'items') else team_members):
        # Get user details for this member
        user = User.query().get(tm.user_id)
        if user:
            members_list.append({
                'id': user.id,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'role': tm.role
            })

    return jsonify({
        'id': team.id,
        'name': team.name,
        'description': team.description,
        'created_by': team.created_by,
        'created_at': team.created_at.isoformat() if hasattr(team.created_at, 'isoformat') else str(team.created_at),
        'updated_at': team.updated_at.isoformat() if hasattr(team.updated_at, 'isoformat') else str(team.updated_at),
        'members': members_list
    }), 200

@teams_bp.route('/<team_id>', methods=['PUT'])
@jwt_required()
def update_team(team_id):
    identity = get_jwt_identity()
    if isinstance(identity, dict):
        current_user_id = identity['id']
    else:
        current_user_id = identity

    # Check if user is the owner of the team
    team = Team.query().get(team_id)
    if not team or team.created_by != current_user_id:
        return jsonify({'error': 'Only team creator can update the team'}), 403

    data = request.get_json()

    if 'name' in data:
        team.name = data['name'].strip()
    if 'description' in data:
        team.description = data['description']

    team.save()  # Save to MongoDB

    return jsonify({
        'message': 'Team updated successfully',
        'team': {
            'id': team.id,
            'name': team.name,
            'description': team.description
        }
    }), 200

@teams_bp.route('/<team_id>', methods=['DELETE'])
@jwt_required()
def delete_team(team_id):
    identity = get_jwt_identity()
    if isinstance(identity, dict):
        current_user_id = identity['id']
    else:
        current_user_id = identity

    # Check if user is the owner of the team
    team = Team.query().get(team_id)
    if not team or team.created_by != current_user_id:
        return jsonify({'error': 'Only team creator can delete the team'}), 403

    # Delete all team members first
    # Get all team members for this team
    team_members = TeamMember.query().filter_by(team_id=team_id)
    for tm in (team_members.items if hasattr(team_members, 'items') else team_members):
        tm.delete()

    # Delete the team in MongoDB
    from mongodb_models import Team as MongoTeam
    result = MongoTeam.delete(team.id)

    if result:
        return jsonify({'message': 'Team deleted successfully'}), 200
    else:
        return jsonify({'error': 'Failed to delete team'}), 500

@teams_bp.route('/<team_id>/members', methods=['POST'])
@jwt_required()
def add_team_member(team_id):
    identity = get_jwt_identity()
    if isinstance(identity, dict):
        current_user_id = identity['id']
    else:
        current_user_id = identity

    # Check if user is the owner of the team
    team = Team.query().get(team_id)
    if not team or team.created_by != current_user_id:
        return jsonify({'error': 'Only team creator can add members'}), 403

    data = request.get_json()

    if 'email' not in data or 'role' not in data:
        return jsonify({'error': 'Email and role are required'}), 400

    # Find user by email
    user_query = User.query().filter_by(email=data['email'].strip().lower())
    user = None
    user_list = user_query.items if hasattr(user_query, 'items') else []
    if not hasattr(user_query, 'items'):  # Direct list from MongoDB
        user_list = user_query

    for u in user_list:
        if u.email == data['email'].strip().lower():
            user = u
            break

    if not user:
        return jsonify({'error': 'User not found'}), 404

    # Check if user is already a member
    existing_members = TeamMember.query().filter_by(user_id=user.id, team_id=team_id)
    existing_member = None
    for em in (existing_members.items if hasattr(existing_members, 'items') else existing_members):
        if str(em.user_id) == str(user.id) and str(em.team_id) == str(team_id):
            existing_member = em
            break

    if existing_member:
        return jsonify({'error': 'User is already a member of this team'}), 409

    team_member = TeamMember(
        user_id=user.id,
        team_id=team_id,
        role=data['role']
    )
    team_member.save()

    return jsonify({
        'message': 'Team member added successfully',
        'member': {
            'id': team_member.id,
            'user_id': user.id,
            'email': user.email,
            'role': team_member.role
        }
    }), 201

@teams_bp.route('/<team_id>/members/<user_id>', methods=['DELETE'])
@jwt_required()
def remove_team_member(team_id, user_id):
    identity = get_jwt_identity()
    if isinstance(identity, dict):
        current_user_id = identity['id']
    else:
        current_user_id = identity

    # Check if user is the owner of the team or trying to remove themselves
    team = Team.query().get(team_id)
    if not team:
        return jsonify({'error': 'Team not found'}), 404

    if team.created_by != current_user_id and current_user_id != user_id:
        return jsonify({'error': 'Only team creator or the user themselves can remove a member'}), 403

    # Cannot remove the owner
    if user_id == team.created_by:
        return jsonify({'error': 'Cannot remove the team creator'}), 400

    # Find the team member
    team_member_query = TeamMember.query().filter_by(user_id=user_id, team_id=team_id)
    team_member = None
    for tm in (team_member_query.items if hasattr(team_member_query, 'items') else team_member_query):
        if str(tm.user_id) == str(user_id) and str(tm.team_id) == str(team_id):
            team_member = tm
            break

    if not team_member:
        return jsonify({'error': 'User is not a member of this team'}), 404

    # Use the delete method on the team member
    success = team_member.delete()

    if success:
        return jsonify({'message': 'Team member removed successfully'}), 200
    else:
        return jsonify({'error': 'Failed to remove team member'}), 500


@teams_bp.route('/<team_id>/leave', methods=['POST'])
@jwt_required()
def leave_team(team_id):
    """Leave a team (non-owner only)."""
    identity = get_jwt_identity()
    current_user_id = identity['id'] if isinstance(identity, dict) else identity

    team = Team.query().get(team_id)
    if not team:
        return jsonify({'error': 'Team not found'}), 404

    if str(team.created_by) == str(current_user_id):
        return jsonify({'error': 'Team owner cannot leave. Delete the team instead.'}), 400

    membership_query = TeamMember.query().filter_by(user_id=current_user_id, team_id=team_id)
    membership = None
    for m in (membership_query.items if hasattr(membership_query, 'items') else membership_query):
        if str(m.user_id) == str(current_user_id) and str(m.team_id) == str(team_id):
            membership = m
            break

    if not membership:
        return jsonify({'error': 'You are not a member of this team'}), 404

    success = membership.delete()
    if success:
        return jsonify({'message': 'You have left the team'}), 200
    return jsonify({'error': 'Failed to leave team'}), 500


@teams_bp.route('/<team_id>/reviews', methods=['GET'])
@jwt_required()
def get_team_reviews(team_id):
    """Return recent code reviews submitted by any team member."""
    identity = get_jwt_identity()
    current_user_id = identity['id'] if isinstance(identity, dict) else identity

    # Verify requester is a member
    membership_query = TeamMember.query().filter_by(user_id=current_user_id, team_id=team_id)
    is_member = any(
        str(m.team_id) == str(team_id) and str(m.user_id) == str(current_user_id)
        for m in (membership_query.items if hasattr(membership_query, 'items') else membership_query)
    )
    if not is_member:
        return jsonify({'error': 'Not a member of this team'}), 403

    # Collect all member user IDs
    all_members_query = TeamMember.query().filter_by(team_id=team_id)
    member_ids = [str(m.user_id) for m in (
        all_members_query.items if hasattr(all_members_query, 'items') else all_members_query
    )]

    if not member_ids:
        return jsonify({'reviews': []}), 200

    from utils.mongodb_utils import get_code_reviews_collection, get_users_collection
    from bson import ObjectId

    reviews_col = get_code_reviews_collection()
    users_col = get_users_collection()

    oid_list = []
    for uid in member_ids:
        try:
            oid_list.append(ObjectId(uid))
        except Exception:
            pass

    # Fetch last 30 completed reviews from team members
    docs = list(reviews_col.find(
        {'user_id': {'$in': oid_list}, 'status': 'completed'},
        {'code': 0}           # exclude raw code to keep payload small
    ).sort('created_at', -1).limit(30))

    # Build a user lookup map
    user_map = {}
    for oid in oid_list:
        u = users_col.find_one({'_id': oid}, {'first_name': 1, 'last_name': 1, 'email': 1})
        if u:
            user_map[str(oid)] = {
                'name': f"{u.get('first_name', '')} {u.get('last_name', '')}".strip() or u.get('email', 'Unknown'),
                'email': u.get('email', ''),
            }

    reviews_out = []
    for d in docs:
        uid_str = str(d.get('user_id', ''))
        submitter = user_map.get(uid_str, {'name': 'Unknown', 'email': ''})

        # Compute average score from scorecard if present
        scorecard = (d.get('review_result') or {}).get('scorecard', {})
        scores = [v for v in scorecard.values() if isinstance(v, (int, float))]
        avg_score = round(sum(scores) / len(scores)) if scores else None

        reviews_out.append({
            'id': str(d['_id']),
            'filename': d.get('filename', 'Unknown'),
            'language': d.get('language', ''),
            'review_type': d.get('review_type', ''),
            'status': d.get('status', ''),
            'score': avg_score,
            'created_at': d['created_at'].isoformat() if hasattr(d.get('created_at'), 'isoformat') else str(d.get('created_at', '')),
            'submitter_name': submitter['name'],
            'submitter_email': submitter['email'],
        })

    return jsonify({'reviews': reviews_out}), 200