#!/usr/bin/env python3
"""
Test script to verify GROQ API functionality directly
"""
import os
import sys
# Add the backend directory to the path so we can import from utils
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))
from utils.ai_review import AIReviewer

def test_groq_api():
    print("Testing GROQ API directly...")
    
    # Load API key from environment
    api_key = os.getenv('GROQ_API_KEY', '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')
    
    print(f"Using API key: {api_key[:10]}...")  # Only show first 10 chars for security
    
    try:
        # Initialize the AIReviewer
        reviewer = AIReviewer(api_key)
        print("AIReviewer initialized successfully")
        
        # Test code to analyze
        test_code = '''
def hello_world():
    name = input("Enter your name: ")
    print("Hello, " + name + "!")
    return name
'''
        
        # Perform a review
        result = reviewer.perform_code_review(
            code=test_code,
            language='python',
            review_type='security'
        )
        
        print("Review completed successfully!")
        print(f"AI Suggestions count: {len(result.get('ai_suggestions', []))}")
        print(f"Scorecard: {result.get('scorecard', {})}")
        
        if result.get('ai_suggestions', []):
            suggestions = result['ai_suggestions']
            print(f"First suggestion: {suggestions[0] if suggestions else 'None'}")
        
        # Check if we got the fallback response
        if (len(result.get('ai_suggestions', [])) == 1 and 
            result['ai_suggestions'][0].get('description') == 'Code submitted for review'):
            print("\n⚠️  WARNING: Got fallback response instead of actual analysis")
            print("This indicates the AI model response might not be parsing correctly.")
        else:
            print("\n✅ SUCCESS: Got proper AI analysis!")
            
        return result
        
    except Exception as e:
        print(f"Error occurred: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    # Set the environment variable for the test
    os.environ['GROQ_API_KEY'] = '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'
    test_groq_api()