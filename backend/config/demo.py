"""
Demo Configuration for ReFactorAI

This module contains demo-specific settings and helper functions
to ensure the application works correctly in demo mode.
"""

import os
from datetime import datetime, timezone

# Demo Mode Flag
DEMO_MODE = os.getenv('DEMO_MODE', 'true').lower() == 'true'

# Demo User Credentials (for easy login in demo)
DEMO_USERS = {
    'admin': {
        'email': 'demo@refactorai.com',
        'password': 'demo123',
        'role': 'admin',
        'first_name': 'Demo',
        'last_name': 'Admin'
    },
    'user': {
        'email': 'user@refactorai.com',
        'password': 'demo123',
        'role': 'user',
        'first_name': 'Demo',
        'last_name': 'User'
    },
    'developer': {
        'email': 'dev@refactorai.com',
        'password': 'demo123',
        'role': 'developer',
        'first_name': 'Demo',
        'last_name': 'Developer'
    }
}

# Demo GitHub Integration
DEMO_GITHUB_REPO = 'demo-user/sample-repo'
DEMO_GITHUB_PR = {
    'number': 1,
    'title': 'Add new feature',
    'state': 'open',
    'author': {
        'login': 'demo-user',
        'avatar_url': 'https://github.com/identicons.png'
    },
    'diff_url': 'https://github.com/demo-user/sample-repo/pull/1.diff',
    'changed_files': [
        {
            'filename': 'src/app.py',
            'status': 'modified',
            'additions': 15,
            'deletions': 5
        },
        {
            'filename': 'src/utils.py',
            'status': 'added',
            'additions': 25,
            'deletions': 0
        }
    ]
}

# Demo Code Samples
DEMO_CODE_SAMPLES = {
    'python': '''
def calculate_total(items):
    total = 0
    for item in items:
        total += item['price']
    return total

def process_payment(credit_card):
    # ⚠️ Security issue: No validation
    card_number = credit_card['number']
    amount = credit_card['amount']
    charge_card(card_number, amount)
    return True
    ''',
    'javascript': '''
function getUserData(userId) {
    const user = users[userId];
    return {
        name: user.name,
        email: user.email,
        password: user.password  // ⚠️ Security issue
    };
}

function processLogin(username, password) {
    const credentials = btoa(username + ':' + password);  // ⚠️ Security issue
    localStorage.setItem('creds', credentials);
}
    ''',
    'react': '''
function UserProfile({ user }) {
    return (
        <div>
            <h2>{user.name}</h2>
            <Email value={user.email} />  {/* ⚠️ No validation */}
            <Password value={user.password} />  {/* ⚠️ No validation */}
        </div>
    );
}
    ''',
    'java': '''
public class UserService {
    public User authenticate(String username, String password) {
        // ⚠️ SQL Injection vulnerability
        String query = "SELECT * FROM users WHERE username = '" + username + "'";
        return db.executeQuery(query);
    }

    public void logPassword(String password) {
        System.out.println("Password: " + password);  // ⚠️ Security issue
    }
}
    '''
}

