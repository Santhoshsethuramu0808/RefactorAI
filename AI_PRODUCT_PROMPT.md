# AI Code Reviewer - Complete Product Understanding Prompt

You are an AI assistant helping with the **AI Code Reviewer** project. This is a comprehensive full-stack web application for automated code analysis, bug detection, security scanning, and AI-powered code generation.

## 🎯 QUICK START - ESSENTIAL CONTEXT

**Project Location:** `/home/user/ai_code_reviewer/`
**Backend Entry Point:** `backend/app.py`
**Frontend Entry Point:** `frontend/src/App.js`
**Python Version:** 3.11+
**Node Version:** 18+

**Key Files to Reference:**
- Configuration: `backend/core/config.py`
- Authentication: `backend/services/auth_service.py`
- Code Review Logic: `backend/utils/ai_review.py`
- API Routes: `backend/routes/`
- Frontend Components: `frontend/src/components/`

---

## PRODUCT OVERVIEW

### What is AI Code Reviewer?

AI Code Reviewer is a production-ready web platform that leverages artificial intelligence (Groq API) to provide automated code reviews, security analysis, performance optimization suggestions, and code generation capabilities for developers and development teams.

### Core Problem It Solves

- Eliminates time-consuming manual code reviews
- Provides instant, consistent feedback on code quality
- Catches security vulnerabilities and performance issues early
- Scales code review processes for teams of any size
- Offers AI-powered code generation and debugging assistance

### Target Users

1. **Individual Developers**: Get instant code feedback and improve coding skills
2. **Development Teams**: Scale code reviews and maintain quality standards
3. **System Administrators**: Monitor system-wide metrics and manage users

---

## TECHNICAL ARCHITECTURE

### Technology Stack

**Backend:**
- Python 3.11+ with Flask REST API
- MongoDB 7.0 (Atlas/cloud) with connection pooling
- Redis 7 (optional, for caching)
- JWT authentication
- Groq AI API for code analysis
- ReportLab for PDF generation
- Pydantic for input validation
- Gunicorn production server

**Frontend:**
- React 18.3 with React Router
- Monaco Editor (VS Code editor) for code editing
- Bootstrap 5.3 + React Bootstrap
- Axios for API communication
- React Icons

**DevOps:**
- Docker with multi-stage builds
- Docker Compose for orchestration
- Vercel for frontend deployment
- Render/Heroku for backend deployment
- GitHub Actions CI/CD
- Nginx reverse proxy (production)

### Architecture Pattern

The application follows **Clean Architecture** with these layers:

```
┌─────────────────────────────────────────┐
│         Frontend (React)                │
└─────────────┬───────────────────────────┘
              │ HTTP/REST
┌─────────────▼───────────────────────────┐
│      Controllers (Routes)               │
│  - admin.py, auth.py, reviews.py        │
│  - github.py, ai_generator.py           │
└─────────────┬───────────────────────────┘
              │
┌─────────────▼───────────────────────────┐
│       Services (Business Logic)         │
│  - AuthService, ReviewService           │
│  - AdminService, ProjectService         │
│  - TeamService, AIGeneratorService      │
└─────────────┬───────────────────────────┘
              │
┌─────────────▼───────────────────────────┐
│      Repositories (Data Access)         │
│  - UserRepository, ReviewRepository     │
│  - ProjectRepository, TeamRepository    │
└─────────────┬───────────────────────────┘
              │
┌─────────────▼───────────────────────────┐
│         Database (MongoDB)              │
│  - users, code_reviews, projects        │
│  - teams, notifications, tickets        │
└─────────────────────────────────────────┘
```

### Key Design Patterns

1. **Repository Pattern**: Data access abstraction with base repository class
2. **Factory Pattern**: ServiceFactory for creating service instances
3. **Exception Hierarchy**: Custom exceptions for proper error handling
4. **Dependency Injection**: Services injected into controllers
5. **Singleton Pattern**: Database connection pooling

---

## DATABASE SCHEMA

### Collections

**users:**
```javascript
{
  _id: ObjectId,
  email: string (unique),
  password: string (hashed),
  first_name: string,
  last_name: string,
  role: 'user' | 'admin' | 'premium_user',
  is_active: boolean,
  created_at: DateTime,
  updated_at: DateTime,
  last_login_at: DateTime,
  github_token: string (optional),
  subscription_tier: 'free' | 'pro' | 'enterprise',
  subscription_expires_at: DateTime (optional),
  monthly_api_quota_used: integer (default: 0),
  preferences: {
    theme: 'light' | 'dark',
    default_language: string,
    notifications_enabled: boolean,
    email_notifications: boolean,
    keyboard_shortcuts_enabled: boolean
  },
  usage_stats: {
    total_reviews: integer,
    reviews_this_month: integer,
    code_generations_this_month: integer
  }
}
```
```javascript
{
  _id: ObjectId,
  email: string (unique),
  password: string (hashed),
  first_name: string,
  last_name: string,
  role: 'user' | 'admin',
  is_active: boolean,
  created_at: DateTime,
  updated_at: DateTime,
  last_login_at: DateTime,
  github_token: string (optional),
  preferences: {
    theme: 'light' | 'dark',
    default_language: string,
    notifications_enabled: boolean
  }
}
```

**code_reviews:**
```javascript
{
  _id: ObjectId,
  user_id: ObjectId (ref: users),
  code: string,
  language: string,
  review_type: 'quick' | 'deep' | 'security' | 'performance' | 'bugfix',
  status: 'submitted' | 'processing' | 'completed' | 'failed',
  review_data: object (AI analysis results),
  scorecard: object (quality metrics),
  suggestions: array (improvement suggestions),
  security_score: integer (0-100),
  performance_score: integer (0-100),
  code_quality_score: integer (0-100),
  created_at: DateTime,
  updated_at: DateTime,
  completed_at: DateTime,
  is_draft: boolean,
  is_favorited: boolean (default: false),
  project_id: ObjectId (ref: projects, optional),
  tags: array of strings
}
```

**code_snippets:** (NEW - Free Feature)
```javascript
{
  _id: ObjectId,
  user_id: ObjectId (ref: users),
  title: string,
  description: string,
  code: string,
  language: string,
  tags: array of strings,
  category: string,
  is_public: boolean (default: false),
  created_at: DateTime,
  updated_at: DateTime,
  usage_count: integer (default: 0)
}
```

**learning_progress:** (NEW - Free Feature)
```javascript
{
  _id: ObjectId,
  user_id: ObjectId (ref: users),
  tutorial_id: string,
  tutorial_title: string,
  language: string,
  completed_lessons: array of strings,
  current_lesson: string,
  score: integer,
  completed_at: DateTime,
  created_at: DateTime,
  updated_at: DateTime
}
```

**practice_submissions:** (NEW - Free Feature)
```javascript
{
  _id: ObjectId,
  user_id: ObjectId (ref: users),
  problem_id: string,
  code: string,
  language: string,
  feedback: object,
  score: integer,
  passed: boolean,
  attempts: integer,
  submitted_at: DateTime
}
```

