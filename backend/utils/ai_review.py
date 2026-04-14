"""
AI Code Review Module

This module implements the AI-powered code review functionality using Groq API
for code analysis, bug detection, security scanning, and improvement suggestions.
"""

import os
from groq import Groq
import json
import re
from typing import Dict, List, Any, Optional, Union, Generator

def get_ai_client(provider='groq', api_key=None):
    """
    Get an AI client for the specified provider.
    Falls back to Groq if the requested provider is unavailable.
    """
    provider = (provider or 'groq').lower()
    if provider == 'groq':
        key = api_key or os.getenv('GROQ_API_KEY')
        if not key or key == 'your-groq-api-key-here':
            return None, 'groq'
        try:
            return Groq(api_key=key), 'groq'
        except Exception:
            return None, 'groq'

    elif provider == 'openai':
        try:
            import openai as _openai
            key = api_key or os.getenv('OPENAI_API_KEY', '')
            if not key:
                raise ValueError('No OpenAI API key configured')
            return _openai.OpenAI(api_key=key), 'openai'
        except ImportError:
            raise ImportError("openai package is not installed. Run: pip install openai")

    elif provider == 'anthropic':
        try:
            import anthropic as _anthropic
            key = api_key or os.getenv('ANTHROPIC_API_KEY', '')
            if not key:
                raise ValueError('No Anthropic API key configured')
            return _anthropic.Anthropic(api_key=key), 'anthropic'
        except ImportError:
            raise ImportError("anthropic package is not installed. Run: pip install anthropic")

    # Unknown provider — fall back to groq
    return get_groq_client(), 'groq'


def perform_ai_review_with_provider(code, language, review_type, provider='groq', api_key=None, custom_rules=None):
    """
    Perform AI code review with a specific provider (groq, openai, or anthropic).
    Returns the same dict format as perform_ai_code_review.
    """
    provider = (provider or 'groq').lower()

    # Build the prompt
    review_prompts = {
        "quick": f"Perform a quick code review for this {language} code. Identify critical issues.",
        "deep": f"Perform a comprehensive code review for this {language} code.",
        "security": f"Perform a security-focused code review for this {language} code. Check OWASP Top 10.",
        "performance": f"Perform a performance-focused code review for this {language} code.",
        "bugfix": f"Review this {language} code specifically for potential bugs and logical errors.",
    }
    base_prompt = review_prompts.get(review_type, review_prompts["quick"])
    if custom_rules:
        import json as _json
        base_prompt += f"\n\nCustom Review Rules (apply these specifically):\n{_json.dumps(custom_rules, indent=2)}"
    full_prompt = f"{base_prompt}\n\nCode to review:\n```{language}\n{code}\n```"

    try:
        if provider == 'openai':
            import openai as _openai
            key = api_key or os.getenv('OPENAI_API_KEY', '')
            client = _openai.OpenAI(api_key=key)
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": full_prompt}],
                temperature=0.3,
                max_tokens=2048,
            )
            review_result = response.choices[0].message.content

        elif provider == 'anthropic':
            import anthropic as _anthropic
            key = api_key or os.getenv('ANTHROPIC_API_KEY', '')
            client = _anthropic.Anthropic(api_key=key)
            message = client.messages.create(
                model="claude-haiku-4-5-20251001",
                max_tokens=2048,
                messages=[{"role": "user", "content": full_prompt}],
            )
            review_result = message.content[0].text

        else:  # groq (default)
            return perform_ai_code_review(code, language, review_type)

        scorecard = extract_scorecard(review_result, code, language)
        return {
            "summary": extract_summary(review_result),
            "aiSuggestions": extract_suggestions(review_result),
            "issues": extract_issues(review_result),
            "improvedCode": extract_improved_code(review_result, code),
            "test_suggestions": generate_test_suggestions(code, language),
            "overall_score": calculate_overall_score(review_result),
            "ai_response": review_result,
            "review_type": review_type,
            "language": language,
            "scorecard": scorecard,
            "detailed_explanations": generate_detailed_explanations(review_result, code, language),
        }

    except Exception as exc:
        import logging
        logging.getLogger('refactorai.ai').warning(
            f"AI provider '{provider}' failed ({exc}), falling back to Groq"
        )
        return perform_ai_code_review(code, language, review_type)


# Initialize Groq client
def get_groq_client():
    api_key = os.getenv('GROQ_API_KEY')
    if not api_key or api_key == 'your-groq-api-key-here':
        # Return None if no API key is available or it's the placeholder
        return None

    # The Groq library doesn't accept a 'proxies' parameter directly
    # Instead, we rely on environment variables being properly handled by the underlying httpx library
    # But we need to ensure we don't pass 'proxies' as a parameter to avoid the error
    try:
        return Groq(api_key=api_key)
    except TypeError as e:
        if "unexpected keyword argument 'proxies'" in str(e):
            # This handles the case where the underlying httpx picks up proxy settings
            # from environment variables and causes issues with the Groq client
            print(f"Proxy configuration error: {e}")
            print("Please ensure your environment proxy settings are configured correctly for the underlying httpx library")
            return None
        else:
            # Re-raise if it's a different TypeError
            raise

