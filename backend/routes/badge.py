"""
CI/CD Badge endpoint
GET /api/badge/review/<review_id>  - returns an SVG score badge for a specific review
GET /api/badge/user                - returns SVG with the authenticated user's avg score
"""
from flask import Blueprint, Response, request
from flask_jwt_extended import jwt_required, get_jwt_identity, verify_jwt_in_request
from bson import ObjectId
from utils.mongodb_utils import get_code_reviews_collection, get_users_collection

badge_bp = Blueprint('badge_bp', __name__)


def _score_color(score: int) -> str:
    if score >= 80:
        return '#22c55e'   # green
    if score >= 60:
        return '#f59e0b'   # amber
    return '#ef4444'       # red


def _badge_svg(label: str, value: str, color: str) -> str:
    label_width = max(len(label) * 7, 40)
    value_width = max(len(value) * 8, 36)
    total_width = label_width + value_width
    label_x = label_width // 2
    value_x = label_width + value_width // 2
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{total_width}" height="20">
  <linearGradient id="s" x2="0" y2="100%">
    <stop offset="0" stop-color="#bbb" stop-opacity=".1"/>
    <stop offset="1" stop-opacity=".1"/>
  </linearGradient>
  <clipPath id="r"><rect width="{total_width}" height="20" rx="3"/></clipPath>
  <g clip-path="url(#r)">
    <rect width="{label_width}" height="20" fill="#555"/>
    <rect x="{label_width}" width="{value_width}" height="20" fill="{color}"/>
    <rect width="{total_width}" height="20" fill="url(#s)"/>
  </g>
  <g fill="#fff" text-anchor="middle" font-family="DejaVu Sans,Verdana,Geneva,sans-serif" font-size="11">
    <text x="{label_x}" y="15" fill="#010101" fill-opacity=".3">{label}</text>
    <text x="{label_x}" y="14">{label}</text>
    <text x="{value_x}" y="15" fill="#010101" fill-opacity=".3">{value}</text>
    <text x="{value_x}" y="14">{value}</text>
  </g>
</svg>"""


@badge_bp.route('/review/<review_id>', methods=['GET'])
def review_badge(review_id):
    """Public badge for a specific review (review must exist)."""
    try:
        doc = get_code_reviews_collection().find_one(
            {'_id': ObjectId(review_id), 'status': 'completed'},
            {'results.scorecard.overall_score': 1}
        )
    except Exception:
        doc = None

    if not doc:
        svg = _badge_svg('code quality', 'N/A', '#9ca3af')
    else:
        score = (doc.get('results') or {}).get('scorecard', {}).get('overall_score', 0)
        svg = _badge_svg('code quality', f'{score}/100', _score_color(score))

    return Response(svg, mimetype='image/svg+xml',
                    headers={'Cache-Control': 'no-cache, max-age=0'})


@badge_bp.route('/user', methods=['GET'])
@jwt_required()
def user_avg_badge():
    """Authenticated badge showing the user's average score across all reviews."""
    uid = get_jwt_identity()
    pipeline = [
        {'$match': {'user_id': ObjectId(uid), 'status': 'completed'}},
        {'$project': {'score': '$results.scorecard.overall_score'}},
        {'$group': {'_id': None, 'avg': {'$avg': '$score'}, 'total': {'$sum': 1}}},
    ]
    res = list(get_code_reviews_collection().aggregate(pipeline))
    if not res or not res[0].get('avg'):
        svg = _badge_svg('avg quality', 'N/A', '#9ca3af')
    else:
        avg = round(res[0]['avg'])
        svg = _badge_svg('avg quality', f'{avg}/100', _score_color(avg))

    return Response(svg, mimetype='image/svg+xml',
                    headers={'Cache-Control': 'no-cache, max-age=0'})
