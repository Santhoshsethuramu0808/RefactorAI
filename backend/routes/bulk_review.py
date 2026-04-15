"""
Bulk Review - Upload a ZIP file and review all code files inside it
POST /api/bulk-review/upload  multipart/form-data: file=<zip>, review_type=<type>
"""
import io
import zipfile
import os
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity

from utils.mongodb_utils import (
    create_code_review_document,
    check_and_increment_quota_atomic,
)
from services.review_worker_service import start_review_worker

bulk_review_bp = Blueprint('bulk_review_bp', __name__)

# Map file extensions to language names
EXT_TO_LANG = {
    'py': 'python', 'js': 'javascript', 'jsx': 'javascript',
    'ts': 'javascript', 'tsx': 'javascript', 'java': 'java',
    'cpp': 'cpp', 'cc': 'cpp', 'c': 'cpp', 'h': 'cpp',
    'php': 'php', 'html': 'html', 'htm': 'html',
    'css': 'css', 'sql': 'sql', 'rb': 'javascript',
    'go': 'javascript', 'cs': 'javascript',
}

# Skip non-code files and large files
SKIP_DIRS = {'.git', 'node_modules', '__pycache__', '.venv', 'venv', 'dist', 'build'}
MAX_FILE_BYTES = 50_000    # 50 KB per file
MAX_FILES = 20             # max files per ZIP


@bulk_review_bp.route('/upload', methods=['POST'])
@jwt_required()
def upload_zip():
    uid = get_jwt_identity()

    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400

    uploaded_file = request.files['file']
    if not uploaded_file.filename.lower().endswith('.zip'):
        return jsonify({'error': 'Only ZIP files are accepted'}), 400

    review_type = request.form.get('review_type', 'quick')
    if review_type not in ('quick', 'deep', 'security', 'performance', 'bugfix'):
        review_type = 'quick'

    try:
        zip_bytes = uploaded_file.read()
        zf = zipfile.ZipFile(io.BytesIO(zip_bytes))
    except zipfile.BadZipFile:
        return jsonify({'error': 'Invalid or corrupt ZIP file'}), 400

    # Collect reviewable files
    code_files = []
    for name in zf.namelist():
        # Skip directories and hidden/build paths
        parts = name.replace('\\', '/').split('/')
        if any(p.startswith('.') or p in SKIP_DIRS for p in parts):
            continue
        if name.endswith('/'):
            continue
        ext = name.rsplit('.', 1)[-1].lower() if '.' in name else ''
        if ext not in EXT_TO_LANG:
            continue
        info = zf.getinfo(name)
        if info.file_size > MAX_FILE_BYTES or info.file_size == 0:
            continue
        code_files.append((name, ext))

    if not code_files:
        return jsonify({'error': 'No reviewable code files found in ZIP (supported: py, js, java, cpp, php, html, css, sql)'}), 400

    # Limit to MAX_FILES
    code_files = code_files[:MAX_FILES]

    started = []
    skipped = []

    for filename, ext in code_files:
        quota_result = check_and_increment_quota_atomic(uid)
        if not quota_result['success']:
            skipped.append({'filename': filename, 'reason': 'quota exceeded'})
            continue

        try:
            content = zf.read(filename).decode('utf-8', errors='replace')
        except Exception:
            skipped.append({'filename': filename, 'reason': 'could not read file'})
            continue

        lang = EXT_TO_LANG[ext]
        title = os.path.basename(filename)

        review_doc = create_code_review_document(uid, {
            'title': title,
            'filename': filename,
            'code': content,
            'language': lang,
            'review_type': review_type,
        })
        review_id = str(review_doc['_id'])
        start_review_worker(review_id)
        started.append({'filename': filename, 'review_id': review_id, 'language': lang})

    return jsonify({
        'message': f'{len(started)} review(s) started',
        'started': started,
        'skipped': skipped,
        'total_files': len(code_files),
    }), 202