def perform_ai_code_review(code: str, language: str = "python", review_type: str = "quick", stream: bool = False) -> Union[Dict[str, Any], Generator[str, None, None]]:
    """
    Perform AI-powered code review using Groq API

    Args:
        code: The source code to review
        language: The programming language of the code
        review_type: Type of review (quick, deep, security, performance, bug_fix)
        stream: Whether to stream the response chunks

    Returns:
        Dictionary containing review results OR a generator yielding response chunks
    """
    client = get_groq_client()

    if not client:
        # Fallback implementation when API key is not available
        return generate_fallback_review(code, language, review_type)

    # Limit size per request to prevent rate limit / token issues,
    # but support arbitrarily large files by chunking instead of truncating.
    # Make this configurable so very large projects can tune it via env var.
    try:
        # You can raise this (e.g. 30000 or 50000) via MAX_CODE_CHARS_PER_CHUNK in .env
        max_code_size = int(os.getenv('MAX_CODE_CHARS_PER_CHUNK', '60000'))
    except ValueError:
        max_code_size = 15000  # fallback if env is misconfigured

    try:
        # Define the review prompt based on review type
        review_prompts = {
            "quick": f"Perform a quick code review for this {language} code. Identify critical issues such as syntax errors, major logical flaws, obvious best practice violations, and potential security vulnerabilities. Provide concise suggestions for improvements focusing on the most impactful changes.",
            "deep": f"Perform a comprehensive code review for this {language} code. Analyze code quality, adherence to best practices, maintainability, performance, potential bugs, security concerns, and architectural patterns. Provide detailed suggestions for improvements, including refactoring recommendations, code organization, and specific implementation alternatives where appropriate.",
            "security": f"Perform a security-focused code review for this {language} code. Thoroughly examine for potential security vulnerabilities including injection flaws (SQL, command, script), authentication and authorization issues, data exposure, privilege escalation, cross-site scripting (XSS), cross-site request forgery (CSRF), buffer overflows, insecure deserialization, and other OWASP Top 10 vulnerabilities. Provide specific security recommendations and secure coding practices.",
            "performance": f"Perform a performance-focused code review for this {language} code. Analyze for performance bottlenecks, inefficient algorithms, memory leaks, unnecessary computations, database query optimization opportunities, I/O operations, caching strategies, and resource management issues. Suggest specific optimizations and performance improvements with code examples where applicable.",
            "bug_fix": f"Review this {language} code specifically for potential bugs and logical errors. Identify issues that could lead to runtime errors, incorrect behavior, unexpected results, edge cases not handled, null pointer exceptions, array out of bounds, infinite loops, race conditions, and other runtime anomalies. Provide specific fixes and code examples for identified issues."
        }

        # Get the appropriate prompt
        base_prompt = review_prompts.get(review_type, review_prompts["quick"])

        # If the code fits in one chunk, use the simple path
        if len(code) <= max_code_size:
            full_prompt = f"{base_prompt}\n\nCode to review:\n```{language}\n{code}\n```"

            chat_completion = client.chat.completions.create(
                messages=[
                    {
                        "role": "user",
                        "content": full_prompt,
                    }
                ],
                model="llama-3.3-70b-versatile",  # Using valid Groq model
                temperature=0.3,  # Lower temperature for more consistent, analytical responses
                max_tokens=2048,
                timeout=60,  # 60 second timeout to prevent hanging
                stream=stream
            )

            if stream:
                def generate():
                    # Yield initial structure if needed, or just yielded text chunks
                    # Here we just yield the text content
                    for chunk in chat_completion:
                        if chunk.choices[0].delta.content:
                            yield chunk.choices[0].delta.content
                return generate()

            review_result = chat_completion.choices[0].message.content
            scorecard = extract_scorecard(review_result, code, language)

            return {
                "summary": extract_summary(review_result),
                "aiSuggestions": extract_suggestions(review_result),
                "issues": extract_issues(review_result),
                "improvedCode": extract_improved_code(review_result, code),
                "test_suggestions": generate_test_suggestions(code, language),
                "overall_score": calculate_overall_score(review_result),
                "ai_response": review_result,
                "review_type": review_type,
                "language": language,
                "scorecard": scorecard,
                "detailed_explanations": generate_detailed_explanations(review_result, code, language)
            }

        # Large file path: split into chunks and aggregate results
        # Only log details about chunking when AI_REVIEW_DEBUG=1 to avoid noisy logs.
        if os.getenv('AI_REVIEW_DEBUG', '0') == '1':
            print(f"Code size ({len(code)} chars) exceeds per-request limit ({max_code_size}). Splitting into chunks for full-file review...")

        chunks = []
        start = 0
        while start < len(code):
            end = start + max_code_size
            chunks.append(code[start:end])
            start = end

        all_review_texts = []
        aggregated_scores = {"code_quality": 0, "maintainability": 0, "security": 0, "performance": 0}
        num_scored_chunks = 0

        for idx, chunk in enumerate(chunks):
            chunk_prompt = (
                f"You are reviewing chunk {idx + 1} of {len(chunks)} from a large {language} code file. "
                f"Point out issues and suggestions for this chunk. Later we will aggregate all chunks into a full review.\n\n"
                f"{base_prompt}"
            )
            full_prompt = f"{chunk_prompt}\n\nCode chunk to review:\n```{language}\n{chunk}\n```"

            chat_completion = client.chat.completions.create(
                messages=[
                    {
                        "role": "user",
                        "content": full_prompt,
                    }
                ],
                model="llama-3.3-70b-versatile",
                temperature=0.3,
                max_tokens=2048,
            )

            chunk_review_text = chat_completion.choices[0].message.content
            all_review_texts.append(f"=== Chunk {idx + 1}/{len(chunks)} Review ===\n{chunk_review_text}")

            # Score this chunk based on its code only
            chunk_score = extract_scorecard(chunk_review_text, chunk, language)
            for key in aggregated_scores.keys():
                aggregated_scores[key] += chunk_score.get(key, 0)
            num_scored_chunks += 1

        # Combine all chunk texts into a single review text
        combined_review_text = "\n\n".join(all_review_texts)

        # Average the scores across chunks
        if num_scored_chunks > 0:
            for key in aggregated_scores.keys():
                aggregated_scores[key] = int(aggregated_scores[key] / num_scored_chunks)
        else:
            aggregated_scores = extract_scorecard("", code, language)

        return {
            "summary": extract_summary(combined_review_text),
            "aiSuggestions": extract_suggestions(combined_review_text),
            "issues": extract_issues(combined_review_text),
            # For now we keep improved_code as the original code for large files
            "improvedCode": extract_improved_code(combined_review_text, code),
            "test_suggestions": generate_test_suggestions(code, language),
            "overall_score": calculate_overall_score(combined_review_text),
            "ai_response": combined_review_text,
            "review_type": review_type,
            "language": language,
            "scorecard": aggregated_scores,
            "detailed_explanations": generate_detailed_explanations(combined_review_text, code, language)
        }

    except Exception as e:
        # If API call fails, return a fallback review
        error_msg = str(e)
        print(f"Error calling Groq API: {error_msg}")

        # Check if it's an authentication error (invalid API key)
        if "401" in error_msg or "invalid_api_key" in error_msg or "Invalid API Key" in error_msg:
            print("Invalid API key detected. Please update your GROQ_API_KEY in the .env file.")
            raise ValueError("AI service authentication failed: invalid or missing GROQ_API_KEY. Please contact the administrator.")

        # Check if it's a rate limit or request size error
        if "413" in error_msg or "rate_limit" in error_msg or "Request too large" in error_msg or "tokens" in error_msg:
            print("Request too large or rate limit exceeded. Using fallback review mechanism.")
            return generate_fallback_review(code, language, review_type)

        return generate_fallback_review(code, language, review_type)