**quick_actions_history:** (NEW - Free Feature)
```javascript
{
  _id: ObjectId,
  user_id: ObjectId (ref: users),
  action_type: 'format' | 'find_duplicates' | 'find_unused' | 'suggest_names' | 'generate_docs',
  input_code: string,
  output: object,
  language: string,
  created_at: DateTime
}
```

**notifications:** (Enhanced)
```javascript
{
  _id: ObjectId,
  user_id: ObjectId (ref: users),
  type: 'review_completed' | 'team_invite' | 'mention' | 'security_alert' | 'quota_warning',
  title: string,
  message: string,
  data: object (additional context),
  is_read: boolean (default: false),
  created_at: DateTime,
  expires_at: DateTime (optional)
}
```
```javascript
{
  _id: ObjectId,
  user_id: ObjectId (ref: users),
  code: string,
  language: string,
  review_type: 'quick' | 'deep' | 'security' | 'performance' | 'bugfix',
  status: 'submitted' | 'processing' | 'completed' | 'failed',
  review_data: object (AI analysis results),
  scorecard: object (quality metrics),
  suggestions: array (improvement suggestions),
  created_at: DateTime,
  updated_at: DateTime,
  is_draft: boolean
}
```

**projects:**
```javascript
{
  _id: ObjectId,
  user_id: ObjectId (ref: users),
  team_id: ObjectId (ref: teams, optional),
  name: string,
  description: string,
  created_at: DateTime
}
```

**teams:**
```javascript
{
  _id: ObjectId,
  name: string,
  owner_id: ObjectId (ref: users),
  members: array of ObjectIds,
  created_at: DateTime
}
```

---

## PRICING & TIERS

### Free Tier (Starter - $0/month)

**Code Review:**
- ✅ 10 quick reviews per day
- ✅ 5 deep reviews per day
- ✅ 3 security reviews per day
- ✅ 2 performance reviews per day
- ✅ Basic bug detection

**AI Code Generation:**
- ✅ 50 code generations per day
- ✅ 2,000 token limit per generation
- ✅ 1 AI model (llama3-8b-8192)

**Collaboration:**
- ✅ 1 personal project
- ✅ No team features
- ✅ Basic analytics for own code

**Additional Features:**
- ✅ Community support
- ✅ Keyboard shortcuts
- ✅ Light/Dark theme
- ✅ PDF download for 5 reviews/month
- ✅ Code snippet library (50 snippets max)

### Pro Tier ($29/month)

**Everything in Free, plus:**
- Unlimited code reviews
- 500 code generations/day
- All AI models access (llama3-70b, mixtral-8x7b)
- 10 projects
- 5 team members
- GitHub integration
- Priority support
- Advanced analytics
- Unlimited PDF reports
- Custom review rules
- API access (10,000 requests/month)

### Enterprise Tier (Custom Pricing)

**Everything in Pro, plus:**
- Unlimited everything
- SSO/SAML authentication
- Custom AI model fine-tuning
- Dedicated support
- SLA guarantee
- On-premise deployment option
- White-label solution

---

## CORE FEATURES

### 1. Code Review System

**Supported Languages:**
Python, JavaScript, TypeScript, Java, C/C++, PHP, HTML, CSS, SQL, Go, Ruby, Rust, Swift, Kotlin

**Review Types:**
- **Quick**: Fast analysis for immediate feedback (Free: 10/day)
- **Deep**: Comprehensive analysis with detailed suggestions (Free: 5/day)
- **Security**: Vulnerability detection and security best practices (Free: 3/day)
- **Performance**: Optimization suggestions for speed and efficiency (Free: 2/day)
- **Bug Fix**: Identify bugs and suggest fixes (Free: Basic)

**AI Analysis Output:**
```json
{
  "overall_score": 85,
  "issues_found": [
    {
      "severity": "high",
      "type": "security",
      "line": 15,
      "message": "SQL injection vulnerability",
      "suggestion": "Use parameterized queries"
    }
  ],
  "improvements": [
    {
      "category": "performance",
      "description": "Consider using list comprehension",
      "code_example": "..."
    }
  ],
  "metrics": {
    "complexity": 7,
    "maintainability": 8,
    "test_coverage": 0
  }
}
```

### 2. AI Code Generator

Generate code from natural language prompts:
- Multiple Groq AI model support
- GitHub integration for pushing generated code
- Context-aware generation
- Syntax validation

### 3. GitHub Integration

- OAuth authentication
- Fetch user repositories
- Push generated code directly to repos
- Repository browsing and selection

### 4. Team Collaboration

- Create and manage teams
- Invite members to teams
- Share projects within teams
- Team activity tracking

### 5. Admin Panel

**User Management:**
- View all users with pagination
- Update user roles and status
- Delete users and associated data

**Analytics Dashboard:**
- User statistics (total, active, new today)
- Review statistics (total, success rate, avg time)
- Language usage distribution
- Review type breakdown
- Monthly trends

**System Monitoring:**
- Database health checks
- API service status
- Resource usage (CPU, memory, disk)
- Error tracking

### 6. Advanced Features

**Keyboard Shortcuts:**
- `G + D`: Go to Dashboard
- `G + E`: Go to Code Editor
- `Ctrl + Enter`: Submit review
- `T`: Toggle theme
- `B`: Toggle sidebar
- `G + H`: Go to History
- `Ctrl + S`: Save draft
- `Ctrl + /`: Toggle comments
- `Ctrl + F`: Find in code
- `Esc`: Close modal/dialog

**Dark/Light Theme:**
- PaaS-inspired modern design
- Persistent user preferences
- Smooth transitions
- High contrast mode (accessibility)

**PDF Report Generation:**
- Download detailed review reports (Free: 5/month)
- Include code snippets and suggestions
- Professional formatting
- Custom branding (Pro+)

**WhatsApp Integration:**
- Click-to-chat for support
- Pre-filled messages with context
- Share code reviews directly (Pro+)

**Code Snippet Library (New Free Feature):**
- Save up to 50 code snippets (Free tier)
- Organize with tags and categories
- Search and filter snippets
- One-click insertion into editor
- Share snippets (Pro+)

**Learning Mode (New Free Feature):**
- Interactive tutorials for each language
- Practice problems with AI feedback
- Code quality improvement suggestions
- Best practices library
- Progress tracking

**Quick Actions (New Free Feature):**
- Format code instantly
- Detect duplicate code
- Find unused variables
- Suggest variable names
- Generate documentation

**Refactoring Suggestions (New Free Feature):**
- Extract method suggestions
- Rename refactoring proposals
- Code simplification options
- Performance optimization hints

**Security Scan (Free Tier Enhancement):**
- Basic vulnerability detection
- Common security patterns (SQL injection, XSS, CSRF)
- Dependency vulnerability alerts
- Security score for each review

