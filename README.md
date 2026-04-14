# ReFactorAI — AI-Powered Code Review Platform

ReFactorAI is a full-stack web application that uses AI (Groq / LLaMA 3.3) to automatically review code for quality, security, performance, and bugs. It supports team collaboration, GitHub PR integration, subscription tiers, and real-time streaming review results.

---

## Table of Contents

1. [Tech Stack](#tech-stack)
2. [Prerequisites](#prerequisites)
3. [Project Structure](#project-structure)
4. [Environment Setup](#environment-setup)
5. [Running Locally](#running-locally)
6. [First-Time Setup](#first-time-setup)
7. [Feature Guide](#feature-guide)
   - [Authentication](#authentication)
   - [Code Review](#code-review)
   - [Review History](#review-history)
   - [AI Assistant & Generator](#ai-assistant--generator)
   - [GitHub Integration](#github-integration)
   - [Subscription & Billing](#subscription--billing)
   - [Support Tickets](#support-tickets)
   - [Admin Panel](#admin-panel)
8. [Role System](#role-system)
9. [API Overview](#api-overview)
10. [Environment Variables Reference](#environment-variables-reference)
11. [Deployment](#deployment)
12. [Troubleshooting](#troubleshooting)

---

## Tech Stack

| Layer     | Technology                                                  |
|-----------|-------------------------------------------------------------|
| Frontend  | React 18, React Router 7, React Bootstrap 5, Monaco Editor  |
| Backend   | Flask 3.0, Flask-JWT-Extended, Flask-Limiter                |
| Database  | MongoDB Atlas (primary), Redis (optional cache)             |
| AI        | Groq API — `llama-3.3-70b-versatile`                        |
| Auth      | JWT (access + refresh tokens), Google OAuth, GitHub OAuth   |
| PDF       | ReportLab                                                   |
| Email     | SMTP (Gmail app password)                                   |
| Hosting   | Vercel (frontend) + any WSGI host (backend)                 |

---

## Prerequisites

- **Python 3.11+**
- **Node.js 18+** and npm
- **MongoDB Atlas** account (free tier works)
- **Groq API key** — free at [console.groq.com](https://console.groq.com)
- **Redis** (optional — for distributed rate limiting and caching)

---

## Project Structure

```
code_reviewer/
├── backend/                  # Flask API server
│   ├── app.py                # Application entry point
│   ├── routes/               # API route blueprints
│   │   ├── auth.py           # Login, register, password reset
│   │   ├── reviews.py        # Code submission & review
│   │   ├── admin.py          # Admin-only endpoints
│   │   ├── github.py         # GitHub PR integration & webhooks
│   │   ├── subscription.py   # Plans, quotas, mock checkout
│   │   ├── oauth.py          # Google & GitHub OAuth
│   │   ├── tickets.py        # Support ticket system
│   │   ├── ai_generator.py   # AI code generation
│   │   └── ...
│   ├── services/             # Business logic layer
│   ├── middleware/           # Auth, CSRF, RBAC, rate limiting
│   ├── utils/                # MongoDB helpers, email, AI review
│   ├── config/               # Configuration classes
│   └── requirements.txt
├── frontend/                 # React SPA
│   ├── src/
│   │   ├── components/       # All page components
│   │   ├── contexts/         # Auth & Theme context providers
│   │   ├── services/api.js   # Axios API client
│   │   └── styles/           # Design system CSS
│   └── package.json
├── .env                      # Environment variables (never commit)
└── README.md
```

---

## Environment Setup

### 1. Clone and enter the project

```bash
git clone <your-repo-url>
cd code_reviewer
```

### 2. Copy and fill in the environment file

The `.env` file lives at the **root** of the project (not inside `backend/`).

```bash
cp .env.example .env
```

Open `.env` and fill in the required values (see [Environment Variables Reference](#environment-variables-reference)).

**Minimum required values to get started:**

```env
MONGODB_URI=mongodb+srv://<user>:<password>@cluster0.xxxxx.mongodb.net/?appName=Cluster0
MONGODB_DB_NAME=ai_code_reviewer
GROQ_API_KEY=gsk_...
SECRET_KEY=any-long-random-string
JWT_SECRET_KEY=another-long-random-string
```

---

## Running Locally

### Backend

```bash
cd backend

# Create and activate a virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run the development server
python app.py
```

The API will be available at `http://localhost:5000`.

### Frontend

Open a **new terminal**:

```bash
cd frontend
npm install
npm start
```

The React app will open at `http://localhost:3000`.

---

## First-Time Setup

### 1. Create the first admin account

Register normally through the UI at `/register`, then promote the account to admin directly in MongoDB:

```js
// MongoDB Atlas → Browse Collections → ai_code_reviewer → users
db.users.updateOne(
  { email: "your@email.com" },
  { $set: { role: "admin" } }
)
```

### 2. Set up MongoDB indexes (recommended for performance)

```bash
cd backend
python setup_indexes.py
```

### 3. Verify everything is working

- Visit `http://localhost:3000/register` → create an account → login
- Go to **Code Editor** → paste some code → click **Submit for AI Review**
- The review results stream back in real time

---

## Feature Guide

### Authentication

| Feature | How to use |
|---|---|
| Email / Password | Register at `/register`, login at `/login` |
| Google OAuth | Click "Continue with Google" on the login page |
| GitHub OAuth | Click "Continue with GitHub" on the login page |
| Forgot password | Click "Forgot password?" → enter email → check inbox for reset link |
| Account lockout | After 5 failed login attempts, account is locked for 15 minutes |

> **OAuth setup**: Register callback URLs in your provider consoles before enabling social login. See [Environment Variables Reference](#environment-variables-reference) for the exact callback URLs.

---

### Code Review

1. Go to **Code Editor** (`/editor`)
2. Paste your code or upload a file (`.py`, `.js`, `.ts`, `.java`, `.cpp`, `.html`, `.css`, `.sql`)
3. Select **Language** and **Review Type**:

   | Type | What it checks |
   |---|---|
   | Quick | Code quality, readability, naming, basic issues |
   | Deep | Architecture, patterns, detailed line-by-line analysis |
   | Security | Vulnerabilities, OWASP Top 10, injection risks |
   | Performance | Bottlenecks, algorithmic complexity, memory usage |
   | Bug Fix | Logic errors, edge cases, runtime issues |

4. Click **Submit for AI Review** — results stream back in real time via SSE
5. The **Results page** shows:
   - Scorecard (code quality, security, performance, maintainability)
   - Suggestions with severity levels (critical / high / medium / low)
   - Detailed explanations and code examples
   - Predictive analytics
6. Download a **PDF report** (Pro/Premium plans) or copy a **Share link**

**Free tier daily quotas:**

| Review Type | Free Limit |
|---|---|
| Quick | 10 / day |
| Deep | 5 / day |
| Security | 3 / day |
| Performance | 2 / day |

---

### Review History

Go to **Review History** (`/review-history`) to:

- Filter reviews by status: **Reviewed**, **Pending**, **Failed**
- Sort by date, title, or language
- **Retry** a failed review at no quota cost
- **Share** a completed review — copies a public link to clipboard
- **Re-submit** code from a previous review to the editor

---

### AI Assistant & Generator

| Feature | Location | Description |
|---|---|---|
| AI Chat | `/chat` | Ask questions about your code, get explanations |
| AI Code Generator | `/ai-generator` | Generate code from natural language prompts |
| UI Code Generator | `/ui-generator` | Generate React / HTML UI components |
| Color Palette | `/color-palette` | Generate design color palettes with AI |

---

### GitHub Integration

#### Connect your GitHub account

1. Go to **Settings** → connect a GitHub personal access token, or log in with GitHub OAuth
2. Your repositories will appear in the GitHub section

#### Review a Pull Request manually

```http
POST /api/github/review-request
Content-Type: application/json
Authorization: Bearer <token>

{
  "owner": "username",
  "repo": "repository-name",
  "pr_number": 42,
  "review_type": "security"
}
```

The backend fetches the PR diff (up to 40 KB), runs the AI review, and returns results.

#### Webhook — auto-review on PR open

1. In your GitHub repo → **Settings → Webhooks → Add webhook**
2. **Payload URL**: `https://your-backend.com/api/github/webhook`
3. **Content type**: `application/json`
4. **Secret**: same value as `GITHUB_WEBHOOK_SECRET` in your `.env`
5. **Events**: select **Pull requests**

Every time a PR is opened or updated, a review runs automatically.

---

### Subscription & Billing

Plans are available at `/subscription`:

| Plan | Price | Monthly Reviews | Features |
|---|---|---|---|
| **Free** | $0 | 10 quick/day | Quick reviews |
| **Pro** | $29/month | 100 | Deep, Security, PDF reports, Priority support |
| **Premium** | $79/month | 1,000 | All types, API access, Dedicated support |

> **Note**: The checkout is a **demo/mock** — no real payment is processed. Clicking "Pay" upgrades your plan directly in the database for testing purposes.

View current usage, quota, and invoice history in the Subscription page.

---

### Support Tickets

- **Submit a ticket**: `/submit-ticket` or via the "Support Tickets" sidebar link
- **View your tickets**: `/my-tickets`
- **Admins** manage all tickets at `/admin/tickets`

---

### Admin Panel

Accessible only to users with `role: admin`. Log in as admin and navigate to `/admin`.

| Section | Description |
|---|---|
| Dashboard | System health, active users, review counts |
| User Management | View all users, edit roles, activate/deactivate accounts |
| Analytics | Usage statistics, review volume, plan distribution |
| Ticket Management | Read and respond to support tickets |
| Live Logs | Real-time server event stream (SSE) |
| Watchdog | Manually trigger cleanup of stuck/hung reviews |

**To change a user's role**, go to User Management → find the user → change their Role.

---

## Role System

| Role | Access Level |
|---|---|
| `user` | Submit reviews, use AI tools, manage own data, subscription |
| `developer` | Everything above + Bug Reports page, Analytics access |
| `admin` | Everything above + User Management, Admin Panel, Live Logs |

Role hierarchy is enforced server-side: an `admin` token satisfies all `developer` and `user` requirements automatically.

---

## API Overview

All routes are prefixed with `/api`. Authenticated routes require:

```
Authorization: Bearer <access_token>
```

| Prefix | Description |
|---|---|
| `/api/auth` | Register, login, token refresh, password reset, CSRF token |
| `/api/oauth` | Google & GitHub OAuth 2.0 flow |
| `/api/reviews` | Submit code, get results, retry, share, download report |
| `/api/admin` | Admin CRUD operations (requires `admin` role) |
| `/api/github` | Repository browser, PR review, webhooks |
| `/api/subscription` | Plans, quota check, invoices, mock checkout |
| `/api/tickets` | Submit and manage support tickets |
| `/api/notifications` | User notification inbox |
| `/api/ai-generator` | AI code & text generation |
| `/api/ui-generator` | AI UI component generation |
| `/api/projects` | Project management |
| `/api/bugs` | Bug reports (developer+ role) |

---

## Environment Variables Reference

| Variable | Required | Description |
|---|---|---|
| `MONGODB_URI` | **Yes** | MongoDB Atlas connection string |
| `MONGODB_DB_NAME` | **Yes** | Database name (e.g. `ai_code_reviewer`) |
| `GROQ_API_KEY` | **Yes** | Groq API key for AI reviews |
| `SECRET_KEY` | **Yes** | Flask session secret (any long random string) |
| `JWT_SECRET_KEY` | **Yes** | JWT signing key (any long random string) |
| `REDIS_URL` | No | Redis connection URL — falls back to in-memory if not set |
| `GOOGLE_OAUTH_CLIENT_ID` | No | Google Cloud Console OAuth 2.0 client ID |
| `GOOGLE_OAUTH_CLIENT_SECRET` | No | Google Cloud Console OAuth 2.0 client secret |
| `GITHUB_OAUTH_CLIENT_ID` | No | GitHub OAuth App client ID |
| `GITHUB_OAUTH_CLIENT_SECRET` | No | GitHub OAuth App client secret |
| `GITHUB_WEBHOOK_SECRET` | No | HMAC secret for verifying GitHub webhook payloads |
| `SMTP_HOST` | No | SMTP server hostname (e.g. `smtp.gmail.com`) |
| `SMTP_PORT` | No | SMTP port — `587` for TLS |
| `SMTP_USER` | No | Sending email address |
| `SMTP_PASSWORD` | No | Gmail app password (16 characters, no spaces) |
| `FRONTEND_URL` | No | Full URL of the frontend — used in OAuth redirects and emails |
| `SENTRY_DSN` | No | Sentry DSN for error tracking (leave blank to disable) |
| `CORS_ORIGINS` | No | Comma-separated allowed origins |
| `FLASK_ENV` | No | `development` or `production` |
| `LOG_LEVEL` | No | `DEBUG`, `INFO`, `WARNING`, or `ERROR` |

**OAuth callback URLs to register in provider consoles:**

| Provider | Callback URL |
|---|---|
| Google Cloud Console | `http://localhost:5000/api/oauth/callback/google` |
| GitHub OAuth App | `http://localhost:5000/api/oauth/callback/github` |

For production, replace `http://localhost:5000` with your deployed backend URL.

---

## Deployment

### Frontend → Vercel

1. Push the project to GitHub
2. Import the repo in [vercel.com](https://vercel.com)
3. Set the root directory to `frontend`
4. Add environment variable: `REACT_APP_API_URL=https://your-backend.com/api`
5. Deploy

### Backend → Gunicorn (any cloud host)

```bash
cd backend
gunicorn app:app --workers 4 --bind 0.0.0.0:5000
```

Set all `.env` variables as environment variables on your hosting platform. The app reads them at startup via `python-dotenv`.

---

## Troubleshooting

**CORS error in the browser console**
> Add `http://localhost:3000` (and your production frontend URL) to `CORS_ORIGINS` in `.env`.

**401 Unauthorized on every request after login**
> Ensure `JWT_SECRET_KEY` has not changed between restarts. Check that the frontend's `REACT_APP_API_URL` points to the correct backend port.

**Reviews stuck on "Pending" forever**
> The AI worker runs in a background thread — check backend terminal output for errors. Admin users can trigger a manual cleanup: **Admin Panel → Watchdog → Run Check**.

**MongoDB connection timeout**
> Whitelist your IP in MongoDB Atlas → **Network Access → Add IP Address**. For development, allow all IPs: `0.0.0.0/0`.

**OAuth redirects fail or loop**
> Verify that `FRONTEND_URL` and `OAUTH_REDIRECT_URI` in `.env` match exactly what is registered in Google Cloud Console / GitHub OAuth Apps settings.

**Email not sending**
> Use a Gmail **App Password** — enable 2-Step Verification first, then generate one at `myaccount.google.com → Security → App Passwords`. Set `SMTP_PASSWORD` to the 16-character app password (remove spaces).

**"Invalid CSRF token" errors on POST requests**
> This usually means the `csrf_token` cookie expired. The frontend auto-refreshes it — hard-reload the page to get a fresh cookie.