def extract_summary(review_text: str) -> str:
    """Extract the summary from the review text"""
    # In a real implementation, this would parse the AI response to extract the summary
    lines = review_text.split('\n')
    # Look for a summary section in the response
    for i, line in enumerate(lines):
        if 'summary' in line.lower() or 'overall' in line.lower():
            # Return the next few lines as the summary
            summary_lines = []
            for j in range(i+1, min(i+6, len(lines))):
                if lines[j].strip() and not lines[j].lower().startswith('suggestion'):
                    summary_lines.append(lines[j])
                else:
                    break
            return ' '.join(summary_lines) if summary_lines else review_text[:500]
    # If no summary section found, return the first 500 characters
    return review_text[:500]

def extract_suggestions(review_text: str) -> List[str]:
    """Extract suggestions from the review text with detailed explanations"""
    import re

    # In a real implementation, this would parse the AI response to extract suggestions
    suggestions = []
    lines = review_text.split('\n')

    # More comprehensive pattern matching for suggestions
    suggestion_patterns = [
        r'(suggest|recommend|consider|you should|it would be better to|try to|add|implement|use|avoid|refactor)',
        r'(improve|enhance|optimize|fix|correct|address|resolve|solve)',
        r'(add|include|provide|document|explain|clarify|comment)',
        r'(better|more efficient|more secure|more maintainable|more readable)'
    ]

    for line in lines:
        line_lower = line.lower().strip()
        for pattern in suggestion_patterns:
            if re.search(pattern, line_lower):
                suggestion = line.strip()
                if suggestion and suggestion not in suggestions and len(suggestion) > 10:  # Avoid very short suggestions
                    suggestions.append(suggestion)

    # Limit to 5 suggestions if we have more
    if suggestions:
        return suggestions[:5]
    else:
        return ["Improve code readability", "Add error handling", "Consider performance implications",
                "Add proper documentation", "Follow language-specific best practices"]