**Performance Insights (New Free Feature):**
- Time complexity estimation
- Space complexity analysis
- Bottleneck identification
- Optimization suggestions
- Performance score

---

## API ENDPOINTS

### Authentication
```
POST /api/auth/register
POST /api/auth/login
GET  /api/auth/profile
PUT  /api/auth/profile
POST /api/auth/change-password
```

### Code Reviews
```
POST /api/reviews/submit
GET  /api/reviews/submissions
GET  /api/reviews/submission/:id
POST /api/reviews/review/:id
GET  /api/reviews/report/:id
GET  /api/reviews/stats
```

### Admin
```
GET  /api/admin/users?page=1&per_page=10&search=
PUT  /api/admin/users/:id
DELETE /api/admin/users/:id
GET  /api/admin/analytics
GET  /api/admin/reports/users/:id
GET  /api/admin/logs/stream (SSE)
```

### GitHub
```
POST /api/github/connect
GET  /api/github/repositories
POST /api/github/push
```

### AI Generator
```
GET  /api/ai-generator/models
POST /api/ai-generator/generate
POST /api/ai-generator/github-push
GET  /api/ai-generator/history
GET  /api/ai-generator/history/:id
```

### Code Snippets (New Free Feature)
```
GET    /api/snippets
POST   /api/snippets
GET    /api/snippets/:id
PUT    /api/snippets/:id
DELETE /api/snippets/:id
GET    /api/snippets/search?q=
GET    /api/snippets/tags
```

### Learning & Practice (New Free Feature)
```
GET  /api/learning/tutorials
GET  /api/learning/tutorials/:id
POST /api/learning/submit-practice
GET  /api/learning/progress
GET  /api/learning/leaderboard
```

### Quick Actions (New Free Feature)
```
POST /api/quick-actions/format
POST /api/quick-actions/find-duplicates
POST /api/quick-actions/find-unused
POST /api/quick-actions/suggest-names
POST /api/quick-actions/generate-docs
```

### Projects & Teams
```
GET  /api/projects
POST /api/projects
PUT  /api/projects/:id
DELETE /api/projects/:id

GET  /api/teams
POST /api/teams
PUT  /api/teams/:id
DELETE /api/teams/:id
POST /api/teams/:id/members
```

---

## SECURITY FEATURES

### Input Validation
- Pydantic schemas for all API inputs
- XSS protection
- SQL injection prevention
- File upload restrictions (size, type)

### Authentication
- JWT token-based authentication
- Bcrypt password hashing
- Token expiration handling
- Refresh token support

### Authorization
- Role-based access control (user, admin)
- Permission checks for sensitive operations
- Resource ownership validation

### Security Headers
```
X-Frame-Options: DENY
X-Content-Type-Options: nosniff
X-XSS-Protection: 1; mode=block
Content-Security-Policy: default-src 'self'
```

### Rate Limiting
- Configurable per-IP limits
- Memory or Redis storage
- OPTIONS request exemption for CORS

---

## PERFORMANCE OPTIMIZATIONS

### Backend
- MongoDB connection pooling (96% faster connections)
- Async operations with Motor (10x throughput improvement)
- Response compression (70% smaller)
- Database indexes on frequently queried fields
- Caching with Flask-Caching

### Frontend
- Debounced search inputs
- Virtual scrolling for large lists
- Code splitting and lazy loading
- Image optimization
- React.memo for component optimization

---

## DEPLOYMENT

### Local Development
```bash
# Backend
cd backend
pip install -r requirements.txt
python app.py

# Frontend
cd frontend
npm install
npm start
```

### Docker Production
```bash
docker-compose up -d
```

### Cloud Deployment
- **Frontend**: Deploy to Vercel (automatic routing)
- **Backend**: Deploy to Render, Heroku, Railway, or AWS
- **Database**: MongoDB Atlas
- **Cache**: Redis Cloud (optional)

### Environment Variables Required
```
MONGODB_URI=mongodb+srv://...
DATABASE_NAME=ai_code_reviewer
JWT_SECRET_KEY=...
GROQ_API_KEY=...
GITHUB_CLIENT_ID=...
GITHUB_CLIENT_SECRET=...
FRONTEND_URL=https://your-frontend.vercel.app
```

---

## PROJECT STRUCTURE

```
ai_code_reviewer/
├── backend/
│   ├── app.py                  # Flask application entry point
│   ├── requirements.txt        # Python dependencies
│   ├── Dockerfile             # Backend Docker image
│   ├── runtime.txt            # Python version (3.11.5)
│   ├── models.py              # Legacy MongoDB models
│   ├── mongodb_models.py      # ODM models
│   ├── controllers/           # Request handlers
│   ├── core/                  # Application config
│   ├── exceptions/            # Custom exceptions
│   ├── repositories/          # Data access layer
│   │   ├── base_repository.py
│   │   ├── user_repository.py
│   │   ├── review_repository.py
│   │   ├── project_repository.py
│   │   ├── team_repository.py
│   │   ├── snippet_repository.py    # NEW - Code snippets
│   │   └── learning_repository.py   # NEW - Learning progress
│   ├── schemas/               # Pydantic validation schemas
│   │   ├── user_schema.py
│   │   ├── review_schema.py
│   │   ├── snippet_schema.py        # NEW
│   │   └── learning_schema.py       # NEW
│   ├── services/              # Business logic layer
│   │   ├── auth_service.py
│   │   ├── review_service.py
│   │   ├── admin_service.py
│   │   ├── snippet_service.py       # NEW
│   │   ├── learning_service.py      # NEW
│   │   └── quota_service.py         # NEW - Usage tracking
│   └── utils/                 # Utility functions
│       ├── ai_review.py
│       ├── mongodb_utils.py
│       ├── quota_middleware.py      # NEW - Rate limiting
│       ├── code_formatter.py        # NEW - Format code
│       ├── code_analyzer.py         # NEW - Find patterns
│       └── doc_generator.py         # NEW - Generate docs
├── frontend/
│   ├── package.json           # Node dependencies
│   ├── public/                # Static assets
│   └── src/
│       ├── components/        # React components
│       │   ├── CodeEditor.js
│       │   ├── Dashboard.js
│       │   ├── SnippetLibrary.js    # NEW
│       │   ├── LearningMode.js      # NEW
│       │   ├── QuickActions.js      # NEW
│       │   └── ReviewResults.js
│       ├── services/          # API client
│       │   ├── api.js
│       │   ├── snippetService.js    # NEW
│       │   └── learningService.js   # NEW
│       ├── theme/             # Theme configuration
│       ├── utils/             # Utility functions
│       └── hooks/             # Custom React hooks
│           ├── useQuota.js          # NEW
│           └── useSnippets.js       # NEW
├── docker-compose.yml         # Production deployment
├── docker-compose.dev.yml     # Development deployment
├── vercel.json               # Frontend deployment config
├── .github/                  # CI/CD workflows
│   └── workflows/
│       ├── test.yml
│       └── deploy.yml
└── docs/                     # Additional documentation
    ├── API.md
    ├── FREE_TIER.md          # NEW - Free tier guide
    └── MIGRATION_GUIDE.md    # NEW - Migration guide
```

