"""
AI Code Review Module

Uses Groq (default), OpenAI, or Anthropic to review code.
The AI is asked to produce a structured JSON block in its response so that
scorecard, suggestions, improved code, etc. are parsed reliably instead of
being reverse-engineered from free-form text.
"""

import os
import json
import re
from typing import Dict, List, Any, Optional, Union, Generator

from groq import Groq


# ── JSON output schema appended to every review prompt ───────────────────────
_JSON_INSTRUCTION = """
---
After your full review above, output ONE JSON block (and nothing after it) that
follows this exact schema. Do NOT add commentary after the JSON.

```json
{
  "summary": "<2-3 sentence executive summary>",
  "overall_score": <0-100 integer>,
  "scorecard": {
    "code_quality":    <0-100>,
    "maintainability": <0-100>,
    "security":        <0-100>,
    "performance":     <0-100>,
    "readability":     <0-100>,
    "best_practices":  <0-100>
  },
  "suggestions": [
    {
      "severity":      "critical|high|medium|low|info",
      "type":          "bug|security|performance|readability|maintainability|best_practice",
      "line_number":   <integer or null>,
      "description":   "<short title>",
      "explanation":   "<detailed explanation>",
      "suggested_fix": "<code snippet or prose fix>"
    }
  ],
  "improved_code": "<complete refactored version of the submitted code>",
  "test_suggestions": ["<test case 1>", "<test case 2>"],
  "detailed_explanations": {
    "code_structure":           {"explanation": "<text>", "functions_count": <int>, "classes_count": <int>},
    "security_considerations":  {"explanation": "<text>", "issues_count": <int>, "issues": ["<issue 1>"]},
    "performance_notes":        {"explanation": "<text>", "issues_count": <int>, "issues": ["<issue 1>"]},
    "best_practices":           {"explanation": "<text>", "issues_count": <int>, "issues": ["<issue 1>"]},
    "readability_assessment":   {"explanation": "<text>", "issues_count": <int>, "issues": ["<issue 1>"]},
    "maintainability_tips":     {"explanation": "<text>", "issues_count": <int>, "issues": ["<issue 1>"]}
  }
}
```
"""

# ── Default model — can be overridden via GROQ_MODEL env var ─────────────────
# llama-3.3-70b-versatile gives significantly better structured-output quality
# than 8b-instant. Keep 8b as a configurable fallback via env.
_DEFAULT_MODEL = 'llama-3.3-70b-versatile'


# ── Client factories ──────────────────────────────────────────────────────────

def get_groq_client():
    api_key = os.getenv('GROQ_API_KEY')
    if not api_key or api_key == 'your-groq-api-key-here':
        return None
    try:
        return Groq(api_key=api_key)
    except TypeError as e:
        if "unexpected keyword argument 'proxies'" in str(e):
            return None
        raise


def get_ai_client(provider='groq', api_key=None):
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
                raise ValueError('No OpenAI API key')
            return _openai.OpenAI(api_key=key), 'openai'
        except ImportError:
            raise ImportError("openai package not installed. Run: pip install openai")

    elif provider == 'anthropic':
        try:
            import anthropic as _anthropic
            key = api_key or os.getenv('ANTHROPIC_API_KEY', '')
            if not key:
                raise ValueError('No Anthropic API key')
            return _anthropic.Anthropic(api_key=key), 'anthropic'
        except ImportError:
            raise ImportError("anthropic package not installed. Run: pip install anthropic")

    return get_groq_client(), 'groq'


# ── Prompt builder ────────────────────────────────────────────────────────────