def extract_issues(review_text: str) -> List[Dict[str, Any]]:
    """Extract issues from the review text with detailed explanations"""
    import re

    # In a real implementation, this would parse the AI response to extract issues
    issues = []

    # More comprehensive pattern matching for different issue types
    issue_patterns = [
        # Security issues
        {
            'pattern': r'(security|injection|vulnerability|exploit|authentication|authorization|session|csrf|xss|sql injection)',
            'type': 'security',
            'severity': 'high',
            'description': 'Security vulnerability detected'
        },
        # Performance issues
        {
            'pattern': r'(performance|slow|inefficient|memory leak|resource|bottleneck|optimization)',
            'type': 'performance',
            'severity': 'medium',
            'description': 'Performance issue detected'
        },
        # Bug issues
        {
            'pattern': r'(bug|error|exception|crash|fail|incorrect|wrong|fault)',
            'type': 'bug',
            'severity': 'high',
            'description': 'Potential bug detected'
        },
        # Best practice issues
        {
            'pattern': r'(best practice|anti-pattern|design pattern|refactor|modular|maintainable)',
            'type': 'best_practice',
            'severity': 'medium',
            'description': 'Best practice violation detected'
        },
        # Readability issues
        {
            'pattern': r'(readable|clarity|unclear|complex|confusing|naming|variable name|function name)',
            'type': 'readability',
            'severity': 'low',
            'description': 'Readability issue detected'
        },
        # Maintainability issues
        {
            'pattern': r'(maintain|complexity|duplicate|repetitive|long method|god object)',
            'type': 'maintainability',
            'severity': 'medium',
            'description': 'Maintainability issue detected'
        }
    ]

    lines = review_text.split('\n')
    for line in lines:
        line_lower = line.lower().strip()
        for pattern_info in issue_patterns:
            if re.search(pattern_info['pattern'], line_lower):
                # Extract line number if mentioned
                line_match = re.search(r'line\s+(\d+)', line_lower)
                line_number = int(line_match.group(1)) if line_match else None

                # Extract more detailed description
                detailed_desc = line.strip()
                if len(detailed_desc) > 100:  # Truncate if too long
                    detailed_desc = detailed_desc[:100] + "..."

                issue = {
                    "type": pattern_info['type'],
                    "description": detailed_desc,
                    "severity": pattern_info['severity'],
                    "lineNumber": line_number,
                    "explanation": f"This {pattern_info['type']} issue could impact the code's {pattern_info['type']} characteristics. {detailed_desc}"
                }
                if issue not in issues:  # Avoid duplicates
                    issues.append(issue)

    # If no issues found, return default issues
    if not issues:
        issues = [
            {"type": "best_practice", "description": "Consider following language-specific best practices", "severity": "low", "explanation": "Following language-specific best practices improves code maintainability and readability"},
            {"type": "readability", "description": "Code could be more readable with better variable names", "severity": "low", "explanation": "Using descriptive variable names makes the code easier to understand and maintain"}
        ]

    return issues

def extract_improved_code(review_text: str, original_code: str) -> str:
    """Extract improved code from the review text with detailed explanations"""
    import re

    # Look for code blocks in the AI response that suggest improvements
    # Pattern to match code blocks with language specification
    code_block_pattern = r'```(?:\w+)?\n(.*?)```'
    matches = re.findall(code_block_pattern, review_text, re.DOTALL)

    if matches:
        # Return the first code block that's different from the original
        for match in matches:
            improved_code = match.strip()
            # Check if this is actually different from the original
            if improved_code != original_code.strip():
                return improved_code

    # If no improved code found in response, return original with comments
    lines = original_code.split('\n')
    improved_lines = []

    # Add comments indicating potential improvements
    for i, line in enumerate(lines):
        improved_lines.append(line)
        # Add improvement suggestions as comments for certain patterns
        stripped = line.strip()
        if stripped.startswith('def ') or stripped.startswith('class '):
            improved_lines.append(f"    # TODO: Add docstring for {stripped.split()[1].split('(')[0] if stripped.startswith('def ') else stripped.split()[1].split(':')[0]}")
        elif 'print(' in stripped and 'debug' in stripped.lower():
            improved_lines.append("    # TODO: Remove debug print statement")
        elif 'TODO' in stripped or 'FIXME' in stripped:
            improved_lines.append("    # TODO: Address this issue")

    return '\n'.join(improved_lines)

def generate_test_suggestions(code: str, language: str) -> List[str]:
    """Generate test suggestions for the code"""
    # This would typically analyze the code to suggest specific tests
    # For now, we'll return generic test suggestions based on language
    test_suggestions = [
        "Write unit tests for individual functions",
        "Add edge case tests",
        "Include error handling tests"
    ]

    if language in ['python', 'java', 'javascript']:
        test_suggestions.extend([
            "Test with various input types",
            "Verify return values"
        ])

    return test_suggestions

def generate_detailed_explanations(review_text: str, code: str, language: str) -> Dict[str, Any]:
    """Generate detailed explanations for the code review"""
    import re

    # Analyze the review text and code to generate detailed explanations
    explanations = {
        "code_structure": analyze_code_structure(code, language),
        "security_considerations": analyze_security_issues(code),
        "performance_notes": analyze_performance_issues(code),
        "best_practices": analyze_best_practices(code, language),
        "readability_assessment": analyze_readability(code),
        "maintainability_tips": analyze_maintainability(code)
    }

    return explanations

