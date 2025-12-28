#!/usr/bin/env python3
"""
Test script to verify the enhanced code review functionality
"""

import sys
import os

# Add the backend directory to the path so we can import the modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from utils.ai_review import perform_ai_code_review, extract_scorecard, extract_issues, extract_suggestions, extract_improved_code, generate_detailed_explanations

def test_enhanced_review():
    """Test the enhanced code review functionality"""
    
    # Sample Python code for testing
    test_code = '''
def calculate_factorial(n):
    """Calculate factorial of n"""
    if n < 0:
        return None
    elif n == 0 or n == 1:
        return 1
    else:
        result = 1
        for i in range(2, n + 1):
            result = result * i
        return result

# Example usage
password = "secret123"  # This is a security issue
print(calculate_factorial(5))
'''
    
    print("Testing enhanced code review functionality...")
    print("="*50)
    
    # Test the enhanced review function
    review_result = perform_ai_code_review(test_code, "python", "deep")
    
    print("Review Result Keys:", list(review_result.keys()))
    print()
    
    # Test scorecard
    print("Scorecard:")
    for key, value in review_result.get('scorecard', {}).items():
        print(f"  {key}: {value}/100")
    print()
    
    # Test issues
    print("Issues Found:")
    for issue in review_result.get('issues', []):
        print(f"  - Type: {issue.get('type')}")
        print(f"    Description: {issue.get('description')}")
        print(f"    Severity: {issue.get('severity')}")
        print(f"    Explanation: {issue.get('explanation', 'N/A')}")
        print(f"    Line: {issue.get('lineNumber', 'N/A')}")
        print()
    
    # Test suggestions
    print("Suggestions:")
    for suggestion in review_result.get('aiSuggestions', []):
        print(f"  - {suggestion}")
    print()

    # Test detailed explanations
    print("Detailed Explanations:")
    detailed_explanations = review_result.get('detailed_explanations', {})
    for category, explanation in detailed_explanations.items():
        print(f"  {category}:")
        if isinstance(explanation, dict):
            for key, value in explanation.items():
                print(f"    {key}: {value}")
        print()

    # Test improved code
    print("Improved Code:")
    print(review_result.get('improvedCode', 'N/A'))
    print()
    
    print("Enhanced code review functionality test completed successfully!")

if __name__ == "__main__":
    test_enhanced_review()