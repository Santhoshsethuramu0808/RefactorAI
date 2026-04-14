# ReFactorAI - Demo Mode Setup Guide

## Overview

ReFactorAI now supports a **demo mode** that makes it easy to demonstrate the application without requiring:

- AI API keys (Groq)
- Real database connections (uses mock data where applicable)
- OAuth provider credentials
- Email service configuration

Demo mode is perfect for:
- 🎤 Product demonstrations
- 📚 Training sessions
- 🏢 Sales presentations
- 🧪 Prototype testing

---

## Quick Start Demo

### 1. Environment Setup

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env and set DEMO_MODE=true
```

### 2. Install Dependencies

```bash
# Backend
cd backend
pip install -r requirements.txt

# Frontend
cd frontend
npm install
```

### 3. Start the Applications

```bash
# Backend (in one terminal)
cd backend
python app.py

# Frontend (in another terminal)
cd frontend
npm start
```

### 4. Access the Demo

- Frontend: http://localhost:3000
- Backend API: http://localhost:5000
- Health Check: http://localhost:5000/

---

## Demo Credentials

Use these pre-configured demo accounts to log in:

| Role | Email | Password | Access |
|-------|-------|----------|--------|
| Admin | `demo@refactorai.com` | `demo123` | Full admin access |
| User | `user@refactorai.com` | `demo123` | Standard user access |
| Developer | `dev@refactorai.com` | `demo123` | Extended developer access |

---

## Demo Features

### ✅ Available in Demo Mode

| Feature | Status | Notes |
|---------|--------|-------|
| User Authentication | ✅ | Login/Register/OAuth working |
| Code Review | ✅ | Simulated AI results (fast response) |
| SSE Streaming | ✅ | Real-time progress updates |
| Project Management | ✅ | Create and manage projects |
| Bug Reporting | ✅ | Full workflow implemented |
| Subscription System | ✅ | Simulated payment flow |
| Admin Dashboard | ✅ | Full admin controls |
| GitHub OAuth | ✅ | Connect GitHub account |
| Repository Browsing | ✅ | View user's GitHub repos |
| Demo Data Endpoints | ✅ | `/api/demo/*` endpoints |

### ⚠️ Limited in Demo Mode

| Feature | Status | Notes |
|---------|--------|-------|
| Real AI Review | ⚠️ | Returns mock data, not real Groq API |
| GitHub PR Review | ⚠️ | Placeholder only (see below) |
| Real Payment | ⚠️ | Simulated (no Stripe) |
| Real Email Sending | ⚠️ | Requires SMTP config |

---

## Demo API Endpoints

### Demo Configuration

```
GET /api/demo/config
```
Returns demo mode status and available demo users.

### Demo Users

```
GET /api/demo/users
```
Returns demo user credentials (for easy login setup).

### Demo Code Samples

```
GET /api/demo/code-sample/<language>
```
Returns sample code with common bugs for testing:
- `python` - Python code with issues
- `javascript` - JavaScript code with issues
- `java` - Java code with issues
- `react` - React code with issues

Languages available: `python`, `javascript`, `java`, `react`, `php`, `go`, `ruby`, `csharp`, `swift`, `kotlin`, `rust`

### Demo Review Results

```
GET /api/demo/review-result/<review_type>
```

Returns simulated AI review results:
- `quick` (basic review)
- `deep` (advanced review)
- `security` (security-focused review)
- `performance` (performance-focused review)

### GitHub PR Demo

```
GET /api/demo/github/pr-demo
```

Returns mock GitHub PR information:
- Repository details
- PR number and title
- Changed files
- Integration status

---

## Demo Code Review Flow

### 1. Submit Code for Review

```
POST /api/reviews/submit
Headers: Authorization: Bearer <token>
Body: {
  "title": "My Code Review",
  "code": "function test() { return true; }",
  "language": "javascript",
  "review_type": "quick"  // quick, deep, security, performance
}
```

**Demo Response (fast, no AI API required):**
```json
{
  "message": "Code submitted successfully",
  "review_id": "demo-review-123",
  "status": "processing",
  "subscription_tier": "free",
  "remaining_quota": 9
}
```

### 2. Connect to SSE Stream

```
GET /api/reviews/review/<id>/stream
Headers: Authorization: Bearer <token>
```

**Demo Response (simulated progress):**
```
event: phase
data: {"phase": "initializing", "message": "Initializing AI review...", "review_id": "...", "percent": 0}

event: phase
data: {"phase": "structure_analysis", "message": "Analyzing code structure...", "review_id": "...", "percent": 14}

event: phase
data: {"phase": "bug_detection", "message": "Detecting potential bugs...", "review_id": "...", "percent": 28}

event: completed
data: {"review_id": "...", "status": "completed", "review_result": {...}}
```

### 3. View Review Results

```
GET /api/reviews/submission/<id>
Headers: Authorization: Bearer <token>
```

**Demo Response:**
```json
{
  "id": "demo-review-123",
  "filename": "My Code Review",
  "language": "javascript",
  "review_type": "quick",
  "status": "completed",
  "review_result": {
    "summary": "Your code has some minor issues...",
    "scorecard": {
      "overall_score": 75,
      "code_quality": 70,
      "security_score": 65,
      "performance_score": 80,
      "maintainability": 75
    },
    "bugs": [...],
    "security_issues": [...],
    "performance_issues": [...],
    "suggestions": [...]
  }
}
```

---

## GitHub Integration Demo

### What IS Implemented

- ✅ GitHub OAuth login
- ✅ Fetch user repositories
- ✅ Browse repository files
- ✅ View repository structure

### What is NOT Implemented (Placeholder Only)

⚠️ **Pull Request Auto-Review**: Returns "logic to be implemented" message
⚠️ **GitHub Webhook Handler**: Returns "Webhook received" message
⚠️ **PR Comment Posting**: Not implemented
⚠️ **PR Status Checks**: Not implemented

### Demo Response

```
GET /api/demo/github/pr-demo
```

Returns:
```json
{
  "demo_mode": true,
  "pr": {
    "number": 1,
    "title": "Add new feature",
    "state": "open"
  },
  "integration_status": {
    "oauth": "✅ Implemented",
    "repo_access": "✅ Implemented",
    "pr_review": "⚠️ Placeholder only",
    "webhook": "⚠️ Placeholder only"
  },
  "note": "Full PR review requires GitHub App configuration and webhook processing."
}
```

---

## Subscription & Billing Demo

### Demo Flow

In demo mode, subscription upgrade uses simulated payment:

```bash
POST /api/subscription/upgrade
Body: { "plan_name": "pro" }
```

**Demo Response:**
```json
{
  "subscription": {
    "id": "sub-123",
    "plan_name": "pro",
    "status": "active",
    "features": [...]
  },
  "invoice": {
    "id": "inv-123",
    "invoice_number": "INV-202503-001",
    "amount": 29.99,
    "total": 32.99,
    "status": "paid"
  },
  "note": "DEMO MODE: Payment simulated. No actual charge made."
}
```

---

## Admin Dashboard Demo

### Demo Admin Features

| Feature | Status |
|----------|--------|
| User Management | ✅ View and manage users |
| Role Management | ✅ Change user roles |
| Analytics | ✅ System analytics (aggregated) |
| Audit Logs | ✅ View activity logs |
| Bug Reports | ✅ Manage bug reports |

### Demo Admin Users

The following users have admin access in demo mode:
- **admin@refactorai.com** / `demo123` - Full admin privileges
- **dev@refactorai.com** / `demo123` - Developer + admin privileges

---

## Production Deployment

To deploy in production mode:

1. **Environment Variables:**
   - Set `DEMO_MODE=false` in `.env`
   - Configure `GROQ_API_KEY` for real AI
   - Set up `MONGODB_URI` to production database
   - Configure `CORS_ORIGINS` to production domains
   - Configure email service (optional)

2. **Required Services:**
   - MongoDB (Atlas or self-hosted)
   - Redis (optional but recommended)
   - Groq API account

3. **Security Checklist:**
   - Change all default secrets
   - Enable `SESSION_COOKIE_SECURE=true`
   - Configure proper `CORS_ORIGINS`
   - Set up HTTPS with proper certificates

---

## Troubleshooting

### Demo Mode Not Working

```bash
# Check if DEMO_MODE is set
echo $DEMO_MODE  # Should be "true"

# Verify demo endpoints
curl http://localhost:5000/api/demo/config
```

### Frontend Not Connecting to Backend

```bash
# Check CORS origins
# Both should match:
echo $CORS_ORIGINS

# Verify backend is running
curl http://localhost:5000/
```

### Demo Review Not Working

```bash
# Check if demo mode is active
curl http://localhost:5000/api/demo/config

# Try using demo code sample
curl http://localhost:5000/api/demo/code-sample/python

# Submit for review with demo code
# Expected: Fast response with simulated results
```

---

## Demo Presentation Tips

### Recommended Demo Flow

1. **Introduction (2 min)**
   - Explain ReFactorAI's purpose
   - Show demo credentials on screen
   - Mention demo mode limitations

2. **Code Review Demo (5 min)**
   - Use demo code samples
   - Submit for review
   - Show real-time progress (SSE)
   - Display results with scorecard

3. **Project Management (2 min)**
   - Create a demo project
   - Group reviews under projects
   - Show project statistics

4. **GitHub Integration (2 min)**
   - Show GitHub OAuth login
   - Browse repositories
   - Explain PR review is planned

5. **Admin Dashboard (3 min)**
   - Show analytics
   - Demonstrate user management
   - Review audit logs

6. **Q&A (5 min)**
   - Answer questions
   - Explain production deployment
   - Discuss customization options

---

## Support

For demo-specific questions or issues:

- 📧 Email: demo@refactorai.com (example)
- 📖 Documentation: See full docs in `/docs/flow.md`
- 🐛 Report Issues: Check `/docs/flow.md` Known Issues section

---

## License

This demo configuration is part of the ReFactorAI project.

**IMPORTANT:** Demo mode is for demonstration purposes only. In production, all endpoints will use real services and require proper configuration.