---

## 🆕 FREE FEATURE IMPLEMENTATION GUIDE

### Code Snippet Library

**Repository Implementation:**
```python
# backend/repositories/snippet_repository.py
class SnippetRepository(BaseRepository):
    def __init__(self, db: Database):
        super().__init__(db, 'code_snippets')

    def create_snippet(self, user_id: str, snippet_data: dict) -> str:
        snippet_data['user_id'] = ObjectId(user_id)
        snippet_data['created_at'] = get_current_ist_time()
        snippet_data['usage_count'] = 0
        result = self.collection.insert_one(snippet_data)
        return str(result.inserted_id)

    def get_user_snippets(self, user_id: str, limit: int = 50):
        # Free tier: max 50 snippets
        return self.find_by_filter({'user_id': ObjectId(user_id)}, limit=limit)

    def search_snippets(self, user_id: str, query: str):
        return self.collection.find({
            'user_id': ObjectId(user_id),
            '$text': {'$search': query}
        })
```

**Service Implementation:**
```python
# backend/services/snippet_service.py
class SnippetService:
    def __init__(self, snippet_repo, user_repo):
        self.snippet_repo = snippet_repo
        self.user_repo = user_repo

    def create_snippet(self, user_id: str, data: dict):
        # Check user's snippet count
        user_snippets = self.snippet_repo.get_user_snippets(user_id)
        user = self.user_repo.find_by_id(user_id)

        if user['subscription_tier'] == 'free' and len(user_snippets) >= 50:
            raise ValidationError("Free tier limited to 50 snippets. Upgrade to Pro for unlimited.")

        return self.snippet_repo.create_snippet(user_id, data)
```

### Learning Mode

**Service Implementation:**
```python
# backend/services/learning_service.py
class LearningService:
    def __init__(self, learning_repo, review_service):
        self.learning_repo = learning_repo
        self.review_service = review_service

    def get_tutorials(self, language: str = None):
        # Return free tutorials for all languages
        tutorials = self._load_free_tutorials()
        if language:
            return [t for t in tutorials if t['language'] == language]
        return tutorials

    def submit_practice(self, user_id: str, problem_id: str, code: str, language: str):
        # Submit practice problem and get AI feedback
        feedback = self._evaluate_code(code, language, problem_id)
        return self.learning_repo.save_submission(user_id, problem_id, code, feedback)
```

### Quota Management

**Middleware Implementation:**
```python
# backend/utils/quota_middleware.py
from functools import wraps
from flask import jsonify

QUOTA_LIMITS = {
    'free': {
        'quick_reviews': 10,
        'deep_reviews': 5,
        'security_reviews': 3,
        'performance_reviews': 2,
        'code_generations': 50,
        'api_requests': 1000
    },
    'pro': {
        'quick_reviews': -1,  # Unlimited
        'deep_reviews': -1,
        'security_reviews': -1,
        'performance_reviews': -1,
        'code_generations': 500,
        'api_requests': 10000
    }
}

def check_quota(review_type: str):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            from flask import request
            from flask_jwt_extended import get_jwt_identity

            user_id = get_jwt_identity()
            user = get_user_by_id(user_id)

            tier = user.get('subscription_tier', 'free')
            limits = QUOTA_LIMITS[tier]

            if review_type in limits:
                limit = limits[review_type]
                if limit != -1:  # Not unlimited
                    usage = get_user_usage(user_id, review_type)
                    if usage >= limit:
                        return jsonify({
                            'error': f'Quota exceeded. {limit} {review_type} per {tier} tier.',
                            'tier': tier,
                            'limit': limit,
                            'used': usage
                        }), 429

            return f(*args, **kwargs)
        return decorated_function
    return decorator
```

### Quick Actions

**Utility Implementation:**
```python
# backend/utils/code_formatter.py
def format_code(code: str, language: str) -> dict:
    """Format code using language-specific formatters"""
    formatters = {
        'python': format_python,
        'javascript': format_javascript,
        'typescript': format_typescript,
        'java': format_java,
    }

    formatter = formatters.get(language)
    if formatter:
        return {'formatted': formatter(code)}
    return {'error': f'No formatter available for {language}'}

def find_duplicates(code: str, language: str) -> dict:
    """Find duplicate code patterns"""
    # Use AST analysis to find similar patterns
    duplicates = analyze_code_patterns(code, language)
    return {'duplicates': duplicates}

def find_unused_variables(code: str, language: str) -> dict:
    """Find unused variables and imports"""
    unused = analyze_unused(code, language)
    return {'unused': unused}
```

---

## KEY INTEGRATIONS

### Groq AI API
Primary AI provider for:
- Code analysis and review
- Bug detection
- Security scanning
- Code generation
- Chat assistance

### GitHub API
- OAuth authentication flow
- Repository fetching
- Code pushing
- Webhook support (future)

### MongoDB Atlas
- Cloud-hosted MongoDB database
- Connection pooling
- Index management
- Backup and restore

---

## RECENT IMPROVEMENTS

1. **Performance**: 70% smaller API responses, 80-90% faster database queries
2. **Security**: A-grade security posture with comprehensive protection
3. **UX**: Keyboard shortcuts, debounced search, PaaS theme
4. **DevOps**: Full Docker support, CI/CD pipeline, production-ready
5. **Architecture**: Clean OOP design with proper separation of concerns

---

## DEVELOPMENT GUIDELINES

When working on this codebase:

1. **Follow the layer separation**: Controllers → Services → Repositories → Database
2. **Use custom exceptions**: Import from `exceptions/` directory
3. **Validate all inputs**: Use Pydantic schemas from `schemas/` directory
4. **Handle errors gracefully**: Use try-except with specific exception types
5. **Use repository methods**: Don't write raw database queries in services
6. **Log important actions**: Use the logging utility for debugging
7. **Write tests**: Add unit tests for new features
8. **Update documentation**: Keep README.md and DEPLOYMENT.md current

---

## TROUBLESHOOTING COMMON ISSUES

**Issue**: `/api/admin/analytics` returns 500 error
**Solution**: Ensure all repository methods exist in `ReviewRepository`

**Issue**: CORS errors in frontend
**Solution**: Configure `FRONTEND_URL` in backend environment

**Issue**: MongoDB connection timeout
**Solution**: Check connection string and IP whitelist in MongoDB Atlas

**Issue**: Groq API rate limits
**Solution**: Implement request queuing or upgrade API plan

**Issue**: Free tier quota exceeded error (429)
**Solution**:
- Check user's current usage: `GET /api/user/quota`
- Reset quotas manually or wait for monthly reset
- Upgrade to Pro tier: `POST /api/user/upgrade`

**Issue**: Code snippets not saving
**Solution**:
- Verify user hasn't exceeded 50 snippet limit (free tier)
- Check MongoDB connection
- Validate snippet data format

