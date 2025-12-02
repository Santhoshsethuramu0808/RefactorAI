import groq
import json
import re
from typing import Dict, List, Any
try:
    from json_repair import repair_json
except ImportError:
    repair_json = None

class AIReviewer:
    def __init__(self, api_key: str):
        if not api_key or api_key == 'your-groq-api-key-here':
            raise ValueError("Valid GROQ_API_KEY is required")
        # Handle potential proxy issues by temporarily clearing proxy environment variables
        import os

        # Temporarily clear proxy-related environment variables if they exist
        proxy_backup = {}
        for var in ['HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy']:
            if var in os.environ:
                proxy_backup[var] = os.environ[var]
                del os.environ[var]

        try:
            self.client = groq.Groq(api_key=api_key)
        except TypeError as e:
            if "proxies" in str(e):
                # If there's still a proxies error, it means there's a deeper issue
                # with the groq library or environment config
                raise ValueError(f"Groq client initialization failed due to proxy configuration: {str(e)}")
            else:
                raise  # Re-raise if it's a different TypeError
        except Exception as e:
            raise e
        finally:
            # Restore original proxy settings
            for var, value in proxy_backup.items():
                os.environ[var] = value

    def perform_code_review(self, code: str, language: str, review_type: str, file_name: str = None) -> Dict[str, Any]:
        """Perform comprehensive AI code review using Groq"""
        try:
            prompt = self._generate_review_prompt(code, language, review_type, file_name)

            response = self.client.chat.completions.create(
                model="llama-3.1-8b-instant",  # Using currently supported Llama 3.1 8B model for code analysis
                messages=[{"role": "user", "content": prompt}],
                max_tokens=4000,
                temperature=0.3,
            )

            ai_response = response.choices[0].message.content
            return self._parse_ai_response(ai_response, code)

        except Exception as e:
            print(f"AI Review Error: {e}")
            return self._get_fallback_review(code)

    def perform_project_review(self, project_files: List[Dict[str, str]], review_type: str) -> Dict[str, Any]:
        """Perform comprehensive AI code review on a multi-file project"""
        try:
            prompt = self._generate_project_review_prompt(project_files, review_type)

            response = self.client.chat.completions.create(
                model="llama-3.1-8b-instant",  # Using currently supported Llama 3.1 8B model for code analysis
                messages=[{"role": "user", "content": prompt}],
                max_tokens=4000,
                temperature=0.3,
            )

            ai_response = response.choices[0].message.content

            # Parse the response assuming it's structured for multi-file review
            return self._parse_project_review_response(ai_response, project_files)

        except Exception as e:
            print(f"Project AI Review Error: {e}")
            # Return fallback review with aggregated info from all files
            fallback_code = "\n\n".join([f["code"] for f in project_files])
            return self._get_fallback_review(fallback_code)

    def _generate_review_prompt(self, code: str, language: str, review_type: str, file_name: str = None) -> str:
        """Generate the AI review prompt"""
        review_focus = {
            'quick': 'basic syntax, common bugs, and simple improvements',
            'deep': 'comprehensive analysis including performance, security, and best practices',
            'security': 'security vulnerabilities, input validation, and secure coding practices',
            'performance': 'performance optimizations, efficiency improvements, and resource usage',
            'bugfix': 'bug detection, logical errors, and debugging suggestions'
        }

        file_context = f"File: {file_name}\n" if file_name else ""

        return f"""Please perform a comprehensive {review_type} code review for the following {language} code.
Focus on: {review_focus.get(review_type, 'general code quality')}

{file_context}Code to review:
``` {language}
{code}
```

Please provide your analysis in the following JSON format:
{{
  "ai_suggestions": [
    {{
      "type": "bug|security|performance|style|logic",
      "description": "Clear description of the issue",
      "line_number": 1,
      "severity": "low|medium|high|critical",
      "suggested_fix": "Specific fix or improvement suggestion"
    }}
  ],
  "improved_code": "The complete improved version of the code",
  "scorecard": {{
    "readability": 85,
    "efficiency": 90,
    "security": 95,
    "structure": 80,
    "comments": 75
  }},
  "test_cases": [
    {{
      "type": "positive|negative|edge|boundary|realworld",
      "description": "Test case description",
      "input": "Input for test",
      "expected_output": "Expected output",
      "code": "Test code if applicable"
    }}
  ],
  "plagiarism_check": {{
    "is_plagiarized": false,
    "similarity_score": 0,
    "sources": []
  }}
}}

Ensure the response is valid JSON only."""

    def _generate_project_review_prompt(self, project_files: List[Dict[str, str]], review_type: str) -> str:
        """Generate the AI review prompt for multi-file projects"""
        review_focus = {
            'quick': 'basic syntax, common bugs, and simple improvements across files',
            'deep': 'comprehensive analysis including performance, security, and best practices across files',
            'security': 'security vulnerabilities, input validation, and secure coding practices across files',
            'performance': 'performance optimizations, efficiency improvements, and resource usage across files',
            'bugfix': 'bug detection, logical errors, and debugging suggestions across files'
        }

        # Build the file list for the prompt
        files_content = []
        for file_info in project_files:
            file_content = f"File: {file_info.get('file_name', 'unnamed')}\nLanguage: {file_info.get('language', 'unknown')}\n"
            file_content += f"``` {file_info.get('language', 'unknown')}\n{file_info['code']}\n```\n"
            files_content.append(file_content)

        all_files_content = "\n".join(files_content)

        return f"""Please perform a comprehensive {review_type} code review for the following multi-file project.
Focus on: {review_focus.get(review_type, 'general code quality')} and cross-file relationships, dependencies, and consistency.

Project files to review:
{all_files_content}

Please provide your analysis in the following JSON format:
{{
  "ai_suggestions": [
    {{
      "type": "bug|security|performance|style|logic|cross-file",
      "description": "Clear description of the issue",
      "file_name": "The name of the file containing the issue",
      "line_number": 1,
      "severity": "low|medium|high|critical",
      "suggested_fix": "Specific fix or improvement suggestion"
    }}
  ],
  "improved_code": "An aggregated improved version incorporating all suggestions",
  "scorecard": {{
    "readability": 85,
    "efficiency": 90,
    "security": 95,
    "structure": 80,
    "comments": 75,
    "consistency": 85
  }},
  "test_cases": [
    {{
      "type": "positive|negative|edge|boundary|realworld|integration",
      "description": "Test case description",
      "input": "Input for test",
      "expected_output": "Expected output",
      "files_involved": ["List of files involved in this test case"]
    }}
  ],
  "plagiarism_check": {{
    "is_plagiarized": false,
    "similarity_score": 0,
    "sources": []
  }},
  "file_relationships": {{
    "dependencies": ["List of file dependencies"],
    "improvements": ["Suggestions for better file organization/modularity"]
  }}
}}

Ensure the response is valid JSON only."""

    def _parse_project_review_response(self, response: str, project_files: List[Dict[str, str]]) -> Dict[str, Any]:
        """Parse the AI response for multi-file project review"""
        try:
            # First, try to extract JSON from the response
            json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', response, re.DOTALL)
            if not json_match:
                # If no code blocks, try to find JSON directly
                json_match = re.search(r'\{.*\}', response, re.DOTALL)

            if json_match:
                json_text = json_match.group(1) if json_match.groups() else json_match.group(0)

                # Remove markdown code block markers if present
                json_text = json_text.replace('```json', '').replace('```', '').strip()

                try:
                    # First, try direct parsing
                    parsed = json.loads(json_text)
                    return self._validate_project_review_structure(parsed, project_files)
                except json.JSONDecodeError:
                    # If direct parsing fails, try to use json-repair if available
                    if repair_json is not None:
                        try:
                            # Use json_repair to fix malformed JSON
                            repaired_json = repair_json(response)
                            parsed = json.loads(repaired_json)
                            return self._validate_project_review_structure(parsed, project_files)
                        except Exception as e:
                            print(f"json-repair failed for project review: {e}")

                    # If json-repair isn't available or failed, try our manual cleaning approach
                    cleaned_json = self._clean_json_response(json_text)

                    try:
                        parsed = json.loads(cleaned_json)
                        return self._validate_project_review_structure(parsed, project_files)
                    except json.JSONDecodeError:
                        print(f"Failed to parse project AI response as JSON after cleaning: {cleaned_json[:200]}...")
                        fallback_code = "\n\n".join([f["code"] for f in project_files])
                        return self._get_fallback_review(fallback_code)
            else:
                print(f"No JSON found in project AI response: {response[:200]}...")
                fallback_code = "\n\n".join([f["code"] for f in project_files])
                return self._get_fallback_review(fallback_code)
        except Exception as e:
            print(f"Error parsing project AI response: {e}")
            fallback_code = "\n\n".join([f["code"] for f in project_files])
            return self._get_fallback_review(fallback_code)

    def _validate_project_review_structure(self, review: Dict[str, Any], project_files: List[Dict[str, str]]) -> Dict[str, Any]:
        """Validate and ensure the project review has all required fields"""
        required_keys = ['ai_suggestions', 'improved_code', 'scorecard', 'test_cases', 'plagiarism_check']

        for key in required_keys:
            if key not in review:
                if key == 'ai_suggestions':
                    review[key] = []
                elif key == 'improved_code':
                    review[key] = "\n\n".join([f["code"] for f in project_files])
                elif key == 'scorecard':
                    review[key] = {
                        "readability": 70,
                        "efficiency": 70,
                        "security": 70,
                        "structure": 70,
                        "comments": 70,
                        "consistency": 70
                    }
                elif key == 'test_cases':
                    review[key] = []
                elif key == 'plagiarism_check':
                    review[key] = {
                        "is_plagiarized": False,
                        "similarity_score": 0,
                        "sources": []
                    }

        # Add file_relationships if not present
        if 'file_relationships' not in review:
            review['file_relationships'] = {
                "dependencies": [],
                "improvements": []
            }

        return review

    def _parse_ai_response(self, response: str, original_code: str) -> Dict[str, Any]:
        """Parse the AI response and ensure valid structure"""
        try:
            # First, try to extract JSON from the response
            json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', response, re.DOTALL)
            if not json_match:
                # If no code blocks, try to find JSON directly
                json_match = re.search(r'\{.*\}', response, re.DOTALL)

            if json_match:
                json_text = json_match.group(1) if json_match.groups() else json_match.group(0)

                # Remove markdown code block markers if present
                json_text = json_text.replace('```json', '').replace('```', '').strip()

                try:
                    # First, try direct parsing
                    parsed = json.loads(json_text)
                    return self._validate_review_structure(parsed, original_code)
                except json.JSONDecodeError:
                    # If direct parsing fails, try to use json-repair if available
                    if repair_json is not None:
                        try:
                            # Use json_repair to fix malformed JSON
                            repaired_json = repair_json(response)
                            parsed = json.loads(repaired_json)
                            return self._validate_review_structure(parsed, original_code)
                        except Exception as e:
                            print(f"json-repair failed: {e}")

                    # If json-repair isn't available or failed, try our manual cleaning approach
                    cleaned_json = self._clean_json_response(json_text)

                    try:
                        parsed = json.loads(cleaned_json)
                        return self._validate_review_structure(parsed, original_code)
                    except json.JSONDecodeError:
                        print(f"Failed to parse AI response as JSON after cleaning: {cleaned_json[:300]}...")

                        # At this point, we've tried multiple approaches, so return fallback
                        print("All parsing attempts failed, returning fallback review")
                        return self._get_fallback_review(original_code)
            else:
                print(f"No JSON found in AI response: {response[:200]}...")
                return self._get_fallback_review(original_code)
        except Exception as e:
            print(f"Error parsing AI response: {e}")
            return self._get_fallback_review(original_code)

    def _clean_json_response(self, json_text: str) -> str:
        """Clean up JSON response to handle multi-line strings and other formatting issues"""
        # The issue is that the AI returns Python code with triple-quoted strings inside JSON
        # We need a robust approach to handle this
        import re

        # Method 1: Handle specific problematic fields like "improved_code", "code" in test_cases
        # Find the start and end positions of triple-quoted content and properly escape it

        # Find all "key": """...""" patterns and replace the content properly
        def fix_multiline_content(match):
            full_match = match.group(0)
            key_part = match.group(1)  # e.g., "improved_code":
            content = match.group(2)   # The actual content between triple quotes

            # Properly escape newlines and quotes in the content
            escaped_content = content.replace('\\', '\\\\')  # Escape backslashes first
            escaped_content = escaped_content.replace('\n', '\\n')  # Then escape newlines
            escaped_content = escaped_content.replace('\r', '\\r')  # And carriage returns
            escaped_content = escaped_content.replace('"', '\\"')  # Finally escape quotes
            # Handle f-string expressions correctly
            escaped_content = re.sub(r'\{([^}]*)\}', r'\\{\1\\}', escaped_content)  # Escape braces in f-strings
            # Fix the f-string brace issue more specifically
            escaped_content = re.sub(r'f"([^"]*)"', lambda m: f'f\\\"{m.group(1)}\\\"', escaped_content)  # Handle f-strings

            # Actually, let's fix f-strings differently - we need to be more careful
            # Reset and handle f-strings properly
            escaped_content = content.replace('\\', '\\\\')  # Escape backslashes first
            escaped_content = escaped_content.replace('\n', '\\n')  # Then escape newlines
            escaped_content = escaped_content.replace('\r', '\\r')  # And carriage returns
            escaped_content = escaped_content.replace('"', '\\"')  # Finally escape quotes

            # Now fix the f-strings issue - replace f"{variable}" with f\"{variable}\"
            # Use a more careful approach
            import re
            # This is still complex. Let's use a simpler approach - just replace the triple-quoted
            # sections entirely, focusing on the most common issue with the improved_code field.

            # A more systematic approach: find and replace triple-quoted content
            # First, let's fix the specific f-string example: f"Error executing command: {e}"
            # In JSON, it would need to be "f\\"Error executing command: \\{e}\\""

            # Actually, let's use a different approach. Let's find all triple-quoted sections,
            # process them separately, then put them back properly escaped.

            # The content already has the triple-quoted parts stripped, so let's just escape it properly
            return f'{key_part}"{escaped_content}",'

        # Use a more targeted approach: find "field_name": """content""" patterns and fix them
        pattern = r'("[^"]*"\s*:\s*)"""\s*\n?((?:[^"]|"(?!"))*?)"""\s*([,\}\]\s]*)'

        # A better solution would be to manually parse the JSON string, looking for
        # triple-quoted values and fixing them. Let's implement a character-by-character parser:

        result = ""
        i = 0
        while i < len(json_text):
            # Look for triple quotes
            if i <= len(json_text) - 3 and json_text[i:i+3] == '"""':
                # This is a problem area - we're inside a value that starts with """
                # Find the end of this triple-quoted section
                start = i
                i += 3  # Skip the opening """

                # Find the closing """
                content_start = i
                level = 1  # We're inside the triple-quoted content
                while i < len(json_text):
                    # Look for the closing """
                    if i <= len(json_text) - 3 and json_text[i:i+3] == '"""':
                        # Found potential closing
                        # Check if this is actually the end by looking ahead at what comes next
                        after = json_text[i+3:i+4] if i+3 < len(json_text) else ''
                        # We need to make sure the """ is followed by something appropriate (comma, brace, bracket, etc.)
                        if after in [',', '}', ']', '\n', ' ', '\t', '\r']:
                            break
                    i += 1

                if i < len(json_text):
                    # Extract the content between the triple quotes
                    content = json_text[content_start:i]
                    # Properly escape this content for JSON
                    escaped_content = content.replace('\\', '\\\\')  # Escape backslashes first
                    escaped_content = escaped_content.replace('\n', '\\n')  # Then escape newlines
                    escaped_content = escaped_content.replace('\r', '\\r')  # And carriage returns
                    escaped_content = escaped_content.replace('"', '\\"')  # Finally escape quotes

                    # Add the properly escaped string to our result
                    result += f'"{escaped_content}"'
                    i += 3  # Skip the closing """
                else:
                    # End of string reached without finding closing triple quotes
                    # Add the original text and break
                    result += json_text[start:]
                    break
            else:
                result += json_text[i]
                i += 1

        return result

    def _validate_review_structure(self, review: Dict[str, Any], original_code: str) -> Dict[str, Any]:
        """Validate and ensure the review has all required fields"""
        required_keys = ['ai_suggestions', 'improved_code', 'scorecard', 'test_cases', 'plagiarism_check']

        for key in required_keys:
            if key not in review:
                if key == 'ai_suggestions':
                    review[key] = []
                elif key == 'improved_code':
                    review[key] = original_code
                elif key == 'scorecard':
                    review[key] = {
                        "readability": 70,
                        "efficiency": 70,
                        "security": 70,
                        "structure": 70,
                        "comments": 70
                    }
                elif key == 'test_cases':
                    review[key] = []
                elif key == 'plagiarism_check':
                    review[key] = {
                        "is_plagiarized": False,
                        "similarity_score": 0,
                        "sources": []
                    }

        return review

    def _get_fallback_review(self, code: str) -> Dict[str, Any]:
        """Return a basic review when AI analysis fails"""
        return {
            "ai_suggestions": [
                {
                    "type": "style",
                    "description": "Code submitted for review",
                    "line_number": 1,
                    "severity": "low",
                    "suggested_fix": "Consider adding more comments and following language-specific best practices"
                }
            ],
            "improved_code": code,
            "scorecard": {
                "readability": 70,
                "efficiency": 70,
                "security": 70,
                "structure": 70,
                "comments": 70
            },
            "test_cases": [
                {
                    "type": "positive",
                    "description": "Basic functionality test",
                    "input": "Sample input",
                    "expected_output": "Expected output",
                    "code": "# Test code here"
                }
            ],
            "plagiarism_check": {
                "is_plagiarized": False,
                "similarity_score": 0,
                "sources": []
            }
        }

    def chat_with_ai(self, message: str, code_context: str = "") -> str:
        """Chat with AI assistant for debugging and explanations"""
        try:
            context = f"Code context:\n{code_context}\n\n" if code_context else ""
            prompt = f"{context}User question: {message}\n\nPlease provide a helpful response about programming, debugging, or code improvement."

            response = self.client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=1000,
                temperature=0.7,
            )

            return response.choices[0].message.content

        except Exception as e:
            error_msg = f"Sorry, I encountered an error: {str(e)}. Please try again."
            print(f"Chat AI Error: {error_msg}")  # Print for server logs
            return error_msg

# Global instance
ai_reviewer = None

def get_ai_reviewer(api_key: str) -> AIReviewer:
    """Get or create AI reviewer instance"""
    # Create a new instance each time to avoid potential connection issues
    # This addresses the proxy issue that can occur with reused instances
    return AIReviewer(api_key)