def analyze_code_structure(code: str, language: str) -> Dict[str, str]:
    """Analyze the code structure and provide explanations"""
    lines = code.split('\n')

    # Count functions/classes
    if language.lower() == 'python':
        functions = len(re.findall(r'^\s*def\s+\w+', code, re.MULTILINE))
        classes = len(re.findall(r'^\s*class\s+\w+', code, re.MULTILINE))
    elif language.lower() in ['javascript', 'js']:
        functions = len(re.findall(r'function\s+\w+|const\s+\w+\s*=', code))
        classes = len(re.findall(r'class\s+\w+', code))
    elif language.lower() == 'java':
        functions = len(re.findall(r'(public|private|protected)\s+\w+\s+\w+\s*\(', code))
        classes = len(re.findall(r'public\s+class\s+\w+', code))
    else:
        functions = len(re.findall(r'def\s+\w+|function\s+\w+|class\s+\w+', code))
        classes = len(re.findall(r'class\s+\w+', code))

    structure_explanation = f"The code contains {functions} function(s) and {classes} class(es). "

    if functions == 0:
        structure_explanation += "Consider breaking down the code into smaller, more manageable functions."
    elif functions > 10:
        structure_explanation += "The code has many functions, which is good for modularity."
    else:
        structure_explanation += "The function count seems reasonable for the code size."

    return {
        "functions_count": functions,
        "classes_count": classes,
        "explanation": structure_explanation
    }

def analyze_security_issues(code: str) -> Dict[str, str]:
    """Analyze the code for potential security issues"""
    security_issues = []

    lines = code.split('\n')
    for i, line in enumerate(lines, 1):
        stripped = line.strip().lower()

        if 'password' in stripped and '=' in stripped:
            security_issues.append(f"Line {i}: Hardcoded password detected")
        elif 'secret' in stripped and '=' in stripped:
            security_issues.append(f"Line {i}: Hardcoded secret detected")
        elif 'api_key' in stripped and '=' in stripped:
            security_issues.append(f"Line {i}: Hardcoded API key detected")
        elif 'sql' in stripped and 'select' in stripped and 'from' in stripped:
            security_issues.append(f"Line {i}: Potential SQL query - ensure protection against injection")
        elif ('input(' in stripped or 'raw_input(' in stripped or 'gets(' in stripped or
              'scanf(' in stripped or 'cin >>' in stripped):
            security_issues.append(f"Line {i}: User input detected - validate and sanitize")

    security_explanation = f"Found {len(security_issues)} potential security issues. "
    if len(security_issues) == 0:
        security_explanation += "No obvious security vulnerabilities detected."
    else:
        security_explanation += "Review these security concerns carefully."

    return {
        "issues_count": len(security_issues),
        "issues": security_issues,
        "explanation": security_explanation
    }

def analyze_performance_issues(code: str) -> Dict[str, str]:
    """Analyze the code for potential performance issues"""
    performance_issues = []

    lines = code.split('\n')
    nested_loop_count = 0

    for i, line in enumerate(lines, 1):
        stripped = line.strip()

        # Count nested loops
        if 'for ' in stripped or 'while ' in stripped:
            indent_level = len(stripped) - len(stripped.lstrip())
            nested_loop_count += 1

        # Check for inefficient operations
        if 'in' in stripped and stripped.count('[') > 0:  # Potential O(n) lookup in list
            performance_issues.append(f"Line {i}: Potential inefficient operation - consider using a set/dict for lookups")
        elif stripped.startswith('print(') or stripped.startswith('console.log') or stripped.startswith('System.out.println'):
            performance_issues.append(f"Line {i}: Debug statement - remove in production")

    performance_explanation = f"Found {len(performance_issues)} potential performance issues. "
    if len(performance_issues) == 0:
        performance_explanation += "No obvious performance bottlenecks detected."
    else:
        performance_explanation += "Consider optimizing these performance concerns."

    return {
        "issues_count": len(performance_issues),
        "issues": performance_issues,
        "explanation": performance_explanation
    }

def analyze_best_practices(code: str, language: str) -> Dict[str, str]:
    """Analyze the code for best practice adherence"""
    best_practice_issues = []

    lines = code.split('\n')

    # Check for comments
    comment_count = len([l for l in lines if l.strip().startswith('#') or '//' in l or l.strip().startswith('/*') or l.strip().startswith("'''") or l.strip().startswith('"""')])

    # Check for function length
    if language.lower() == 'python':
        functions = re.findall(r'def\s+(\w+)\s*\([^)]*\):((?:\n\s+.*)*?)\n(?!\s)', code + '\n', re.MULTILINE)
    else:
        functions = []

    long_functions = []
    for func_name, func_body in functions:
        func_lines = func_body.count('\n')
        if func_lines > 20:
            long_functions.append(func_name)

    if comment_count == 0:
        best_practice_issues.append("No comments found - consider adding documentation")

    if long_functions:
        best_practice_issues.extend([f"Function '{func_name}' is very long - consider refactoring" for func_name in long_functions])

    best_practice_explanation = f"Found {len(best_practice_issues)} best practice concerns. "
    if len(best_practice_issues) == 0:
        best_practice_explanation += "Code follows good best practices."
    else:
        best_practice_explanation += "Consider addressing these best practice concerns."

    return {
        "issues_count": len(best_practice_issues),
        "issues": best_practice_issues,
        "explanation": best_practice_explanation
    }