# Demo Review Results (simulated)
DEMO_REVIEW_RESULTS = {
    'basic': {
        'summary': 'Your code has some minor issues that should be addressed.',
        'overall_score': 75,
        'scorecard': {
            'overall_score': 75,
            'code_quality': 70,
            'security': 65,
            'performance': 80,
            'maintainability': 75
        },
        'bugs': [
            {
                'line_number': 15,
                'severity': 'medium',
                'description': 'Potential null reference if total is None',
                'suggestion': 'Add null check or use default value'
            }
        ],
        'security_issues': [
            {
                'type': 'Input Validation',
                'severity': 'low',
                'description': 'No input sanitization on user input',
                'fix_recommendation': 'Use proper validation libraries'
            }
        ],
        'performance_issues': [
            {
                'type': 'Inefficient Loop',
                'impact': 'low',
                'description': 'Using nested loops where list comprehension would be more efficient',
                'optimization': 'Consider using list comprehension or built-in functions'
            }
        ],
        'suggestions': [
            {
                'category': 'Style',
                'suggestion': 'Consider using f-strings instead of string concatenation',
                'example': 'f"Hello, {name}" vs "Hello " + name'
            },
            {
                'category': 'Documentation',
                'suggestion': 'Add docstrings to all functions',
                'example': 'def calculate_total(items):\n    """Calculate total price."""'
            }
        ]
    },
    'advanced': {
        'summary': 'Comprehensive review completed. Several security and performance issues identified.',
        'overall_score': 62,
        'scorecard': {
            'overall_score': 62,
            'code_quality': 65,
            'security_score': 45,
            'performance_score': 70,
            'maintainability': 60
        },
        'bugs': [
            {
                'line_number': 12,
                'severity': 'high',
                'description': 'SQL Injection vulnerability - user input directly in query',
                'suggestion': 'Use parameterized queries or ORM with proper escaping'
            },
            {
                'line_number': 28,
                'severity': 'critical',
                'description': 'Hardcoded credentials - API key exposed in source code',
                'suggestion': 'Move credentials to environment variables or secret management'
            },
            {
                'line_number': 35,
                'severity': 'medium',
                'description': 'No error handling - exceptions will crash application',
                'suggestion': 'Add try-except blocks with proper error handling'
            }
        ],
        'security_issues': [
            {
                'type': 'SQL Injection',
                'severity': 'high',
                'description': 'Multiple SQL injection vulnerabilities found',
                'fix_recommendation': 'Use parameterized queries, input validation, and ORM'
            },
            {
                'type': 'XSS (Cross-Site Scripting)',
                'severity': 'high',
                'description': 'User input rendered without sanitization',
                'fix_recommendation': 'Implement Content Security Policy and sanitize user input'
            },
            {
                'type': 'Broken Authentication',
                'severity': 'critical',
                'description': 'Weak password hashing algorithm (MD5) with no salt',
                'fix_recommendation': 'Use bcrypt with salt rounds >= 12'
            }
        ],
        'performance_issues': [
            {
                'type': 'N+1 Query Problem',
                'impact': 'high',
                'description': 'Query inside loop executing N+1 database calls',
                'optimization': 'Use JOIN or bulk operations'
            },
            {
                'type': 'Memory Leak',
                'impact': 'medium',
                'description': 'Event listeners not properly cleaned up',
                'optimization': 'Remove event listeners when component unmounts'
            }
        ],
        'suggestions': [
            {
                'category': 'Security',
                'suggestion': 'Implement proper authentication and authorization',
                'example': 'Use JWT tokens with refresh token rotation'
            },
            {
                'category': 'Performance',
                'suggestion': 'Optimize database queries with proper indexing',
                'example': 'Add compound indexes on frequently queried fields'
            }
        ]
    },
    'security': {
        'summary': 'Security analysis complete. Multiple critical vulnerabilities found.',
        'overall_score': 45,
        'scorecard': {
            'overall_score': 45,
            'code_quality': 60,
            'security_score': 20,
            'performance_score': 55,
            'maintainability': 50
        },
        'bugs': [
            {
                'line_number': 8,
                'severity': 'critical',
                'description': 'Hardcoded admin credentials - can bypass all security',
                'suggestion': 'Remove credentials from code immediately'
            },
            {
                'line_number': 22,
                'severity': 'critical',
                'description': 'Command injection - system() call with user input',
                'suggestion': 'Use safe APIs with input validation'
            },
            {
                'line_number': 45,
                'severity': 'critical',
                'description': 'Path traversal vulnerability - unvalidated file paths',
                'suggestion': 'Validate and sanitize file paths, use whitelist'
            }
        ],
        'security_issues': [
            {
                'type': 'Path Traversal',
                'severity': 'critical',
                'description': 'Unvalidated file path allows directory traversal attacks',
                'fix_recommendation': 'Use os.path.join() with whitelist validation'
            },
            {
                'type': 'Insecure Deserialization',
                'severity': 'high',
                'description': 'pickle.loads() on untrusted data can execute arbitrary code',
                'fix_recommendation': 'Use JSON or YAML instead, validate input'
            },
            {
                'type': 'Missing CORS Headers',
                'severity': 'medium',
                'description': 'API not enforcing CORS policies',
                'fix_recommendation': 'Configure CORS with proper origins and credentials'
            }
        ],
        'performance_issues': [],
        'suggestions': [
            {
                'category': 'Critical Security',
                'suggestion': 'Remove all hardcoded credentials immediately',
                'example': 'Move to environment variables or secret management system'
            }
        ]
    }
}


def get_demo_config():
    """Get demo configuration for frontend"""
    return {
        'demo_mode': DEMO_MODE,
        'demo_users': list(DEMO_USERS.keys()),
        'demo_code_samples': list(DEMO_CODE_SAMPLES.keys()),
        'available_languages': list(DEMO_CODE_SAMPLES.keys()) + ['php', 'go', 'ruby', 'csharp', 'swift', 'kotlin', 'rust'],
        'github_integration': {
            'enabled': False,  # ⚠️ PR review not implemented yet
            'demo_repo': DEMO_GITHUB_REPO,
            'note': 'Full PR integration requires GitHub App configuration'
        },
        'features': {
            'code_review': True,
            'github_oauth': True,
            'team_collaboration': False,  # Coming in future
            'pr_review': False,  # Placeholder only
            'real_time_streaming': True
        }
    }


def get_demo_user(email_or_role):
    """Get demo user configuration"""
    return DEMO_USERS.get(email_or_role.lower(), DEMO_USERS['user'])


def get_demo_code_sample(language):
    """Get demo code sample for a language"""
    return DEMO_CODE_SAMPLES.get(language.lower(), DEMO_CODE_SAMPLES.get('python'))


def get_demo_review_result(review_type):
    """Get demo review result based on review type"""
    review_type_map = {
        'quick': 'basic',
        'deep': 'advanced',
        'bugfix': 'advanced',
        'security': 'security',
        'performance': 'advanced'
    }
    normalized_type = review_type_map.get(review_type.lower(), 'basic')
    return DEMO_REVIEW_RESULTS.get(normalized_type, DEMO_REVIEW_RESULTS['basic'])


def is_demo_mode():
    """Check if application is running in demo mode"""
    return DEMO_MODE