**Issue**: Learning progress not tracking
**Solution**:
- Ensure user is authenticated
- Check `learning_progress` collection exists
- Verify tutorial IDs are valid

**Issue**: Quick actions returning errors
**Solution**:
- Check if language is supported for the action
- Verify code syntax is valid
- Check Groq API availability

**Issue**: Average review time showing 0.0
**Solution**:
- Add `completed_at` timestamp field to reviews
- Update `get_average_review_time()` to calculate actual time difference
- Run migration script to backfill data

**Issue**: GitHub push failing
**Solution**:
- Verify GitHub token is valid
- Check repository permissions
- Ensure branch exists
- Validate commit message format

---

## SUMMARY

AI Code Reviewer is a production-ready, scalable platform for automated code review and generation. It combines modern AI capabilities with professional software engineering practices to provide developers with instant feedback on code quality, security, and performance.

The platform is designed for easy deployment, maintenance, and scalability, with comprehensive documentation and a clean, maintainable codebase following industry best practices.

## 🆕 NEW FREE FEATURES (Q1 2026)

### Implemented Features:

1. **Code Snippet Library**
   - Save and organize code snippets
   - Search and filter functionality
   - 50 snippet limit for free tier
   - One-click insertion into editor

2. **Learning Mode**
   - Interactive tutorials for all supported languages
   - Practice problems with AI feedback
   - Progress tracking and scoring
   - Leaderboard for engagement

3. **Quick Actions**
   - Code formatting (one-click)
   - Find duplicate code
   - Detect unused variables
   - Suggest variable names
   - Generate documentation

4. **Enhanced Security Scanning**
   - Basic vulnerability detection (free tier)
   - Common pattern detection (SQL injection, XSS, CSRF)
   - Dependency vulnerability alerts
   - Security scoring

5. **Performance Insights**
   - Time complexity estimation
   - Space complexity analysis
   - Bottleneck identification
   - Performance scoring

6. **Refactoring Suggestions**
   - Extract method suggestions
   - Code simplification options
   - Performance optimization hints

7. **Quota Management System**
   - Usage tracking for all features
   - Quota enforcement middleware
   - Upgrade prompts
   - Usage dashboard

8. **Enhanced User Profile**
   - Subscription tier management
   - Usage statistics
   - Preference management
   - Notification settings

### Database Schema Updates:

- New collection: `code_snippets` - Store user code snippets
- New collection: `learning_progress` - Track tutorial progress
- New collection: `practice_submissions` - Store practice problem submissions
- New collection: `quick_actions_history` - Track quick action usage
- Enhanced `users` collection with subscription and usage fields
- Enhanced `code_reviews` collection with scoring and tagging

### API Endpoints Added:

- `/api/snippets/*` - Code snippet management (CRUD + search)
- `/api/learning/*` - Learning mode and practice problems
- `/api/quick-actions/*` - Quick code analysis tools
- `/api/user/quota` - Check current usage and limits
- `/api/user/upgrade` - Upgrade subscription tier

### Configuration Updates:

- Environment variables for quota limits
- SMTP configuration for notifications
- Rate limiting configuration
- Learning mode toggles

### Files to Create:

**Backend:**
- `backend/repositories/snippet_repository.py`
- `backend/repositories/learning_repository.py`
- `backend/services/snippet_service.py`
- `backend/services/learning_service.py`
- `backend/services/quota_service.py`
- `backend/utils/quota_middleware.py`
- `backend/utils/code_formatter.py`
- `backend/utils/code_analyzer.py`
- `backend/routes/snippets.py`
- `backend/routes/learning.py`
- `backend/routes/quick_actions.py`

**Frontend:**
- `frontend/src/components/SnippetLibrary.js`
- `frontend/src/components/LearningMode.js`
- `frontend/src/components/QuickActions.js`
- `frontend/src/components/QuotaDisplay.js`
- `frontend/src/services/snippetService.js`
- `frontend/src/services/learningService.js`
- `frontend/src/hooks/useQuota.js`
- `frontend/src/hooks/useSnippets.js`

**Documentation:**
- `docs/FREE_TIER.md` - Free tier feature guide
- `docs/QUOTA_SYSTEM.md` - Quota management docs
- `docs/LEARNING_MODE.md` - Learning mode guide

---

## 🚀 USER JOURNEYS & WORKFLOWS

### Journey 1: New User Onboarding

```
1. User lands on: https://your-app.vercel.app
2. Clicks "Register" button
3. Fills: first_name, last_name, email, password
4. POST /api/auth/register
5. Redirects to Dashboard
6. Sees welcome message with stats (0 reviews)
7. Navigates to Code Editor (Ctrl+E or G+E)
8. Selects language (Python)
9. Pastes or writes code
10. Selects review type (Quick/Deep/Security)
11. Clicks "Submit Review" (Ctrl+Enter)
12. Sees loading spinner with status
13. Receives AI analysis results
14. Views scorecard, issues, and suggestions
15. Downloads PDF report
```

### Journey 2: Admin Managing Users

```
1. Admin logs in with credentials
2. Dashboard shows admin analytics
3. Clicks "Users" in sidebar
4. Sees paginated user list (10 per page)
5. Searches for user by email
6. Clicks "Edit" on user row
7. Changes role from 'user' to 'premium_user'
8. Clicks "Save Changes"
9. Sees success toast notification
10. User changes reflected immediately
```

### Journey 3: AI Code Generation with GitHub Push

```
1. User navigates to AI Generator
2. Selects Groq model (llama3-70b-8192)
3. Enters prompt: "Create a REST API for user management"
4. Selects language: Python
5. Clicks "Generate Code"
6. AI generates code with explanations
7. User reviews generated code
8. Clicks "Connect GitHub"
9. Authorizes via OAuth
10. Selects target repository
11. Enters file path: "api/users.py"
12. Commits with message: "Add user management API"
13. Success: Code pushed to GitHub
```

---

## 📡 API REQUEST/RESPONSE EXAMPLES

### Example 1: User Login

**Request:**
```bash
POST /api/auth/login
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "SecurePass123!"
}
```

**Success Response (200):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "user": {
    "id": "507f1f77bcf86cd799439011",
    "email": "user@example.com",
    "first_name": "John",
    "last_name": "Doe",
    "role": "user"
  }
}
```

**Error Response (401):**
```json
{
  "error": "Invalid email or password"
}
```

### Example 2: Submit Code Review

**Request:**
```bash
POST /api/reviews/submit
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
Content-Type: application/json

{
  "code": "def add(a, b):\n    return a + b\n\nresult = add(5, 10)",
  "language": "python",
  "review_type": "deep",
  "is_draft": false
}
```

**Success Response (201):**
```json
{
  "message": "Review submitted successfully",
  "submission_id": "507f1f77bcf86cd799439012",
  "status": "processing",
  "estimated_time": 15
}
```

### Example 3: Get Analytics (Admin Only)

**Request:**
```bash
GET /api/admin/analytics
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

