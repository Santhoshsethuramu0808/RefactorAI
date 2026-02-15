import sys
import os
import json
from urllib.parse import unquote

# Add the backend directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

# Set environment variables for Vercel
os.environ.setdefault('FLASK_APP', 'backend/app.py')

from app import app

def handler(environ, start_response):
    # Vercel routes /api/* to this handler
    # Flask app has blueprints registered with prefixes like '/api/auth', '/api/reviews', etc.
    # So when Vercel sends /api/auth/register, Flask should receive it as-is and route properly
    # The blueprint with url_prefix='/api/auth' expects the full path /api/auth/register
    environ['SCRIPT_NAME'] = ''

    with app.request_context(environ):
        try:
            # Get the response from Flask
            response = app.full_dispatch_request()

            # Prepare response
            status = f"{response.status_code} {response.status}"
            headers = [(name, value) for name, value in response.headers]

            # Get response data
            response_data = response.get_data()

            start_response(status, headers)
            return [response_data]
        except Exception as e:
            # Handle errors
            import traceback
            error_msg = str(e)
            print(f"Error in handler: {error_msg}")
            print(traceback.format_exc())

            error_response = json.dumps({
                "error": "Internal server error",
                "message": str(e)
            })
            status = "500 Internal Server Error"
            headers = [("Content-Type", "application/json")]
            start_response(status, headers)
            return [error_response.encode()]