def _build_review_prompt(language: str, review_type: str) -> str:
    """Return the detailed system prompt for the given review type."""
    prompts = {
        "quick": f"""You are an expert {language} code reviewer performing a QUICK REVIEW. Your goal is to rapidly surface the most impactful problems a developer must address before merging.

Analyse the code and report on each of these areas in order:

1. **Critical Bugs** — runtime errors, null/undefined dereferences, off-by-one errors, incorrect conditionals, unhandled exceptions that will cause crashes in production.
2. **Security Red Flags** — hardcoded secrets, SQL/command injection, missing input validation, exposed sensitive data, authentication bypasses.
3. **Severe Logic Flaws** — wrong algorithm, inverted conditions, missing return statements, incorrect data mutations.
4. **Obvious Best-Practice Violations** — unused variables, dead code, deeply nested logic that harms readability, missing null checks.
5. **Quick Wins** — small, high-value improvements (rename a misleading variable, add a missing guard clause, extract a magic number to a constant).

For every issue found:
- State the **line number or function name** where it occurs.
- Explain **why it is a problem** in one sentence.
- Show a **corrected code snippet** (keep it short).

End with a **Priority Action List** of at most 5 items the developer must fix immediately, ranked by severity.""",

        "deep": f"""You are a senior {language} engineer performing an in-depth DEEP CODE REVIEW. Evaluate every dimension of code quality as if this code will be maintained by a large team for years.

### 1. Architecture & Design
- SOLID principles, DRY, separation of concerns.
- Anti-patterns (God object, tight coupling, leaky abstractions).
- Suggest structural refactors with before/after examples.

### 2. Code Quality & Readability
- Naming clarity, function length and complexity, comment quality.
- Dead code, redundant logic, unnecessary complexity.

### 3. Correctness & Logic
- Trace every code path — all branches handled?
- Edge cases: empty inputs, null/undefined, zero, negative numbers.
- Off-by-one errors, race conditions, shared mutable state.

### 4. Error Handling & Resilience
- Exceptions caught at the right level, resources always released.
- What happens when external dependencies are unavailable?

### 5. Security
- Input validation on every external input.
- Injection vulnerabilities, auth/authz checks, sensitive data exposure.

### 6. Performance
- Algorithmic complexity, N+1 queries, unnecessary loops inside loops.
- Memory: large objects held longer than needed.

### 7. Testability & Test Coverage
- Pure functions, dependency injection.
- Suggest specific unit test cases with inputs and expected outputs.

### 8. Maintainability & Documentation
- Adequate docstring/JSDoc, magic numbers as named constants.

For every finding provide location, severity (Critical/High/Medium/Low), explanation, and refactored code example.
Close with a Scorecard summary and a prioritised backlog.""",

        "security": f"""You are a penetration tester and secure-code specialist performing a SECURITY AUDIT of {language} code.

Audit every category below. Report severity as Critical / High / Medium / Low / Informational.

### A. Injection Attacks
SQL, Command, Template, LDAP, XML (XXE), XPath injection.

### B. Authentication & Session Management
Hardcoded credentials, weak hashing, insecure session tokens, missing expiry, JWT issues.

### C. Authorisation & Access Control
Missing permission checks, IDOR, privilege escalation, mass assignment.

### D. Sensitive Data Exposure
Secrets in logs, PII unencrypted, weak crypto, poor key management.

### E. Input Validation & Output Encoding
Type/length/format validation, XSS, CSRF, open redirect, path traversal.

### F. Dependency & Supply Chain
Outdated libraries, dangerous functions (eval, pickle.loads, yaml.load).

### G. Cryptography
Deprecated algorithms, hardcoded IVs/salts, weak random for security.

### H. Error Handling & Information Leakage
Stack traces exposed, verbose error messages revealing internals.

For each finding: vulnerability name, CWE/OWASP reference, exact location, attack scenario, and remediation code.
Close with Executive Risk Summary: overall rating, top 3 to fix, compliance impact (GDPR/PCI-DSS/HIPAA).""",

        "performance": f"""You are a performance engineer performing a PERFORMANCE REVIEW of {language} code.

### 1. Algorithmic Complexity
Flag O(n²) or worse. Suggest optimal data structures with complexity analysis.

### 2. Database & Query Optimisation
N+1 queries, missing WHERE filters, SELECT *, missing indexes, bulk operations.

### 3. Memory Management
Objects in tight loops, unbounded caches, memory leaks, unnecessary copying.

### 4. I/O & Network
Blocking I/O, missing connection pooling, repeated requests that can be cached.

### 5. Concurrency & Parallelism
Sequential independent ops (Promise.all, asyncio.gather), lock contention, CPU on event loop.

### 6. Caching Strategy
Expensive results on every request, cache invalidation, HTTP-level caching.

### 7. Code-Level Micro-optimisations
String concat in loops, repeated attribute lookups, unnecessary type conversions.

For each finding: location, current vs optimised complexity, before/after code, estimated impact.
Close with Performance Scorecard: top 3 changes and estimated throughput/latency improvement.""",

        "bugfix": f"""You are a debugging expert performing a BUG-HUNT REVIEW of {language} code.

### 1. Runtime Crashes & Exceptions
Null dereferences, index out of bounds, type errors, division by zero, stack overflow.

### 2. Logic Errors
Inverted conditions, wrong variable, off-by-one, incorrect precedence, fall-through.

### 3. State & Data Mutation Bugs
Shared mutable state, unexpected reference mutation, stale closures.

### 4. Concurrency & Race Conditions
TOCTOU bugs, missing atomic operations, deadlocks.

### 5. Edge Cases & Boundary Conditions
Empty input, single element, very large inputs, Unicode, timezone, float precision.

### 6. Resource & Cleanup Bugs
File handles/DB connections not closed on error paths.

### 7. API & Interface Contract Violations
Wrong argument order, inconsistent return types, missing external data validation.

For every bug: location, type, root cause, reproduction scenario, fixed code, severity.
Close with Bug Summary Table and Regression Test Checklist.""",
    }
    base = prompts.get(review_type, prompts["quick"])
    return base + _JSON_INSTRUCTION