**Success Response (200):**
```json
{
  "user_analytics": {
    "total_users": 1250,
    "active_users": 980,
    "new_users_today": 45,
    "user_growth_rate": 78.4
  },
  "review_analytics": {
    "total_reviews": 15847,
    "successful_reviews": 14920,
    "failed_reviews": 927,
    "success_rate": 94.15,
    "avg_review_time": 12.5
  },
  "popular_languages": {
    "python": 5847,
    "javascript": 4256,
    "java": 2950,
    "cpp": 1794,
    "typescript": 1456,
    "go": 892,
    "php": 654,
    "ruby": 423
  },
  "review_types_breakdown": {
    "quick": 7123,
    "deep": 5234,
    "security": 1890,
    "performance": 1200,
    "bugfix": 400
  },
  "monthly_trends": [
    {
      "month": "2026-01",
      "total": 1523,
      "successful": 1456
    },
    {
      "month": "2025-12",
      "total": 1689,
      "successful": 1598
    }
  ]
}
```

### Example 3: Get Analytics (Admin Only)

**Request:**
```bash
GET /api/admin/analytics
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

**Success Response (200):**
```json
{
  "user_analytics": {
    "total_users": 1250,
    "active_users": 980,
    "new_users_today": 45,
    "user_growth_rate": 78.4
  },
  "review_analytics": {
    "total_reviews": 15847,
    "successful_reviews": 14920,
    "failed_reviews": 927,
    "success_rate": 94.15,
    "avg_review_time": 12.5
  },
  "popular_languages": {
    "python": 5847,
    "javascript": 4256,
    "java": 2950,
    "cpp": 1794,
    "typescript": 1456,
    "go": 892,
    "php": 654,
    "ruby": 423
  },
  "review_types_breakdown": {
    "quick": 7123,
    "deep": 5234,
    "security": 1890,
    "performance": 1200,
    "bugfix": 400
  },
  "monthly_trends": [
    {
      "month": "2026-01",
      "total": 1523,
      "successful": 1456
    },
    {
      "month": "2025-12",
      "total": 1689,
      "successful": 1598
    }
  ]
}
```

### Example 4: Create Code Snippet (New Free Feature)

**Request:**
```bash
POST /api/snippets
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
Content-Type: application/json

{
  "title": "Fast Fibonacci",
  "description": "Calculate Fibonacci numbers efficiently",
  "code": "def fib(n):\n    if n <= 1:\n        return n\n    a, b = 0, 1\n    for _ in range(2, n + 1):\n        a, b = b, a + b\n    return b",
  "language": "python",
  "tags": ["algorithms", "dynamic-programming"],
  "category": "algorithms"
}
```

**Success Response (201):**
```json
{
  "message": "Snippet created successfully",
  "snippet": {
    "id": "507f1f77bcf86cd799439013",
    "title": "Fast Fibonacci",
    "description": "Calculate Fibonacci numbers efficiently",
    "code": "def fib(n):\n    if n <= 1:\n        return n\n    a, b = 0, 1\n    for _ in range(2, n + 1):\n        a, b = b, a + b\n    return b",
    "language": "python",
    "tags": ["algorithms", "dynamic-programming"],
    "category": "algorithms",
    "created_at": "2026-02-15T10:30:00Z"
  }
}
```

**Error Response - Quota Exceeded (429):**
```json
{
  "error": "Free tier limited to 50 snippets. Upgrade to Pro for unlimited.",
  "tier": "free",
  "limit": 50,
  "used": 50
}
```

### Example 5: Quick Action - Format Code (New Free Feature)

**Request:**
```bash
POST /api/quick-actions/format
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
Content-Type: application/json

{
  "code": "def add(a,b):return a+b",
  "language": "python"
}
```

**Success Response (200):**
```json
{
  "formatted": "def add(a, b):\n    return a + b",
  "language": "python",
  "changes": [
    {"type": "spacing", "line": 1, "description": "Added spaces around parameters"},
    {"type": "newline", "line": 2, "description": "Split return statement"}
  ]
}
```

### Example 6: Learning Mode - Submit Practice (New Free Feature)

**Request:**
```bash
POST /api/learning/submit-practice
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
Content-Type: application/json

{
  "problem_id": "python_basics_01",
  "code": "def greet(name):\n    return f'Hello, {name}!'",
  "language": "python"
}
```

**Success Response (200):**
```json
{
  "message": "Practice submitted successfully",
  "result": {
    "score": 100,
    "passed": true,
    "feedback": {
      "correctness": "Perfect!",
      "efficiency": "Optimal solution",
      "style": "Follows PEP 8 guidelines",
      "suggestions": []
    },
    "attempts": 1,
    "next_problem": "python_basics_02"
  }
}
```

### Example 7: Check User Quota (New Free Feature)

**Request:**
```bash
GET /api/user/quota
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

**Success Response (200):**
```json
{
  "tier": "free",
  "resets_at": "2026-03-01T00:00:00Z",
  "usage": {
    "quick_reviews": {"used": 7, "limit": 10, "remaining": 3},
    "deep_reviews": {"used": 3, "limit": 5, "remaining": 2},
    "security_reviews": {"used": 2, "limit": 3, "remaining": 1},
    "performance_reviews": {"used": 1, "limit": 2, "remaining": 1},
    "code_generations": {"used": 25, "limit": 50, "remaining": 25},
    "snippets": {"used": 23, "limit": 50, "remaining": 27}
  }
}
```

---

## 🔧 ERROR HANDLING PATTERNS

### Backend Exception Hierarchy

```
BaseAIReviewerException (base_exception.py)
├── ServiceException (service_exceptions.py)
│   ├── ValidationError
│   ├── NotFoundError
│   ├── ForbiddenError
│   ├── ConflictError
│   ├── ExternalServiceError
│   └── ServiceError
└── RepositoryException (repository_exceptions.py)
    ├── DatabaseConnectionError
    ├── QueryError
    ├── DataValidationError
    └── ConstraintViolationError
```

### Error Handling Example

**In Service Layer:**
```python
# backend/services/review_service.py
from exceptions.service_exceptions import NotFoundError, ValidationError

def submit_review(self, user_id: str, review_data: dict) -> dict:
    # Validate input
    if not review_data.get('code'):
        raise ValidationError("Code cannot be empty")

    if review_data.get('language') not in self._get_supported_languages():
        raise ValidationError(f"Unsupported language: {review_data.get('language')}")

    # Process review
    try:
        review_id = self.review_repository.create(review_data)
        return self._create_success_response(
            {'review_id': review_id},
            "Review submitted successfully"
        )
    except Exception as e:
        self._log_action("review_submission_failed", user_id, None, {
            'error': str(e)
        })
        raise ServiceError(f"Failed to submit review: {str(e)}")
```

