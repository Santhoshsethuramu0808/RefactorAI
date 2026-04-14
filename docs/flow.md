# ReFactorAI - Complete Implementation Plan & Flow Diagrams

## Table of Contents
1. [System Architecture Overview](#system-architecture-overview)
2. [Technology Stack](#technology-stack)
3. [Database Schema](#database-schema)
4. [API Endpoints Structure](#api-endpoints-structure)
5. [Authentication & Authorization Flow](#authentication--authorization-flow)
6. [Core Feature Flows](#core-feature-flows)
7. [Role-Based Access Control](#role-based-access-control)
8. [Implementation Phases](#implementation-phases)
9. [Security Model](#security-model)
10. [Performance Optimizations](#performance-optimizations)
11. [GitHub Integration Status](#github-integration-status) ⚠️ NEW
12. [Known Issues & Loopholes](#known-issues--loopholes) ⚠️ NEW
13. [Futuristic Plans](#futuristic-plans) ⚠️ NEW

---

## System Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          REFACTORAI SYSTEM ARCHITECTURE                     │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌──────────────┐         ┌──────────────┐         ┌──────────────┐        │
│  │              │         │              │         │              │        │
│  │   REACT      │◄────────┤   FLASK      │◄────────┤   MONGODB    │        │
│  │  FRONTEND    │  HTTP   │   BACKEND    │  MONGO  │  DATABASE    │        │
│  │              │         │              │   DB    │              │        │
│  │  • JWT Auth  │         │  • REST API  │         │  • Users     │        │
│  │  • SSE Stream│         │  • JWT Val   │         │  • Reviews   │        │
│  │  • PWA       │         │  • OAuth     │         │  • Projects  │        │
│  │  • Routes    │         │  • Groq AI   │         │  • Bugs      │        │
│  │              │         │  • PDF Gen   │         │  • Invoices  │        │
│  └──────────────┘         └──────────────┘         │  • Audit     │        │
│           ▲                       │                 │  • Subs      │        │
│           │                       │                 └──────────────┘        │
│           │                       ▼                       ▲                │
│           │              ┌──────────────┐               │                │
│           │              │              │               │                │
│           │              │   REDIS      │               │                │
│           │              │   (OPTIONAL) │               │                │
│           │              │              │               │                │
│           │              │  • Cache     │               │                │
│           │              │  • Rate Limit│               │                │
│           │              └──────────────┘               │                │
│           │                       ▲                     │                │
│           │                       │                     │                │
│           │              ┌────────┴─────────────────────┘                │
│           │              │                                           │
│           └──────────────┼───────────────────────────────────────────┘
│                          │
│                   ┌──────┴──────┐
│                   │             │
│              ┌────┴─────┐  ┌────┴─────┐
│              │  GROQ    │  │  OAUTH   │
│              │   API    │  │ PROVIDERS│
│              │          │  │          │
│              │ • AI     │  │ • Google │
│              │   Review │  │ • GitHub │
│              │ • Code   │  └──────────┘
│              │   Gen    │
│              └──────────┘
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Technology Stack

### Frontend
- **React 18.3.1** - UI Framework
- **React Router 7** - Client-side routing
- **Axios** - HTTP client
- **Material UI / Tailwind CSS** - Styling
- **Service Worker** - PWA capabilities

### Backend
- **Flask 3.0.0** - Web framework
- **Flask-JWT-Extended** - JWT authentication
- **Flask-CORS** - CORS handling
- **PyMongo** - MongoDB driver
- **Pydantic** - Schema validation
- **Bcrypt** - Password hashing
- **ReportLab / WeasyPrint** - PDF generation
- **SSE** - Server-Sent Events for real-time updates
- **Threading / Celery** - Background task processing for AI operations

### Database
- **MongoDB** - Primary database
- **Redis (Optional)** - Caching and rate limiting

### External APIs
- **Groq API** - AI-powered code review and generation
  - Timeout: 60 seconds per request
  - Retry logic: Up to 3 retries with exponential backoff (1s, 2s, 4s)
  - All failures logged with error_message in review document
- **Google OAuth 2.0** - Authentication
- **GitHub OAuth 2.0** - Authentication + optional repo access

---

## Database Schema

### users
```
{
  _id: ObjectId,
  email: string (unique, indexed),
  password: string (nullable, bcrypt hashed),
  first_name: string,
  last_name: string,
  role: "user" | "developer" | "admin" (default: "user"),
  subscription_tier: "free" | "pro" | "premium" (default: "free"),
  oauth_provider: null | "google" | "github",
  provider_user_id: string (nullable),
  profile_picture: string (URL),
  is_active: boolean (default: true),
  github_access_token: string (encrypted, nullable),
  token_version: number (default: 0, incremented on password change/logout),
  created_at: DateTime,
  updated_at: DateTime,
  usage_stats: {
    reviews_count: number (default: 0),
    reviews_this_month: number (default: 0),
    code_gen_count: number (default: 0),
    last_reset: DateTime (format: YYYY-MM-01, first day of month)
  }
}
```

### usage_logs (for high-scale deployments)
```
{
  _id: ObjectId,
  user_id: ObjectId (indexed, ref: users),
  action_type: "review" | "code_gen" | "login",
  timestamp: DateTime (indexed for TTL),
  metadata: object
}
```

**Note:** For moderate scale, `usage_stats` embedded in `users` is sufficient. For high scale (>10k users), use `usage_logs` collection with aggregation.

### code_reviews
```
{
  _id: ObjectId,
  user_id: ObjectId (indexed, ref: users),
  project_id: ObjectId (nullable, ref: projects),
  title: string,
  code: string,
  language: string,
  review_type: "basic" | "advanced" | "security",
  status: "processing" | "completed" | "failed",
  phase: string (nullable), // Current processing phase for SSE tracking
  error_message: string (nullable), // Error details when status="failed"
  ai_prompt_version: string (default: "v1.0"), // Track which prompt version was used
  model_used: string (default: "qwen-32b"), // Track which AI model was used
  scorecard: {
    overall_score: number (0-100),
    code_quality: number,
    security_score: number,
    performance_score: number,
    maintainability: number
  } (nullable),
  bugs: [{
    line_number: number,
    severity: "low" | "medium" | "high" | "critical",
    description: string,
    suggestion: string
  }],
  security_issues: [{
    type: string,
    severity: "low" | "medium" | "high" | "critical",
    description: string,
    fix_recommendation: string
  }],
  performance_issues: [{
    type: string,
    impact: "low" | "medium" | "high",
    description: string,
    optimization: string
  }],
  suggestions: [{
    category: string,
    suggestion: string,
    example: string
  }],
  raw_ai_response: string (nullable), // Full AI JSON response stored separately
  is_deleted: boolean (default: false), // Soft delete instead of hard delete
  worker_started_at: DateTime (nullable), // When background worker started
  worker_timeout_at: DateTime (nullable), // Watchdog timeout (2 minutes)
  created_at: DateTime,
  completed_at: DateTime (nullable),
  updated_at: DateTime
}
```

**⚠️ MongoDB Document Size Warning:**
- MongoDB has a 16MB document size limit
- With 50,000 char code + AI-generated arrays, rare edge case could hit limit
- **MVP Approach:** Limit AI prompt to output max 100 issues total across all categories
- **Production Approach:** Store raw AI output in GridFS if exceeds 10MB
- Current design is safe for typical use cases

### projects
```
{
  _id: ObjectId,
  user_id: ObjectId (indexed, ref: users),
  name: string,
  description: string (nullable),
  created_at: DateTime,
  updated_at: DateTime,
  stats: {
    total_reviews: number (default: 0),
    avg_score: number,
    last_review_at: DateTime
  }
}
```

### bug_reports
```
{
  _id: ObjectId,
  user_id: ObjectId (indexed, ref: users - reporter),
  title: string,
  description: string,
  severity: "low" | "medium" | "high" | "critical",
  status: "open" | "in_progress" | "resolved" | "rejected",
  assigned_to: ObjectId (nullable, ref: users - developer),
  related_review_id: ObjectId (nullable, ref: code_reviews),
  resolution_notes: string (nullable),
  created_at: DateTime,
  updated_at: DateTime
}
```

### subscriptions
```
{
  _id: ObjectId,
  user_id: ObjectId (indexed, ref: users),
  plan_name: "free" | "pro" | "premium",
  price: number,
  currency: "USD" | "EUR",
  status: "active" | "expired" | "cancelled",
  start_date: DateTime,
  end_date: DateTime,
  features: [string],
  created_at: DateTime,
  updated_at: DateTime
}
```

### invoices
```
{
  _id: ObjectId,
  user_id: ObjectId (indexed, ref: users),
  subscription_id: ObjectId (ref: subscriptions),
  invoice_number: string (unique),
  amount: number,
  tax: number,
  total: number,
  currency: "USD" | "EUR",
  status: "paid" | "pending" | "failed",
  pdf_path: string,
  email_status: "not_sent" | "sent" | "failed" (default: "not_sent"),
  email_error: string (nullable),
  sent_at: DateTime (nullable),
  created_at: DateTime
}
```

### audit_logs
```
{
  _id: ObjectId,
  user_id: ObjectId (indexed, ref: users),
  action_type: string,
  target_id: ObjectId (nullable),
  target_type: string (nullable),
  metadata: object,
  ip_address: string,
  user_agent: string,
  timestamp: DateTime
}
```

### oauth_states (temporary, TTL 5 minutes)
```
{
  _id: ObjectId,
  state: string (unique, indexed),
  provider: "google" | "github",
  redirect_uri: string,
  created_at: DateTime,
  expires_at: DateTime
}
```

### oauth_tokens (one-time exchange, TTL 5 minutes)
```
{
  _id: ObjectId,
  code: string (unique, indexed),
  user_id: ObjectId (indexed, ref: users),
  access_token: string,
  refresh_token: string (nullable),
  created_at: DateTime,
  expires_at: DateTime,
  is_consumed: boolean (default: false)
}
```

### github_integrations (for storing connected GitHub accounts)
```
{
  _id: ObjectId,
  user_id: ObjectId (indexed, ref: users),
  github_user_id: string,
  github_username: string,
  access_token: string (encrypted, nullable),
  is_active: boolean (default: true),
  connected_at: DateTime,
  updated_at: DateTime
}
```

---

## API Endpoints Structure

**⚠️ NOTE:** Some documented paths differ from actual implementation. See [Known Issues](#known-issues--loopholes) for details.

### Authentication (`/api/auth`)

```
POST   /api/auth/register
       Body: { email, password, firstName, lastName }
       Response: { user, access_token, refresh_token }

POST   /api/auth/login
       Body: { email, password }
       Response: { user, access_token, refresh_token }

POST   /api/auth/refresh
       Cookies: refresh_token (HttpOnly, sent automatically by browser)
       Headers: Authorization: Bearer <access_token> (optional, for validation)
       Response: { access_token }
       Sets: New refresh_token HttpOnly cookie

POST   /api/auth/logout
       Headers: Authorization: Bearer <access_token>
       Response: { message }

GET    /api/auth/me
       Headers: Authorization: Bearer <access_token>
       Response: { user }

GET    /api/auth/profile
       Headers: Authorization: Bearer <access_token>
       Response: { user }

PUT    /api/auth/profile
       Headers: Authorization: Bearer <access_token>
       Body: { first_name?, last_name?, email?, bio?, ... }
       Response: { user }

POST   /api/auth/forgot-password
       Body: { email }
       Response: { message }

POST   /api/auth/reset-password
       Body: { token, new_password }
       Response: { message }

POST   /api/auth/change-password
       Headers: Authorization: Bearer <access_token>
       Body: { current_password, new_password }
       Response: { message }

POST   /api/auth/verify-reset-token
       Body: { token }
       Response: { valid, email }

GET    /api/auth/csrf-token
       Headers: Authorization: Bearer <access_token>
       Response: { csrf_token }
```

### OAuth (`/api/oauth`)

```
GET    /api/oauth/auth/<provider>
       Query: ?redirect_uri=...
       Rate Limit: 10 requests per minute per IP
       Response: { auth_url, state, provider }

GET    /api/oauth/callback/<provider>
       Query: ?code=...&state=...
       Rate Limit: 10 requests per minute per IP
       Redirect: { frontend_url }/oauth/callback?code=...&action=...

POST   /api/oauth/exchange-token
       Body: { code }
       Response: { access_token, refresh_token }

POST   /api/oauth/link/<provider>
       Headers: Authorization: Bearer <access_token>
       Body: { code, state }
       Response: { message, provider, action }

DELETE /api/oauth/unlink/<provider>
       Headers: Authorization: Bearer <access_token>
       Response: { message }

GET    /api/oauth/providers
       Headers: Authorization: Bearer <access_token>
       Response: { providers: [...] }
```

### Code Reviews (`/api/reviews`) ⚠️ PATH DIFFERENCE

**Documented:** `POST /api/reviews`
**Actual:** `POST /api/reviews/submit`

```
POST   /api/reviews/submit          ⚠️ Actual implementation path
       Headers: Authorization: Bearer <access_token>
       Body: { title?, code, language, review_type, project_id? }
       Validation:
         - title: optional, min 3 chars, max 200 chars
         - code: required, min 10 chars, max 50,000 chars (~500 lines)
         - language: required, must be supported language
         - review_type: required, one of: quick, deep, security, performance
       Errors:
         - 400: Validation failed (e.g., code too long)
         - 429: Quota exceeded
       Response: { review_id, status, remaining_quota }

POST   /api/reviews/review/<id>/stream    ⚠️ Actual implementation path
       Headers: Authorization: Bearer <access_token>
       Response: SSE Stream (text/event-stream)
       Events: progress, phase, completed, error

GET    /api/reviews/submissions     ⚠️ Actual implementation path
       Headers: Authorization: Bearer <access_token>
       Query: ?page=1&per_page=10
       Response: { submissions: [...], total, page, pages }

GET    /api/reviews/submission/<id> ⚠️ Actual implementation path
       Headers: Authorization: Bearer <access_token>
       Response: { submission }

GET    /api/reviews/report/<id>
       Headers: Authorization: Bearer <access_token>
       Response: { submission, review_result, predictive_analytics }

POST   /api/reviews/chat
       Headers: Authorization: Bearer <access_token>
       Body: { message, code_context? }
       Response: { response }

DELETE /api/reviews/<id>
       Headers: Authorization: Bearer <access_token>
       Action: Soft delete (sets is_deleted=true)
       Response: { message }
```

### SSE Streaming (`/api/streaming`)

**Documented:** `GET /api/streaming/review/:id`
**Actual:** `GET /api/reviews/review/:id/stream`

```
GET    /api/streaming/review/:id
       Headers: Authorization: Bearer <access_token>
       Response: SSE Stream (text/event-stream)
       Events: progress, phase, completed, error
```

### Projects (`/api/projects`)

```
POST   /api/projects
       Headers: Authorization: Bearer <access_token>
       Body: { name, description }
       Response: { project }

GET    /api/projects
       Headers: Authorization: Bearer <access_token>
       Query: ?page=1&limit=20
       Response: { projects: [...], total }

GET    /api/projects/:id
       Headers: Authorization: Bearer <access_token>
       Response: { project }

PUT    /api/projects/:id
       Headers: Authorization: Bearer <access_token>
       Body: { name, description }
       Response: { project }

DELETE /api/projects/:id
       Headers: Authorization: Bearer <access_token>
       Response: { message }

GET    /api/projects/:id/reviews
       Headers: Authorization: Bearer <access_token>
       Query: ?page=1&limit=20
       Response: { reviews: [...], total }
```

### Bug Reports (`/api/bugs`)

```
POST   /api/bugs
       Headers: Authorization: Bearer <access_token>
       Body: { title, description, severity, related_review_id? }
       Response: { bug_report }

GET    /api/bugs
       Headers: Authorization: Bearer <access_token>
       Query: ?status=open&severity=high
       Response: { bug_reports: [...] } (filtered by role)

GET    /api/bugs/:id
       Headers: Authorization: Bearer <access_token>
       Response: { bug_report }

PUT    /api/bugs/:id/status
       Headers: Authorization: Bearer <access_token>
       Body: { status, resolution_notes? }
       Response: { bug_report } (Developer only)

PUT    /api/bugs/:id/assign
       Headers: Authorization: Bearer <access_token>
       Body: { developer_id }
       Response: { bug_report } (Admin only)
```

### Subscription & Billing (`/api/subscription`)

```
GET    /api/subscription/current
       Headers: Authorization: Bearer <access_token>
       Response: { subscription, plan_details, usage }

POST   /api/subscription/upgrade
       Headers: Authorization: Bearer <access_token>
       Body: { plan_name }
       Idempotency:
         - Check for existing active subscription before creating new one
         - Prevent duplicate invoices from double-click
         - Return existing subscription if already on requested plan
       Response: { subscription, invoice }

POST   /api/subscription/checkout/create
       Headers: Authorization: Bearer <access_token>
       Body: { tier: "pro" | "premium" }
       Response: { checkout_url, session_id } or development mode message

POST   /api/subscription/webhook/stripe
       Headers: Stripe-Signature
       Response: { received }
       Events handled:
         - checkout.session.completed
         - invoice.paid
         - invoice.payment_failed
         - customer.subscription.updated
         - customer.subscription.deleted

GET    /api/subscription/invoices
       Headers: Authorization: Bearer <access_token>
       Query: ?page=1&per_page=20
       Response: { invoices: [...], total, page, pages }

GET    /api/subscription/invoices/:id/pdf
       Headers: Authorization: Bearer <access_token>
       Response: PDF file

GET    /api/subscription/quota
       Headers: Authorization: Bearer <access_token>
       Query: ?type=reviews
       Response: { has_quota, remaining, limit }

GET    /api/subscription/plans
       Response: { plans: {...} }
```

### Admin (`/api/admin`)

```
GET    /api/admin/users
       Headers: Authorization: Bearer <access_token>
       Query: ?page=1&limit=20&role=user
       Response: { users: [...], total } (Admin only)
       Audit: Log access request with admin_id and timestamp

PUT    /api/admin/users/:id/role
       Headers: Authorization: Bearer <access_token>
       Body: { role }
       Response: { user } (Admin only)

GET    /api/admin/analytics
       Headers: Authorization: Bearer <access_token>
       Response: { total_users, total_reviews, revenue, ... } (Admin only)
       Data Scope: Aggregated numbers ONLY - no personal user data exposed
       Audit: Log access request (timestamp, admin_id, action="view_analytics")

GET    /api/admin/audit-logs
       Headers: Authorization: Bearer <access_token>
       Query: ?page=1&limit=100&user_id=...
       Response: { logs: [...], total } (Admin only)
```

### GitHub (`/api/github`) ⚠️ PR REVIEW NOT IMPLEMENTED

```
POST   /api/github/connect
       Headers: Authorization: Bearer <access_token>
       Body: { github_token }
       Response: { message, github_user }

GET    /api/github/repositories
       Headers: Authorization: Bearer <access_token>
       Query: ?page=1&per_page=30&type=all
       Response: { repositories: [...] }

GET    /api/github/repositories/<owner>/<repo>/files
       Headers: Authorization: Bearer <access_token>
       Query: ?path=...
       Response: { files: [...], path, repository }

POST   /api/github/review-request       ⚠️ PLACEHOLDER ONLY
       Headers: Authorization: Bearer <access_token>
       Body: { owner, repo, pull_request_number }
       Response: { message: "GitHub review request logic to be implemented", status: "pending" }

POST   /api/github/webhook              ⚠️ PLACEHOLDER ONLY
       Headers: X-GitHub-Event, X-Hub-Signature
       Response: { message: "Webhook received" }
```

---

## Authentication & Authorization Flow

### Registration Flow

```
┌─────────┐                  ┌─────────┐                  ┌─────────┐
│ FRONTEND│                  │ BACKEND │                  │  MONGODB│
└────┬────┘                  └────┬────┘                  └────┬────┘
     │                             │                             │
     │ POST /api/auth/register        │                             │
     │ {email, password, name}      │                             │
     ├─────────────────────────────►│                             │
     │                             │ Validate email format          │
     │                             │ Check if email exists         │
     │                             │─────────────────────────────►│
     │                             │ Find one by email            │
     │                             │◄─────────────────────────────│
     │                             │                             │
     │                             │ If not exists:              │
     │                             │ Hash password (bcrypt)       │
     │                             │ Create user document         │
     │                             │─────────────────────────────►│
     │                             │ Insert user                 │
     │                             │◄─────────────────────────────│
     │                             │                             │
     │                             │ Generate JWT access_token    │
     │                             │ Generate refresh_token       │
     │                             │ Set HttpOnly cookie          │
     │                             │ Log audit action             │
     │                             │─────────────────────────────►│
     │◄─────────────────────────────│ {user, access_token}       │
     │                             │                             │
     │ Store access_token in memory  │                             │
     │ refresh_token in HttpOnly cookie│                             │
     │ Redirect to dashboard       │                             │
     │                             │                             │
```

### OAuth Login Flow

```
┌─────────┐   ┌─────────┐   ┌─────────┐   ┌─────────┐   ┌─────────┐
│ FRONTEND│   │ BACKEND │   │  OAUTH  │   │  MONGODB│   │  GROQ   │
└────┬────┘   └────┬────┘   └────┬────┘   └────┬────┘   └─────────┘
     │             │              │             │             │
     │ GET /api/oauth/auth/google│             │             │
     ├────────────►│              │             │             │
     │             │ Generate state param      │             │
     │             │ Store state in DB         │             │
     │             │─────────────►│             │             │
     │             │              │             │             │
     │             │◄─────────────│ {auth_url, state}         │
     │◄────────────│ {auth_url, state}           │             │
     │             │              │             │             │
     │ Redirect user to auth_url │             │             │
     ├───────────────────────────►│             │             │
     │             │              │  User logs in/consents   │
     │             │              │◄────────────┼─────────────┤
     │             │              │             │             │
     │             │              │  Redirect with code&state  │
     │             │◄─────────────┼─────────────┤             │
     │             │              │             │             │
     │ GET /api/oauth/callback/google?code=...&state=...
     ├────────────►│              │             │             │
     │             │ Validate state from DB     │             │
     │             │─────────────►│             │             │
     │             │◄─────────────│ State valid  │             │
     │             │              │             │             │
     │             │ Exchange code for token    │             │
     │             ├─────────────►│             │             │
     │             │◄─────────────│ {access_token}            │
     │             │              │             │             │
     │             │ Fetch user profile         │             │
     │             ├─────────────►│             │             │
     │             │◄─────────────│ {email, name, picture}   │
     │             │              │             │             │
     │             │ Check if user exists by email           │
     │             │─────────────►│             │             │
     │             │◄─────────────│ User data   │             │
     │             │              │             │             │
     │             │ Create/Update user         │             │
     │             │─────────────►│             │             │
     │             │◄─────────────│ {user_id}   │             │
     │             │              │             │             │
     │             │ Generate JWT tokens        │             │
     │             │ Log audit                 │             │
     │             │              │             │             │
     │             │ Generate one-time code     │             │
     │             │ Store tokens with code     │             │
     │             │─────────────►│             │             │
     │             │              │             │             │
     │ Redirect frontend?code=one_time_code     │             │
     │◄────────────│              │             │             │
     │             │              │             │             │
     │ POST /api/oauth/exchange-token           │             │
     │ {code: one_time_code}    │             │             │
     ├────────────►│              │             │             │
     │             │ Validate one-time code     │             │
     │             │─────────────►│             │             │
     │             │◄─────────────│ Tokens found│             │
     │             │              │             │             │
     │◄────────────│ {access_token, refresh_token}           │
```

---

## Core Feature Flows

### Code Review Submission Flow

```
┌─────────┐   ┌─────────┐   ┌─────────┐   ┌─────────┐   ┌─────────┐
│ FRONTEND│   │ BACKEND │   │  MONGODB│   │  WORKER │   │   GROQ  │
└────┬────┘   └────┬────┘   └────┬────┘   └────┬────┘   └─────────┘
     │             │             │             │             │
     │ POST /api/reviews/submit │             │             │
     │ {code, language, type}  │             │             │
     ├────────────►│             │             │             │
     │             │ Validate JWT              │             │
     │             │ Check quota (atomic)      │             │
     │             │─────────────►│             │             │
     │             │◄─────────────│ {quota_ok}  │             │
     │             │             │             │             │
     │             | ⚠️ QUOTA CONSUMED NOW |             │
     │             | NO ROLLBACK IF FAILS  │             │
     │             | See Known Issues      │             │
     │             │             │             │             │
     │             │ Create review doc          │             │
     │             │─────────────►│             │             │
     │             │◄─────────────│ {review_id}  │             │
     │             │             │             │             │
     │             │ Start background worker    │             │
     │             │─────────────►│             │             │
     │             │             │             │             │
     │◄────────────│ {review_id, status}   │             │             │
     │             │             │             │             │
     │ Establish SSE connection  │             │             │
     ├──────────────────────────────────────────►│             │
     │             │             │             │
     │             │             │ Process review│             │
     │             │             ├─────────────►│             │
     │             │             │             │             │
     │             │             │ Call Groq API│             │
     │             │             │             ├────────────►│
     │             │             │             │◄─────────────│{response} │
     │             │             │             │             │
     │             │             │ Parse response │             │
     │             │             ├─────────────►│             │
     │             │             │             │             │
     │             │             │ Update doc    │             │
     │             │◄─────────────│             │             │
     │             │             │             │             │
     │◄──────────────────────────────────────────│ {done}     │             │
     │             │             │             │             │
```

### Bug Report Assignment Flow

```
┌─────────┐   ┌─────────┐   ┌─────────┐
│ USER    │   │ BACKEND │   │  MONGODB│
└────┬────┘   └────┬────┘   └────┬────┘
     │             │             │
     │ POST /api/bugs  │
     │ {title, desc, severity}│
     ├────────────►│             │
     │             │ Validate JWT  │
     │             │─────────────►│
     │             │◄─────────────│ {user}      │
     │             │             │
     │             │ Create bug    │
     │             │─────────────►│
     │             │◄─────────────│ {bug_id}    │
     │             │             │
     │◄────────────│ {bug_report} │             │
     │             │             │

┌─────────┐   ┌─────────┐   ┌─────────┐
│ ADMIN   │   │ BACKEND │   │  MONGODB│
└────┬────┘   └────┬────┘   └────┬────┘
     │             │             │
     │ PUT /api/bugs/:id/assign│
     │ {developer_id} │
     ├────────────►│             │
     │             │ Validate Admin│
     │             │─────────────►│
     │             │◄─────────────│ {valid}     │
     │             │             │
     │             │ Update bug.assigned_to│
     │             │─────────────►│
     │             │◄─────────────│ {ack}       │
     │             │             │
     │◄────────────│ {bug_report} │             │
     │             │             │
     │ Notify developer│
     ├────────────►│ {bug_report} │
     │             │             │
```

### Subscription Upgrade Flow

```
┌─────────┐   ┌─────────┐   ┌─────────┐   ┌─────────┐   ┌─────────┐
│  USER   │   │ BACKEND │   │  MONGODB│   │  EMAIL  │   │   PDF   │
└────┬────┘   └────┬────┘   └────┬────┘   └────┬────┘   └────┬────┘
     │             │             │             │             │
     │ POST /api/subscription/upgrade           │
     │ {plan_name: "pro"}         │             │
     ├────────────►│             │             │
     │             │ Validate JWT               │
     │             │ Check current subscription │
     │             │─────────────►│             │
     │             │◄─────────────│ {current}  │             │
     │             │             │             │
     │             │ ⚠️ SIMULATED PAYMENT      │
     │             │ (for development only)      │
     │             | Production flow:            │
     │             | - Stripe/PayPal redirect   │
     │             | - Webhook confirmation     │
     │             | In simulated mode:          │
     │             | - Invoice marked "paid"     │
     │             | - No payment validation      │
     │             | - For development/testing    │
     │             │             │
     │             │ Calculate pricing          │
     │             │ Create subscription record │
     │             │─────────────►│             │
     │             │◄─────────────│ {sub_id}   │
     │             │             │             │
     │             │ Generate invoice PDF       │
     │             │ Store PDF file            │
     │             │ Create invoice record     │
     │             │─────────────►│             │
     │             │◄─────────────│ {inv_id}   │
     │             │             │             │
     │             │ Update user.subscription_tier             │
     │             │─────────────►│             │
     │             │◄─────────────│ {ack}      │
     │             │             │             │
     │             │ Send invoice email        │
     │             ├──────────────────────────►│
     │             │◄──────────────────────────│ {sent}     │
     │             │ Log audit                  │
     │             │─────────────►│             │
     │             │             │             │
     │◄────────────│ {subscription, invoice}   │             │
     │             │             │             │
```

---

## Role-Based Access Control

### Permission Matrix

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         PERMISSION MATRIX                               │
├─────────────────────────────────────────────────────────────────────────┤
│ RESOURCE                    │ USER │ DEV  │ ADMIN │                     │
├─────────────────────────────────────────────────────────────────────────┤
│ View own profile             │  ✓  │  ✓  │  ✓   │                     │
│ Update own profile           │  ✓  │  ✓  │  ✓   │                     │
│ Delete own account           │  ✓  │  ✓  │  ✓   │                     │
├─────────────────────────────────────────────────────────────────────────┤
│ Submit code review           │  ✓  │  ✓  │  ✓*  │ (*for testing only) │
│ View own reviews             │  ✓  │  ✓  │  ✓   │                     │
│ View all reviews             │  ✗  │  ✗  │  ✓   │                     │
├─────────────────────────────────────────────────────────────────────────┤
│ Create bug report            │  ✓  │  ✓  │  ✓   │                     │
│ View own bug reports         │  ✓  │  ✓  │  ✓   │                     │
│ View assigned bug reports    │  ✗  │  ✓  │  ✓   │                     │
│ View all bug reports         │  ✗  │  ✗  │  ✓   │                     │
│ Update bug status            │  ✗  │  ✓* │  ✓   │ (*assigned only)    │
│ Assign bug to developer      │  ✗  │  ✗  │  ✓   │                     │
├─────────────────────────────────────────────────────────────────────────┤
│ Create project               │  ✓  │  ✓  │  ✓   │                     │
│ View own projects            │  ✓  │  ✓  │  ✓   │                     │
│ View all projects            │  ✗  │  ✗  │  ✓   │                     │
├─────────────────────────────────────────────────────────────────────────┤
│ View own subscription        │  ✓  │  ✓  │  ✓   │                     │
│ Upgrade subscription         │  ✓  │  ✓  │  ✓   │                     │
│ View all subscriptions       │  ✗  │  ✗  │  ✓   │                     │
├─────────────────────────────────────────────────────────────────────────┤
│ View own invoices            │  ✓  │  ✓  │  ✓   │                     │
│ View all invoices            │  ✗  │  ✗  │  ✓   │                     │
├─────────────────────────────────────────────────────────────────────────┤
│ View system analytics        │  ✗  │  ✓† │  ✓   │ (†internal staff only)│
│ View audit logs              │  ✗  │  ✗  │  ✓   │                     │
├─────────────────────────────────────────────────────────────────────────┤
│ Manage users (CRUD)          │  ✗  │  ✗  │  ✓   │                     │
│ Change user roles            │  ✗  │  ✗  │  ✓   │                     │
│ View usage statistics        │  ✗  │  ✓  │  ✓   │                     │
└─────────────────────────────────────────────────────────────────────────┘
```

### JWT Token Structure

```
HEADER:
{
  "alg": "HS256",
  "typ": "JWT"
}

PAYLOAD:
{
  "user_id": "507f1f77bcf86cd799439011",
  "email": "user@example.com",
  "role": "user",
  "token_version": 0,
  "iat": 1706659200,
  "exp": 1706662800
}

SIGNATURE:
HMACSHA256(
  base64UrlEncode(header) + "." + base64UrlEncode(payload),
  SECRET_KEY
)
```

**Important:**
- `subscription_tier` is NOT included in JWT - fetched from DB on each request
- `token_version` allows immediate token invalidation by incrementing in DB
- Frontend must fetch subscription from `/api/auth/me` endpoint
- This ensures subscription upgrades take effect immediately

### Role Enforcement Middleware

```python
@token_required
def role_required(*allowed_roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(current_user, *args, **kwargs):
            if current_user.get('role') not in allowed_roles:
                return error_response('Insufficient permissions', 403)
            return f(current_user, *args, **kwargs)
        return decorated_function
    return decorator

# Usage:
@app.route('/api/admin/users')
@token_required
@role_required('admin')
def get_all_users(current_user):
    # Only admin can access
    pass
```

---

## Implementation Phases

### Phase 1: Foundation (Week 1-2)
**Goal**: Basic authentication and database setup

**Backend Tasks:**
- [x] Set up Flask application structure
- [x] Configure MongoDB connection
- [x] Implement user model with schema validation
- [x] Implement password hashing with bcrypt
- [x] Create JWT token generation and validation
- [x] Implement registration endpoint
- [x] Implement login endpoint
- [x] Implement JWT middleware
- [x] Create audit log model and helper functions
- [x] Set up environment configuration

**Frontend Tasks:**
- [x] Create React app with routing
- [x] Implement authentication context
- [x] Create login page
- [x] Create registration page
- [x] Implement JWT storage and refresh
- [x] Create protected route component
- [x] Set up Axios interceptors for JWT

**Testing:**
- [x] Unit tests for auth endpoints
- [x] Integration tests for registration/login flow

---

### Phase 2: OAuth Integration (Week 2)
**Goal**: Google and GitHub OAuth login

**Backend Tasks:**
- [x] Create oauth_states model with TTL
- [x] Implement OAuth service (Google + GitHub)
- [x] Create OAuth callback endpoints
- [x] Implement one-time code exchange mechanism
- [x] Link OAuth accounts to existing users
- [x] Create OAuth unlink endpoint

**Frontend Tasks:**
- [x] Create OAuth login component
- [x] Implement OAuth callback handling
- [x] Add OAuth buttons to login page
- [x] Display linked providers in settings

**Testing:**
- [x] Test Google OAuth flow end-to-end
- [x] Test GitHub OAuth flow end-to-end
- [x] Test account linking/unlinking

---

### Phase 3: Core AI Code Review (Week 3-4)
**Goal**: Main feature - AI-powered code review

**Backend Tasks:**
- [x] Create code_reviews model
- [x] Implement quota checking middleware
- [x] Create review submission endpoint
- [x] Add code length validation (max 50,000 chars)
- [x] Integrate Groq API for code analysis
- [x] Implement structured prompt engineering
- [x] Add AI retry logic with exponential backoff (max 3 retries)
- [x] Implement atomic DB updates (findOne + updateOne)
- [x] Create SSE streaming endpoint
- [x] Implement progress phase tracking
- [x] Add failure handling (update status="failed" on error)
- [x] Parse and store AI results
- [x] Create review retrieval endpoints
- [x] Implement review history pagination

**Frontend Tasks:**
- [x] Create code submission form
- [x] Implement syntax highlighting (Monaco/CodeMirror)
- [x] Create SSE client for real-time updates
- [x] Build progress indicator component
- [x] Create results display component
- [x] Implement scorecard visualization
- [x] Create bug/security/performance sections
- [x] Add code comparison view
- [x] Implement review history list

**Testing:**
- [x] Test code submission flow
- [x] Test SSE streaming with reconnection
- [x] Test error handling
- [x] Test quota enforcement

---

### Phase 4: Project Management (Week 4)
**Goal**: Group reviews under projects

**Backend Tasks:**
- [x] Create projects model
- [x] Implement project CRUD endpoints
- [x] Update review submission to accept project_id
- [x] Add project aggregation queries
- [x] Create project statistics endpoint

**Frontend Tasks:**
- [x] Create project list page
- [x] Create project creation form
- [x] Display project stats cards
- [x] Add project selection in review form
- [x] Create project detail view

---

### Phase 5: Bug Reporting System (Week 5)
**Goal**: Internal bug tracking workflow

**Backend Tasks:**
- [x] Create bug_reports model
- [x] Implement bug CRUD endpoints
- [x] Add role-based filtering (user/dev/admin)
- [x] Implement bug assignment logic
- [x] Create bug status update endpoint
- [x] Add SSE notifications for bug updates
- [x] Implement bug-related review linking

**Frontend Tasks:**
- [x] Create bug report form
- [x] Create bug list page (filtered by role)
- [x] Create bug detail view
- [x] Implement assignment interface (admin)
- [x] Create status update interface (developer)
- [x] Add bug notifications

---

### Phase 6: Subscription & Billing (Week 6)
**Goal**: Tiered access and invoice generation

**Backend Tasks:**
- [x] Create subscriptions and invoices models
- [x] Define subscription tiers (free/pro/premium)
- [x] Implement quota limits per tier
- [x] Implement monthly quota reset:
  - All quota calculations MUST use UTC timezone
  - Inline check: if `current_date(UTC) - last_reset(UTC) > 30 days`, reset and update `last_reset`
  - Store `last_reset` as UTC datetime: `YYYY-MM-01T00:00:00Z`
  - Prevent timezone-related quota inconsistencies
- [x] Create subscription upgrade endpoint
- [x] Implement PDF invoice generation
- [x] Create invoice storage and retrieval
- [x] Implement email invoice delivery (optional, requires SMTP)
- [x] Add subscription management endpoints

**Frontend Tasks:**
- [x] Create pricing page
- [x] Create subscription upgrade flow
- [x] Display current plan and usage
- [x] Create invoice list page
- [x] Implement PDF invoice viewer
- [x] Add usage meter display

---

### Phase 7: Admin Dashboard (Week 7)
**Goal**: Admin controls and system analytics

**Backend Tasks:**
- [x] Create user management endpoints
- [x] Implement role change endpoint
- [x] Create system analytics aggregation
- [x] Implement audit log retrieval
- [x] Add system health checks
- [x] Create bulk operations endpoints

**Frontend Tasks:**
- [x] Create admin dashboard layout
- [x] Create user management table
- [x] Implement role change interface
- [x] Create analytics charts
- [x] Create audit log viewer
- [x] Add system metrics display

---

### Phase 8: Security Hardening (Week 8)
**Goal**: Production-ready security

**Tasks:**
- [x] Implement rate limiting (in-memory, see Known Issues)
- [x] Add input validation to all endpoints
- [x] Implement CSRF protection
- [x] Add security headers (CORS, CSP, etc.)
- [x] Set up HTTPS enforcement
- [ ] Implement API key rotation
- [ ] Add request signing for sensitive ops
- [ ] Implement session management
- [x] Add password reset flow
- [ ] Implement 2FA (optional)
- [ ] Security audit and penetration testing

---

### Phase 9: Performance & Optimization (Week 9)
**Goal**: Scale and optimize

**Tasks:**
- [x] Add MongoDB indexing
- [x] Implement response compression
- [ ] Add caching layer (Redis)
- [x] Optimize database queries
- [ ] Implement connection pooling
- [x] Add CDN for static assets
- [x] Implement lazy loading
- [ ] Code splitting for frontend
- [x] Add monitoring and logging
- [ ] Load testing and optimization

---

### Phase 10: PWA & Offline (Week 10)
**Goal**: Progressive Web App features

**Tasks:**
- [x] Implement service worker
- [x] Add offline page caching
- [x] Cache review history for offline view
- [x] Add offline queue for failed requests
- [ ] Implement background sync
- [x] Add install prompt
- [x] Create app manifest
- [x] Test PWA installation

---

## Security Model

### Password Security
```
Registration/Password Change:
1. Client validates password strength (min 8 chars, uppercase, lowercase, number)
2. Client sends password over HTTPS
3. Server validates password format
4. Server hashes password using bcrypt with salt rounds=12
5. Server stores only hash in database
6. Server never logs or exposes plaintext password

Login:
1. Client sends email + password over HTTPS
2. Server retrieves user by email
3. Server uses bcrypt.verify(password, stored_hash)
4. Server generates JWT token (no password in token)
5. Server returns JWT token
```

### JWT Security
```
Access Token:
- Expiration: 1 hour
- Contains: user_id, email, role, token_version
- Does NOT contain: subscription_tier (fetched from DB)
- Storage: Memory (React state) - NEVER localStorage
- Transmission: Authorization: Bearer <access_token> header
- Refresh: Via refresh token endpoint

Refresh Token:
- Expiration: 30 days
- Contains: user_id, token_version
- Storage: HttpOnly cookie (secure, sameSite=strict)
- Transmission: AUTOMATIC in Cookie header (NOT in Authorization header)
- Rotation: New refresh token issued on each refresh
- Blacklisting: Old refresh token invalidated after rotation
- Frontend: NO JavaScript access needed (HttpOnly)

Refresh Flow:
POST /api/auth/refresh
Headers: Authorization: Bearer <access_token> (optional, can validate without)
Cookies: refresh_token=<token> (sent automatically by browser)
Response: Sets new refresh_token cookie, returns new access_token

Revocation Strategies:
1. **Primary:** Increment user.token_version in DB (invalidates all tokens immediately)
2. **Optional:** Add blacklisted tokens to Redis with TTL (enhancement, requires Redis)
3. Immediate revocation on password change/logout

**Important:**
- token_version check is SUFFICIENT for security (works 100% without Redis)
- Redis blacklist is optional enhancement for faster invalidation
- Application is secure with MongoDB-only implementation

Why NOT localStorage:
- localStorage vulnerable to XSS attacks
- Any malicious script can read JWT
- HttpOnly cookies cannot be accessed by JavaScript
- Memory storage + HttpOnly refresh cookie = defense in depth

Refresh Token Rotation:
- POST /api/auth/refresh with HttpOnly cookie
- Backend validates refresh token
- Backend checks token_version matches DB
- Backend issues NEW access token + NEW refresh token
- OLD refresh token added to blacklist (Redis) or marked as used
- New refresh token stored in new HttpOnly cookie
```

### OAuth Security
```
State Parameter:
- Generate random 32-byte token
- Store in database with 5-minute TTL
- Validate on callback
- Prevents CSRF attacks

Token Exchange:
- One-time exchange code mechanism
- Server-side token exchange (never exposes tokens to client)
- Tokens stored server-side with expiration
- Single-use codes consumed after exchange

Scope Limiting:
- Request minimum required scopes
- user:email (GitHub)
- openid, email, profile (Google)
```

### API Security
```
Rate Limiting:
- Auth endpoints: 5 requests per minute per IP
- Review endpoints: Based on subscription tier
  - Free: 10/day
  - Pro: 100/day
  - Premium: 1000/day
- Admin endpoints: No limit (but logged)

Input Validation:
- All inputs validated using Pydantic schemas
- NoSQL injection prevention:
  - Use Pydantic schemas for strict type validation
  - Whitelist allowed field names in queries
  - Never pass user input directly to MongoDB queries
  - Use parameterized query builders (MongoDB $ operators with caution)
  - Sanitize regex patterns in $regex queries
- XSS prevention: sanitize user-generated content
- File upload validation: type, size, content
- Length limits on all string inputs

CORS Configuration:
- Strict origin whitelist
- Credentials: true
- Expose specific headers only
- Pre-flight handling

Admin Data Privacy:
- Admin analytics expose ONLY aggregated numbers
- No personal user data (emails, names, etc.) in analytics
- Individual user access via dedicated user management endpoints
- Audit logs include user_id but require admin role to access
```

### Data Encryption
```
At Rest:
- MongoDB encryption at rest (enterprise feature)
- Environment variables for API keys
- Encrypted GitHub tokens (AES-256)

In Transit:
- TLS 1.3 for all connections
- Certificate pinning (mobile)
- HSTS headers
```

---

## Performance Optimizations

### Database Indexing
```javascript
// Users collection
db.users.createIndex({ email: 1 }, { unique: true })
db.users.createIndex({ subscription_tier: 1 })
db.users.createIndex({ role: 1 })

// Code reviews collection
db.code_reviews.createIndex({ user_id: 1, created_at: -1 })
db.code_reviews.createIndex({ project_id: 1 })
db.code_reviews.createIndex({ status: 1 })
db.code_reviews.createIndex({ user_id: 1, status: 1 })

// Bug reports collection
db.bug_reports.createIndex({ user_id: 1, status: 1 })
db.bug_reports.createIndex({ assigned_to: 1, status: 1 })

// Subscriptions collection
db.subscriptions.createIndex({ user_id: 1 })
db.subscriptions.createIndex({ status: 1, end_date: 1 })

// Invoices collection
db.invoices.createIndex({ user_id: 1, created_at: -1 })

// Audit logs collection
db.audit_logs.createIndex({ user_id: 1, timestamp: -1 })
db.audit_logs.createIndex({ action_type: 1, timestamp: -1 })
```

### Caching Strategy
```
Redis Cache Structure (when available):
- user:{user_id}:profile → User profile (TTL: 1 hour)
- user:{user_id}:quota → Usage quota (TTL: 5 minutes)
- review:{review_id}:results → Review results (TTL: 24 hours)
- project:{project_id}:stats → Project stats (TTL: 30 minutes)
- session:{session_id} → Session data (TTL: 1 hour)

Cache Invalidation:
- Write-through: Update cache on database write
- Explicit invalidation on updates
- TTL-based expiration for stale data

Redis Fallback Logic (FREE - no Redis required):
```python
def get_from_cache(key):
    """Try Redis first, fallback to MongoDB"""
    try:
        if redis_client:
            value = redis_client.get(key)
            if value:
                return json.loads(value)
    except Exception:
        pass  # Redis unavailable, silently fallback

    # Fallback: Fetch from MongoDB
    if "user:" in key:
        user_id = key.split(":")[1]
        return db.users.find_one({"_id": ObjectId(user_id)})
    # Similar logic for other keys...

def set_cache(key, value, ttl):
    """Try to set in Redis, ignore if unavailable"""
    try:
        if redis_client:
            redis_client.setex(
                key,
                ttl,
                json.dumps(value, default=str)
            )
    except Exception:
        pass  # Cache unavailable, continue without it
```

How to use:
- Try Redis operations with try/except
- Always have MongoDB fallback
- Application works perfectly WITHOUT Redis
- Redis is optional performance enhancement only
- FREE: Uses only MongoDB (no additional infrastructure cost)
```

### Response Compression
```
Gzip Compression:
- JSON responses: Always compress
- Threshold: Compress responses > 1KB
- Level: 6 (balanced)
- Exclude: Already compressed (images, PDFs)

Frontend:
- Minify JavaScript/CSS
- Code splitting
- Tree shaking
- Image optimization (WebP, lazy loading)
```

### Pagination Strategy
```
Cursor-based Pagination (for large datasets):
- Use _id as cursor
- Efficient for large collections
- No skip() performance issues

Offset-based Pagination (for small datasets):
- Use skip() and limit()
- Simpler implementation
- Good for < 1000 documents

Default page size: 20
Max page size: 100
```

---

## GitHub Integration Status ⚠️ NEW

### Current Implementation Status

| Feature | Status | Notes |
|---------|--------|-------|
| GitHub OAuth Login | ✅ IMPLEMENTED | Users can login with GitHub |
| GitHub Token Storage | ✅ IMPLEMENTED | Tokens stored in `github_integrations` collection |
| Fetch User Repositories | ✅ IMPLEMENTED | `/api/github/repositories` endpoint |
| Fetch Repository Files | ✅ IMPLEMENTED | `/api/github/repositories/<owner>/<repo>/files` endpoint |
| PR Review Request | ⚠️ PLACEHOLDER | Returns "logic to be implemented" |
| GitHub Webhook Handler | ⚠️ PLACEHOLDER | Returns "Webhook received" only |

### ⚠️ IMPORTANT: PR Review NOT Implemented

**The following features are NOT currently implemented:**

1. **Pull Request Automatic Review** - No automatic review when PR is opened
2. **PR Diff Extraction** - No code to fetch PR changes
3. **PR Comment Posting** - No ability to post review findings as comments
4. **PR Status Checks** - No ability to block merges based on review score
5. **Branch Protection Integration** - No GitHub protection rules integration

### What IS Available

Users can currently:
- Login using GitHub OAuth
- Connect GitHub account and store access token
- Browse their GitHub repositories
- Browse repository file structures
- Manually submit code for review (not from PRs)

### Future GitHub Integration Requirements

To enable full PR review, the following would need to be implemented:

| Component | Effort |
|-----------|---------|
| GitHub Webhook signature verification | 1 week |
| PR event handling (opened, synchronized, updated) | 1 week |
| PR diff extraction from GitHub API | 1 week |
| AI review on PR changes | 1 week |
| PR comment posting via GitHub API | 1 week |
| PR status check updates | 3 days |
| GitHub App registration and configuration | 1 week |

**Total Estimated Effort:** 4-5 weeks for full PR integration

---

## Known Issues & Loopholes ⚠️ NEW

### 🔴 HIGH SEVERITY

#### 1. Quota System Race Condition
**Location:** `backend/routes/reviews.py:127-148`

**Issue:**
```python
# Quota check happens BEFORE worker starts
quota_result = check_and_increment_quota_atomic(current_user_id)
# If worker fails, quota is already consumed
start_review_worker(review_id)
```

**Loophole:** If AI worker crashes or times out, user's quota is consumed but review never completes.

**Impact:** Users can be charged for reviews they never received.

**Mitigation Required:**
- Use "pending" quota state
- Confirm quota only on successful completion
- Implement quota rollback mechanism

---

#### 2. No Transaction Rollback for Failed Reviews
**Location:** `backend/routes/reviews.py:163-168`

**Issue:**
```python
# NOTE: If worker fails, quota will need manual rollback.
# Current architecture: quota is atomically incremented before worker starts.
```

**Loophole:** No automatic rollback when review fails.

---

#### 3. In-Memory Rate Limiting (Process-Specific)
**Location:** `backend/middleware/rate_limiter.py:23-24`

**Issue:**
```python
_requests = defaultdict(list)  # Lost on server restart!
```

**Loophole:** Rate limits reset on every server restart/deployment.

**Impact:**
- Users can bypass rate limits by waiting for deployment
- Multi-worker deployments don't share rate limit state

**Fix Required:** Use Redis or MongoDB for distributed rate limiting.

---

#### 4. Hardcoded File Path in Error Handler
**Location:** `backend/app.py:204`

**Issue:**
```python
with open('c:/Users/santh/code_reviewer/backend/error_trace.log', 'w') as f:
```

**Loophole:** Absolute Windows path hardcoded - will break in production/Linux.

**Impact:** Error logging fails in production environments.

---

#### 5. CSRF Token Stored in Non-HttpOnly Cookie
**Location:** `backend/middleware/csrf.py:194`

**Issue:**
```python
httponly=False,  # Must be readable by JavaScript for header inclusion
```

**Loophole:** CSRF cookie is accessible to JavaScript (XSS risk).

**Recommendation:** This is intentional for the double-submit pattern, but creates risk if token泄露.

---

### 🟡 MEDIUM SEVERITY

#### 6. No Input Sanitization for SQL/NoSQL Injection
**Location:** Multiple endpoints

**Issue:** No comprehensive input validation for MongoDB queries.

**Example:**
```python
# Direct user input to query without sanitization
user = get_users_collection().find_one({'email': email})
```

**Recommendation:** Use Pydantic schemas consistently, implement query parameter whitelisting.

---

#### 7. No Request Signature Validation
**Location:** Missing entirely

**Issue:** Sensitive operations (password change, email update) don't require additional verification.

**Recommendation:** Implement request signing for critical operations.

---

#### 8. OAuth State Expiration Check Issue
**Location:** `backend/services/oauth_service.py:200`

**Issue:**
```python
if state_doc.get('expires_at', datetime.utcnow()) < datetime.utcnow():
```

**Bug:** Comparison uses `datetime.utcnow()` (naive) but `state_doc.get('expires_at')` is timezone-aware.

**Impact:** State validation may fail intermittently.

---

#### 9. No Brute Force Protection
**Location:** `backend/routes/auth.py`

**Issue:** Rate limits exist but no account lockout after failed attempts.

**Recommendation:** Implement progressive delay and temporary account lockout.

---

### 🟢 LOW SEVERITY

#### 10. Missing Index Definitions
**Location:** Documentation specifies indexes, but no verification of creation

**Issue:** Indexes mentioned in flow.md may not exist in MongoDB.

**Recommendation:** Add index verification on application startup.

---

#### 11. No Request ID Tracking in All Responses
**Location:** Partial implementation

**Issue:** `X-Request-ID` set in response but not returned in JSON body for API clients.

---

#### 12. Inconsistent Error Response Format
**Location:** Various endpoints

**Issue:** Some return `{'error': ...}`, others return `{'message': ...}`.

---

## Futuristic Plans ⚠️ NEW

### Phase 1: Short-Term (1-3 months)

#### 1.1 Fix Critical Loopholes
- [ ] Implement distributed rate limiting (Redis/MongoDB)
- [ ] Add quota rollback mechanism for failed reviews
- [ ] Fix hardcoded file paths
- [ ] Comprehensive input sanitization
- [ ] Brute force protection

#### 1.2 Enhance Code Review Experience
- [ ] **Diff View**: Show side-by-side code comparison
- [ ] **Line-by-Line Comments**: Allow AI comments on specific lines
- [ ] **Export Options**: PDF, Markdown, HTML exports
- [ ] **Custom AI Prompts**: Allow users to customize review criteria
- [ ] **Review Templates**: Pre-defined review patterns for different use cases

#### 1.3 Real-Time Collaboration
- [ ] **WebSocket Integration**: Replace SSE with WebSocket for true bi-directional communication
- [ ] **Team Reviews**: Allow multiple team members to review same code
- [ ] **Comment System**: Team can comment on AI findings
- [ ] **Review Status**: Draft → In Review → Approved → Rejected

---

### Phase 2: Medium-Term (3-6 months)

#### 2.1 Advanced AI Features
- [ ] **Multi-Model Support**: Allow selection of different AI models (GPT-4, Claude, local LLaMA)
- [ ] **Fine-Tuned Models**: Train custom models for specific codebases
- [ ] **Context-Aware Reviews**: Use project history for better suggestions
- [ ] **Auto-Fix Suggestions**: AI can generate fixed code snippets
- [ ] **Security Scanning Integration**: SAST tools (SonarQube, CodeQL)

#### 2.2 Project Management 2.0
- [ ] **Repository Integration**: GitLab, Bitbucket, Azure DevOps
- [ ] **PR Automation**: Auto-review pull requests
- [ ] **CI/CD Integration**: GitHub Actions, Jenkins pipelines
- [ ] **Branch Protection**: Block merges if review score below threshold

#### 2.3 Analytics & Reporting
- [ ] **Code Quality Trends**: Track quality over time
- [ ] **Technical Debt Metrics**: Quantify debt across projects
- [ ] **Team Productivity**: Code review velocity statistics
- [ ] **Custom Dashboards**: User-configurable analytics views
- [ ] **SLA Reporting**: Service Level Agreement tracking for teams

#### 2.4 Enterprise Features
- [ ] **SSO Integration**: SAML, OpenID Connect
- [ ] **Role-Based Access Control**: Fine-grained permissions (read, review, admin)
- [ ] **Audit Trail Enhancement**: Immutable logs with blockchain verification
- [ ] **Data Retention Policies**: Configurable data lifecycle
- [ ] **Compliance Reports**: SOC 2, ISO 27001 ready

---

### Phase 3: Long-Term (6-12 months)

#### 3.1 AI-First Architecture
- [ ] **Self-Hosted AI**: Support for local LLMs (Ollama, vLLM)
- [ ] **Model Fine-Tuning**: Per-organization custom models
- [ ] **Codebase Learning**: AI learns project-specific patterns
- [ ] **Predictive Review**: AI suggests reviews before submission

#### 3.2 Marketplace Ecosystem
- [ ] **Plugin System**: Third-party review rules and integrations
- [ ] **Custom Rule Builder**: No-code rule creation
- [ ] **Community Templates**: Share review templates publicly
- [ ] **API for Reviewers**: External tools can submit reviews

#### 3.3 DevOps Integration
- [ ] **Infrastructure as Code Review**: Terraform, CloudFormation reviews
- [ ] **Security Scanning**: Docker image, K8s manifest reviews
- [ ] **Compliance Checking**: GDPR, HIPAA code analysis

#### 3.4 Monetization 2.0
- [ ] **Usage-Based Pricing**: Pay-per-review beyond quota
- [ ] **Enterprise Contracts**: Annual billing with volume discounts
- [ ] **White-Labeling**: Reseller program for agencies
- [ ] **API Access**: Paid API for programmatic reviews

---

## Summary

This implementation plan provides a complete roadmap for building ReFactorAI from scratch. The system is designed as a modular monolith that can easily scale horizontally or be split into microservices if needed.

**Key Design Decisions:**
1. **Stateless authentication** using JWT for scalability
2. **MongoDB** for flexible schema and horizontal scaling
3. **SSE** for real-time updates (simpler than WebSocket)
4. **Role-based access** for security and multi-tenancy
5. **Quota-based system** for subscription tiers
6. **Audit logging** for compliance and debugging
7. **External AI API** (Groq) to avoid GPU infrastructure
8. **Redis-optional caching** with MongoDB fallback (100% FREE)
9. **Background threading** for async processing (no Celery required)

**💰 FREE Implementation:**
- ✅ MongoDB: Free tier on MongoDB Atlas (512MB)
- ✅ Flask: Open-source, free
- ✅ React: Open-source, free
- ✅ Groq API: Free tier available (up to 10K requests/day)
- ✅ Redis: Optional, not required (MongoDB fallback)
- ✅ Threading: Built-in Python (no Celery needed for single-worker)
- ✅ Email: Gmail SMTP (free for personal use, rate limited)
  - ⚠️ Gmail: ~500 emails/day limit
  - Production: Use SendGrid/Mailgun (free tiers available)
- ✅ Hosting: Can deploy on Render/Railway free tiers

**Total Infrastructure Cost: $0/month** (with free tiers)

**Critical Path:**
Phase 1 → Phase 3 → Phase 5 → Phase 6 → Phase 8

**Parallel Development:**
- Phases 2, 4 can be done in parallel with Phase 3
- Phase 7 can be done in parallel with Phase 6
- Phases 9, 10 can be done in parallel after Phase 8

**Estimated Timeline:** 10 weeks for full implementation with testing.

---

### Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.3.0 | 2025 | Initial comprehensive specification |
| 1.4.0 | 2026-03-15 | Added GitHub integration status, Known Issues section, Futuristic Plans, API path corrections, Implementation status tracking |
| 1.5.0 | 2026-03-15 | **DEMO MODE IMPLEMENTED** - Full demo mode with mock data, demo endpoints, fixed issues |

---

## Demo Implementation Guide 🚀 NEW

**Status:** ✅ **FULLY IMPLEMENTED** - Ready for demo presentations

**Quick Links:**
- 📖 Demo Setup Guide: [`../DEMO_README.md`](../DEMO_README.md)
- 📝 Implementation Summary: [`../DEMO_IMPLEMENTATION_SUMMARY.md`](../DEMO_IMPLEMENTATION_SUMMARY.md)
- 🔧 Environment Template: [`.env.example`](.env.example)

---

### Demo Mode Features

**What's Different in Demo Mode:**

| Feature | Demo Mode | Production Mode |
|---------|-----------|----------------|
| AI Reviews | ⚡ Fast mock responses (~5 sec) | 🔍 Real Groq API calls (~10-60 sec) |
| GitHub PR Review | ⚠️ Placeholder with demo data | 🔵 Not implemented |
| Authentication | ✅ Demo pre-configured accounts | 🔵 Requires user registration |
| Payment Flow | ⚠️ Simulated (no charge) | 🔵 Stripe integration |
| Database | ✅ Works with MongoDB (or mock) | 🔵 Requires configured MongoDB |

---

### Demo Credentials

Use these accounts to log in quickly:

| Role | Email | Password | Access Level |
|-------|-------|----------|-------------|
| **Admin** | `demo@refactorai.com` | `demo123` | Full access |
| **User** | `user@refactorai.com` | `demo123` | Standard user |
| **Developer** | `dev@refactorai.com` | `demo123` | Extended access |

---

### How to Enable Demo Mode

```bash
# 1. Set up environment
cp .env.example .env

# 2. Enable demo mode
echo "DEMO_MODE=true" >> .env

# 3. Start the application
cd backend && python app.py

# Frontend (in another terminal)
cd frontend && npm start
```

---

### Demo API Endpoints

**New Demo Endpoints:**

| Endpoint | Purpose | Response |
|----------|---------|----------|
| `GET /api/demo/config` | Demo mode status and configuration |
| `GET /api/demo/users` | Demo user credentials |
| `GET /api/demo/code-sample/<language>` | Sample code with bugs |
| `GET /api/demo/review-result/<type>` | Mock review results |
| `GET /api/demo/github/pr-demo` | GitHub PR mock data |
| `POST /api/demo/reset-data` | Reset demo data (admin only) |

---

### Demo Code Review Flow

**Fast Response Time:** ~5-10 seconds (vs 10-60 seconds in production)

```
User submits code →
Mock AI analysis →
Results in 5 seconds!
```

**Sample Review Result:**

```json
{
  "scorecard": {
    "overall_score": 75,
    "code_quality": 70,
    "security_score": 65,
    "performance_score": 80,
    "maintainability": 75
  },
  "bugs": [
    {
      "line_number": 15,
      "severity": "medium",
      "description": "Potential null reference"
    }
  ],
  "suggestions": [
    {
      "category": "Style",
      "suggestion": "Use f-strings"
    }
  ]
}
```

---

### Demo GitHub Integration

**✅ What Works:**
- GitHub OAuth login
- Browse user's repositories
- Fetch repository files
- View repository structure

**⚠️ Placeholder Only:**
- PR automatic review
- PR comment posting
- PR status checks

**Demo Response for PR:**

```
GET /api/demo/github/pr-demo
```

Returns GitHub PR integration status showing:
- ✅ OAuth: Implemented
- ✅ Repository Access: Implemented
- ⚠️ PR Review: Placeholder only
- ⚠️ Webhook: Placeholder only

---

### Fixed Issues in Demo Implementation

| Issue | Original Severity | Status | Demo Fix |
|-------|------------------|--------|----------|
| Hardcoded file path | 🔴 High | ✅ Fixed |
| API path mismatches | 🟡 Medium | ✅ Added aliases |
| GitHub PR placeholder | 🟡 Medium | ✅ Demo response |
| GitHub webhook placeholder | 🟡 Medium | ✅ Demo response |
| Quota race condition | 🔴 High | ⚠️ OK for demo |
| In-memory rate limiting | 🔴 High | ⚠️ OK for demo |

---

### Production Deployment Checklist

**Required for Production (NOT for Demo):**

- [ ] Set `DEMO_MODE=false` in `.env`
- [ ] Configure `GROQ_API_KEY` for real AI
- [ ] Set up production MongoDB
- [ ] Configure `CORS_ORIGINS` for production domains
- [ ] Enable `SESSION_COOKIE_SECURE=true`
- [ ] Configure email service (optional)
- [ ] Set up Redis (recommended)
- [ ] Remove hardcoded demo credentials
- [ ] Review and update all security settings

---

## GitHub Integration Status

### Current Implementation Status

| Feature | Status | Notes |
|---------|--------|-------|
| GitHub OAuth Login | ✅ IMPLEMENTED | Users can login with GitHub |
| GitHub Token Storage | ✅ IMPLEMENTED | Tokens stored in `github_integrations` collection |
| Fetch User Repositories | ✅ IMPLEMENTED | `/api/github/repositories` endpoint |
| Fetch Repository Files | ✅ IMPLEMENTED | `/api/github/repositories/<owner>/<repo>/files` endpoint |
| PR Review Request | ⚠️ PLACEHOLDER | Returns mock demo response |
| GitHub Webhook Handler | ⚠️ PLACEHOLDER | Returns "Webhook received" |

**⚠️ IMPORTANT: PR Review NOT Implemented**

**The following features are NOT currently implemented:**

1. **Pull Request Automatic Review** - No automatic review when PR is opened
2. **PR Diff Extraction** - No code to fetch PR changes
3. **PR Comment Posting** - No ability to post review findings as comments
4. **PR Status Checks** - No ability to block merges based on review score
5. **Branch Protection Integration** - No GitHub protection rules integration

**What IS Available:**

Users can currently:
- Login using GitHub OAuth
- Connect GitHub account and store access token
- Browse their GitHub repositories
- Browse repository file structures
- Manually submit code for review (not from PRs)

---

## Known Issues & Loopholes

### 🔴 HIGH SEVERITY

#### 1. Quota System Race Condition
**Location:** `backend/routes/reviews.py:127-148`

**Issue:** Quota check happens BEFORE worker starts, no rollback on failure.

**Demo Status:** ⚠️ OK for demo - Fast responses minimize race condition risk

**Mitigation Required for Production:**
- Use "pending" quota state
- Confirm quota only on successful completion
- Implement quota rollback mechanism

---

#### 2. No Transaction Rollback for Failed Reviews
**Location:** `backend/routes/reviews.py:163-168`

**Issue:** No automatic rollback when review fails.

**Demo Status:** ⚠️ OK for demo - Fast responses reduce failure rate

**Mitigation Required for Production:**
- Implement rollback on worker failure

---

#### 3. In-Memory Rate Limiting (Process-Specific)
**Location:** `backend/middleware/rate_limiter.py:23-24`

**Issue:** Rate limits reset on server restart.

**Demo Status:** ⚠️ OK for demo - Single instance demo

**Mitigation Required for Production:**
- Use Redis or MongoDB for distributed rate limiting

---

#### 4. Hardcoded File Path in Error Handler
**Location:** `backend/app.py:204` (BEFORE FIX)

**Issue:** Absolute Windows path hardcoded.

**Status:** ✅ FIXED - Now uses environment variable

**Solution:** Uses `ERROR_LOG_PATH` environment variable or falls back to backend directory

---

#### 5. CSRF Token Stored in Non-HttpOnly Cookie
**Location:** `backend/middleware/csrf.py:194`

**Issue:** CSRF cookie accessible to JavaScript (XSS risk).

**Demo Status:** ⚠️ OK for demo - Acceptable risk for demo

**Mitigation Required for Production:**
- Consider security implications
- Alternative: Store in HttpOnly cookie with additional validation

---

### 🟡 MEDIUM SEVERITY

#### 6. No Input Sanitization for SQL/NoSQL Injection
**Location:** Multiple endpoints

**Issue:** No comprehensive input validation for MongoDB queries.

**Demo Status:** ⚠️ OK for demo - Internal API only

**Mitigation Required for Production:**
- Use Pydantic schemas consistently
- Implement query parameter whitelisting

---

#### 7. No Request Signature Validation
**Location:** Missing entirely

**Issue:** Sensitive operations don't require additional verification.

**Demo Status:** ⚠️ OK for demo - JWT only

**Mitigation Required for Production:**
- Implement request signing for critical operations

---

#### 8. OAuth State Expiration Check Issue
**Location:** `backend/services/oauth_service.py:200`

**Issue:** Comparison uses naive and timezone-aware datetime.

**Demo Status:** ⚠️ OK for demo - Rare occurrence

**Mitigation Required for Production:**
- Fix timezone handling consistently

---

#### 9. No Brute Force Protection
**Location:** `backend/routes/auth.py`

**Issue:** Rate limits exist but no account lockout.

**Demo Status:** ⚠️ OK for demo - Acceptable risk

**Mitigation Required for Production:**
- Implement progressive delay
- Temporary account lockout

---

### 🟢 LOW SEVERITY

#### 10. Missing Index Definitions
**Location:** Documentation specifies indexes, but no verification of creation.

**Issue:** Indexes may not exist in MongoDB.

**Demo Status:** ⚠️ OK for demo - Not critical

**Mitigation Required:**
- Add index verification on application startup

---

## Futuristic Plans

### Phase 1: Short-Term (1-3 months)

#### 1.1 Fix Critical Loopholes
- [ ] Implement distributed rate limiting (Redis/MongoDB)
- [ ] Add quota rollback mechanism for failed reviews
- [ ] Fix hardcoded file paths
- [ ] Comprehensive input sanitization
- [ ] Brute force protection

#### 1.2 Enhance Code Review Experience
- [ ] **Diff View**: Show side-by-side code comparison
- [ ] **Line-by-Line Comments**: Allow AI comments on specific lines
- [ ] **Export Options**: PDF, Markdown, HTML exports
- [ ] **Custom AI Prompts**: Allow users to customize review criteria
- [ ] **Review Templates**: Pre-defined review patterns

#### 1.3 Real-Time Collaboration
- [ ] **WebSocket Integration**: Replace SSE with WebSocket
- [ ] **Team Reviews**: Allow multiple team members to review same code
- [ ] **Comment System**: Team can comment on AI findings
- [ ] **Review Status**: Draft → In Review → Approved → Rejected

---

### Phase 2: Medium-Term (3-6 months)

#### 2.1 Advanced AI Features
- [ ] **Multi-Model Support**: Allow selection of different AI models
- [ ] **Fine-Tuned Models**: Train custom models for specific codebases
- [ ] **Context-Aware Reviews**: Use project history for suggestions
- [ ] **Auto-Fix Suggestions**: AI can generate fixed code snippets
- [ ] **Security Scanning Integration**: SAST tools (SonarQube, CodeQL)

#### 2.2 Project Management 2.0
- [ ] **Repository Integration**: GitLab, Bitbucket, Azure DevOps
- [ ] **PR Automation**: Auto-review pull requests
- [ ] **CI/CD Integration**: GitHub Actions, Jenkins pipelines
- [ ] **Branch Protection**: Block merges if review score below threshold

#### 2.3 Analytics & Reporting
- [ ] **Code Quality Trends**: Track quality over time
- [ ] **Technical Debt Metrics**: Quantify debt across projects
- [ ] **Team Productivity**: Code review velocity statistics
- [ ] **Custom Dashboards**: User-configurable analytics views
- [ ] **SLA Reporting**: Service Level Agreement tracking

#### 2.4 Enterprise Features
- [ ] **SSO Integration**: SAML, OpenID Connect
- [ ] **Role-Based Access Control**: Fine-grained permissions
- [ ] **Audit Trail Enhancement**: Immutable logs with blockchain verification
- [ ] **Data Retention Policies**: Configurable data lifecycle
- [ ] **Compliance Reports**: SOC 2, ISO 27001 ready

---

### Phase 3: Long-Term (6-12 months)

#### 3.1 AI-First Architecture
- [ ] **Self-Hosted AI**: Support for local LLMs (Ollama, vLLM)
- [ ] **Model Fine-Tuning**: Per-organization custom models
- [ ] **Codebase Learning**: AI learns project-specific patterns
- [ ] **Predictive Review**: AI suggests reviews before submission

#### 3.2 Marketplace Ecosystem
- [ ] **Plugin System**: Third-party review rules and integrations
- [ ] **Custom Rule Builder**: No-code rule creation
- [ ] **Community Templates**: Share review templates publicly
- [ ] **API for Reviewers**: External tools can submit reviews

#### 3.3 DevOps Integration
- [ ] **Infrastructure as Code Review**: Terraform, CloudFormation reviews
- [ ] **Security Scanning**: Docker image, K8s manifest reviews
- [ ] **Compliance Checking**: GDPR, HIPAA code analysis

#### 3.4 Monetization 2.0
- [ ] **Usage-Based Pricing**: Pay-per-review beyond quota
- [ ] **Enterprise Contracts**: Annual billing with volume discounts
- [ ] **White-Labeling**: Reseller program for agencies
- [ ] **API Access**: Paid API for programmatic reviews

---

## Summary

This implementation plan provides a complete roadmap for building ReFactorAI from scratch. The system is designed as a modular monolith that can easily scale horizontally or be split into microservices if needed.

**Key Design Decisions:**
1. **Stateless authentication** using JWT for scalability
2. **MongoDB** for flexible schema and horizontal scaling
3. **SSE** for real-time updates (simpler than WebSocket)
4. **Role-based access** for security and multi-tenancy
5. **Quota-based system** for subscription tiers
6. **Audit logging** for compliance and debugging
7. **External AI API** (Groq) to avoid GPU infrastructure
8. **Redis-optional caching** with MongoDB fallback (100% FREE)
9. **Background threading** for async processing (no Celery required)

**💰 FREE Implementation:**
- ✅ MongoDB: Free tier on MongoDB Atlas (512MB)
- ✅ Flask: Open-source, free
- ✅ React: Open-source, free
- ✅ Groq API: Free tier available (up to 10K requests/day)
- ✅ Redis: Optional, not required (MongoDB fallback)
- ✅ Threading: Built-in Python (no Celery needed for single-worker)
- ✅ Email: Gmail SMTP (free for personal use, rate limited)
  - ⚠️ Gmail: ~500 emails/day limit
  - Production: Use SendGrid/Mailgun (free tiers available)
- ✅ Hosting: Can deploy on Render/Railway free tiers

**Total Infrastructure Cost: $0/month** (with free tiers)

**Critical Path:**
Phase 1 → Phase 3 → Phase 5 → Phase 6 → Phase 8

**Parallel Development:**
- Phases 2, 4 can be done in parallel with Phase 3
- Phase 7 can be done in parallel with Phase 6
- Phases 9, 10 can be done in parallel after Phase 8

**Estimated Timeline:** 10 weeks for full implementation with testing.

---

## Demo Mode Implementation 🚀

**Status:** ✅ **FULLY IMPLEMENTED**

**Documentation:**
- 📖 Demo Setup Guide: [`DEMO_README.md`](DEMO_README.md)
- 📝 Implementation Summary: [`DEMO_IMPLEMENTATION_SUMMARY.md`](DEMO_IMPLEMENTATION_SUMMARY.md)

**Implementation:**
- Demo-specific endpoints in `/api/demo/*`
- Mock AI responses for fast demo experience
- Pre-configured demo user accounts
- Simulated GitHub PR data
- Demo configuration module

**Files Added:**
- `backend/config/demo.py` - Demo configuration and helpers
- `backend/routes/demo.py` - Demo-specific endpoints
- `DEMO_README.md` - Complete demo setup guide
- `DEMO_IMPLEMENTATION_SUMMARY.md` - Detailed implementation notes

**Demo Features:**
- ⚡ Fast mock AI reviews (5 seconds vs 60 seconds)
- ✅ Real-time progress simulation
- 📝 Pre-configured demo credentials
- 🐛 Demo GitHub PR mock data
- 🎨 Sample code with common bugs

---

Generated for ReFactorAI Implementation
Updated: March 21, 2026
Version: 1.6.0 - New Ideas & Features Added

---

## New Feature Ideas & Enhancements 🚀 NEW

**Date:** March 21, 2026
**Status:** Implementation Proposals

--- 

### Quick Wins (1-2 weeks implementation)

#### 1. Code Diff Visualization ⚡
**Description:** Side-by-side comparison between original and AI-improved code

**Implementation:**
```
New Component: DiffViewer.js
- Side-by-side diff view with highlighted changes
- Unified diff mode option
- Export diff as patch file
- Integration with existing ReviewResults component
```

**API Addition:**
```python
GET /api/reviews/:id/diff
Response: {
    "original_code": "...",
    "improved_code": "...",
    "diff_chunks": [
        {
            "type": "addition|deletion|modification",
            "line_start": 10,
            "line_end": 15,
            "content": "..."
        }
    ]
}
```

#### 2. Review Templates Marketplace 📚
**Description:** Pre-built rule sets that teams can share and clone

**Database Schema Addition:**
```javascript
// review_templates
{
    _id: ObjectId,
    name: string,
    description: string,
    category: "security" | "performance" | "style" | "best-practices",
    rules: [{
        rule_id: ObjectId,
        enabled: boolean
    }],
    created_by: ObjectId (ref: users),
    is_public: boolean,
    usage_count: number,
    rating: number (1-5),
    created_at: DateTime
}
```

**API Endpoints:**
```
GET    /api/templates              - List public templates
GET    /api/templates/my          - User's templates
POST   /api/templates             - Create template
PUT    /api/templates/:id          - Update template
DELETE  /api/templates/:id          - Delete template
POST   /api/templates/:id/clone   - Clone to user account
GET    /api/templates/:id/rate    - Rate template
```

**Pre-built Templates to Include:**
- PEP 8 Python Style Guide
- OWASP Top 10 Security Rules
- React Performance Patterns
- REST API Best Practices
- Database Query Optimization
- TypeScript Strict Mode Rules

#### 3. Smart Code Analysis Cache 💾
**Description:** Cache review results for identical code to reduce AI API calls

**Implementation:**
```python
# New Service: review_cache_service.py
from hashlib import sha256
from datetime import datetime, timedelta

def get_code_hash(code: str) -> str:
    """Generate SHA-256 hash of code"""
    return sha256(code.encode()).hexdigest()

def get_cached_review(code_hash: str, review_type: str):
    """Return cached review if exists and not expired"""
    cache_entry = db.review_cache.find_one({
        'code_hash': code_hash,
        'review_type': review_type
    })

    if cache_entry and cache_entry['expires_at'] > datetime.utcnow():
        return cache_entry['review_result']

    return None

def cache_review_result(code_hash: str, review_type: str, result: dict):
    """Cache review result with 7-day expiration"""
    db.review_cache.insert_one({
        'code_hash': code_hash,
        'review_type': review_type,
        'review_result': result,
        'created_at': datetime.utcnow(),
        'expires_at': datetime.utcnow() + timedelta(days=7),
        'hits': 0
    })

def increment_cache_hit(code_hash: str):
    """Track cache effectiveness"""
    db.review_cache.update_one(
        {'code_hash': code_hash},
        {'$inc': {'hits': 1}}
    )
```

**Cache Statistics Endpoint:**
```
GET /api/cache/stats
Response: {
    "total_cached_reviews": 15420,
    "cache_hit_rate": 0.67,
    "api_calls_saved": 10234,
    "estimated_cost_savings": "$123.45"
}
```

#### 4. Review Comments & Discussion 💬
**Description:** Allow team collaboration on review findings

**Database Schema:**
```javascript
// review_comments
{
    _id: ObjectId,
    review_id: ObjectId (ref: code_reviews),
    finding_id: ObjectId (nullable),  // Comment on specific finding
    user_id: ObjectId (ref: users),
    content: string,
    parent_comment_id: ObjectId (nullable),  // For threads
    mentioned_users: [ObjectId],  // @mentions
    is_resolved: boolean,
    created_at: DateTime,
    updated_at: DateTime
}
```

**API Endpoints:**
```
GET    /api/reviews/:id/comments        - Get all comments
POST   /api/reviews/:id/comments        - Add comment
PUT    /api/comments/:id               - Edit comment
DELETE  /api/comments/:id               - Delete comment
POST   /api/comments/:id/resolve      - Mark thread as resolved
```

#### 5. Enhanced Keyboard Shortcuts ⌨️
**Description:** Expand keyboard shortcuts for power users

**New Shortcuts to Add:**
| Shortcut | Action |
|----------|--------|
| `Ctrl + K` | Focus code editor |
| `Ctrl + R` | Submit review |
| `Ctrl + L` | Clear code editor |
| `Ctrl + S` | Save draft (offline) |
| `Ctrl + Shift + N` | New review |
| `Ctrl + Shift + H` | View history |
| `Ctrl + Shift + A` | Open AI Assistant |
| `Ctrl + Shift + G` | Open AI Generator |
| `Ctrl + Shift + T` | Open templates |
| `Esc` | Close modal/dialog |
| `/` | Quick search |
| `?` | Show shortcuts help modal |

**Implementation:**
```javascript
// Enhanced KeyboardShortcuts.js
const shortcuts = {
    'ctrl+k': focusEditor,
    'ctrl+r': submitReview,
    'ctrl+l': clearEditor,
    'ctrl+s': saveDraft,
    'ctrl+shift+n': newReview,
    'ctrl+shift+h': viewHistory,
    'ctrl+shift+g': openGenerator,
    'ctrl+shift+t': openTemplates,
    'ctrl+shift+a': openAssistant,
    'escape': closeModal,
    '/': focusSearch,
    '?': showHelpModal
};

useKeyboardShortcuts(shortcuts);
```

---

### Advanced Features (4-6 weeks implementation)

#### 6. AI-Powered Auto-Refactoring 🤖
**Description:** One-click application of AI suggested fixes

**Frontend Component:**
```javascript
// AutoRefactor.js
const AutoRefactor = ({ review }) => {
    const [selectedFixes, setSelectedFixes] = useState([]);
    const [previewCode, setPreviewCode] = useState('');
    const [isApplying, setIsApplying] = useState(false);

    const applyFixes = async () => {
        setIsApplying(true);
        try {
            const res = await api.post(`/reviews/${review.id}/refactor`, {
                fix_ids: selectedFixes
            });
            setPreviewCode(res.data.refactored_code);
            addNotification('Fixes applied successfully!', 'success');
        } finally {
            setIsApplying(false);
        }
    };

    const toggleFix = (fixId) => {
        if (selectedFixes.includes(fixId)) {
            setSelectedFixes(selectedFixes.filter(id => id !== fixId));
        } else {
            setSelectedFixes([...selectedFixes, fixId]);
        }
    };

    return (
        <Card>
            <Card.Header>Auto-Refactor</Card.Header>
            <Card.Body>
                {review.bugs.map(bug => (
                    <Form.Check
                        key={bug.id}
                        label={bug.description}
                        checked={selectedFixes.includes(bug.id)}
                        onChange={() => toggleFix(bug.id)}
                    />
                ))}
                <Button onClick={applyFixes} disabled={isApplying}>
                    Apply Selected Fixes
                </Button>
                {previewCode && (
                    <CodeEditor value={previewCode} readOnly />
                )}
            </Card.Body>
        </Card>
    );
};
```

**Backend Route:**
```python
# reviews.py addition
@reviews_bp.route('/<review_id>/refactor', methods=['POST'])
@jwt_required()
def auto_refactor(review_id):
    """Apply selected AI fixes to original code"""
    data = request.get_json()
    fix_ids = data.get('fix_ids', [])

    review = get_review(review_id)
    original_code = review['code']

    # Get selected fixes
    selected_fixes = [f for f in review['bugs'] if f['id'] in fix_ids]

    # Use AI to intelligently merge fixes
    refactor_prompt = f"""
    Apply these fixes to the code:
    {json.dumps(selected_fixes)}

    Original code:
    {original_code}

    Return ONLY the refactored code.
    """

    refactored_code = ai_generate_code(refactor_prompt)

    # Store refactored version
    store_refactored_version(review_id, original_code, refactored_code, fix_ids)

    return jsonify({
        'refactored_code': refactored_code,
        'fixes_applied': len(selected_fixes),
        'diff': generate_diff(original_code, refactored_code)
    })
```

#### 7. Team Review Collaboration Mode 👥
**Description:** Multiple team members reviewing code simultaneously

**Real-time Features:**
```
WebSocket Events:
- cursor_position: {user_id, line, column, timestamp}
- typing_status: {user_id, is_typing}
- comment_added: {comment}
- review_status: {review_id, status, user_id}

Frontend Implementation:
- Show other users' cursors with name labels
- Typing indicators (e.g., "John is typing...")
- Live comment updates (no refresh needed)
- Collaborative status badges
```

**Database Schema Addition:**
```javascript
// review_sessions
{
    _id: ObjectId,
    review_id: ObjectId (ref: code_reviews),
    participants: [ObjectId],  // Currently active reviewers
    status: "draft" | "in_review" | "approved" | "rejected",
    started_at: DateTime,
    completed_at: DateTime
}

// review_votes
{
    _id: ObjectId,
    review_id: ObjectId (ref: code_reviews),
    user_id: ObjectId (ref: users),
    vote: "approve" | "reject" | "request_changes",
    comment: string,
    voted_at: DateTime
}
```

#### 8. Predictive Quality Scoring 📊
**Description:** Predict code quality before AI review

**Implementation:**
```python
# New Service: predictive_quality.py
from scikitlearn.ensemble import RandomForestClassifier
import joblib

def train_quality_model():
    """Train model on historical review data"""
    features = []
    labels = []

    for review in get_historical_reviews(limit=10000):
        features.append(extract_code_features(review['code']))
        labels.append(review['scorecard']['overall_score'])

    model = RandomForestClassifier(n_estimators=100)
    model.fit(features, labels)

    joblib.dump(model, 'quality_model.pkl')
    return model

def predict_quality(code: str) -> dict:
    """Predict code quality before review"""
    model = joblib.load('quality_model.pkl')
    features = extract_code_features(code)
    prediction = model.predict([features])[0]

    return {
        'predicted_score': prediction,
        'confidence': 0.87,  # Model confidence
        'likely_issues': predict_common_issues(code),
        'suggested_review_type': recommend_review_type(code)
    }

def extract_code_features(code: str) -> list:
    """Extract features for ML model"""
    return [
        len(code),  # Code length
        code.count('\n'),  # Line count
        len([c for c in code if c in '{}()[];']),  # Complexity
        len(re.findall(r'def |class |function', code)),  # Function/class count
        len(re.findall(r'import |from .* import', code)),  # Imports
        # ... more features
    ]
```

**API Endpoint:**
```
POST /api/reviews/predict-quality
Body: { code: "..." }
Response: {
    "predicted_score": 78,
    "confidence": 0.87,
    "likely_issues": ["Missing error handling", "SQL injection risk"],
    "suggested_review_type": "security"
}
```

#### 9. Multi-Repository Batch Review 📁
**Description:** Review entire git repositories at once

**API Endpoint:**
```python
# New Route: reviews.py
@reviews_bp.route('/repository', methods=['POST'])
@jwt_required()
def review_repository():
    """Review multiple files in a repository"""
    data = request.get_json()

    github_url = data.get('github_url')
    branch = data.get('branch', 'main')
    file_patterns = data.get('file_patterns', ['**/*.py', '**/*.js'])
    exclude_patterns = data.get('exclude_patterns', [])
    review_type = data.get('review_type', 'basic')

    # Fetch repository structure
    repo_info = get_github_repo_info(github_url, branch)

    # Filter files by patterns
    files_to_review = filter_files(repo_info['files'], file_patterns, exclude_patterns)

    # Create batch review job
    batch_review = create_batch_review({
        'user_id': get_jwt_identity(),
        'github_url': github_url,
        'branch': branch,
        'total_files': len(files_to_review),
        'status': 'processing'
    })

    # Queue files for parallel processing
    for file in files_to_review:
        queue_review_job({
            'batch_id': batch_review['_id'],
            'file_path': file['path'],
            'file_content': file['content'],
            'review_type': review_type
        })

    return jsonify({
        'batch_id': str(batch_review['_id']),
        'total_files': len(files_to_review),
        'status': 'processing',
        'estimated_time': f"{len(files_to_review) * 30}s"
    })
```

**Frontend Progress Component:**
```javascript
// RepositoryReviewProgress.js
const RepositoryReviewProgress = ({ batchId }) => {
    const [progress, setProgress] = useState({ completed: 0, total: 0 });
    const [fileResults, setFileResults] = useState([]);

    useEffect(() => {
        const ws = new WebSocket(`/ws/reviews/batch/${batchId}`);

        ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            if (data.type === 'progress') {
                setProgress(data.progress);
            } else if (data.type === 'file_complete') {
                setFileResults(prev => [...prev, data.result]);
            } else if (data.type === 'complete') {
                ws.close();
                navigate(`/reviews/batch/${batchId}/results`);
            }
        };

        return () => ws.close();
    }, [batchId]);

    return (
        <Card>
            <ProgressBar now={(progress.completed / progress.total) * 100} />
            <h3>{progress.completed} / {progress.total} files reviewed</h3>
            <ListGroup>
                {fileResults.map(file => (
                    <ListGroup.Item key={file.path}>
                        <Badge bg={file.score > 80 ? 'success' : 'warning'}>
                            {file.score}
                        </Badge>
                        {file.path}
                    </ListGroup.Item>
                ))}
            </ListGroup>
        </Card>
    );
};
```

#### 10. Review Insights Dashboard 📈
**Description:** Advanced analytics on review trends and patterns

**API Endpoint:**
```python
@reviews_bp.route('/insights', methods=['GET'])
@jwt_required()
def get_review_insights():
    """Get comprehensive review analytics"""
    user_id = get_jwt_identity()
    time_range = request.args.get('range', '30d')  # 7d, 30d, 90d, 1y

    # Quality trends over time
    quality_trends = aggregate_quality_over_time(user_id, time_range)

    # Common issues patterns
    common_issues = find_common_issues(user_id, limit=10)

    # Improvement velocity
    improvement_velocity = calculate_improvement_velocity(user_id)

    # Language distribution
    language_distribution = get_language_distribution(user_id, time_range)

    return jsonify({
        'quality_trends': quality_trends,
        'common_issues': common_issues,
        'improvement_velocity': improvement_velocity,
        'language_distribution': language_distribution,
        'recommendations': generate_recommendations(common_issues, quality_trends)
    })
```

**Dashboard Component:**
```javascript
// ReviewInsights.js
const ReviewInsights = () => {
    const [insights, setInsights] = useState(null);

    useEffect(() => {
        api.get('/reviews/insights?range=30d').then(res => {
            setInsights(res.data);
        });
    }, []);

    return (
        <Container>
            <Row>
                <Col md={6}>
                    <Card>
                        <Card.Header>Quality Trends</Card.Header>
                        <Card.Body>
                            <LineChart data={insights.quality_trends} />
                        </Card.Body>
                    </Card>
                </Col>
                <Col md={6}>
                    <Card>
                        <Card.Header>Language Distribution</Card.Header>
                        <Card.Body>
                            <PieChart data={insights.language_distribution} />
                        </Card.Body>
                    </Card>
                </Col>
            </Row>
            <Row>
                <Col>
                    <Card>
                        <Card.Header>Common Issues</Card.Header>
                        <Card.Body>
                            <Table>
                                {insights.common_issues.map(issue => (
                                    <tr key={issue.type}>
                                        <td>{issue.type}</td>
                                        <td>{issue.count}</td>
                                        <td>
                                            <Badge bg={issue.trend === 'decreasing' ? 'success' : 'danger'}>
                                                {issue.trend}
                                            </Badge>
                                        </td>
                                    </tr>
                                ))}
                            </Table>
                        </Card.Body>
                    </Card>
                </Col>
            </Row>
        </Container>
    );
};
```

---

### Innovative Features (2-3 months implementation)

#### 11. CLI Tool with Git Hooks 💻
**Description:** Command-line tool for local code review

**Installation:**
```bash
$ npm install -g @refactorai/cli
$ refactorai setup --api-key YOUR_KEY
```

**Commands:**
```bash
# Review current changes
$ refactorai review
🔍 Analyzing changes...
Found 3 issues:
  • [HIGH] SQL injection in user_model.py:45
  • [MEDIUM] Missing error handling in api.py:12
  • [LOW] Unused import in utils.py:3

# Interactive review
$ refactorai review --interactive
? Fix SQL injection issue? Yes
✓ Applied fix
? Fix missing error handling? Skip

# Install git hooks
$ refactorai install-hooks
✓ Pre-commit hook installed
✓ Pre-push hook installed

# Now, on each commit:
$ git commit -m "Add user auth"
🔍 Running ReFactorAI...
  Score: 72/100
  Warning: Score below 80, commit blocked
  Run 'refactorai show 1' for details
  Use 'refactorai bypass' to proceed

# Review specific file
$ refactorai review src/api.py --type security

# Review diff
$ refactorai review --diff HEAD~1
```

**Project Structure:**
```
@refactorai/cli/
├── bin/
│   ├── refactorai          # Main CLI entry point
├── src/
│   ├── commands/
│   │   ├── review.js      # Review command
│   │   ├── setup.js       # Setup command
│   │   ├── hooks.js       # Git hooks commands
│   │   └── config.js      # Configuration management
│   ├── utils/
│   │   ├── git.js         # Git operations
│   │   ├── api.js         # API client
│   │   └── formatter.js   # Output formatting
│   └── hooks/
│       ├── pre-commit      # Pre-commit hook
│       └── pre-push       # Pre-push hook
├── package.json
└── README.md
```

#### 12. Custom AI Model Training (Enterprise) 🎓
**Description:** Train models on team's codebase

**API Endpoints:**
```python
# New Route: custom_models.py
@custom_models_bp.route('/train', methods=['POST'])
@jwt_required()
@role_required('admin', 'enterprise')
def train_custom_model():
    """Train model on organization's codebase"""
    data = request.get_json()

    project_id = data.get('project_id')
    model_name = data.get('model_name')
    training_data = get_project_reviews(project_id)

    # Prepare training data
    X_train, y_train = prepare_training_data(training_data)

    # Train custom model
    model = train_model(X_train, y_train)

    # Save model
    model_path = f"models/custom/{user_id}_{model_name}.pkl"
    joblib.dump(model, model_path)

    # Register model
    register_custom_model({
        'user_id': get_jwt_identity(),
        'model_name': model_name,
        'model_path': model_path,
        'training_samples': len(training_data),
        'created_at': datetime.utcnow()
    })

    return jsonify({
        'model_id': str(model_id),
        'status': 'trained',
        'accuracy': evaluate_model(model, X_test, y_test)
    })

@custom_models_bp.route('/<model_id>/use', methods=['POST'])
@jwt_required()
def use_custom_model(model_id):
    """Use custom model for review"""
    model = get_custom_model(model_id)

    if model['user_id'] != get_jwt_identity():
        return jsonify({'error': 'Unauthorized'}), 403

    # Load and use model
    custom_model = joblib.load(model['model_path'])

    return jsonify({
        'message': 'Using custom model',
        'model_name': model['model_name']
    })
```

#### 13. Gamification System 🏆
**Description:** Engage users with achievements and leaderboards

**Database Schema:**
```javascript
// achievements
{
    _id: ObjectId,
    user_id: ObjectId (ref: users),
    achievement_type: "bug_hunter" | "security_expert" | "code_poet" | "streak_master" | "mentor",
    title: string,
    description: string,
    icon_url: string,
    tier: "bronze" | "silver" | "gold" | "platinum",
    progress: number (0-100),
    unlocked_at: DateTime (nullable),
    metadata: object  // Achievement-specific data
}

// user_achievements
{
    _id: ObjectId,
    user_id: ObjectId,
    points: number (default: 0),
    level: number (1-100),
    streak_days: number,
    last_activity: DateTime,
    badges_unlocked: [ObjectId]
}

// leaderboards
{
    _id: ObjectId,
    type: "reviews" | "bugs_found" | "quality_score" | "streak",
    period: "daily" | "weekly" | "monthly" | "all_time",
    entries: [{
        rank: number,
        user_id: ObjectId,
        score: number
    }],
    updated_at: DateTime
}
```

**Achievement Definitions:**
```javascript
const ACHIEVEMENTS = {
    bug_hunter: {
        title: "Bug Hunter",
        description: "Found 100 bugs in code reviews",
        icon: "🔍",
        tiers: {
            bronze: { requirement: 10, points: 50 },
            silver: { requirement: 50, points: 100 },
            gold: { requirement: 100, points: 200 },
            platinum: { requirement: 500, points: 500 }
        }
    },
    security_expert: {
        title: "Security Expert",
        description: "Completed 50 security reviews",
        icon: "🔒",
        tiers: {
            bronze: { requirement: 5, points: 50 },
            silver: { requirement: 25, points: 100 },
            gold: { requirement: 50, points: 200 }
        }
    },
    code_poet: {
        title: "Code Poet",
        description: "Reviewed 1000 lines of code",
        icon: "✨",
        tiers: {
            bronze: { requirement: 100, points: 25 },
            silver: { requirement: 500, points: 100 },
            gold: { requirement: 1000, points: 200 }
        }
    },
    streak_master: {
        title: "Streak Master",
        description: "Submitted reviews for 30 consecutive days",
        icon: "🔥",
        tiers: {
            bronze: { requirement: 7, points: 50 },
            silver: { requirement: 14, points: 100 },
            gold: { requirement: 30, points: 250 }
        }
    },
    mentor: {
        title: "Mentor",
        description: "Helped 10 team members via comments",
        icon: "🤝",
        tiers: {
            bronze: { requirement: 3, points: 50 },
            silver: { requirement: 10, points: 200 },
            gold: { requirement: 25, points: 400 }
        }
    }
};
```

#### 14. AI Test Case Generation 🧪
**Description:** Generate unit tests from review findings

**Implementation:**
```python
# New Service: test_generator.py
def generate_test_cases(review_id: str) -> list:
    """Generate test cases based on bugs found"""
    review = get_review(review_id)
    bugs = review.get('bugs', [])

    test_cases = []

    for bug in bugs:
        # Generate test for each bug
        test_prompt = f"""
        Generate a unit test to verify this bug is fixed:

        Bug: {bug['description']}
        Location: Line {bug['line_number']}
        Severity: {bug['severity']}

        Code context:
        {extract_code_context(review['code'], bug['line_number'])}

        Generate a pytest test that:
        1. Reproduces the bug
        2. Verifies the fix works
        3. Tests edge cases
        """

        test_code = ai_generate_code(test_prompt)

        test_cases.append({
            'bug_id': bug['id'],
            'test_type': 'unit',
            'framework': 'pytest',
            'code': test_code,
            'file_name': f"test_{bug['id']}.py"
        })

    # Generate integration tests for the whole review
    integration_test = generate_integration_test(review)

    return test_cases + [integration_test]

def generate_integration_test(review: dict) -> dict:
    """Generate integration test for the reviewed code"""
    prompt = f"""
    Generate an integration test for this code:

    {review['code']}

    Review findings:
    - Security issues: {len(review.get('security_issues', []))}
    - Performance issues: {len(review.get('performance_issues', []))}
    - Bugs: {len(review.get('bugs', []))}

    Create a comprehensive integration test.
    """

    return {
        'test_type': 'integration',
        'code': ai_generate_code(prompt),
        'file_name': f"test_integration_{review['_id']}.py"
    }
```

**API Endpoint:**
```
POST /api/reviews/:id/generate-tests
Response: {
    "test_cases": [
        {
            "bug_id": "...",
            "test_type": "unit",
            "framework": "pytest",
            "code": "...",
            "file_name": "test_1.py"
        }
    ],
    "coverage_estimate": 0.85
}
```

#### 15. Code Debt Calculator 💰
**Description:** Track and visualize technical debt

**API Endpoint:**
```python
@projects_bp.route('/<project_id>/debt', methods=['GET'])
@jwt_required()
def calculate_code_debt(project_id):
    """Calculate technical debt for a project"""
    project = get_project(project_id)

    reviews = get_project_reviews(project_id)

    total_debt_hours = 0
    debt_by_file = []
    debt_by_category = {'bugs': 0, 'security': 0, 'performance': 0, 'style': 0}

    for review in reviews:
        severity_hours = {
            'critical': 8,
            'high': 4,
            'medium': 2,
            'low': 0.5
        }

        for issue in review.get('bugs', []):
            hours = severity_hours.get(issue['severity'], 1)
            total_debt_hours += hours
            debt_by_category['bugs'] += hours

        # Track debt per file
        for issue in review.get('bugs', []):
            file_path = issue.get('file_path', 'unknown')
            existing = next((d for d in debt_by_file if d['file'] == file_path), None)

            if existing:
                existing['debt'] += severity_hours.get(issue['severity'], 1)
                existing['issues'] += 1
            else:
                debt_by_file.append({
                    'file': file_path,
                    'debt': severity_hours.get(issue['severity'], 1),
                    'issues': 1
                })

    # Calculate debt trend
    debt_trend = calculate_debt_trend(project_id)

    return jsonify({
        'total_debt_hours': round(total_debt_hours, 2),
        'total_debt_days': round(total_debt_hours / 8, 2),
        'debt_by_file': sorted(debt_by_file, key=lambda x: x['debt'], reverse=True)[:20],
        'debt_by_category': debt_by_category,
        'trend': debt_trend,  # 'increasing', 'stable', 'decreasing'
        'interest_rate': calculate_new_issues_rate(project_id),  # New issues per week
        'paydown_plan': generate_debt_paydown_plan(debt_by_file)
    })
```

**Dashboard Visualization:**
```javascript
// CodeDebtDashboard.js
const CodeDebtDashboard = ({ projectId }) => {
    const [debt, setDebt] = useState(null);

    useEffect(() => {
        api.get(`/projects/${projectId}/debt`).then(res => {
            setDebt(res.data);
        });
    }, [projectId]);

    return (
        <Container>
            <Alert variant={debt.trend === 'increasing' ? 'danger' : 'success'}>
                Technical Debt is {debt.trend}
                ({debt.interest_rate} new issues/week)
            </Alert>

            <Row>
                <Col md={4}>
                    <Card>
                        <Card.Body className="text-center">
                            <h2>{debt.total_debt_hours}h</h2>
                            <p className="text-muted">Total Technical Debt</p>
                        </Card.Body>
                    </Card>
                </Col>
                <Col md={8}>
                    <Card>
                        <Card.Header>Debt by File</Card.Header>
                        <Card.Body>
                            <BarChart data={debt.debt_by_file} />
                        </Card.Body>
                    </Card>
                </Col>
            </Row>

            <Card>
                <Card.Header>Paydown Plan</Card.Header>
                <ListGroup>
                    {debt.paydown_plan.map((week, index) => (
                        <ListGroup.Item key={index}>
                            Week {week.week}: {week.target}
                        </ListGroup.Item>
                    ))}
                </ListGroup>
            </Card>
        </Container>
    );
};
```

---

### Mobile & Accessibility (3-4 weeks implementation)

#### 16. Enhanced PWA with Background Sync 📱
**Service Worker Enhancement:**
```javascript
// public/sw-enhanced.js
const SYNC_QUEUE_KEY = 'refactorai_sync_queue';
const SYNC_INTERVAL = 5 * 60 * 1000; // 5 minutes

// Background sync
self.setInterval(() => {
    syncQueue();
}, SYNC_INTERVAL);

async function syncQueue() {
    const queue = JSON.parse(localStorage.getItem(SYNC_QUEUE_KEY) || '[]');

    for (const item of queue) {
        if (item.status === 'pending' && navigator.onLine) {
            try {
                await fetch(item.url, {
                    method: item.method,
                    headers: item.headers,
                    body: item.body
                });

                item.status = 'synced';
                item.synced_at = Date.now();
            } catch (error) {
                item.retry_count = (item.retry_count || 0) + 1;
                if (item.retry_count >= 3) {
                    item.status = 'failed';
                }
            }
        }
    }

    localStorage.setItem(SYNC_QUEUE_KEY, JSON.stringify(queue));
    sendNotificationToClients('queueUpdated', { queue });
}

// Push notification for review completion
async function sendPushNotification(reviewId, result) {
    const subscription = await getPushSubscription();

    await fetch('/api/notifications/push', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            subscription,
            title: 'Review Complete',
            body: `Your code review is ready! Score: ${result.score}`,
            url: `/reviews/${reviewId}`
        })
    });
}

// Offline-first data caching
const CACHE_NAMES = {
    reviews: 'refactorai-reviews',
    submissions: 'refactorai-submissions',
    templates: 'refactorai-templates'
};

self.addEventListener('install', (event) => {
    // Cache essential resources
    event.waitUntil(
        caches.open(CACHE_NAMES.reviews).then(cache => {
            return cache.addAll([
                '/api/reviews/submissions',
                '/api/templates'
            ]);
        })
    );
});
```

#### 17. Voice-Activated Code Review 🎙️
**Web Speech API Integration:**
```javascript
// VoiceReview.js
const VoiceReview = () => {
    const [isListening, setIsListening] = useState(false);
    const [transcript, setTranscript] = useState('');
    const recognitionRef = useRef(null);

    useEffect(() => {
        if ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window) {
            const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
            const recognition = new SpeechRecognition();
            recognition.continuous = false;
            recognition.interimResults = true;
            recognition.lang = 'en-US';

            recognition.onresult = (event) => {
                const transcript = event.results[0][0].transcript;
                setTranscript(transcript);
            };

            recognition.onend = () => setIsListening(false);

            recognitionRef.current = recognition;
        }
    }, []);

    const startListening = () => {
        if (recognitionRef.current) {
            setIsListening(true);
            recognitionRef.current.start();
        }
    };

    const submitVoiceReview = () => {
        // Parse voice command
        const command = parseVoiceCommand(transcript);

        if (command.type === 'review') {
            // "Review this code for security issues"
            submitReview({
                code: getCurrentCode(),
                review_type: command.review_type || 'security',
                voice_prompt: transcript
            });
        } else if (command.type === 'generate') {
            // "Generate a REST API for user management"
            generateCode({
                prompt: command.prompt,
                language: command.language || 'python'
            });
        }
    };

    return (
        <Card>
            <Card.Header>Voice Review</Card.Header>
            <Card.Body>
                <Button
                    onClick={startListening}
                    disabled={isListening}
                    variant={isListening ? 'danger' : 'primary'}
                >
                    {isListening ? '🛑 Stop' : '🎙️ Start Listening'}
                </Button>

                {isListening && (
                    <Alert variant="info">
                        Listening... Say something like:
                        <ul>
                            <li>"Review this for security"</li>
                            <li>"Generate a REST API"</li>
                            <li>"Explain this code"</li>
                        </ul>
                    </Alert>
                )}

                {transcript && (
                    <Alert variant="success">
                        <strong>You said:</strong> {transcript}
                        <Button onClick={submitVoiceReview} className="mt-2">
                            Submit Voice Command
                        </Button>
                    </Alert>
                )}
            </Card.Body>
        </Card>
    );
};
```

---

### API Extensions Summary

**New Endpoints to Add:**

| Category | Endpoint | Method | Purpose |
|----------|-----------|--------|
| **Diff** | `/api/reviews/:id/diff` | GET | Get code diff |
| **Templates** | `/api/templates` | GET/POST | Manage review templates |
| **Templates** | `/api/templates/:id` | GET/PUT/DELETE | Template CRUD |
| **Templates** | `/api/templates/:id/clone` | POST | Clone template |
| **Templates** | `/api/templates/:id/rate` | POST | Rate template |
| **Comments** | `/api/reviews/:id/comments` | GET | Get review comments |
| **Comments** | `/api/reviews/:id/comments` | POST | Add comment |
| **Comments** | `/api/comments/:id` | PUT/DELETE | Comment CRUD |
| **Comments** | `/api/comments/:id/resolve` | POST | Resolve thread |
| **Refactor** | `/api/reviews/:id/refactor` | POST | Auto-apply fixes |
| **Predict** | `/api/reviews/predict-quality` | POST | Predict code quality |
| **Batch** | `/api/reviews/repository` | POST | Batch repository review |
| **Insights** | `/api/reviews/insights` | GET | Review analytics |
| **Tests** | `/api/reviews/:id/generate-tests` | POST | Generate test cases |
| **Debt** | `/api/projects/:id/debt` | GET | Calculate technical debt |
| **Models** | `/api/custom-models/train` | POST | Train custom model |
| **Models** | `/api/custom-models/:id/use` | POST | Use custom model |
| **Achievements** | `/api/achievements` | GET | Get user achievements |
| **Achievements** | `/api/achievements/:id/unlock` | POST | Unlock achievement |
| **Leaderboard** | `/api/leaderboard` | GET | Get rankings |
| **Cache** | `/api/cache/stats` | GET | Cache statistics |

---

### Database Schema Additions

**New Collections:**

```javascript
// review_templates
{
    _id: ObjectId,
    name: string,
    description: string,
    category: string,
    rules: [{rule_id: ObjectId, enabled: boolean}],
    created_by: ObjectId (ref: users),
    is_public: boolean,
    usage_count: number,
    rating: number (1-5),
    created_at: DateTime
}

// review_comments
{
    _id: ObjectId,
    review_id: ObjectId (ref: code_reviews),
    finding_id: ObjectId (nullable),
    user_id: ObjectId (ref: users),
    content: string,
    parent_comment_id: ObjectId (nullable),
    mentioned_users: [ObjectId],
    is_resolved: boolean,
    created_at: DateTime,
    updated_at: DateTime
}

// review_diff_snapshots
{
    _id: ObjectId,
    review_id: ObjectId (ref: code_reviews),
    original_code: string,
    improved_code: string,
    diff_chunks: [{
        type: string,
        line_start: number,
        line_end: number,
        content: string
    }],
    created_at: DateTime
}

// achievements
{
    _id: ObjectId,
    user_id: ObjectId (ref: users),
    achievement_type: string,
    title: string,
    description: string,
    icon_url: string,
    tier: string,
    progress: number (0-100),
    unlocked_at: DateTime (nullable),
    metadata: object
}

// user_achievements
{
    _id: ObjectId,
    user_id: ObjectId,
    points: number,
    level: number (1-100),
    streak_days: number,
    last_activity: DateTime,
    badges_unlocked: [ObjectId]
}

// leaderboards
{
    _id: ObjectId,
    type: string,
    period: string,
    entries: [{
        rank: number,
        user_id: ObjectId,
        score: number
    }],
    updated_at: DateTime
}

// review_cache
{
    _id: ObjectId,
    code_hash: string,
    review_type: string,
    review_result: object,
    created_at: DateTime,
    expires_at: DateTime,
    hits: number
}

// custom_models
{
    _id: ObjectId,
    user_id: ObjectId (ref: users),
    model_name: string,
    model_path: string,
    training_samples: number,
    accuracy: number,
    created_at: DateTime,
    last_used: DateTime (nullable)
}
```

---

## Implementation Priority Matrix

### Sprint 1 (Weeks 1-2) - Foundation
| Feature | Effort | Value | Priority |
|---------|--------|-------|---------|
| Code Diff Visualization | 1 week | High | P1 |
| Review Templates | 1 week | High | P1 |
| Cache Implementation | 3 days | Medium | P2 |
| Enhanced Shortcuts | 2 days | Medium | P2 |

### Sprint 2 (Weeks 3-4) - User Experience
| Feature | Effort | Value | Priority |
|---------|--------|-------|---------|
| Review Comments | 1 week | High | P1 |
| Auto-Refactor | 2 weeks | High | P1 |
| Insights Dashboard | 1 week | Medium | P2 |
| PWA Enhancements | 1 week | Medium | P2 |

### Sprint 3 (Weeks 5-6) - Advanced AI
| Feature | Effort | Value | Priority |
|---------|--------|-------|---------|
| Predictive Quality | 1 week | High | P1 |
| Test Generation | 1 week | High | P1 |
| Self-Healing | 2 weeks | Medium | P2 |
| Code Debt | 1 week | Medium | P2 |

### Sprint 4 (Weeks 7-8) - Collaboration
| Feature | Effort | Value | Priority |
|---------|--------|-------|---------|
| Team Review Mode | 2 weeks | High | P1 |
| Batch Repository Review | 1 week | High | P1 |
| Real-time Cursors | 1 week | Medium | P2 |
| Gamification | 2 weeks | Medium | P2 |

### Sprint 5 (Weeks 9-10) - Innovation
| Feature | Effort | Value | Priority |
|---------|--------|-------|---------|
| CLI with Git Hooks | 2 weeks | High | P1 |
| Custom AI Models | 3 weeks | High | P1 |
| Voice Review | 1 week | Medium | P2 |
| Semantic Search | 1 week | Medium | P2 |

---

**End of New Ideas Section**

---

## Stitch-Inspired Features 🎨 NEW

**Date:** March 21, 2026
**Inspired by:** Google Stitch - AI-Powered UI Generation
**Reference:** https://stitch.withgoogle.com

**Overview:** Google Stitch generates UIs for mobile and web applications, making design ideation fast and easy. Below are similar features for ReFactorAI to enable AI-powered UI/UX code generation.

---

### Quick Wins (1-2 weeks)

#### 1. UI Component Generator 🖼️
**Description:** Generate React/HTML/CSS components from natural language descriptions

**API Addition:**
```python
@ui_generator_bp.route('/generate-component', methods=['POST'])
@jwt_required()
def generate_ui_component():
    """
    Generate UI component from text description

    Request Body:
    {
        "description": "A responsive card component with an image, title, description, and action button",
        "framework": "react" | "vue" | "html",
        "style_framework": "bootstrap" | "tailwind" | "css-modules",
        "theme": "light" | "dark" | "auto"
    }

    Response:
    {
        "component_code": "...",
        "styles": "...",
        "preview_html": "...",
        "usage_example": "..."
    }
    """
```

**Frontend Component:**
```javascript
// UICodeGenerator.js
const UICodeGenerator = () => {
    const [description, setDescription] = useState('');
    const [framework, setFramework] = useState('react');
    const [result, setResult] = useState(null);

    const generateComponent = async () => {
        const response = await api.post('/ui-generator/generate-component', {
            description,
            framework,
            style_framework: 'bootstrap'
        });
        setResult(response.data);
    };

    return (
        <Card>
            <Card.Header>AI UI Component Generator</Card.Header>
            <Card.Body>
                <Form>
                    <Form.Group>
                        <Form.Label>Describe your component</Form.Label>
                        <Form.Control
                            as="textarea"
                            rows={3}
                            value={description}
                            onChange={(e) => setDescription(e.target.value)}
                            placeholder="A responsive card component with image, title, and button..."
                        />
                    </Form.Group>
                    <Form.Group>
                        <Form.Label>Framework</Form.Label>
                        <Form.Select value={framework} onChange={(e) => setFramework(e.target.value)}>
                            <option value="react">React</option>
                            <option value="vue">Vue</option>
                            <option value="html">HTML/CSS</option>
                        </Form.Select>
                    </Form.Group>
                    <Button onClick={generateComponent}>Generate Component</Button>
                </Form>

                {result && (
                    <Tabs defaultActiveKey="code" className="mt-3">
                        <Tab eventKey="code" title="Code">
                            <CodeEditor code={result.component_code} language="jsx" />
                        </Tab>
                        <Tab eventKey="preview" title="Preview">
                            <div dangerouslySetInnerHTML={{__html: result.preview_html}} />
                        </Tab>
                    </Tabs>
                )}
            </Card.Body>
        </Card>
    );
};
```

#### 2. Color Palette Generator 🎨
**Description:** Generate CSS themes and color palettes from images or descriptions

**API Addition:**
```python
@ui_generator_bp.route('/palette/generate', methods=['POST'])
@jwt_required()
def generate_palette():
    """
    Generate color palette from description or analyze from image

    Request Body:
    {
        "source_type": "description" | "image",
        "description": "A calm, professional color scheme for a banking app",
        "image_url": "..." // optional
    }

    Response:
    {
        "palette": {
            "primary": "#2563eb",
            "secondary": "#64748b",
            "accent": "#0ea5e9",
            "background": "#f8fafc",
            "text": "#0f172a",
            "success": "#22c55e",
            "warning": "#f59e0b",
            "error": "#ef4444"
        },
        "css_variables": "...",
        "tailwind_config": "..."
    }
    """
```

#### 3. Layout Suggestion Engine 📐
**Description:** AI suggests optimal layouts for specific use cases (dashboards, e-commerce, blogs, etc.)

**API Addition:**
```python
@ui_generator_bp.route('/layouts/suggest', methods=['POST'])
@jwt_required()
def suggest_layout():
    """
    Get layout suggestions for specific use case

    Request Body:
    {
        "use_case": "dashboard" | "e-commerce" | "blog" | "portfolio" | "admin",
        "sections": ["header", "sidebar", "main", "footer"],
        "device": "desktop" | "tablet" | "mobile"
    }

    Response:
    {
        "layout": {
            "name": "Classic Dashboard Layout",
            "description": "Left sidebar navigation with top header and main content area",
            "components": [
                {"name": "Sidebar", "width": "250px", "position": "left"},
                {"name": "Header", "height": "60px", "position": "top"},
                {"name": "Main", "flex": "1"}
            ],
            "css_grid": "...",
            "responsive_breakpoints": {...}
        },
        "alternatives": [...]
    }
    """
```

---

### Advanced Features (3-4 weeks)

#### 4. Real-Time Live Preview ⚡
**Description:** Live preview panel that updates as code is being generated (streaming)

**Implementation:**
```python
@ui_generator_bp.route('/generate/stream', methods=['POST'])
@jwt_required()
def generate_ui_stream():
    """
    Stream UI code generation with real-time preview

    Uses SSE for real-time code streaming
    """
    def generate():
        description = request.json.get('description')
        framework = request.json.get('framework', 'react')

        # Stream code chunks
        for chunk in generate_code_chunks(description, framework):
            yield f"data: {json.dumps({'chunk': chunk, 'progress': ...})}\n\n"

    return Response(generate(), mimetype='text/event-stream')
```

**Frontend Streaming:**
```javascript
// UICodeGeneratorStreaming.js
const UICodeGeneratorStreaming = () => {
    const [code, setCode] = useState('');
    const [preview, setPreview] = useState('');

    useEffect(() => {
        const eventSource = new EventSource('/api/ui-generator/generate/stream');

        eventSource.onmessage = (event) => {
            const data = JSON.parse(event.data);
            setCode(prev => prev + data.chunk);

            // Update preview in real-time (debounced)
            updatePreview(code + data.chunk);
        };

        return () => eventSource.close();
    }, []);

    return (
        <div className="split-view">
            <CodeEditor code={code} language="jsx" />
            <LivePreview html={preview} />
        </div>
    );
};
```

#### 5. Component Library Builder 📚
**Description:** Generate entire component libraries with consistent design system

**API Addition:**
```python
@ui_generator_bp.route('/library/generate', methods=['POST'])
@jwt_required()
def generate_component_library():
    """
    Generate a full component library

    Request Body:
    {
        "library_name": "My Design System",
        "components": ["Button", "Card", "Modal", "Form", "Table"],
        "design_tokens": {...},
        "framework": "react"
    }

    Response:
    {
        "library": {
            "name": "My Design System",
            "components": {...},
            "index_file": "...",
            "storybook_config": "...",
            "package_json": "..."
        },
        "download_url": "..."
    }
    """
```

#### 6. Responsive Design Checker 📱
**Description:** Automatically check and fix responsive design issues

**API Addition:**
```python
@ui_generator_bp.route('/responsive/check', methods=['POST'])
@jwt_required()
def check_responsive():
    """
    Analyze code for responsive design issues

    Request Body:
    {
        "code": "...",
        "framework": "react"
    }

    Response:
    {
        "issues": [
            {
                "type": "missing_breakpoint",
                "severity": "medium",
                "location": "Button.js:23",
                "message": "Component lacks mobile breakpoint for small screens",
                "suggestion": "Add @media (max-width: 576px) {...}"
            }
        ],
        "score": 75,
        "improved_code": "..."
    }
    """
```

---

### Innovative Features (2-3 months)

#### 7. Sketch-to-Code ✏️
**Description:** Convert hand-drawn wireframes/sketches to code using image analysis

**API Addition:**
```python
@ui_generator_bp.route('/sketch-to-code', methods=['POST'])
@jwt_required()
def sketch_to_code():
    """
    Convert sketch image to code

    Request: multipart/form-data with image file

    Response:
    {
        "detected_elements": [
            {"type": "button", "position": {...}, "label": "Submit"},
            {"type": "input", "position": {...}, "placeholder": "Email"}
        ],
        "generated_code": "...",
        "confidence": 0.87
    }
    """
```

#### 8. Design System Analyzer 🎯
**Description:** Analyze existing codebase to extract and document design system

**API Addition:**
```python
@ui_generator_bp.route('/design-system/analyze', methods=['POST'])
@jwt_required()
def analyze_design_system():
    """
    Extract design tokens and patterns from codebase

    Request Body:
    {
        "repository_url": "https://github.com/user/repo",
        "paths": ["src/components", "src/styles"]
    }

    Response:
    {
        "colors": {...},
        "typography": {...},
        "spacing": {...},
        "shadows": {...},
        "border_radius": {...},
        "components": [...],
        "design_tokens_file": "..."
    }
    """
```

#### 9. A/B Test Generator 🧪
**Description:** Generate multiple UI variants for A/B testing

**API Addition:**
```python
@ui_generator_bp.route('/ab-test/generate', methods=['POST'])
@jwt_required()
def generate_ab_test():
    """
    Generate A/B test variants

    Request Body:
    {
        "component_description": "A sign-up form with email, password, and submit button",
        "variants": 3,
        "differences": ["color", "layout", "copy"]
    }

    Response:
    {
        "variants": [
            {
                "id": "variant_a",
                "name": "Original Blue",
                "code": "...",
                "differences": ["primary_color: blue"]
            },
            {
                "id": "variant_b",
                "name": "Green Action",
                "code": "...",
                "differences": ["primary_color: green", "button_size: larger"]
            },
            {
                "id": "variant_c",
                "name": "Minimal White",
                "code": "...",
                "differences": ["layout: minimal", "remove_borders"]
            }
        ],
        "integration_code": "..."
    }
    """
```

#### 10. Accessibility Auto-Fixer ♿
**Description:** Automatically fix accessibility issues in UI code

**API Addition:**
```python
@ui_generator_bp.route('/accessibility/fix', methods=['POST'])
@jwt_required()
def fix_accessibility():
    """
    Fix WCAG accessibility issues

    Request Body:
    {
        "code": "...",
        "framework": "react",
        "wcag_level": "AA"
    }

    Response:
    {
        "issues_found": 12,
        "issues_fixed": 10,
        "fixed_code": "...",
        "changes": [
            {
                "type": "add_aria_label",
                "element": "Button",
                "value": "Submit form",
                "line": 45
            },
            {
                "type": "add_alt_text",
                "element": "img",
                "value": "Company logo",
                "line": 12
            }
        ]
    }
    """
```

---

### Stitch-like Visual Effects 🌊

#### 11. Animated Background Generator ✨
**Description:** Generate CSS/Canvas animations similar to Stitch's particle wave effect

**API Addition:**
```python
@ui_generator_bp.route('/animation/generate', methods=['POST'])
@jwt_required()
def generate_animation():
    """
    Generate animated background effects

    Request Body:
    {
        "type": "particles" | "waves" | "gradient" | "mesh",
        "colors": ["#1a1a2e", "#16213e", "#0f3460"],
        "speed": "slow" | "medium" | "fast",
        "technology": "css" | "canvas" | "webgl"
    }

    Response:
    {
        "animation_code": "...",
        "preview_gif_url": "...",
        "performance_impact": "low"
    }
    ```

    **Example: Particle Wave Animation (Stitch-like)**
    ```javascript
    // Stitch-inspired particle wave effect
    class ParticleWave {
        constructor(canvas) {
            this.canvas = canvas;
            this.ctx = canvas.getContext('2d');
            this.particles = [];
            this.resize();
            this.initParticles();
            this.animate();
        }

        initParticles() {
            for (let i = 0; i < 100; i++) {
                this.particles.push({
                    x: Math.random() * this.width,
                    y: Math.random() * this.height,
                    size: Math.random() * 3 + 1,
                    speedX: Math.random() * 0.5 - 0.25,
                    speedY: Math.random() * 0.5 - 0.25,
                    opacity: Math.random() * 0.5 + 0.25
                });
            }
        }

        animate() {
            this.ctx.clearRect(0, 0, this.width, this.height);

            this.particles.forEach(p => {
                p.x += p.speedX;
                p.y += p.speedY;

                // Wrap around edges
                if (p.x < 0) p.x = this.width;
                if (p.x > this.width) p.x = 0;
                if (p.y < 0) p.y = this.height;
                if (p.y > this.height) p.y = 0;

                this.ctx.beginPath();
                this.ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
                this.ctx.fillStyle = `rgba(255, 255, 255, ${p.opacity})`;
                this.ctx.fill();
            });

            requestAnimationFrame(() => this.animate());
        }
    }
    ```

---

### API Extensions - UI Generator

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/ui-generator/generate-component` | POST | Generate single UI component |
| `/api/ui-generator/generate/stream` | POST | Stream component generation |
| `/api/ui-generator/palette/generate` | POST | Generate color palette |
| `/api/ui-generator/layouts/suggest` | POST | Get layout suggestions |
| `/api/ui-generator/library/generate` | POST | Generate component library |
| `/api/ui-generator/responsive/check` | POST | Check responsive design |
| `/api/ui-generator/sketch-to-code` | POST | Convert sketch to code |
| `/api/ui-generator/design-system/analyze` | POST | Extract design system |
| `/api/ui-generator/ab-test/generate` | POST | Generate A/B variants |
| `/api/ui-generator/accessibility/fix` | POST | Fix accessibility issues |
| `/api/ui-generator/animation/generate` | POST | Generate animations |

---

### Database Schema Additions - UI Generator

```javascript
// ui_components
{
    _id: ObjectId,
    user_id: ObjectId (ref: users),
    name: string,
    description: string,
    component_code: string,
    styles: string,
    framework: "react" | "vue" | "html",
    preview_html: string,
    tags: [string],
    is_public: boolean,
    usage_count: number,
    created_at: DateTime
}

// ui_generations
{
    _id: ObjectId,
    user_id: ObjectId (ref: users),
    prompt: string,
    generated_code: string,
    framework: string,
    model_used: string,
    tokens_used: number,
    created_at: DateTime
}

// color_palettes
{
    _id: ObjectId,
    user_id: ObjectId (ref: users),
    name: string,
    description: string,
    colors: {
        primary: string,
        secondary: string,
        accent: string,
        background: string,
        text: string,
        success: string,
        warning: string,
        error: string
    },
    css_variables: string,
    created_at: DateTime
}

// component_libraries
{
    _id: ObjectId,
    user_id: ObjectId (ref: users),
    name: string,
    description: string,
    components: [{
        name: string,
        code: string,
        props: object
    }],
    design_tokens: object,
    framework: string,
    download_count: number,
    created_at: DateTime
}
```

---

### Implementation Roadmap - UI Generator

**Phase 1: Foundation (Week 1-2)**
- UI Component Generator endpoint
- Color Palette Generator
- Basic frontend components

**Phase 2: Advanced (Week 3-4)**
- Real-time streaming preview
- Layout suggestions
- Component Library Builder
- Responsive Design Checker

**Phase 3: Innovation (Week 5-8)**
- Sketch-to-Code integration
- Design System Analyzer
- A/B Test Generator
- Accessibility Auto-Fixer
- Animated Background Generator

---

**End of Stitch-Inspired Features Section**