def analyze_readability(code: str) -> Dict[str, str]:
    """Analyze the code for readability"""
    import re

    readability_issues = []
    lines = code.split('\n')

    # Check for variable naming
    for i, line in enumerate(lines, 1):
        # Find single character variables (excluding common loop variables)
        single_char_vars = re.findall(r'(?:^|\s)([a-ho-zA-HO-Z])\s*=', line)
        for var in single_char_vars:
            if var not in ['i', 'j', 'k', 'x', 'y']:  # Common acceptable single-char vars
                readability_issues.append(f"Line {i}: Single character variable '{var}' - use more descriptive names")

    # Check for line length
    long_lines = [i+1 for i, line in enumerate(lines) if len(line) > 88]
    if long_lines:
        readability_issues.append(f"Lines {', '.join(map(str, long_lines[:5]))} are too long (consider <88 chars)")

    readability_explanation = f"Found {len(readability_issues)} readability concerns. "
    if len(readability_issues) == 0:
        readability_explanation += "Code appears to be readable."
    else:
        readability_explanation += "Improving readability will make the code easier to maintain."

    return {
        "issues_count": len(readability_issues),
        "issues": readability_issues,
        "explanation": readability_explanation
    }

def analyze_maintainability(code: str) -> Dict[str, str]:
    """Analyze the code for maintainability"""
    maintainability_issues = []

    lines = code.split('\n')

    # Check for duplicated code (simple heuristic)
    line_counts = {}
    for line in lines:
        stripped = line.strip()
        if len(stripped) > 10:  # Only consider lines with content
            line_counts[stripped] = line_counts.get(stripped, 0) + 1

    duplicated_lines = [line for line, count in line_counts.items() if count > 2]
    if duplicated_lines:
        maintainability_issues.append(f"Found duplicated code patterns: {len(duplicated_lines)} patterns repeated")

    maintainability_explanation = f"Found {len(maintainability_issues)} maintainability concerns. "
    if len(maintainability_issues) == 0:
        maintainability_explanation += "Code appears maintainable."
    else:
        maintainability_explanation += "Addressing these concerns will improve maintainability."

    return {
        "issues_count": len(maintainability_issues),
        "issues": maintainability_issues,
        "explanation": maintainability_explanation
    }

def calculate_overall_score(review_text: str) -> int:
    """Calculate an overall quality score based on the review"""
    # This would analyze the review to calculate a quality score
    # For now, return a default score
    return 75

def extract_scorecard(review_text: str, code: str, language: str) -> Dict[str, int]:
    """Extract detailed scorecard metrics from the review text with marks for different aspects"""
    import re

    # Analyze the code to generate scorecard metrics
    lines = code.split('\n')
    line_count = len([l for l in lines if l.strip()])

    # Calculate various metrics based on code analysis
    code_quality = 75  # Base score
    maintainability = 75
    security = 75
    performance = 75
    readability = 75
    best_practices = 75

    # Adjust based on code analysis
    # Check for comments ratio
    comment_lines = len([l for l in lines if l.strip().startswith('#') or '//' in l or l.strip().startswith('/*') or l.strip().startswith("'''") or l.strip().startswith('"""')])
    if line_count > 0:
        comment_ratio = comment_lines / line_count
        if comment_ratio < 0.05:  # Less than 5% comments
            maintainability -= 15
            readability -= 10
        elif comment_ratio < 0.1:  # Less than 10% comments
            maintainability -= 10
            readability -= 5
        else:
            maintainability += 5
            readability += 5

    # Check for potential security issues
    for line in lines:
        stripped = line.strip().lower()
        if 'password' in stripped or 'secret' in stripped or 'api_key' in stripped:
            if '=' in stripped:
                security -= 20

    # Check for performance issues
    nested_loops = 0
    for line in lines:
        if 'for ' in line or 'while ' in line:
            nested_loops += 1
    if nested_loops > 3:
        performance -= 10

    # Check for variable naming conventions
    poor_names = 0
    for line in lines:
        # Look for single character variable names (except common ones like i, j, k in loops)
        single_char_vars = re.findall(r'(?:^|\s)([a-ho-zA-HO-Z])\s*=', line)
        for var in single_char_vars:
            if var not in ['i', 'j', 'k']:  # Common loop variables
                poor_names += 1

    if poor_names > 0:
        readability -= poor_names * 5
        best_practices -= poor_names * 3

    # Check for function complexity (simple heuristic)
    function_count = 0
    long_functions = 0  # Functions with more than 20 lines
    for i, line in enumerate(lines):
        if re.match(r'(def |function |func |private void |public void |private int |public int |private string |public string )', line.strip()):
            function_count += 1
            # Count lines until next function or end
            func_end = i + 1
            while func_end < len(lines) and not re.match(r'(def |function |func |private void |public void |private int |public int |private string |public string )', lines[func_end].strip()):
                func_end += 1

            func_lines = func_end - i
            if func_lines > 20:  # Consider functions longer than 20 lines as potentially complex
                long_functions += 1

    if long_functions > 0:
        maintainability -= long_functions * 5
        readability -= long_functions * 3

    # Adjust based on code complexity (simple heuristic)
    if language.lower() == 'python':
        function_count = len(re.findall(r'def\s+\w+\s*\(', code))
    elif language.lower() in ['javascript', 'js']:
        function_count = len(re.findall(r'function\s+\w+|const\s+\w+\s*=|let\s+\w+\s*=', code))
    elif language.lower() == 'java':
        function_count = len(re.findall(r'(public|private|protected)\s+\w+\s+\w+\s*\(', code))

    if function_count > 10:  # Many functions might indicate good modularity
        code_quality += 10
        maintainability += 5
        best_practices += 5
    elif function_count == 0:  # No functions might indicate poor structure
        code_quality -= 10
        maintainability -= 10
        best_practices -= 10

    # Check for error handling (simple heuristic)
    has_error_handling = bool(re.search(r'(try|except|catch|throw|throws|error)', code.lower()))
    if has_error_handling:
        code_quality += 5
        best_practices += 5
    else:
        code_quality -= 5
        best_practices -= 5

    # Ensure scores are within bounds
    code_quality = max(20, min(100, code_quality))
    maintainability = max(20, min(100, maintainability))
    security = max(20, min(100, security))
    performance = max(20, min(100, performance))
    readability = max(20, min(100, readability))
    best_practices = max(20, min(100, best_practices))

    return {
        "code_quality": code_quality,
        "maintainability": maintainability,
        "security": security,
        "performance": performance,
        "readability": readability,
        "best_practices": best_practices
    }

