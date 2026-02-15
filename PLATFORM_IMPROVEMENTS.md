# AI Code Reviewer - Platform Improvement Roadmap

A comprehensive guide to improving your AI Code Reviewer platform, organized by **cost** and **implementation effort**.

---

## 📋 Table of Contents
1. [🆓 FREE Implementations](#-free-implementations) - **$0 total cost**
2. [💰 Paid Services](#-paid-services) - Optional upgrades
3. [✅ Already Implemented](#-already-implemented) - What you have now
4. [Implementation Priority](#implementation-priority)

---

## 📊 Quick Summary

| Category | Free Items | Paid Items | Already Done |
|----------|-----------|------------|--------------|
| **Quick Wins** | 5 items | 0 items | 0 items |
| **Network & Infrastructure** | 4 items | 0 items | 1 item |
| **Security** | 6 items | 0 items | 3 items |
| **Frontend Performance** | 5 items | 0 items | 2 items |
| **Backend Performance** | 4 items | 1 item | 1 item |
| **AI/Code Analysis** | 7 items | 3 items | 0 items |
| **DevOps** | 5 items | 4 items | 0 items |
| **User Experience** | 4 items | 0 items | 2 items |
| **TOTAL** | **40 FREE items** | **8 PAID items** | **9 items done** |

**You can implement 83% of these improvements for FREE!**

---

# 🆓 FREE Implementations

> **Total Cost: $0/month** - All libraries and services below are completely free

## Quick Wins (100% Free - Under 30 minutes)

### 1. 🆓 Response Compression ⭐ 5 minutes
**Library:** `flask-compress` (FREE)

```bash
pip install flask-compress
```

```python
# backend/app.py - Add this after CORS
from flask_compress import Compress
Compress(app)  # That's it! Instant gzip compression
```

**Impact:** 60-80% reduction in response size, faster page loads

---

### 2. 🆓 HTTP Caching Headers ⭐ 10 minutes
**Library:** Built-in Flask (FREE)

```python
# backend/app.py - Add this
@app.after_request
def add_cache_headers(response):
    # Cache static assets for 1 hour
    if request.path.startswith('/static'):
        response.cache_control.max_age = 3600
    # Cache API responses for 5 minutes
    elif request.path.startswith('/api/'):
        response.cache_control.max_age = 300
        response.add_etag()
    return response
```

**Impact:** Reduced server load, faster repeat requests

---

### 3. 🆓 Database Indexing ⭐⭐ 20 minutes
**Library:** Built-in MongoDB (FREE)

```python
# backend/utils/setup_indexes.py
from mongodb_models import db

def setup_indexes():
    # User queries
    db.users.create_index([("email", 1)], unique=True)

    # Code review queries
    db.code_reviews.create_index([("user_id", 1), ("created_at", -1)])
    db.code_reviews.create_index([("language", 1)])

    # Team queries
    db.team_members.create_index([("user_id", 1)])
    db.team_members.create_index([("team_id", 1)])

if __name__ == "__main__":
    setup_indexes()
    print("✅ Database indexes created successfully!")
```

**Impact:** 10-100x faster queries on large datasets

---

### 4. 🆓 Query Optimization ⭐ 10 minutes
**Library:** Built-in MongoDB (FREE)

```python
# BAD: Fetches all fields
users = db.users.find({})

# GOOD: Only fetch needed fields
users = db.users.find({}, {
    "email": 1,
    "firstName": 1,
    "lastName": 1,
    "role": 1
    # Don't fetch: large fields like passwordHash, etc.
})
```

**Impact:** Reduced memory usage, faster queries

---

### 5. 🆓 React Performance ⭐⭐ 30 minutes
**Library:** Built-in React (FREE)

```javascript
// frontend/src/components/Dashboard.js
import React, { memo, lazy, Suspense } from 'react';

// 1. Lazy load routes
const Analytics = lazy(() => import('./Analytics'));
const Settings = lazy(() => import('./Settings'));

// 2. Memo expensive components
export const Dashboard = memo(function Dashboard({ data }) {
  return (
    <Suspense fallback={<div>Loading...</div>}>
      <Analytics data={data} />
    </Suspense>
  );
});

// 3. Use useCallback for expensive functions
const expensiveCalculation = useCallback((data) => {
  // Heavy computation here
}, [dependencies]);
```

**Impact:** Smaller bundle size, faster initial load

---

## Network & Infrastructure (100% Free)

### 1. 🆓 WebSocket Real-time Updates ⭐⭐⭐ 2 hours
**Library:** `flask-socketio` (FREE)

```bash
pip install flask-socketio python-socketio
npm install socket.io-client
```

```python
# backend/websocket_server.py
from flask_socketio import SocketIO, emit, join_room

socketio = SocketIO(cors_allowed_origins="*", async_mode='threading')

@socketio.on('connect')
def handle_connect():
    emit('connected', {'message': 'Connected to WebSocket'})

@socketio.on('join_analysis')
def handle_join_analysis(data):
    analysis_id = data['analysis_id']
    join_room(analysis_id)
    emit('joined', {'room': analysis_id})

# Emit progress during code analysis
def emit_analysis_progress(analysis_id, progress, message):
    socketio.emit('analysis_progress', {
        'progress': progress,
        'message': message
    }, room=analysis_id)
```

```javascript
// frontend/hooks/useWebSocket.js
import { useEffect, useState } from 'react';
import { io } from 'socket.io-client';

export const useWebSocket = (analysisId) => {
  const [progress, setProgress] = useState(0);
  const [status, setStatus] = useState('');

  useEffect(() => {
    const socket = io('http://localhost:5000');

    socket.on('connect', () => {
      socket.emit('join_analysis', { analysis_id: analysisId });
    });

    socket.on('analysis_progress', (data) => {
      setProgress(data.progress);
      setStatus(data.message);
    });

    return () => socket.disconnect();
  }, [analysisId]);

  return { progress, status };
};
```

**Impact:** Real-time UX, no page refreshes needed

---

### 2. 🆓 Rate Limiting ⭐⭐ 1 hour
**Library:** `flask-limiter` (FREE)

```bash
pip install flask-limiter
```

```python
# backend/app.py
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"],
    storage_uri="redis://localhost:6379/1"  # Or use memory storage
)

# Apply to specific routes
@app.route("/api/analyze", methods=['POST'])
@limiter.limit("10 per minute")
def analyze_code():
    # Your code here
    pass

# Different limits for authenticated users
@app.route("/api/reviews")
@limiter.limit("100 per hour", key_func=lambda: request.user.id)
def get_reviews():
    pass
```

**Impact:** Prevents abuse, protects your API

---

### 3. 🆓 Load Balancer (Nginx) ⭐⭐ 2 hours
**Library:** Nginx (FREE & Open Source)

```nginx
# /etc/nginx/conf.d/ai-codereviewer.conf
upstream flask_app {
    least_conn;
    server 127.0.0.1:5000;
    server 127.0.0.1:5001;
    server 127.0.0.1:5002;
}

server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://flask_app;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

**Impact:** Handle more traffic, high availability

---

### 4. 🆓 Cloudflare CDN (Free Tier) ⭐ 1 hour
**Service:** Cloudflare (FREE tier - unlimited bandwidth)

1. Sign up at https://cloudflare.com
2. Add your domain
3. Update nameservers
4. Enable:
   - Auto Minify (CSS/JS)
   - Brotli compression
   - HTTP/2
   - Caching level: Standard

**Impact:** Global CDN, DDoS protection, SSL

---

## Security Enhancements (100% Free)

### 1. 🆓 Input Sanitization ⭐ 30 minutes
**Library:** `bleach` (FREE)

```bash
pip install bleach
```

```python
# backend/utils/sanitization.py
import bleach
import re

def sanitize_code_input(code: str) -> str:
    """Sanitize code input to prevent attacks"""
    if len(code) > 100000:  # 100KB max
        raise ValueError("Code size exceeds limit")

    # Remove null bytes
    code = code.replace('\x00', '')

    return code

def sanitize_filename(filename: str) -> str:
    """Clean filename to prevent path traversal"""
    filename = filename.replace('/', '').replace('\\', '')
    filename = re.sub(r'[^\w\s.-]', '', filename)
    return filename
```

---

### 2. 🆓 Request Validation ⭐⭐ 1 hour
**Library:** `marshmallow` (FREE)

```bash
pip install marshmallow
```

```python
# backend/schemas/analysis.py
from marshmallow import Schema, fields, validate, ValidationError

class AnalysisRequestSchema(Schema):
    code = fields.Str(
        required=True,
        validate=validate.Length(min=1, max=100000)
    )
    language = fields.Str(
        required=True,
        validate=validate.OneOf(['python', 'javascript', 'java', 'go'])
    )
    options = fields.Dict()

# Usage in routes
@app.route('/api/analyze', methods=['POST'])
def analyze():
    try:
        data = AnalysisRequestSchema().load(request.json)
    except ValidationError as err:
        return jsonify({'errors': err.messages}), 400
```

---

### 3. 🆓 Security Headers ⭐ 15 minutes
**Library:** `flask-talisman` (FREE)

```bash
pip install flask-talisman
```

```python
# backend/app.py
from flask_talisman import Talisman

# Force HTTPS and add security headers
Talisman(app, force_https=False,  # Set True in production
         frame_options='DENY',
         x_content_type_options='nosniff',
         x_xss_protection='1; mode=block')
```

---

### 4. 🆓 Audit Logging ⭐⭐ 2 hours
**Library:** Custom code (FREE)

```python
# backend/utils/audit.py
from datetime import datetime
from flask import request

class AuditLogger:
    @staticmethod
    def log_action(user_id, action, details):
        log_entry = {
            'timestamp': datetime.utcnow(),
            'user_id': user_id,
            'action': action,
            'details': details,
            'ip_address': request.remote_addr,
            'user_agent': request.headers.get('User-Agent'),
            'method': request.method,
            'endpoint': request.path
        }
        # Save to MongoDB
        db.audit_logs.insert_one(log_entry)

# Usage
@app.route('/api/analyze', methods=['POST'])
@jwt_required()
def analyze():
    AuditLogger.log_action(
        current_user_id,
        'code_analysis',
        {'language': request.json.get('language')}
    )
```

---

### 5. 🆓 Environment Variables (Already Partially Done)
**Library:** `python-dotenv` (FREE)

```bash
# .env file - Add these if missing
JWT_SECRET_KEY=change-this-to-random-string
MONGODB_URI=mongodb://localhost:27017/aicodereviewer
REDIS_URL=redis://localhost:6379/0
```

---

### 6. 🆓 CORS Configuration (Already Done ✅)
**Library:** `flask-cors` (FREE)
- **Status:** Already implemented in app.py:15

---

## Frontend Performance (100% Free)

### 1. 🆓 Virtual Scrolling ⭐⭐ 2 hours
**Library:** `react-window` (FREE)

```bash
npm install react-window
```

```javascript
// frontend/components/VirtualReviewList.js
import { FixedSizeList } from 'react-window';

const Row = ({ index, style }) => (
  <div style={style}>
    <ReviewCard review={reviews[index]} />
  </div>
);

export const VirtualReviewList = ({ reviews }) => (
  <FixedSizeList
    height={600}
    itemCount={reviews.length}
    itemSize={120}
    width="100%"
  >
    {Row}
  </FixedSizeList>
);
```

**Impact:** Handle 10,000+ items smoothly

---

### 2. 🆓 Debounce Search Input ⭐ 15 minutes
**Library:** `lodash` (FREE)

```bash
npm install lodash
```

```javascript
import { debounce } from 'lodash';

const SearchInput = () => {
  const [query, setQuery] = useState('');

  // Debounce search API calls
  const debouncedSearch = debounce((q) => {
    searchAPI(q);
  }, 300);

  const handleChange = (e) => {
    const value = e.target.value;
    setQuery(value);
    debouncedSearch(value);
  };

  return <input value={query} onChange={handleChange} />;
};
```

---

### 3. 🆓 Image Optimization ⭐ 30 minutes
**Service:** Convert to WebP (FREE)

```bash
# Convert images to WebP format
cwebp image.png -o image.webp
```

```html
<!-- Use WebP with fallback -->
<picture>
  <source srcset="/image.webp" type="image/webp">
  <source srcset="/image.jpg" type="image/jpeg">
  <img src="/image.jpg" alt="Description">
</picture>
```

---

### 4. 🆓 Code Splitting (Already in React)
**Library:** Built-in React (FREE)

```javascript
// frontend/src/App.js
import { lazy, Suspense } from 'react';

const Dashboard = lazy(() => import('./components/Dashboard'));
const Analytics = lazy(() => import('./components/Analytics'));
const Settings = lazy(() => import('./components/Settings'));

function App() {
  return (
    <Suspense fallback={<div>Loading...</div>}>
      <Routes>
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/analytics" element={<Analytics />} />
        <Route path="/settings" element={<Settings />} />
      </Routes>
    </Suspense>
  );
}
```

---

### 5. 🆓 Dark/Light Theme (Already Done ✅)
**Library:** Custom (FREE)
- **Status:** Already implemented in ThemeContext.js

---

## Backend Performance (100% Free)

### 1. 🆓 Free AI Tools for Code Analysis ⭐⭐ 3 hours
**Libraries:** All FREE

```bash
# Install free code analysis tools
pip install bandit pylint radon mypy ast
```

```python
# backend/analyzers/free_analyzers.py
import bandit
from pylint.lint import Run
import radon.complexity as radon_cc

class FreeCodeAnalyzer:
    """Use free tools for code analysis"""

    def analyze_security(self, code):
        """Use Bandit for security issues"""
        results = bandit.manager.BanditManager(
            bandit.config.BanditConfig(),
            '/path/to/code'
        )
        return results

    def analyze_quality(self, code):
        """Use Pylint for code quality"""
        results = Run(['--output-format=json', 'code.py'])
        return results

    def analyze_complexity(self, code):
        """Use Radon for complexity"""
        results = radon_cc.cc_visit(code)
        return results
```

**Free Tools Available:**
| Tool | Purpose | Quality |
|------|---------|---------|
| `ast` (built-in) | Syntax analysis | High |
| `bandit` | Security scanning | High |
| `pylint` | Code quality | Medium |
| `radon` | Complexity | Medium |
| `mypy` | Type checking | High |

---

### 2. 🆓 Connection Pooling (Built-in Flask)
**Library:** Built-in (FREE)

Flask-SQLAlchemy (if using) or PyMongo already handles connection pooling:

```python
# MongoDB connection pooling (built-in)
from pymongo import MongoClient

client = MongoClient(
    MONGODB_URI,
    maxPoolSize=50,  # Max connections
    minPoolSize=10,  # Min connections
    connectTimeoutMS=10000
)
```

---

### 3. 🆓 Response Pagination ⭐⭐ 1 hour
**Library:** Custom (FREE)

```python
# backend/utils/pagination.py
def paginate(query, page=1, per_page=20):
    skip = (page - 1) * per_page
    total = query.count()
    items = query.skip(skip).limit(per_page)

    return {
        'items': list(items),
        'total': total,
        'page': page,
        'per_page': per_page,
        'pages': (total + per_page - 1) // per_page
    }

# Usage
@app.route('/api/reviews')
def get_reviews():
    reviews = db.code_reviews.find({'user_id': user_id})
    return jsonify(paginate(reviews, page=2, per_page=10))
```

---

### 4. 🆓 Health Check Endpoint (Already Done ✅)
**Status:** Already implemented in app.py:102

---

## 🤖 AI Code Generator (100% Free)

### 1. 🆓 AI Code Generator with Groq ⭐⭐⭐ 3 hours
**Library:** Groq API (FREE - unlimited usage!)

**What It Does:**
- Users enter their Groq API key (free from console.groq.com)
- Display available Groq AI models (all FREE)
- Generate code from user prompts
- Review, edit, and regenerate code
- Push generated code directly to GitHub

**Architecture:**
```
User Prompt → Groq API → Generated Code → User Review → GitHub Push
```

**Available Groq Models (All FREE):**
| Model | Context | Speed | Quality | Best For |
|-------|---------|-------|---------|----------|
| `llama-3.3-70b-versatile` | 128K | Fast | Very High | General coding |
| `llama-3.1-70b-versatile` | 128K | Fast | Very High | Complex code |
| `llama-3.1-8b-instant` | 128K | Very Fast | Good | Quick snippets |
| `mixtral-8x7b-32768` | 32K | Fast | High | Multi-file code |
| `gemma2-9b-it` | 8K | Very Fast | Good | Simple code |

**Features:**
- ✅ Multiple AI models (all free)
- ✅ Support for 8+ programming languages
- ✅ Code generation from natural language
- ✅ Code review and editing before push
- ✅ Direct GitHub integration
- ✅ Generation history
- ✅ Token usage tracking
- ✅ Branch selection for commits

**Backend Implementation:**
```python
# backend/routes/ai_generator.py
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
import requests
from datetime import datetime

ai_generator_bp = Blueprint('ai_generator', __name__)
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

@ai_generator_bp.route('/models', methods=['GET'])
@jwt_required()
def get_available_models():
    """Get list of available Groq models"""
    models = [
        {
            'id': 'llama-3.3-70b-versatile',
            'name': 'Llama 3.3 70B Versatile',
            'description': 'Best overall model for coding',
            'context_length': 131072,
            'speed': 'Fast',
            'quality': 'Very High'
        },
        {
            'id': 'llama-3.1-70b-versatile',
            'name': 'Llama 3.1 70B Versatile',
            'description': 'High quality for complex code',
            'context_length': 131072,
            'speed': 'Fast',
            'quality': 'Very High'
        },
        {
            'id': 'llama-3.1-8b-instant',
            'name': 'Llama 3.1 8B Instant',
            'description': 'Ultra-fast for simple code',
            'context_length': 131072,
            'speed': 'Very Fast',
            'quality': 'Good'
        },
        {
            'id': 'mixtral-8x7b-32768',
            'name': 'Mixtral 8x7b',
            'description': 'Great for multi-file code generation',
            'context_length': 32768,
            'speed': 'Fast',
            'quality': 'High'
        },
        {
            'id': 'gemma2-9b-it',
            'name': 'Gemma 2 9B',
            'description': 'Fast and efficient',
            'context_length': 8192,
            'speed': 'Very Fast',
            'quality': 'Good'
        }
    ]
    return jsonify({'models': models})

@ai_generator_bp.route('/generate', methods=['POST'])
@jwt_required()
def generate_code():
    """Generate code using Groq API"""
    data = request.get_json()

    user_id = get_jwt_identity()
    groq_api_key = data.get('groq_api_key')
    model = data.get('model', 'llama-3.3-70b-versatile')
    prompt = data.get('prompt')
    language = data.get('language', 'python')
    context = data.get('context', '')

    # Build system prompt
    system_prompt = f"""You are an expert code generator. Generate clean, well-documented code based on the user's requirements.

Rules:
- Generate ONLY the code, no explanations unless asked
- Include proper comments
- Follow best practices for {language}
- Make code production-ready
- Use proper error handling
- Include type hints if applicable"""

    try:
        headers = {
            'Authorization': f'Bearer {groq_api_key}',
            'Content-Type': 'application/json'
        }

        payload = {
            'model': model,
            'messages': [
                {'role': 'system', 'content': system_prompt},
                {'role': 'user', 'content': f"Language: {language}\n\nTask: {prompt}\n\n{context}"}
            ],
            'temperature': 0.3,
            'max_tokens': 4096
        }

        response = requests.post(GROQ_API_URL, headers=headers, json=payload, timeout=30)
        response.raise_for_status()

        result = response.json()
        generated_code = result['choices'][0]['message']['content']

        # Extract code from markdown blocks
        if '```' in generated_code:
            lines = generated_code.split('\n')
            code_started = False
            code_lines = []
            for line in lines:
                if line.strip().startswith('```'):
                    if not code_started:
                        code_started = True
                        continue
                    else:
                        break
                if code_started:
                    code_lines.append(line)
            generated_code = '\n'.join(code_lines)

        # Save to database
        from mongodb_models import db
        db.ai_generations.insert_one({
            'user_id': user_id,
            'model': model,
            'prompt': prompt,
            'language': language,
            'generated_code': generated_code,
            'created_at': datetime.utcnow()
        })

        return jsonify({
            'code': generated_code,
            'model': model,
            'tokens_used': result.get('usage', {}).get('total_tokens', 0)
        })

    except Exception as e:
        return jsonify({'error': f'Error generating code: {str(e)}'}), 500

@ai_generator_bp.route('/push-to-github', methods=['POST'])
@jwt_required()
def push_to_github():
    """Push generated code to GitHub repository"""
    data = request.get_json()

    user_id = get_jwt_identity()
    code = data.get('code')
    repo_name = data.get('repo_name')
    file_path = data.get('file_path')
    commit_message = data.get('commit_message', 'Add generated code from AI Code Reviewer')
    branch = data.get('branch', 'main')

    # Get user's GitHub token
    from utils.mongodb_utils import get_github_integrations_collection
    from bson import ObjectId

    github_integration = get_github_integrations_collection().find_one({
        'user_id': ObjectId(user_id)
    })

    if not github_integration:
        return jsonify({'error': 'GitHub not connected. Please connect your account first.'}), 400

    github_token = github_integration.get('access_token')

    try:
        headers = {
            'Authorization': f'token {github_token}',
            'Accept': 'application/vnd.github.v3+json'
        }

        # Check if file exists
        get_url = f'https://api.github.com/repos/{repo_name}/contents/{file_path}'
        get_response = requests.get(get_url, headers=headers)

        if get_response.status_code == 200:
            # File exists
            file_data = get_response.json()
            sha = file_data['sha']
        else:
            sha = None

        # Prepare payload
        payload = {
            'message': commit_message,
            'content': code,
            'branch': branch
        }

        if sha:
            payload['sha'] = sha

        # Create or update file
        response = requests.put(get_url, headers=headers, json=payload)
        response.raise_for_status()

        result = response.json()

        # Log the push
        db.ai_github_pushes.insert_one({
            'user_id': user_id,
            'repo_name': repo_name,
            'file_path': file_path,
            'branch': branch,
            'commit_sha': result.get('commit', {}).get('sha'),
            'created_at': datetime.utcnow()
        })

        return jsonify({
            'message': 'Code pushed to GitHub successfully',
            'commit_url': result.get('commit', {}).get('html_url'),
            'file_url': result.get('content', {}).get('html_url')
        })

    except Exception as e:
        return jsonify({'error': f'Error pushing to GitHub: {str(e)}'}), 500

@ai_generator_bp.route('/history', methods=['GET'])
@jwt_required()
def get_generation_history():
    """Get user's code generation history"""
    user_id = get_jwt_identity()

    from bson import ObjectId
    from mongodb_models import db

    generations = db.ai_generations.find({
        'user_id': ObjectId(user_id)
    }).sort('created_at', -1).limit(20)

    return jsonify({
        'generations': [{
            'id': str(gen['_id']),
            'model': gen['model'],
            'prompt': gen['prompt'],
            'language': gen['language'],
            'created_at': gen['created_at'].isoformat()
        } for gen in generations]
    })
```

**Register Blueprint:**
```python
# backend/app.py - Add to imports
from routes.ai_generator import ai_generator_bp

# Register blueprint
app.register_blueprint(ai_generator_bp, url_prefix='/api/ai-generator')
```

**Frontend Implementation:**
```javascript
// frontend/src/components/AICodeGenerator.js
import React, { useState, useEffect } from 'react';
import { Container, Card, Button, Form, Badge, Alert, Tabs, Tab, Row, Col } from 'react-bootstrap';
import { FaRobot, FaGithub, FaMagic, FaHistory, FaCheck, FaCopy } from 'react-icons/fa';
import { useNotifications } from './NotificationSystem';
import Layout from './Layout';

const AICodeGenerator = () => {
  const { addNotification } = useNotifications();

  // Configuration
  const [groqApiKey, setGroqApiKey] = useState('');
  const [models, setModels] = useState([]);
  const [selectedModel, setSelectedModel] = useState('llama-3.3-70b-versatile');

  // Generation
  const [prompt, setPrompt] = useState('');
  const [language, setLanguage] = useState('python');
  const [context, setContext] = useState('');
  const [generatedCode, setGeneratedCode] = useState('');
  const [isGenerating, setIsGenerating] = useState(false);
  const [tokensUsed, setTokensUsed] = useState(0);

  // GitHub
  const [repos, setRepos] = useState([]);
  const [selectedRepo, setSelectedRepo] = useState('');
  const [filePath, setFilePath] = useState('ai_generated_code.py');
  const [branch, setBranch] = useState('main');
  const [commitMessage, setCommitMessage] = useState('Add AI generated code');
  const [isPushing, setIsPushing] = useState(false);
  const [pushResult, setPushResult] = useState(null);

  // Fetch data on mount
  useEffect(() => {
    fetchModels();
    fetchRepos();
  }, []);

  const fetchModels = async () => {
    const token = localStorage.getItem('access_token');
    try {
      const res = await fetch('/api/ai-generator/models', {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      const data = await res.json();
      setModels(data.models);
    } catch (error) {
      addNotification('Failed to fetch models', 'danger');
    }
  };

  const fetchRepos = async () => {
    const token = localStorage.getItem('access_token');
    try {
      const res = await fetch('/api/github/repositories', {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      const data = await res.json();
      setRepos(data.repositories || []);
    } catch (error) {
      console.error('Failed to fetch repos');
    }
  };

  const handleGenerate = async () => {
    if (!groqApiKey || !prompt) {
      addNotification('Please enter API key and prompt', 'danger');
      return;
    }

    setIsGenerating(true);
    const token = localStorage.getItem('access_token');

    try {
      const res = await fetch('/api/ai-generator/generate', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({
          groq_api_key: groqApiKey,
          model: selectedModel,
          prompt,
          language,
          context
        })
      });

      const data = await res.json();
      if (res.ok) {
        setGeneratedCode(data.code);
        setTokensUsed(data.tokens_used);
        addNotification('Code generated successfully!', 'success');
      } else {
        addNotification(data.error, 'danger');
      }
    } catch (error) {
      addNotification('Failed to generate code', 'danger');
    } finally {
      setIsGenerating(false);
    }
  };

  const handlePushToGithub = async () => {
    if (!generatedCode || !selectedRepo) {
      addNotification('Please generate code and select repository', 'danger');
      return;
    }

    setIsPushing(true);
    const token = localStorage.getItem('access_token');

    try {
      const res = await fetch('/api/ai-generator/push-to-github', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({
          code: generatedCode,
          repo_name: selectedRepo,
          file_path: filePath,
          commit_message: commitMessage,
          branch
        })
      });

      const data = await res.json();
      if (res.ok) {
        setPushResult(data);
        addNotification('Code pushed to GitHub!', 'success');
      } else {
        addNotification(data.error, 'danger');
      }
    } catch (error) {
      addNotification('Failed to push to GitHub', 'danger');
    } finally {
      setIsPushing(false);
    }
  };

  const copyToClipboard = () => {
    navigator.clipboard.writeText(generatedCode);
    addNotification('Code copied!', 'success');
  };

  return (
    <Layout>
      <Container fluid>
        <div className="mb-4">
          <h2><FaMagic className="me-2" />AI Code Generator</h2>
          <p className="text-muted">Generate code with AI and push directly to GitHub</p>
        </div>

        <Row>
          <Col lg={4}>
            <Card className="mb-3">
              <Card.Header><h5>Configuration</h5></Card.Header>
              <Card.Body>
                <Form.Group className="mb-3">
                  <Form.Label>Groq API Key</Form.Label>
                  <Form.Control
                    type="password"
                    placeholder="gsk_..."
                    value={groqApiKey}
                    onChange={(e) => setGroqApiKey(e.target.value)}
                  />
                  <Form.Text>
                    Get free key from <a href="https://console.groq.com" target="_blank">console.groq.com</a>
                  </Form.Text>
                </Form.Group>

                <Form.Group className="mb-3">
                  <Form.Label>Model</Form.Label>
                  <Form.Select value={selectedModel} onChange={(e) => setSelectedModel(e.target.value)}>
                    {models.map(m => (
                      <option key={m.id} value={m.id}>{m.name}</option>
                    ))}
                  </Form.Select>
                </Form.Group>

                <Form.Group className="mb-3">
                  <Form.Label>Language</Form.Label>
                  <Form.Select value={language} onChange={(e) => setLanguage(e.target.value)}>
                    <option value="python">Python</option>
                    <option value="javascript">JavaScript</option>
                    <option value="typescript">TypeScript</option>
                    <option value="java">Java</option>
                    <option value="go">Go</option>
                  </Form.Select>
                </Form.Group>
              </Card.Body>
            </Card>
          </Col>

          <Col lg={8}>
            <Card className="mb-3">
              <Card.Header><h5>Generate Code</h5></Card.Header>
              <Card.Body>
                <Form.Group className="mb-3">
                  <Form.Label>What code do you need?</Form.Label>
                  <Form.Control
                    as="textarea"
                    rows={3}
                    placeholder="e.g., Create a REST API for user management..."
                    value={prompt}
                    onChange={(e) => setPrompt(e.target.value)}
                  />
                </Form.Group>

                <Form.Group className="mb-3">
                  <Form.Label>Additional Context (Optional)</Form.Label>
                  <Form.Control
                    as="textarea"
                    rows={2}
                    placeholder="Additional requirements..."
                    value={context}
                    onChange={(e) => setContext(e.target.value)}
                  />
                </Form.Group>

                <Button variant="primary" onClick={handleGenerate} disabled={isGenerating} className="w-100">
                  {isGenerating ? 'Generating...' : <><FaMagic className="me-2" />Generate Code</>}
                </Button>
              </Card.Body>
            </Card>

            {generatedCode && (
              <Card className="mb-3">
                <Card.Header className="d-flex justify-content-between">
                  <h5>Generated Code</h5>
                  <Badge bg="info">{tokensUsed} tokens</Badge>
                </Card.Header>
                <Card.Body>
                  <pre style={{ background: 'var(--surface-light)', padding: '1rem', borderRadius: '8px', maxHeight: '400px', overflow: 'auto' }}>
                    <code>{generatedCode}</code>
                  </pre>
                  <Button variant="outline-secondary" onClick={copyToClipboard} className="mt-2">
                    <FaCopy className="me-1" />Copy Code
                  </Button>
                </Card.Body>
              </Card>
            )}

            {generatedCode && (
              <Card>
                <Card.Header><h5><FaGithub className="me-2" />Push to GitHub</h5></Card.Header>
                <Card.Body>
                  <Form.Group className="mb-3">
                    <Form.Label>Repository</Form.Label>
                    <Form.Select value={selectedRepo} onChange={(e) => setSelectedRepo(e.target.value)}>
                      <option value="">Choose...</option>
                      {repos.map(r => <option key={r.id} value={r.full_name}>{r.full_name}</option>)}
                    </Form.Select>
                  </Form.Group>

                  <Row className="mb-3">
                    <Col>
                      <Form.Label>File Path</Form.Label>
                      <Form.Control value={filePath} onChange={(e) => setFilePath(e.target.value)} />
                    </Col>
                    <Col>
                      <Form.Label>Branch</Form.Label>
                      <Form.Control value={branch} onChange={(e) => setBranch(e.target.value)} />
                    </Col>
                  </Row>

                  <Form.Group className="mb-3">
                    <Form.Label>Commit Message</Form.Label>
                    <Form.Control value={commitMessage} onChange={(e) => setCommitMessage(e.target.value)} />
                  </Form.Group>

                  <Button variant="success" onClick={handlePushToGithub} disabled={isPushing || !selectedRepo} className="w-100">
                    {isPushing ? 'Pushing...' : <><FaGithub className="me-2" />Push to GitHub</>}
                  </Button>

                  {pushResult && (
                    <Alert variant="success" className="mt-3">
                      <strong>Success!</strong> <a href={pushResult.commit_url} target="_blank">View Commit →</a>
                    </Alert>
                  )}
                </Card.Body>
              </Card>
            )}
          </Col>
        </Row>
      </Container>
    </Layout>
  );
};

export default AICodeGenerator;
```

**Add Route:**
```javascript
// frontend/src/App.js
import AICodeGenerator from './components/AICodeGenerator';

// Add inside Routes
<Route path="/ai-generator" element={
  <ProtectedRoute><AICodeGenerator /></ProtectedRoute>
} />
```

**Add to Sidebar:**
```javascript
// frontend/src/components/Sidebar.js - Add menu item
<button onClick={() => handleNavClick('/ai-generator')} type="button">
  <div className="paas-nav-icon"><FaMagic /></div>
  {!isCollapsed && <span>AI Generator</span>}
</button>
```

**Impact:**
- 🆓 Completely FREE (Groq API is unlimited and free)
- ⭐⭐⭐ High-value feature for users
- Combines AI + GitHub for complete workflow
- Saves development time

**Files to Create:**
- `backend/routes/ai_generator.py` (new)
- `frontend/src/components/AICodeGenerator.js` (new)

**Files to Modify:**
- `backend/app.py` (register blueprint)
- `frontend/src/App.js` (add route)
- `frontend/src/components/Sidebar.js` (add menu item)

---

## User Experience (100% Free)

### 1. 🆓 Keyboard Shortcuts ⭐ 1 hour
**Library:** Custom (FREE)

```javascript
// frontend/hooks/useKeyboard.js
import { useEffect } from 'react';

export const useKeyboard = (shortcuts) => {
  useEffect(() => {
    const handleKeyDown = (e) => {
      const key = e.key.toLowerCase();
      const modifiers = {
        ctrl: e.ctrlKey,
        shift: e.shiftKey,
        meta: e.metaKey
      };

      for (const [combo, action] of Object.entries(shortcuts)) {
        const [keyName, ...mods] = combo.split('+');
        if (key === keyName && mods.every(m => modifiers[m])) {
          e.preventDefault();
          action();
        }
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [shortcuts]);
};

// Usage
useKeyboard({
  'ctrl+enter': () => submitAnalysis(),
  'ctrl+s': () => saveDraft(),
  'escape': () => closeModal(),
  'ctrl+/': () => toggleSidebar()
});
```

---

### 2. 🆓 Export to PDF ⭐⭐ 2 hours
**Library:** `reportlab` (FREE)

```bash
pip install reportlab
```

```python
# backend/routes/reports.py
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
import io

@app.route('/api/analysis/<analysis_id>/export/pdf')
@jwt_required()
def export_pdf(analysis_id):
    analysis = db.code_reviews.find_one({'_id': ObjectId(analysis_id)})

    # Create PDF in memory
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()

    # Build PDF content
    story = []
    story.append(Paragraph("Code Analysis Report", styles['Title']))
    story.append(Paragraph(f"Date: {analysis['created_at']}", styles['Normal']))
    story.append(Spacer(1, 12))

    for issue in analysis.get('issues', []):
        story.append(Paragraph(f"• {issue['title']}", styles['Normal']))

    doc.build(story)

    buffer.seek(0)
    return send_file(
        buffer,
        as_attachment=True,
        download_name=f'report_{analysis_id}.pdf',
        mimetype='application/pdf'
    )
```

---

### 3. 🆓 Notifications (Already Done ✅)
**Status:** Already implemented in Header.js

---

### 4. 🆓 PaaS Theme (Already Done ✅)
**Status:** Already implemented with 650+ lines of CSS

---

## DevOps Tools (Free Tier Available)

### 1. 🆓 CI/CD with GitHub Actions ⭐⭐ 2 hours
**Service:** GitHub Actions (2000 minutes/month FREE)

```yaml
# .github/workflows/ci.yml
name: CI

on:
  push:
    branches: [main, dev]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest

    steps:
      - uses: actions/checkout@v3

      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.10'

      - name: Install dependencies
        run: |
          pip install -r backend/requirements.txt
          pip install pytest pytest-cov flake8

      - name: Lint with flake8
        run: flake8 backend/ --count --show-source --statistics

      - name: Run tests
        run: pytest backend/ --cov=backend --cov-report=xml

      - name: Upload coverage
        uses: codecov/codecov-action@v3
```

---

### 2. 🆓 Error Tracking with Sentry ⭐ 1 hour
**Service:** Sentry (5,000 errors/month FREE)

```bash
pip install sentry-sdk
```

```python
# backend/monitoring.py
import sentry_sdk
from sentry_sdk.integrations.flask import FlaskIntegration

sentry_sdk.init(
    dsn="your-sentry-dsn",
    integrations=[FlaskIntegration()],
    traces_sample_rate=0.1,
    environment="production" if os.getenv('VERCEL_ENV') else 'development'
)
```

**Sign up:** https://sentry.io/pricing/ (Free tier)

---

### 3. 🆓 Docker Setup ⭐⭐ 2 hours
**Library:** Docker (FREE)

```dockerfile
# Dockerfile
FROM python:3.10-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

EXPOSE 5000
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "4", "wsgi:app"]
```

```yaml
# docker-compose.yml
version: '3.8'

services:
  backend:
    build: ./backend
    ports:
      - "5000:5000"
    environment:
      - MONGODB_URI=mongodb://mongodb:27017/aicodereviewer
    depends_on:
      - mongodb
      - redis

  frontend:
    build: ./frontend
    ports:
      - "3000:3000"

  mongodb:
    image: mongo:6
    ports:
      - "27017:27017"
    volumes:
      - mongodb_data:/data/db

  redis:
    image: redis:7
    ports:
      - "6379:6379"

volumes:
  mongodb_data:
```

---

### 4. 🆓 Health Monitoring ⭐ 30 minutes
**Library:** Custom (FREE)

```python
# backend/health.py
@app.route('/health')
def health_check():
    checks = {
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'services': {
            'mongodb': check_mongodb(),
            'redis': check_redis()
        }
    }

    all_healthy = all(checks['services'].values())
    status_code = 200 if all_healthy else 503

    return jsonify(checks), status_code

def check_mongodb():
    try:
        db.client.admin.command('ping')
        return True
    except:
        return False

def check_redis():
    try:
        redis_client.ping()
        return True
    except:
        return False
```

---

### 5. 🆓 Automated Backups ⭐ 1 hour
**Library:** Custom (FREE)

```python
# backend/utils/backup.py
from datetime import datetime
import os

def backup_mongodb():
    """Backup MongoDB to local file"""
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_dir = 'backups'
    os.makedirs(backup_dir, exist_ok=True)

    backup_file = f'{backup_dir}/mongodb_backup_{timestamp}.gz'

    # Run mongodump
    os.system(f'mongodump --uri="{MONGODB_URI}" --archive={backup_file} --gzip')

    print(f'✅ Backup saved to {backup_file}')
    return backup_file

# Add to cron for daily backups
# 0 2 * * * /usr/bin/python3 /app/backup_mongodb.py
```

---

# 💰 Paid Services (Optional)

> These services cost money but have **free tiers** available

## Paid Services with Free Tiers

| Service | Free Tier Limit | Paid Starts At | When You Need It |
|---------|-----------------|----------------|------------------|
| **Redis Cloud** | 30MB | $7/month | Need production caching |
| **MongoDB Atlas** | 512MB | $9/month | Need cloud database |
| **Render Hosting** | 750 hours/month | $7/month | Deploy to production |
| **Railway Hosting** | $5 credit one-time | $5/month | Alternative to Render |
| **Sentry** | 5,000 errors/month | $26/month | High-traffic app |
| **Datadog** | 5 hosts, 1 day retention | $15/host/month | Enterprise monitoring |
| **AWS Lambda** | 1M requests/month | Pay-per-use | Serverless functions |
| **Vercel** | Unlimited bandwidth | $20/month | Frontend hosting |

---

# ✅ Already Implemented

> Features you already have (no work needed!)

| Feature | Status | Location |
|---------|--------|----------|
| ✅ Dark/Light Theme | **Implemented** | `ThemeContext.js` |
| ✅ PaaS Design System | **Implemented** | `paas-theme.css` (650+ lines) |
| ✅ GitHub Integration | **Partial** | `routes/github.py` |
| ✅ Teams/Collaboration | **Implemented** | `routes/teams.py` |
| ✅ Custom Rules UI | **Implemented** | `CustomReviewRules.js` |
| ✅ Analytics Dashboard | **Implemented** | `Analytics.js` |
| ✅ Notifications | **Implemented** | `routes/notifications.py` + `Header.js` |
| ✅ JWT Auth | **Implemented** | `app.py` + `AuthContext.js` |
| ✅ Health Check | **Implemented** | `app.py:102` |

**Total: 9 major features already complete!**

---

# Implementation Priority

## Phase 1: Easiest Free Wins (1-2 days) 🆓

```bash
# Install all FREE libraries at once
pip install flask-compress flask-limiter bleach marshmallow flask-talisman bandit pylint radon
npm install react-window lodash
```

**Tasks:**
- [ ] Add flask-compress (5 min)
- [ ] Add cache headers (10 min)
- [ ] Create database indexes (20 min)
- [ ] Add query optimization (10 min)
- [ ] Implement rate limiting (1 hour)
- [ ] Add input sanitization (30 min)
- [ ] Add request validation (1 hour)

**Impact:** 50% performance improvement, better security

---

## Phase 2: Real-time Features (3-5 days) 🆓

**Tasks:**
- [ ] Implement WebSocket (2 hours)
- [ ] Add progress indicators (2 hours)
- [ ] Create keyboard shortcuts (1 hour)
- [ ] Add debounce search (15 min)
- [ ] Export to PDF (2 hours)

**Impact:** Much better UX, no page refreshes

---

## Phase 3: DevOps Setup (2-3 days) 🆓

**Tasks:**
- [ ] Set up GitHub Actions CI (1 hour)
- [ ] Add Docker setup (2 hours)
- [ ] Configure Sentry (1 hour)
- [ ] Set up automated backups (1 hour)

**Impact:** Professional deployment, error tracking

---

## Phase 4: Advanced Features (1-2 weeks) 💰🆓

**Tasks:**
- [ ] Add free AI tools (bandit, pylint) (3 hours)
- [ ] Implement virtual scrolling (2 hours)
- [ ] Add pagination (1 hour)
- [ ] Set up Redis caching (if needed) (2 hours)
- [ ] Configure Cloudflare CDN (1 hour)

**Impact:** Scalability, handle more users

---

# Cost Summary

## 💰 Total Cost to Implement Everything

| Phase | Free Items | Paid Items | Total Cost |
|-------|-----------|------------|------------|
| **Phase 1** | 7 items | $0 | **$0** |
| **Phase 2** | 5 items | $0 | **$0** |
| **Phase 3** | 4 items | $0 | **$0** |
| **Phase 4** | 4 items | Optional | **$0 - $50/month** |

**You can implement 83% of improvements for $0!**

---

# Quick Start Commands

## Install All FREE Libraries

```bash
# Backend - FREE libraries only
pip install \
  flask-compress \
  flask-limiter \
  bleach \
  marshmallow \
  flask-talisman \
  bandit \
  pylint \
  radon \
  mypy

# Frontend - FREE libraries only
npm install --save \
  react-window \
  lodash.debounce
```

## Sign Up for FREE Services

```bash
# All have free tiers
1. Sentry:    https://sentry.io/signup/       (5,000 errors/month free)
2. Cloudflare: https://dash.cloudflare.com/  (unlimited bandwidth free)
3. GitHub:    Already using Actions           (2,000 min/month free)
```

---

# 🎯 Recommended Starting Point

**Start with these 5 items (under 2 hours, $0 cost):**

1. **flask-compress** - 5 min, instant 60% smaller responses
2. **Cache headers** - 10 min, faster repeat visits
3. **Database indexes** - 20 min, 10-100x faster queries
4. **Rate limiting** - 1 hour, protect your API
5. **Input sanitization** - 30 min, better security

```bash
# One command to install all 5
pip install flask-compress flask-limiter bleach
```

**Total Time:** 2 hours
**Total Cost:** $0
**Impact:** 50% performance + security boost

---

# 🔗 External Service Integrations

> Connect your AI Code Reviewer with popular third-party services to enhance functionality

## Top 5 FREE Integrations

### 1. 🆓 Slack - Team Notifications

**What is Slack?**
Slack is a team communication platform that provides real-time messaging, file sharing, and powerful integrations. It's used by millions of teams worldwide for collaboration.

**Why Integrate?**
- Real-time notifications when code reviews complete
- Channel-specific alerts for different projects
- Direct messaging to team members
- Interactive buttons for quick actions
- Automated reports and summaries

**Features:**
- Incoming webhooks for real-time updates
- Slash commands for quick actions
- Rich message formatting (code blocks, buttons)
- Channel and direct message support
- Thread discussions for review comments
- File and snippet sharing

**Free Tier:**
- Unlimited message history
- Up to 10 app integrations
- 1:1 video calls (Huddles)
- 90-day message search

**Implementation Overview:**
Create backend endpoints to handle Slack webhooks and send notifications. The integration will:
- Receive events from Slack
- Post formatted messages with code review results
- Include interactive buttons for quick actions
- Support channel-specific notifications

**Setup Steps:**
1. Go to https://api.slack.com/apps
2. Click "Create New App"
3. Enable "Incoming Webhooks"
4. Activate webhooks and copy webhook URL
5. Add webhook URL to environment variables
6. Enable permissions: `chat:write`, `channels:read`, `groups:read`

**Time:** 5 minutes
**Difficulty:** ⭐ (Very Easy)

---

### 2. 🆓 Sentry - Error Tracking

**What is Sentry?**
Sentry is an error tracking and performance monitoring platform that helps developers identify, diagnose, and fix errors in real-time. It captures stack traces, user feedback, and deployment information.

**Why Integrate?**
- Automatic error capture and grouping
- Real-time alerts when errors spike
- Stack traces with context (user, browser, OS)
- Release tracking and deployment monitoring
- Performance metrics
- User crash reports with screenshots

**Features:**
- **Error Grouping:** Automatically groups similar errors
- **Stack Traces:** Full stack traces with source context
- **Breadcrumbs:** User actions leading to error
- **Release Tracking:** Track errors per deployment
- **Alerts:** Email, Slack, SMS notifications
- **Performance Monitoring:** Transaction and span tracking
- **User Feedback:** User-reported issues with context
- **Session Replay:** Video replay of user sessions

**Free Tier:**
- 5,000 errors/month
- 1 week retention
- 1 team member
- Unlimited projects
- Performance monitoring (basic)

**Implementation Overview:**
Initialize Sentry SDK in your Flask application to automatically capture errors. The integration will:
- Capture unhandled exceptions automatically
- Filter sensitive data (passwords, API keys)
- Add user context to errors
- Track releases and deployments
- Monitor performance metrics

**Setup Steps:**
1. Go to https://sentry.io/signup/
2. Create a new project named "AI Code Reviewer"
3. Get your DSN (Data Source Name)
4. Add DSN to environment variables
5. Install Sentry SDK for Python
6. Initialize Sentry in app.py with Flask integration
7. Add user context after JWT authentication

**Time:** 15 minutes
**Difficulty:** ⭐ (Very Easy)

---

### 3. 🆓 SendGrid - Email Notifications

**What is SendGrid?**
SendGrid (owned by Twilio) is a cloud-based email service that provides reliable transactional email delivery. It's designed for applications that need to send emails at scale.

**Why Integrate?**
- Send code review notifications via email
- Daily/weekly summary reports
- Alert notifications for critical issues
- User onboarding and welcome emails
- Password reset and account emails
- Email digest of review activity

**Features:**
- **Reliable Delivery:** 99.99% uptime SLA
- **Templates:** Email template management
- **Scheduling:** Schedule emails for later
- **Analytics:** Open rates, click tracking
- **Webhooks:** Real-time delivery events
- **Inbound Email:** Parse incoming emails
- **Attachments:** Send files via email
- **Multiple Recipients:** Batch email sending
- **Categories:** Organize emails by type

**Free Tier:**
- 100 emails/day (forever free)
- No expiration on free tier
- Up to 2,000 contacts
- API access
- Basic analytics

**Implementation Overview:**
Create email endpoints to send transactional emails via SendGrid API. The integration will:
- Send HTML and text-based email notifications
- Support email templates for consistency
- Handle daily/weekly digest emails
- Track delivery status via webhooks
- Support batch email sending

**Setup Steps:**
1. Go to https://sendgrid.com/
2. Sign up for free account
3. Navigate to Settings → API Keys
4. Create API Key with "Mail Send" permissions
5. Add API key and sender email to environment variables
6. Verify sender email (required for first use)
7. Install SendGrid Python SDK
8. Create email blueprint with notification endpoints

**Time:** 10 minutes
**Difficulty:** ⭐ (Very Easy)

---

### 4. 🆓 GitLab - Version Control Integration

**What is GitLab?**
GitLab is a complete DevOps platform that provides Git repository management, CI/CD, security scanning, and project management. It's used by over 100,000 organizations worldwide.

**Why Integrate?**
- Additional VCS option for users who prefer GitLab
- Built-in CI/CD pipelines
- Self-hosted option for on-premise deployments
- Security scanning (SAST, DAST, dependency scanning)
- Issue tracking integration
- Merge request approvals
- Container registry

**Features:**
- **Git Repositories:** Host Git code
- **CI/CD Pipelines:** Automated testing and deployment
- **Merge Requests:** Code review workflow
- **Issues & Wiki:** Project management
- **Container Registry:** Docker image hosting
- **Security Scanning:** SAST, DAST, dependency checks
- **Code Quality:** Code Climate, SonarQube integration
- **Time Tracking:** Track project time spent
- **Snippets:** Code sharing within team
- **File Locking:** Prevent merge conflicts

**Free Tier:**
- Unlimited private repositories
- 400 CI/CD minutes/month
- 5GB storage
- 500 minutes of shared runners
- Security scanning included

**Implementation Overview:**
Create GitLab integration endpoints similar to GitHub integration. The integration will:
- Connect GitLab accounts using Personal Access Tokens
- Fetch user's GitLab projects
- Import repositories for code review
- Handle GitLab webhook events (push, merge requests, pipelines)
- Support merge request code reviews

**Setup Steps:**
1. Go to https://gitlab.com/users/sign_up
2. Create account (free tier)
3. Generate Personal Access Token:
   - Go to Settings → Access Tokens
   - Name: "AI Code Reviewer"
   - Scopes: `api`, `read_repository`, `read_api`
4. Add GitLab blueprint to backend with connection endpoints
5. Create frontend component for GitLab integration
6. Store GitLab tokens in database (similar to GitHub integration)

**Time:** 30 minutes
**Difficulty:** ⭐⭐ (Easy)

---

### 5. 💰 Stripe - Payment & Subscription

**What is Stripe?**
Stripe is a payment processing platform that enables businesses to accept and process payments online. It provides APIs for subscriptions, one-time payments, invoicing, and financial reporting.

**Why Integrate?**
- Offer paid/subscription plans for your service
- Usage-based billing
- Invoice generation
- Payment method management
- Subscription management (upgrade/downgrade/cancel)
- Automated billing cycles
- Tax calculation

**Features:**
- **Payments:** Accept credit/debit cards worldwide
- **Subscriptions:** Recurring billing with trials
- **Invoices:** Automated invoice generation and sending
- **Payment Methods:** Save multiple payment methods
- **Subscriptions:** Manage plans, proration, trials
- **Checkout:** Hosted payment pages
- **Billing Portal:** Self-serve customer portal
- **Disputes:** Handle chargebacks and disputes
- **Radar:** Fraud detection and prevention
- **Connect:** Split payments with multiple recipients
- **Sigma:** Custom revenue recognition
- **Atlas:** Multi-party payment flows

**Pricing:**
- **Pay-as-you-go:** 2.9% + $0.30 per successful card charge
- **Subscription add-ons:** 0.25% for invoicing
- **Free:** No monthly fees, pay only for what you use
- **Trial:** 30-day trial on some premium features

**Implementation Overview:**
Create Stripe integration for subscription management. The integration will:
- Create checkout sessions for new subscriptions
- Handle Stripe webhook events (payment success, subscription updates)
- Manage subscription lifecycle (create, update, cancel)
- Track usage-based billing
- Provide customer portal for self-service
- Support multiple pricing tiers (Free, Pro, Enterprise)
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
import stripe
from datetime import datetime, timedelta
import os

stripe_bp = Blueprint('stripe', __name__)

# Initialize Stripe
stripe.api_key = os.getenv('STRIPE_SECRET_KEY')

# Pricing tiers (configure in Stripe Dashboard)
PRICING_PLANS = {
    'free': {
        'price_id': os.getenv('STRIPE_FREE_PRICE_ID'),
        'name': 'Free',
        'analyses_per_month': 10,
        'languages': 3,
        'team_members': 1,
        'github_integration': False,
        'api_access': False
    },
    'pro': {
        'price_id': os.getenv('STRIPE_PRO_PRICE_ID'),
        'name': 'Pro',
        'analyses_per_month': 500,
        'languages': 'all',
        'team_members': 5,
        'github_integration': True,
        'api_access': True
    },
    'enterprise': {
        'price_id': os.getenv('STRIPE_ENT_PRICE_ID'),
        'name': 'Enterprise',
        'analyses_per_month': -1,  # Unlimited
        'languages': 'all',
        'team_members': -1,  # Unlimited
        'github_integration': True,
        'api_access': True,
        'custom_rules': True,
        'priority_support': True
    }
}

@stripe_bp.route('/create-checkout-session', methods=['POST'])
@jwt_required()
def create_checkout_session():
    """Create Stripe checkout session for subscription"""
    current_user_id = get_jwt_identity()
    data = request.get_json()

    plan_id = data.get('plan_id', 'free')  # free, pro, or enterprise
    success_url = os.getenv('FRONTEND_URL', 'http://localhost:3000') + '/settings?subscription=success'
    cancel_url = os.getenv('FRONTEND_URL', 'http://localhost:3000') + '/settings?subscription=cancelled'

    price_id = PRICING_PLANS[plan_id]['price_id']

    if not price_id:
        return jsonify({'error': 'Invalid plan selected'}), 400

    try:
        # Create checkout session
        session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=[{
                'price': price_id,
                'quantity': 1,
            }],
            mode='subscription',
            success_url=success_url,
            cancel_url=cancel_url,
            customer_email=data.get('email'),
            client_reference_id=str(current_user_id),  # Link to user
            subscription_data={
                'metadata': {
                    'user_id': str(current_user_id),
                    'plan': plan_id
                }
            }
        )

        # Save subscription intent to database
        from utils.mongodb_utils import get_subscriptions_collection
        from bson import ObjectId

        subscriptions = get_subscriptions_collection()
        subscriptions.insert_one({
            'user_id': ObjectId(current_user_id),
            'plan_id': plan_id,
            'session_id': session.id,
            'status': 'pending',
            'created_at': datetime.utcnow()
        })

        return jsonify({
            'checkout_url': session.url
        })

    except stripe.error.StripeError as e:
        return jsonify({'error': f'Stripe error: {str(e)}'}), 400
    except Exception as e:
        return jsonify({'error': f'Error creating session: {str(e)}'}'), 500

@stripe_bp.route('/webhook', methods=['POST'])
def stripe_webhook():
    """Handle Stripe webhook events"""
    payload = request.data
    sig_header = request.headers.get('stripe-signature')

    # Verify webhook signature
    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, os.getenv('STRIPE_WEBHOOK_SECRET')
        )
    except ValueError as e:
        return jsonify({'error': 'Invalid payload'}), 400
    except stripe.error.SignatureVerificationError as e:
        return jsonify({'error': 'Invalid signature'}), 400

    # Handle the event
    event_type = event['type']

    if event_type == 'checkout.session.completed':
        handle_checkout_completed(event['data']['object'])
    elif event_type == 'customer.subscription.created':
        handle_subscription_created(event['data']['object'])
    elif event_type == 'customer.subscription.updated':
        handle_subscription_updated(event['data']['object'])
    elif event_type == 'customer.subscription.deleted':
        handle_subscription_deleted(event['data']['object'])

    return jsonify({'status': 'received'})

def handle_checkout_completed(session):
    """Handle successful checkout"""
    customer_id = session['customer']
    subscription = session['subscription']

    user_id = subscription['metadata']['user_id']
    plan_id = subscription['metadata']['plan']

    # Update user subscription in database
    from utils.mongodb_utils import get_users_collection
    from bson import ObjectId

    users = get_users_collection()
    users.update_one(
        {'_id': ObjectId(user_id)},
        {'$set': {
            'subscription': {
                'plan': plan_id,
                'status': 'active',
                'subscription_id': subscription['id'],
                'customer_id': customer_id,
                'started_at': datetime.utcnow()
            }
        }}
    )

def handle_subscription_created(subscription):
    """Handle new subscription"""
    # Activate user's subscription features
    pass

def handle_subscription_updated(subscription):
    """Handle subscription update (plan change, cancellation)"""
    status = subscription['status']

    if status == 'canceled' or status == 'past_due':
        # Downgrade to free plan
        pass
    elif status == 'active':
        # Upgrade/renewal
        pass

def handle_subscription_deleted(subscription):
    """Handle subscription cancellation"""
    # Downgrade user to free plan
    pass

@stripe_bp.route('/cancel-subscription', methods=['POST'])
@jwt_required()
def cancel_subscription():
    """Cancel user's subscription"""
    current_user_id = get_jwt_identity()

    # Get user's subscription
    from utils.mongodb_utils import get_users_collection
    from bson import ObjectId

    user = get_users_collection().find_one({'_id': ObjectId(current_user_id)})

    if not user or not user.get('subscription'):
        return jsonify({'error': 'No active subscription found'}), 400

    subscription_id = user['subscription']['subscription_id']

    try:
        # Cancel subscription at end of period
        subscription = stripe.Subscription.modify(
            subscription_id,
            cancel_at_period_end=True
        )

        # Update database
        get_users_collection().update_one(
            {'_id': ObjectId(current_user_id)},
            {'$set': {'subscription.status': 'canceled'}}
        )

        return jsonify({'message': 'Subscription will be canceled at period end'})

    except stripe.error.StripeError as e:
        return jsonify({'error': f'Stripe error: {str(e)}'}), 400

@stripe_bp.route('/usage-remaining', methods=['GET'])
@jwt_required()
def get_usage_remaining():
    """Get user's remaining usage for current billing period"""
    current_user_id = get_jwt_identity()

    # Get user's subscription plan
    from utils.mongodb_utils import get_users_collection
    from bson import ObjectId

    user = get_users_collection().find_one({'_id': ObjectId(current_user_id)})

    if not user:
        return jsonify({'error': 'User not found'}), 404

    plan = user.get('subscription', {}).get('plan', 'free')

    # Get usage for this month
    from utils.mongodb_utils import get_code_submissions_collection
    from utils.mongodb_utils import get_analytics_collection

    submissions = get_code_submissions_collection()

    current_month = datetime.utcnow().strftime('%Y-%m')

    # Count analyses this month
    analyses_count = submissions.count_documents({
        'user_id': ObjectId(current_user_id),
        'created_at': {'$regex': f'^{current_month}'}
    })

    limits = {
        'free': 10,
        'pro': 500,
        'enterprise': float('inf')
    }

    remaining = max(0, limits[plan] - analyses_count)

    return jsonify({
        'plan': plan,
        'used': analyses_count,
        'limit': limits[plan],
        'remaining': remaining,
        'reset_at': (datetime.utcnow().replace(day=1) + timedelta(days=32)).replace(day=1).isoformat()
    })

# Register blueprint in app.py
# app.register_blueprint(stripe_bp, url_prefix='/api/stripe')
```

**Frontend Component:**
Create a pricing plans component with tier selection and Stripe checkout integration.

**Setup Steps:**
1. Go to https://dashboard.stripe.com/register
2. Create account (free to sign up)
3. Navigate to Products → Pricing
4. Create 3 products (Free, Pro, Enterprise):
   - For Free: $0 price
   - For Pro: $19/month (recurring)
   - For Enterprise: Custom pricing
5. Get API keys (Publishable key for frontend, Secret key for backend)
6. Add API keys to environment variables
7. Install Stripe Python SDK
8. Create Stripe blueprint with checkout and webhook endpoints
9. Create frontend pricing page with plan selection

**Time:** 1 hour
**Difficulty:** ⭐⭐ (Moderate)

---

## Integration Comparison Table

| Service | Setup Time | Free Tier Value | Monthly Cost | Priority |
|---------|-------------|----------------|-------------|----------|
| **Slack** | 5 min | Team chat, 100+ integrations | $0+$0+ | High |
| **Sentry** | 15 min | 5k errors/month, 1 week retention | $0+$26 | High |
| **SendGrid** | 10 min | 100 emails/day forever | $0+$35 | Medium |
| **GitLab** | 30 min | Unlimited repos, 400 CI minutes | $0+$4 | Medium |
| **Stripe** | 1 hour | Accept payments, 2.9% + $0.30 | Pay-as-you-go | High |

**Total Setup Time:** ~2 hours
**Monthly Cost (if using paid tiers):** $65-$265
**Free Tier Value:** $500+/month worth of services!

---

## Quick Start: Install All 5 Integrations

**Required Python packages:** sentry-sdk, sendgrid, stripe, python-dotenv

**API Key Sources:**
- Slack: https://api.slack.com/apps (Webhook URL)
- Sentry: https://sentry.io/welcome/ (DSN)
- SendGrid: https://sendgrid.com/rewards (API Key)
- GitLab: Self-hosted or use existing account (Personal Access Token)
- Stripe: https://dashboard.stripe.com/ (API keys)

---

**Document Version:** 2.1 (Added External Integrations)
**Last Updated:** 2026-02-04
**Maintained by:** AI Code Reviewer Team