# ── JSON extraction & parsing ─────────────────────────────────────────────────

def _extract_ai_json(text: str) -> Optional[Dict]:
    """
    Extract the JSON block from the AI response.
    Tries several patterns in order of reliability.
    """
    # 1. Fenced ```json … ``` block (what we ask for)
    m = re.search(r'```json\s*(\{.*?\})\s*```', text, re.DOTALL)
    if m:
        raw = m.group(1)
    else:
        # 2. Last standalone { … } block in the text
        candidates = list(re.finditer(r'\{[\s\S]*\}', text))
        if not candidates:
            return None
        raw = candidates[-1].group(0)

    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        # 3. Try to repair common issues: trailing commas, single quotes
        repaired = re.sub(r',\s*([}\]])', r'\1', raw)  # trailing commas
        try:
            return json.loads(repaired)
        except json.JSONDecodeError:
            return None


def _parse_ai_json(data: Dict, original_code: str) -> Dict[str, Any]:
    """Map the AI JSON block to the internal review result schema."""
    scorecard = data.get('scorecard', {})

    def _clamp(v, lo=0, hi=100):
        try:
            return max(lo, min(hi, int(v)))
        except (TypeError, ValueError):
            return 70

    clean_scorecard = {
        'code_quality':    _clamp(scorecard.get('code_quality', 70)),
        'maintainability': _clamp(scorecard.get('maintainability', 70)),
        'security':        _clamp(scorecard.get('security', 70)),
        'performance':     _clamp(scorecard.get('performance', 70)),
        'readability':     _clamp(scorecard.get('readability', 70)),
        'best_practices':  _clamp(scorecard.get('best_practices', 70)),
    }

    overall = _clamp(data.get('overall_score',
                              sum(clean_scorecard.values()) // len(clean_scorecard)))

    # Suggestions — normalise field names
    raw_suggestions = data.get('suggestions', [])
    suggestions = []
    for s in raw_suggestions:
        if not isinstance(s, dict):
            continue
        suggestions.append({
            'severity':      s.get('severity', 'info'),
            'type':          s.get('type', 'general'),
            'line_number':   s.get('line_number'),
            'description':   s.get('description', ''),
            'explanation':   s.get('explanation', ''),
            'suggested_fix': s.get('suggested_fix', ''),
        })

    improved = data.get('improved_code', '') or ''
    if not improved.strip() or improved.strip() == original_code.strip():
        improved = None  # no real improvement — don't show diff tab

    test_suggestions = data.get('test_suggestions', [])
    if not isinstance(test_suggestions, list):
        test_suggestions = []

    # detailed_explanations — use AI data, fall back gracefully
    de = data.get('detailed_explanations', {})
    detailed_explanations = {
        'code_structure':          de.get('code_structure',          {'explanation': '', 'functions_count': 0, 'classes_count': 0}),
        'security_considerations': de.get('security_considerations', {'explanation': '', 'issues_count': 0, 'issues': []}),
        'performance_notes':       de.get('performance_notes',       {'explanation': '', 'issues_count': 0, 'issues': []}),
        'best_practices':          de.get('best_practices',          {'explanation': '', 'issues_count': 0, 'issues': []}),
        'readability_assessment':  de.get('readability_assessment',  {'explanation': '', 'issues_count': 0, 'issues': []}),
        'maintainability_tips':    de.get('maintainability_tips',    {'explanation': '', 'issues_count': 0, 'issues': []}),
    }

    return {
        'summary':                clean_scorecard,   # overridden below
        '_summary_text':          data.get('summary', ''),
        'overall_score':          overall,
        'scorecard':              clean_scorecard,
        'aiSuggestions':          suggestions,
        'issues':                 suggestions,       # legacy field — same data
        'improvedCode':           improved,
        'test_suggestions':       test_suggestions,
        'detailed_explanations':  detailed_explanations,
    }


# ── Heuristic fallbacks (used only when AI JSON is unavailable) ───────────────

def _heuristic_scorecard(code: str, language: str) -> Dict[str, int]:
    """
    Score the code using static heuristics only.
    Used as a last resort when AI is unavailable or returns no JSON.
    """
    lines = code.split('\n')
    non_empty = [l for l in lines if l.strip()]
    line_count = max(len(non_empty), 1)

    comment_lines = sum(1 for l in lines if l.strip().startswith('#')
                        or '//' in l
                        or l.strip().startswith('/*')
                        or l.strip().startswith("'''")
                        or l.strip().startswith('"""'))
    comment_ratio = comment_lines / line_count

    # Scores start at 70
    cq = maint = sec = perf = read = bp = 70

    # Comments
    if comment_ratio < 0.05:
        maint -= 15; read -= 10
    elif comment_ratio > 0.15:
        maint += 5; read += 5

    # Security: hardcoded sensitive values
    for line in lines:
        s = line.strip().lower()
        if any(k in s for k in ('password', 'secret', 'api_key')) and '=' in s:
            sec -= 20
            break

    # Performance: nested loops
    loop_count = sum(1 for l in lines if re.search(r'\b(for|while)\b', l))
    if loop_count > 4:
        perf -= 10

    # Naming: single-char vars
    bad_names = sum(len(re.findall(r'(?:^|\s)([a-ho-zA-HO-Z])\s*=', l))
                    for l in lines)
    if bad_names:
        read -= min(bad_names * 4, 20)
        bp   -= min(bad_names * 2, 10)

    # Error handling
    if re.search(r'\b(try|except|catch|throw|throws)\b', code, re.IGNORECASE):
        cq += 5; bp += 5
    else:
        cq -= 5; bp -= 5

    # Function count
    if language.lower() == 'python':
        fc = len(re.findall(r'^\s*def\s+\w+', code, re.MULTILINE))
    elif language.lower() in ('javascript', 'js', 'typescript', 'ts'):
        fc = len(re.findall(r'\bfunction\b|\bconst\s+\w+\s*=\s*(?:async\s*)?\(', code))
    else:
        fc = len(re.findall(r'\bdef\b|\bfunction\b', code))

    if fc > 8:
        cq += 5; maint += 5; bp += 5
    elif fc == 0:
        cq -= 10; maint -= 10; bp -= 10

    clamp = lambda v: max(20, min(100, int(v)))
    return {k: clamp(v) for k, v in {
        'code_quality': cq, 'maintainability': maint,
        'security': sec, 'performance': perf,
        'readability': read, 'best_practices': bp,
    }.items()}


def _heuristic_summary(review_text: str) -> str:
    lines = review_text.split('\n')
    for i, line in enumerate(lines):
        if re.search(r'\b(summary|overall|conclusion)\b', line, re.IGNORECASE):
            parts = [l.strip() for l in lines[i+1:i+6] if l.strip()]
            if parts:
                return ' '.join(parts)
    return review_text[:400].strip()


def _heuristic_suggestions(review_text: str) -> List[Dict]:
    """Extract suggestion-like lines from free-form review text."""
    suggestions = []
    seen = set()
    sev_map = {
        'critical': 'critical', 'high': 'high', 'medium': 'medium',
        'low': 'low', 'warning': 'medium', 'error': 'high',
    }
    type_patterns = [
        (r'\b(security|inject|xss|csrf|vulnerab)\b', 'security'),
        (r'\b(performance|slow|inefficien|O\(n|bottleneck)\b', 'performance'),
        (r'\b(bug|error|crash|exception|null|undefined|fail)\b', 'bug'),
        (r'\b(readable|clarity|naming|variable name)\b', 'readability'),
        (r'\b(maintain|duplicate|complex|refactor)\b', 'maintainability'),
        (r'\b(suggest|recommend|consider|best practice|improve)\b', 'best_practice'),
    ]
    for line in review_text.split('\n'):
        stripped = line.strip()
        if len(stripped) < 20 or stripped in seen:
            continue
        ll = stripped.lower()
        if not re.search(r'\b(suggest|recommend|consider|should|must|avoid|add|fix|use|improve|remove|replace)\b', ll):
            continue
        seen.add(stripped)

        # detect severity
        severity = 'info'
        for word, sev in sev_map.items():
            if word in ll:
                severity = sev
                break

        # detect type
        issue_type = 'best_practice'
        for pat, t in type_patterns:
            if re.search(pat, ll):
                issue_type = t
                break

        # detect line number
        lm = re.search(r'\bline[s]?\s+(\d+)', ll)
        ln = int(lm.group(1)) if lm else None

        suggestions.append({
            'severity': severity,
            'type': issue_type,
            'line_number': ln,
            'description': stripped[:120],
            'explanation': stripped,
            'suggested_fix': '',
        })
        if len(suggestions) >= 10:
            break
    return suggestions


# ── Main entry points ─────────────────────────────────────────────────────────

def perform_ai_code_review(
    code: str,
    language: str = 'python',
    review_type: str = 'quick',
    stream: bool = False,
) -> Union[Dict[str, Any], Generator[str, None, None]]:
    """
    Perform AI-powered code review using Groq.
    Returns a result dict, or a generator of text chunks when stream=True.
    """
    client = get_groq_client()
    if not client:
        return generate_fallback_review(code, language, review_type)

    # Size limits
    try:
        max_code_size = int(os.getenv('MAX_CODE_CHARS_PER_CHUNK', '8000'))
    except ValueError:
        max_code_size = 8000
    HARD_CAP = int(os.getenv('MAX_CODE_CHARS_HARD_CAP', '10000'))
    if len(code) > HARD_CAP:
        code = code[:HARD_CAP] + f'\n\n[Note: code truncated from {len(code)} to {HARD_CAP} chars]'

    model = os.getenv('GROQ_MODEL', _DEFAULT_MODEL)
    base_prompt = _build_review_prompt(language, review_type)

    try:
        if len(code) <= max_code_size:
            full_prompt = f"{base_prompt}\n\nCode to review:\n```{language}\n{code}\n```"
            completion = client.chat.completions.create(
                messages=[{'role': 'user', 'content': full_prompt}],
                model=model,
                temperature=0.2,
                max_tokens=4096,
                timeout=90,
                stream=stream,
            )

            if stream:
                def _gen():
                    for chunk in completion:
                        if chunk.choices[0].delta.content:
                            yield chunk.choices[0].delta.content
                return _gen()

            review_text = completion.choices[0].message.content
            return _build_result(review_text, code, language, review_type)

        # Large file: chunk and aggregate
        chunks, all_texts = [], []
        start = 0
        while start < len(code):
            chunks.append(code[start:start + max_code_size])
            start += max_code_size

        agg = {'code_quality': 0, 'maintainability': 0, 'security': 0,
               'performance': 0, 'readability': 0, 'best_practices': 0}

        for idx, chunk in enumerate(chunks):
            chunk_prompt = (
                f"You are reviewing chunk {idx+1}/{len(chunks)} of a large {language} file.\n"
                f"{base_prompt}\n\nCode chunk:\n```{language}\n{chunk}\n```"
            )
            resp = client.chat.completions.create(
                messages=[{'role': 'user', 'content': chunk_prompt}],
                model=model, temperature=0.2, max_tokens=4096,
            )
            chunk_text = resp.choices[0].message.content
            all_texts.append(f"=== Chunk {idx+1}/{len(chunks)} ===\n{chunk_text}")

            parsed = _extract_ai_json(chunk_text)
            if parsed and 'scorecard' in parsed:
                sc = parsed['scorecard']
                for k in agg:
                    try:
                        agg[k] += int(sc.get(k, 70))
                    except (TypeError, ValueError):
                        agg[k] += 70
            else:
                hs = _heuristic_scorecard(chunk, language)
                for k in agg:
                    agg[k] += hs[k]

        n = len(chunks)
        for k in agg:
            agg[k] = max(0, min(100, agg[k] // n))

        combined = '\n\n'.join(all_texts)
        result = _build_result(combined, code, language, review_type)
        result['scorecard'] = agg  # averaged across chunks
        result['overall_score'] = sum(agg.values()) // len(agg)
        return result

    except Exception as e:
        err = str(e)
        import logging
        logging.getLogger('refactorai.ai').error(f"Groq review failed: {err}")
        if any(x in err for x in ('401', 'invalid_api_key', 'Invalid API Key')):
            raise ValueError("AI service authentication failed: invalid or missing GROQ_API_KEY.")
        return generate_fallback_review(code, language, review_type)


def perform_ai_review_with_provider(
    code: str,
    language: str,
    review_type: str,
    provider: str = 'groq',
    api_key: str = None,
    custom_rules=None,
) -> Dict[str, Any]:
    """
    Perform review with a specific provider (groq / openai / anthropic).
    Falls back to Groq on error.
    """
    provider = (provider or 'groq').lower()
    if provider == 'groq':
        return perform_ai_code_review(code, language, review_type)

    base_prompt = _build_review_prompt(language, review_type)
    if custom_rules:
        base_prompt += f"\n\nCustom Review Rules:\n{json.dumps(custom_rules, indent=2)}"
    full_prompt = f"{base_prompt}\n\nCode to review:\n```{language}\n{code}\n```"

    try:
        if provider == 'openai':
            import openai as _openai
            key = api_key or os.getenv('OPENAI_API_KEY', '')
            client = _openai.OpenAI(api_key=key)
            resp = client.chat.completions.create(
                model='gpt-4o-mini',
                messages=[{'role': 'user', 'content': full_prompt}],
                temperature=0.2, max_tokens=4096,
            )
            review_text = resp.choices[0].message.content

        elif provider == 'anthropic':
            import anthropic as _anthropic
            key = api_key or os.getenv('ANTHROPIC_API_KEY', '')
            client = _anthropic.Anthropic(api_key=key)
            msg = client.messages.create(
                model='claude-haiku-4-5-20251001',
                max_tokens=4096,
                messages=[{'role': 'user', 'content': full_prompt}],
            )
            review_text = msg.content[0].text

        else:
            return perform_ai_code_review(code, language, review_type)

        return _build_result(review_text, code, language, review_type)

    except Exception as exc:
        import logging
        logging.getLogger('refactorai.ai').warning(
            f"Provider '{provider}' failed ({exc}), falling back to Groq")
        return perform_ai_code_review(code, language, review_type)


def _build_result(review_text: str, code: str, language: str, review_type: str) -> Dict[str, Any]:
    """
    Build the final result dict from an AI response string.
    Tries to parse the embedded JSON block; falls back to heuristics.
    """
    parsed_json = _extract_ai_json(review_text)

    if parsed_json and 'scorecard' in parsed_json:
        r = _parse_ai_json(parsed_json, code)
        summary_text = r.pop('_summary_text', '') or _heuristic_summary(review_text)
        suggestions = r['aiSuggestions']
    else:
        # JSON not found / malformed — use heuristics
        scorecard = _heuristic_scorecard(code, language)
        suggestions = _heuristic_suggestions(review_text)
        summary_text = _heuristic_summary(review_text)
        improved_raw = _extract_first_code_block(review_text, code)
        improved = improved_raw if (improved_raw and improved_raw.strip() != code.strip()) else None
        r = {
            'overall_score': sum(scorecard.values()) // len(scorecard),
            'scorecard': scorecard,
            'aiSuggestions': suggestions,
            'issues': suggestions,
            'improvedCode': improved,
            'test_suggestions': _heuristic_test_suggestions(code, language),
            'detailed_explanations': _heuristic_detailed_explanations(code, language),
        }

    return {
        'summary': summary_text,
        'aiSuggestions': r.get('aiSuggestions', suggestions),
        'issues': r.get('issues', suggestions),
        'improvedCode': r.get('improvedCode', None),
        'test_suggestions': r.get('test_suggestions', []),
        'overall_score': r.get('overall_score', 70),
        'ai_response': review_text,
        'review_type': review_type,
        'language': language,
        'scorecard': r.get('scorecard', {}),
        'detailed_explanations': r.get('detailed_explanations', {}),
    }


def _extract_first_code_block(review_text: str, original_code: str) -> str:
    """Return the first code block that differs from the original, or original."""
    matches = re.findall(r'```(?:\w+)?\n(.*?)```', review_text, re.DOTALL)
    for m in matches:
        candidate = m.strip()
        if candidate and candidate != original_code.strip():
            return candidate
    return original_code


def _heuristic_test_suggestions(code: str, language: str) -> List[str]:
    suggestions = ['Write unit tests for individual functions', 'Add edge case tests', 'Include error handling tests']
    funcs = re.findall(r'def\s+(\w+)\s*\(|function\s+(\w+)\s*\(', code)
    for f in funcs[:3]:
        name = f[0] or f[1]
        if name and not name.startswith('_'):
            suggestions.append(f"Test `{name}()` with valid, invalid, and boundary inputs")
    return suggestions[:6]


def _heuristic_detailed_explanations(code: str, language: str) -> Dict[str, Any]:
    lines = code.split('\n')
    if language.lower() == 'python':
        fc = len(re.findall(r'^\s*def\s+\w+', code, re.MULTILINE))
        cc = len(re.findall(r'^\s*class\s+\w+', code, re.MULTILINE))
    elif language.lower() in ('javascript', 'js', 'typescript', 'ts'):
        fc = len(re.findall(r'\bfunction\b|\bconst\s+\w+\s*=\s*(?:async\s*)?\(', code))
        cc = len(re.findall(r'\bclass\s+\w+', code))
    else:
        fc = len(re.findall(r'\bdef\b|\bfunction\b', code))
        cc = len(re.findall(r'\bclass\s+\w+', code))

    sec_issues = []
    for i, line in enumerate(lines, 1):
        s = line.strip().lower()
        if any(k in s for k in ('password', 'secret', 'api_key')) and '=' in s:
            sec_issues.append(f"Line {i}: possible hardcoded credential")
        if re.search(r'\beval\b|\bexec\b', s):
            sec_issues.append(f"Line {i}: dangerous eval/exec usage")

    perf_issues = []
    for i, line in enumerate(lines, 1):
        if re.search(r'\bfor\b.*\bfor\b', line):
            perf_issues.append(f"Line {i}: possible nested loop — check complexity")

    comment_count = sum(1 for l in lines if l.strip().startswith('#') or '//' in l)
    comment_ratio = comment_count / max(len(lines), 1)
    bp_issues = []
    if comment_ratio < 0.05:
        bp_issues.append("Very low comment ratio — consider adding documentation")

    long_lines = [str(i+1) for i, l in enumerate(lines) if len(l) > 88]
    read_issues = [f"Lines {', '.join(long_lines[:5])} exceed 88 chars"] if long_lines else []

    dup_counts: Dict[str, int] = {}
    for l in lines:
        s = l.strip()
        if len(s) > 15:
            dup_counts[s] = dup_counts.get(s, 0) + 1
    maint_issues = [f"Duplicated pattern: {s[:60]}..." for s, n in dup_counts.items() if n > 2][:3]

    return {
        'code_structure':           {'explanation': f"{fc} function(s), {cc} class(es) found.", 'functions_count': fc, 'classes_count': cc},
        'security_considerations':  {'explanation': f"{len(sec_issues)} potential security concern(s).", 'issues_count': len(sec_issues), 'issues': sec_issues},
        'performance_notes':        {'explanation': f"{len(perf_issues)} performance concern(s) detected.", 'issues_count': len(perf_issues), 'issues': perf_issues},
        'best_practices':           {'explanation': f"{len(bp_issues)} best-practice concern(s).", 'issues_count': len(bp_issues), 'issues': bp_issues},
        'readability_assessment':   {'explanation': f"{len(read_issues)} readability concern(s).", 'issues_count': len(read_issues), 'issues': read_issues},
        'maintainability_tips':     {'explanation': f"{len(maint_issues)} maintainability concern(s).", 'issues_count': len(maint_issues), 'issues': maint_issues},
    }


# ── Fallback review (no AI available) ────────────────────────────────────────

def generate_fallback_review(code: str, language: str, review_type: str) -> Dict[str, Any]:
    """Static analysis review when AI is unavailable."""
    import logging
    logging.getLogger('refactorai.ai').warning(
        "AI unavailable — generating heuristic fallback review")

    scorecard = _heuristic_scorecard(code, language)
    suggestions = []
    lines = code.split('\n')

    for i, line in enumerate(lines, 1):
        s = line.strip()
        if not s:
            continue
        if len(line) > 88:
            suggestions.append({
                'severity': 'low', 'type': 'readability', 'line_number': i,
                'description': f"Line {i} is too long ({len(line)} chars)",
                'explanation': 'Keep lines under 88 characters for readability.',
                'suggested_fix': 'Break the line using appropriate line continuation.',
            })
        if any(a in s.lower() for a in ('print(', 'console.log', 'debugger', 'console.debug')):
            suggestions.append({
                'severity': 'medium', 'type': 'best_practice', 'line_number': i,
                'description': f"Debug statement on line {i}",
                'explanation': 'Remove debug output before deploying to production.',
                'suggested_fix': 'Delete or replace with proper logging.',
            })
        if any(k in s.lower() for k in ('password', 'secret', 'token', 'api_key')) and '=' in s:
            suggestions.append({
                'severity': 'high', 'type': 'security', 'line_number': i,
                'description': f"Possible hardcoded credential on line {i}",
                'explanation': 'Store sensitive values in environment variables, not source code.',
                'suggested_fix': 'Use os.getenv("SECRET") or a secrets manager.',
            })

    detail = _heuristic_detailed_explanations(code, language)
    overall = sum(scorecard.values()) // len(scorecard)

    return {
        'summary': 'Automated static analysis (AI unavailable). Configure GROQ_API_KEY for full AI review.',
        'aiSuggestions': suggestions[:10],
        'issues': suggestions[:10],
        'improvedCode': None,
        'test_suggestions': _heuristic_test_suggestions(code, language),
        'overall_score': overall,
        'ai_response': 'AI service unavailable — heuristic analysis only.',
        'review_type': review_type,
        'language': language,
        'scorecard': scorecard,
        'detailed_explanations': detail,
    }


# ── Legacy shim functions (kept for any direct imports elsewhere) ─────────────

def extract_summary(review_text: str) -> str:
    return _heuristic_summary(review_text)

def extract_suggestions(review_text: str) -> List[str]:
    return [s['description'] for s in _heuristic_suggestions(review_text)]

def extract_issues(review_text: str) -> List[Dict[str, Any]]:
    return _heuristic_suggestions(review_text)

def extract_improved_code(review_text: str, original_code: str) -> str:
    return _extract_first_code_block(review_text, original_code)

def generate_test_suggestions(code: str, language: str) -> List[str]:
    return _heuristic_test_suggestions(code, language)

def generate_detailed_explanations(review_text: str, code: str, language: str) -> Dict[str, Any]:
    parsed = _extract_ai_json(review_text)
    if parsed and 'detailed_explanations' in parsed:
        return parsed['detailed_explanations']
    return _heuristic_detailed_explanations(code, language)

def extract_scorecard(review_text: str, code: str, language: str) -> Dict[str, int]:
    parsed = _extract_ai_json(review_text)
    if parsed and 'scorecard' in parsed:
        sc = parsed['scorecard']
        clamp = lambda v: max(20, min(100, int(v or 70)))
        return {
            'code_quality':    clamp(sc.get('code_quality', 70)),
            'maintainability': clamp(sc.get('maintainability', 70)),
            'security':        clamp(sc.get('security', 70)),
            'performance':     clamp(sc.get('performance', 70)),
            'readability':     clamp(sc.get('readability', 70)),
            'best_practices':  clamp(sc.get('best_practices', 70)),
        }
    return _heuristic_scorecard(code, language)

def calculate_overall_score(review_text: str) -> int:
    parsed = _extract_ai_json(review_text)
    if parsed and 'overall_score' in parsed:
        try:
            return max(0, min(100, int(parsed['overall_score'])))
        except (TypeError, ValueError):
            pass
    return 70