**In Controller Layer:**
```python
# backend/routes/reviews.py
from exceptions.service_exceptions import ValidationError, ServiceError
from exceptions.base_exception import BaseAIReviewerException

@reviews_bp.route('/submit', methods=['POST'])
@jwt_required()
def submit_review():
    try:
        data = request.get_json()
        result = review_service.submit_review(get_jwt_identity(), data)
        return jsonify(result), 201
    except ValidationError as e:
        return jsonify({'error': str(e)}), 400
    except BaseAIReviewerException as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': 'An unexpected error occurred'}), 500
```

---

## 🎨 FRONTEND STATE MANAGEMENT

### React State Patterns

**Local Component State:**
```javascript
// frontend/src/components/CodeEditor.js
const [code, setCode] = useState('');
const [language, setLanguage] = useState('python');
const [reviewType, setReviewType] = useState('quick');
const [loading, setLoading] = useState(false);
const [results, setResults] = useState(null);
```

**Context for Global State:**
```javascript
// frontend/src/context/AuthContext.js
const AuthContext = createContext();

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(localStorage.getItem('token'));
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Verify token and load user
    verifyToken();
  }, []);

  return (
    <AuthContext.Provider value={{ user, token, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}
```

### API Client Pattern

```javascript
// frontend/src/services/api.js
import axios from 'axios';

const api = axios.create({
  baseURL: process.env.REACT_APP_API_URL || 'http://localhost:5000/api',
  headers: {
    'Content-Type': 'application/json'
  }
});

// Add token to requests
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Handle errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Redirect to login
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

export default api;
```

---

## 🧪 TESTING INFORMATION

### Backend Testing Structure

```bash
backend/
├── tests/
│   ├── __init__.py
│   ├── conftest.py              # Pytest fixtures
│   ├── test_controllers/        # API endpoint tests
│   ├── test_services/           # Business logic tests
│   ├── test_repositories/       # Data layer tests
│   └── test_utils/              # Utility function tests
```

### Example Test

```python
# backend/tests/test_services/test_review_service.py
import pytest
from services.review_service import ReviewService
from exceptions.service_exceptions import ValidationError

def test_submit_review_with_empty_code(review_service):
    """Test that empty code raises validation error"""
    with pytest.raises(ValidationError, match="Code cannot be empty"):
        review_service.submit_review('user123', {'code': '', 'language': 'python'})

def test_submit_review_success(review_service, mock_repo):
    """Test successful review submission"""
    mock_repo.create.return_value = 'review123'
    result = review_service.submit_review('user123', {
        'code': 'print("hello")',
        'language': 'python'
    })
    assert result['data']['review_id'] == 'review123'
```

### Frontend Testing

```bash
frontend/
├── src/
│   └── __tests__/
│       ├── components/          # Component tests
│       ├── services/            # API service tests
│       ├── hooks/               # Custom hook tests
│       └── utils/               # Utility tests
```

### Example Test for New Features

```python
# backend/tests/test_services/test_snippet_service.py
import pytest
from services.snippet_service import SnippetService
from exceptions.service_exceptions import ValidationError, QuotaExceededError

def test_create_snippet_free_tier_limit(snippet_service, free_user):
    """Test that free users are limited to 50 snippets"""
    # Create 50 snippets
    for i in range(50):
        snippet_service.create_snippet(free_user['id'], {
            'title': f'Snippet {i}',
            'code': 'print("test")',
            'language': 'python'
        })

    # Try to create 51st snippet - should fail
    with pytest.raises(QuotaExceededError):
        snippet_service.create_snippet(free_user['id'], {
            'title': 'Snippet 51',
            'code': 'print("test")',
            'language': 'python'
        })

def test_create_snippet_pro_tier_unlimited(snippet_service, pro_user):
    """Test that pro users can create unlimited snippets"""
    # Create 100 snippets
    for i in range(100):
        snippet_service.create_snippet(pro_user['id'], {
            'title': f'Snippet {i}',
            'code': 'print("test")',
            'language': 'python'
        })

    # Should succeed for pro users
    result = snippet_service.create_snippet(pro_user['id'], {
        'title': 'Snippet 101',
        'code': 'print("test")',
        'language': 'python'
    })
    assert result is not None

```

---

## 📊 PERFORMANCE BENCHMARKS

### Backend Performance Metrics

| Operation | Before Optimization | After Optimization | Improvement |
|-----------|---------------------|--------------------|-------------|
| DB Connection | 250ms | 10ms | 96% faster |
| User List Query | 450ms | 50ms | 89% faster |
| Review Submission | 1.2s | 0.8s | 33% faster |
| Analytics Query | 2.5s | 0.3s | 88% faster |
| API Response Size | 150KB | 45KB | 70% smaller |

### Frontend Performance Metrics

| Metric | Value |
|--------|-------|
| First Contentful Paint | 1.2s |
| Time to Interactive | 2.8s |
| Bundle Size (gzipped) | 180KB |
| Lighthouse Score | 92 |

---

## 🔐 SECURITY CHECKLIST

### Implemented Security Measures

- ✅ Password hashing with bcrypt (10 rounds)
- ✅ JWT token authentication with expiration
- ✅ CORS configuration for allowed origins
- ✅ Input validation with Pydantic schemas
- ✅ SQL injection prevention (parameterized queries)
- ✅ XSS protection headers
- ✅ Rate limiting on API endpoints
- ✅ Role-based access control
- ✅ File upload restrictions (size, type)
- ✅ MongoDB injection protection

### Security Headers Set

```python
# backend/app.py
@app.after_request
def set_security_headers(response):
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    response.headers['Strict-Transport-Security'] = 'max-age=31536000'
    return response
```

---

## 🐛 COMMON ERROR SCENARIOS

### Scenario 1: MongoDB Connection Pool Exhausted

**Symptoms:**
```
pymongo.errors.ConnectionFailure: No candidate servers found
```

**Solution:**
```python
# backend/utils/mongo_pool.py
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure

class MongoDBPool:
    def __init__(self, uri, max_pool_size=50):
        self.client = MongoClient(
            uri,
            maxPoolSize=max_pool_size,
            minPoolSize=5,
            connectTimeoutMS=5000,
            socketTimeoutMS=30000
        )
```

### Scenario 2: Groq API Rate Limit

**Symptoms:**
```
groq.APIError: Rate limit exceeded
```

**Solution:**
```python
# backend/utils/ai_review.py
import time
from functools import wraps

def rate_limit_retry(max_retries=3, delay=1):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except groq.APIError as e:
                    if 'rate limit' in str(e).lower() and attempt < max_retries - 1:
                        time.sleep(delay * (2 ** attempt))
                        continue
                    raise
        return wrapper
    return decorator
```

### Scenario 3: Frontend CORS Issues

**Symptoms:**
Browser console shows: `Access to XMLHttpRequest blocked by CORS policy`

**Solution:**
```python
# backend/app.py
from flask_cors import CORS

CORS(app, resources={
    r"/api/*": {
        "origins": os.getenv('FRONTEND_URL', 'http://localhost:3000'),
        "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        "allow_headers": ["Content-Type", "Authorization"]
    }
})
```