def generate_fallback_review(code: str, language: str, review_type: str) -> Dict[str, Any]:
    """
    Generate a fallback review when API is not available
    This implements enhanced code analysis without AI
    """
    print("Using fallback review mechanism - API key not available or API call failed")

    # Enhanced code analysis
    lines = code.split('\n')
    line_count = len([l for l in lines if l.strip()])

    # Language-specific patterns to look for
    if language.lower() == 'python':
        comment_patterns = ['#']
        string_patterns = ['"""', "'''", '"', "'"]
        function_patterns = ['def ', 'class ']
    elif language.lower() in ['javascript', 'js']:
        comment_patterns = ['//', '/*', '*/']
        string_patterns = ['"', "'", '`']
        function_patterns = ['function ', 'const ', 'let ', 'var ', '=>']
    elif language.lower() == 'java':
        comment_patterns = ['//', '/*', '*/']
        string_patterns = ['"', "'"]
        function_patterns = ['public ', 'private ', 'protected ', 'static ']
    else:
        comment_patterns = ['#', '//', '/*', '*/']
        string_patterns = ['"', "'"]
        function_patterns = []

    # Analyze code structure and potential issues
    potential_issues = []
    empty_blocks = 0
    long_lines = 0
    comment_count = 0
    function_count = 0

    for i, line in enumerate(lines, 1):
        stripped = line.strip()

        # Check for common issues
        if not stripped:
            continue

        # Count lines longer than 88/80 characters (Python/JS style guides)
        if len(line) > 88:
            long_lines += 1
            potential_issues.append({
                "type": "readability",
                "description": f"Line {i} is too long ({len(line)} chars). Consider breaking it up.",
                "severity": "medium",
                "explanation": f"Long lines reduce readability. Try to keep lines under 88 characters for better code formatting.",
                "lineNumber": i
            })

        # Check for development artifacts
        if any(dev_artifact in stripped.lower() for dev_artifact in ['print(', 'console.log', 'debugger', 'console.debug', 'alert(']):
            potential_issues.append({
                "type": "development_artifact",
                "description": f"Found development artifact on line {i}: {stripped[:50]}...",
                "severity": "medium",
                "explanation": f"Development artifacts like print statements should be removed from production code.",
                "lineNumber": i
            })

        # Check for potential hardcoded credentials
        if any(cred in stripped.lower() for cred in ['password', 'secret', 'token', 'api_key', 'key']):
            if any(assign in stripped for assign in ['=', ':']):
                potential_issues.append({
                    "type": "security",
                    "description": f"Possible hardcoded credential on line {i}: {stripped[:50]}...",
                    "severity": "high",
                    "explanation": f"Hardcoded credentials are a security risk. Store sensitive information in environment variables or secure configuration files.",
                    "lineNumber": i
                })

        # Count comments
        if any(comment in stripped for comment in comment_patterns):
            comment_count += 1

        # Count functions/classes
        if any(pattern in stripped for pattern in function_patterns):
            function_count += 1

        # Check for empty code blocks
        if stripped in ['{', '}', 'pass', '...']:
            empty_blocks += 1

    # Calculate code statistics
    code_quality_score = 70  # Base score

    # Adjust score based on analysis
    if comment_count < line_count * 0.1:  # Less than 10% comments
        code_quality_score -= 10
    if long_lines > 0:
        code_quality_score -= min(long_lines * 2, 15)  # Up to 15 points deduction
    if empty_blocks > line_count * 0.1:  # More than 10% empty blocks
        code_quality_score -= 10

    # Ensure score is within bounds
    code_quality_score = max(20, min(95, code_quality_score))

    # Generate more specific suggestions based on review type and language
    suggestions = []

    # Customize suggestions based on review type
    if review_type == "security":
        suggestions.extend([
            "Review input validation and sanitization",
            "Check for proper authentication and authorization",
            "Verify secure handling of sensitive data",
            "Implement proper error handling without information leakage",
            "Review use of cryptographic functions and libraries",
            "Validate all user inputs to prevent injection attacks",
            "Use parameterized queries to prevent SQL injection",
            "Sanitize output to prevent XSS vulnerabilities"
        ])
    elif review_type == "performance":
        suggestions.extend([
            "Optimize algorithm complexity where possible",
            "Minimize unnecessary computations in loops",
            "Consider caching strategies for expensive operations",
            "Review database query efficiency",
            "Optimize memory usage and prevent memory leaks",
            "Minimize I/O operations and batch them when possible",
            "Consider lazy loading for large data structures",
            "Profile code to identify actual bottlenecks"
        ])
    elif review_type == "bug_fix":
        suggestions.extend([
            "Add comprehensive error handling",
            "Validate all inputs and function parameters",
            "Test edge cases and boundary conditions",
            "Check for null pointer exceptions",
            "Verify correct handling of asynchronous operations",
            "Ensure proper resource cleanup with try/finally blocks",
            "Review exception handling to prevent unhandled exceptions",
            "Test concurrent access if applicable"
        ])
    elif review_type == "deep":
        suggestions.extend([
            "Improve code organization and modularity",
            "Refactor complex functions into smaller, focused units",
            "Enhance documentation and code comments",
            "Consider design patterns for better structure",
            "Improve variable and function naming clarity",
            "Reduce code duplication and extract reusable components",
            "Ensure consistent coding style throughout the project",
            "Add proper logging for debugging and monitoring"
        ])
    else:  # quick or default
        suggestions.extend([
            "Consider adding proper error handling",
            "Add comments to explain complex logic",
            "Follow language-specific style guidelines",
            "Consider breaking down complex functions into smaller ones",
            "Review variable naming for clarity and consistency"
        ])

    # Add language-specific suggestions
    if language.lower() == 'python':
        suggestions.extend([
            "Follow PEP 8 style guide",
            "Use type hints for better code documentation",
            "Consider using f-strings for string formatting",
            "Use list comprehensions where appropriate",
            "Leverage Python's built-in libraries efficiently",
            "Use context managers for resource management",
            "Consider using dataclasses for simple data containers",
            "Follow Python naming conventions (snake_case for functions)"
        ])
    elif language.lower() in ['javascript', 'js']:
        suggestions.extend([
            "Use strict mode ('use strict')",
            "Consider using const/let instead of var",
            "Handle asynchronous operations properly with async/await or promises",
            "Use template literals for string interpolation",
            "Implement proper error handling with try/catch blocks",
            "Avoid global variables and use modules for encapsulation",
            "Use arrow functions appropriately",
            "Consider using modern ES6+ features for cleaner code"
        ])
    elif language.lower() == 'java':
        suggestions.extend([
            "Follow Java naming conventions",
            "Use proper exception handling with try-with-resources",
            "Consider memory efficiency and garbage collection",
            "Implement proper equals() and hashCode() methods",
            "Use StringBuilder for string concatenation in loops",
            "Consider using Java streams for collections processing",
            "Follow the principle of least privilege for access modifiers",
            "Use annotations appropriately for code documentation"
        ])

    # Calculate scorecard for fallback
    scorecard = extract_scorecard("", code, language)  # Use empty review text for fallback
    detailed_explanations = generate_detailed_explanations("", code, language)

    # Create an enhanced review with more descriptive content
    review_type_descriptions = {
        "quick": "quick",
        "deep": "comprehensive",
        "security": "security-focused",
        "performance": "performance-focused",
        "bug_fix": "bug-fix focused"
    }

    review = {
        "summary": f"Enhanced {review_type_descriptions.get(review_type, 'code')} analysis of {language} code with {line_count} lines. Found {function_count} functions/classes, {comment_count} comments, and {len(potential_issues)} potential issues.",
        "aiSuggestions": suggestions,
        "issues": potential_issues,
        "improvedCode": code,
        "test_suggestions": [
            "Write unit tests for each function/method",
            "Add integration tests for complex functionality",
            "Include edge case tests and error condition tests",
            "Consider property-based testing for complex functions",
            f"Add {language}-specific testing frameworks if applicable",
            "Implement test coverage analysis to identify untested code",
            "Create performance tests for critical functionality"
        ],
        "overall_score": code_quality_score,
        "ai_response": f"API not available - enhanced {review_type} analysis performed",
        "review_type": review_type,
        "language": language,
        "scorecard": scorecard,
        "detailed_explanations": detailed_explanations
    }

    return review