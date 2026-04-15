"""
Offline Sync Route

Accepts a batch of offline-collected code review submissions from the frontend
and submits them as real reviews. Returns the new review IDs so the frontend
can clear its local IndexedDB store and redirect users to results.
"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

sync_bp = Blueprint("sync_bp", __name__)

VALID_LANGUAGES = {"python", "javascript", "java", "cpp", "php", "html", "css", "sql", "go", "rb"}
VALID_REVIEW_TYPES = {"quick", "deep", "security", "performance", "bugfix"}


@sync_bp.route("/batch", methods=["POST"])
@jwt_required()
def sync_batch():
    """
    Sync offline submissions from the client.

    POST /api/sync/batch
    Body: {
        submissions: [
            {
                offline_id: str,       # client-side temp ID (returned back for tracking)
                title: str,
                code: str,
                language: str,
                review_type: str,
            },
            ...
        ]
    }

    Returns: {
        synced: [{ offline_id, review_id, status }],
        failed: [{ offline_id, error }]
    }
    """
    user_id = get_jwt_identity()
    data = request.get_json() or {}
    submissions = data.get("submissions", [])

    if not isinstance(submissions, list):
        return jsonify({"error": "submissions must be an array"}), 400

    if len(submissions) > 50:
        return jsonify({"error": "Maximum 50 submissions per sync batch"}), 400

    synced = []
    failed = []

    for item in submissions:
        offline_id = item.get("offline_id", "unknown")

        try:
            title = (item.get("title") or "Offline Submission").strip()
            code = (item.get("code") or "").strip()
            language = (item.get("language") or "python").strip().lower()
            review_type = (item.get("review_type") or "quick").strip().lower()

            if not code:
                raise ValueError("code is required")

            if language not in VALID_LANGUAGES:
                language = "python"

            if review_type not in VALID_REVIEW_TYPES:
                review_type = "quick"

            from utils.mongodb_utils import create_code_review_document
            from services.review_worker_service import start_review_worker

            review_doc = create_code_review_document(user_id, {
                "title": title,
                "filename": f"offline_{offline_id[:8]}.{language[:3]}",
                "code": code,
                "language": language,
                "review_type": review_type,
            })
            review_id = str(review_doc["_id"])
            start_review_worker(review_id)

            synced.append({"offline_id": offline_id, "review_id": review_id, "status": "queued"})

        except Exception as exc:
            failed.append({"offline_id": offline_id, "error": str(exc)})

    return jsonify({"synced": synced, "failed": failed}), 200
