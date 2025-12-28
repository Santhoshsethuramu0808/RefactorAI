#!/usr/bin/env python3
"""
Test script to debug the actual AI response format
"""
import os
import sys
# Add the backend directory to the path so we can import from utils
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from utils.ai_review import AIReviewer
import json
import re

# Monkey-patch the perform_code_review method to see what the AI actually returns
original_perform_code_review = None

def debug_perform_code_review(self, code: str, language: str, review_type: str, file_name: str = None):
    """Debug version that shows the raw AI response"""
    try:
        prompt = self._generate_review_prompt(code, language, review_type, file_name)

        response = self.client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=4000,
            temperature=0.3,
        )

        ai_response = response.choices[0].message.content
        print("Raw AI Response:")
        print("="*50)
        print(ai_response)
        print("="*50)
        
        # Extract JSON part if present
        json_match = re.search(r'\{.*\}', ai_response, re.DOTALL)
        if json_match:
            print("\nExtracted JSON part:")
            print("-"*30)
            print(json_match.group())
            print("-"*30)
        else:
            print("\nNo JSON found in response!")
        
        # Now call the original parsing
        return self._parse_ai_response(ai_response, code)

    except Exception as e:
        print(f"AI Review Error: {e}")
        return self._get_fallback_review(code)

def test_debug():
    print("Testing with debug output...")
    
    # Set the environment variable for the test
    os.environ['GROQ_API_KEY'] = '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'
    
    try:
        # Monkey-patch the method
        AIReviewer._parse_ai_response = debug_parse_ai_response
        AIReviewer.perform_code_review = debug_perform_code_review
        
        # Initialize the AIReviewer
        reviewer = AIReviewer(os.environ['GROQ_API_KEY'])
        print("AIReviewer initialized successfully")
        
        # Test code to analyze
        test_code = '''
def insecure_function(user_input):
    # This is a command injection vulnerability
    command = "ls " + user_input
    os.system(command)
'''
        
        # Perform a review
        result = reviewer.perform_code_review(
            code=test_code,
            language='python',
            review_type='security'
        )
        
        print("\nFinal result:")
        print(json.dumps(result, indent=2))
        
        # Check if we got the fallback response
        if (len(result.get('ai_suggestions', [])) == 1 and 
            result['ai_suggestions'][0].get('description') == 'Code submitted for review'):
            print("\n⚠️  Still getting fallback response")
        else:
            print("\n✅ Success: Got proper AI analysis!")
            
    except Exception as e:
        print(f"Error occurred: {e}")
        import traceback
        traceback.print_exc()

def debug_parse_ai_response(self, response: str, original_code: str) -> dict:
    """Debug version of the parse function"""
    print(f"\nParsing response (first 300 chars): {response[:300]}...")
    
    try:
        # First, try to extract JSON from the response
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            print(f"Found JSON match: {json_match.group()[:200]}...")
            try:
                parsed = json.loads(json_match.group())
                print("Successfully parsed JSON!")
                return self._validate_review_structure(parsed, original_code)
            except json.JSONDecodeError as e:
                print(f"JSON decode error: {e}")
                # If direct parsing fails, try to clean up the response first
                cleaned_response = json_match.group()
                # Remove markdown code block markers if present
                cleaned_response = cleaned_response.replace('```json', '').replace('```', '').strip()
                print(f"Cleaned response: {cleaned_response[:200]}...")
                try:
                    parsed = json.loads(cleaned_response)
                    print("Successfully parsed cleaned JSON!")
                    return self._validate_review_structure(parsed, original_code)
                except json.JSONDecodeError as e2:
                    print(f"Still failed to parse cleaned JSON: {e2}")
                    print(f"Cleaned response was: {cleaned_response}")
                    return self._get_fallback_review(original_code)
        else:
            print("No JSON found in response")
            return self._get_fallback_review(original_code)
    except Exception as e:
        print(f"Error in debug parse: {e}")
        return self._get_fallback_review(original_code)

if __name__ == "__main__":
    test_debug()