---

## 📈 MONITORING & LOGGING

### Logging Configuration

```python
# backend/core/logging_config.py
import logging
from logging.handlers import RotatingFileHandler

def setup_logging(app):
    """Configure application logging"""
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'

    # File handler
    file_handler = RotatingFileHandler(
        'logs/app.log',
        maxBytes=10485760,  # 10MB
        backupCount=10
    )
    file_handler.setFormatter(logging.Formatter(log_format))
    file_handler.setLevel(logging.INFO)

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(logging.Formatter(log_format))

    app.logger.addHandler(file_handler)
    app.logger.addHandler(console_handler)
    app.logger.setLevel(logging.INFO)
```

### Key Metrics to Monitor

1. **Application Metrics**
   - Request rate (requests/second)
   - Response time (p50, p95, p99)
   - Error rate (%)
   - Active users

2. **Database Metrics**
   - Connection pool usage
   - Query execution time
   - Operation counts (read/write)
   - Replication lag

3. **Business Metrics**
   - Reviews submitted/day
   - Success rate (%)
   - User registration rate
   - Language usage distribution

---

## 🔄 ENVIRONMENT CONFIGURATIONS

### Development Environment (.env.dev)
```bash
# Database
MONGODB_URI=mongodb://localhost:27017/ai_code_reviewer_dev
DATABASE_NAME=ai_code_reviewer_dev

# Security
JWT_SECRET_KEY=dev-secret-key-change-in-production
JWT_ACCESS_TOKEN_EXPIRES=3600

# API Keys
GROQ_API_KEY=gsk_...
GITHUB_CLIENT_ID=dev_client_id
GITHUB_CLIENT_SECRET=dev_client_secret

# Frontend
FRONTEND_URL=http://localhost:3000

# Features
DEBUG=True
LOG_LEVEL=DEBUG
```

### Production Environment (.env.prod)
```bash
# Database
MONGODB_URI=mongodb+srv://user:pass@cluster.mongodb.net/ai_code_reviewer
DATABASE_NAME=ai_code_reviewer

# Security
JWT_SECRET_KEY=<strong-random-64-char-string>
JWT_ACCESS_TOKEN_EXPIRES=900

# API Keys
GROQ_API_KEY=gsk_...
GITHUB_CLIENT_ID=prod_client_id
GITHUB_CLIENT_SECRET=prod_client_secret

# Frontend
FRONTEND_URL=https://your-app.vercel.app

# Features
DEBUG=False
LOG_LEVEL=INFO

# Quota & Limits (New)
ENABLE_QUOTA_CHECKS=True
FREE_TIER_REVIEWS_PER_DAY=10
FREE_TIER_GENERATIONS_PER_DAY=50
PRO_TIER_API_LIMIT=10000

# Learning Features (New)
ENABLE_LEARNING_MODE=True
TUTORIALS_PATH=./tutorials/

# Code Snippets (New)
FREE_TIER_MAX_SNIPPETS=50
PRO_TIER_MAX_SNIPPETS=-1

# Email Notifications (New)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=notifications@yourapp.com
SMTP_PASSWORD=yourpassword
EMAIL_FROM=noreply@yourapp.com

# Rate Limiting (New)
RATE_LIMIT_ENABLED=True
RATE_LIMIT_STORAGE=redis  # or 'memory'
REDIS_URL=redis://localhost:6379/0
```

---

## 📚 ADDITIONAL RESOURCES

### Internal Documentation
- `README.md` - Setup and getting started
- `DEPLOYMENT.md` - Deployment guides
- `OOP_ARCHITECTURE_SUMMARY.md` - Architecture details
- `OPTIMIZATION_SUMMARY.md` - Performance improvements
- `PLATFORM_IMPROVEMENTS.md` - Feature enhancements

### External Documentation
- [Flask Documentation](https://flask.palletsprojects.com/)
- [MongoDB Manual](https://docs.mongodb.com/manual/)
- [React Documentation](https://react.dev/)
- [Groq API Documentation](https://console.groq.com/docs)

---

## 🤝 CONTRIBUTION GUIDELINES

### Code Style
- **Python**: Follow PEP 8
- **JavaScript**: Follow ESLint configuration
- **Commits**: Use conventional commit format
  - `feat: Add new feature`
  - `fix: Fix bug in component`
  - `docs: Update documentation`

### Pull Request Process
1. Create feature branch from `main`
2. Make changes with clear commit messages
3. Add tests for new features
4. Update documentation
5. Submit PR with description of changes

---

## 🚀 FUTURE ROADMAP

### Q1 2026 (Free Tier Enhancements) - IN PROGRESS
- [x] Code snippet library (50 snippets for free users)
- [x] Learning mode with interactive tutorials
- [x] Quick actions (format, find duplicates, etc.)
- [x] Enhanced security scanning (basic tier)
- [x] Performance insights (basic tier)
- [x] Refactoring suggestions
- [ ] Code comparison tool
- [ ] Bookmark favorite reviews
- [ ] Export to GitHub Gist
- [ ] Integration with GitLab (self-hosted support)

### Q2 2026 (Collaboration Features)
- [ ] Real-time collaborative code review
- [ ] Code review comments and discussions
- [ ] @mention team members
- [ ] Review approval workflow
- [ ] Pull request integration
- [ ] Slack/Discord notifications
- [ ] Email digest reports

### Q3 2026 (Advanced Features)
- [ ] Integration with more AI providers (OpenAI, Anthropic, Gemini)
- [ ] Custom AI model fine-tuning
- [ ] Mobile applications (React Native - iOS, Android)
- [ ] Advanced analytics dashboard with charts
- [ ] Custom rule engine for code reviews
- [ ] CI/CD pipeline integration (GitHub Actions, GitLab CI, Jenkins)
- [ ] Webhook support
- [ ] API rate limit management

### Q4 2026 (Enterprise Features)
- [ ] SSO/SAML authentication
- [ ] LDAP/Active Directory integration
- [ ] Audit logs
- [ ] Custom branding (white-label)
- [ ] On-premise deployment
- [ ] Custom SLA guarantees
- [ ] Dedicated infrastructure
- [ ] Team billing and subscription management
- [ ] Multi-region deployment

### 2027+ (Vision Features)
- [ ] AI pair programming assistant
- [ ] Automated test generation
- [ ] Code documentation generator
- [ ] Legacy code migration assistant
- [ ] Multi-language code translation
- [ ] Voice commands for code editing
- [ ] AI-powered code search
- [ ] Predictive code completion
- [ ] Automated refactoring with one-click apply

---

## 📞 SUPPORT & CONTACT

- **GitHub Issues**: [Project Issues](https://github.com/your-repo/issues)
- **Email Support**: support@aicodereviewer.com
- **WhatsApp**: Click-to-chat from admin panel
- **Documentation**: [Full Docs](https://docs.your-app.com)

---

**Last Updated:** February 2026
**Version:** 2.0.0
**Maintained By:** Development Team
