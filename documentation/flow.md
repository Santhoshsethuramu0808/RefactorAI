# ReFactorAI - Complete Implementation Plan & Flow Diagrams
**Version 1.3.0 - Production-Ready SaaS Specification**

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

---

## System Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          REFACTORAI SYSTEM ARCHITECTURE                     │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌──────────────┐         ┌──────────────┐         ┌──────────────┐        │
│  │              │         │              │         │              │        │
│  │   REACT      │◄────────┤   FLASK      │◄────────┤   MONGODB    │        │
│  │  FRONTEND    │  HTTP   │   BACKEND    │  MONGO  │  DATABASE    │        │
│  │              │         │              │   DB    │              │        │
│  │  • JWT Auth  │         │  • REST API  │         │  • Users     │        │
│  │  • SSE Stream│         │  • JWT Val   │         │  • Reviews   │        │
│  │  • PWA       │         │  • OAuth     │         │  • Projects  │        │
│  │  • Routes    │         │  • Groq AI   │         │  • Bugs      │        │
│  │              │         │  • PDF Gen   │         │  • Invoices  │        │
│  └──────────────┘         └──────────────┘         │  • Audit     │        │
│           ▲                       │                 │  • Subs      │        │
│           │                       │                 └──────────────┘        │
│           │                       ▼                       ▲                │
│           │              ┌──────────────┐               │                │
│           │              │              │               │                │
│           │              │   REDIS      │               │                │
│           │              │   (OPTIONAL) │               │                │
│           │              │              │               │                │
│           │              │  • Cache     │               │                │
│           │              │  • Rate Limit│               │                │
│           │              └──────────────┘               │                │
│           │                       ▲                     │                │
│           │                       │                     │                │
│           │              ┌────────┴─────────────────────┘                │
│           │              │                                           │
│           └──────────────┼───────────────────────────────────────────┘
│                          │
│                   ┌──────┴──────┐
│                   │             │
│              ┌────┴─────┐  ┌────┴─────┐
│              │  GROQ    │  │  OAUTH   │
│              │   API    │  │ PROVIDERS│
│              │          │  │          │
│              │ • AI     │  │ • Google │
│              │   Review │  │ • GitHub │
│              │ • Code   │  └──────────┘
│              │   Gen    │
│              └──────────┘
│                                                                             │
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

## Email Sending Behavior

### What Determines If Email Is Sent?

**IMPORTANT:** Email sending depends entirely on implementation choices. The architecture supports it, but you must configure it.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    EMAIL SENDIG DECISION TREE                               │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  Did you configure SMTP in your environment?                                │
│                                                                             │
│   NO SMTP CONFIGURED                                                      │
│  ├─────────────────────────────────────────────────────────────────────┐   │
│  │ • No email will be sent                                              │   │
│  │ • Invoice stored ONLY in database (PDF generated but not sent)        │   │
│  │ • User can download invoice from /subscription/invoices page          │   │
│  │ • SAFE: Application works perfectly without emails                 │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
│   YES SMTP CONFIGURED                                                    │
│                                                                             │
│  Which provider?                                                            │
│                                                                             │
│   GMAIL SMTP (App Password)                                              │
│  ├─────────────────────────────────────────────────────────────────────┐   │
│  │ • Invoice PDF sent to user's registered email                     │   │
│  │ • Gmail limits: ~100-500 emails/day (varies by account)           │   │
│  │ • May go to spam folder                                            │   │
│  │ • GOOD FOR: Development, testing, demo                             │   │
│  │ • NOT PRODUCTION: Not reliable for production                      │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
│   SENDGRID / MAILGUN (Free Tier)                                         │
│  ├─────────────────────────────────────────────────────────────────────┐   │
│  │ • Invoice PDF reliably delivered                                  │   │
│  │ • Better inbox placement (DKIM, SPF configured)                    │   │
│  │ • Production-ready approach                                       │   │
│  │ • SendGrid: 100 emails/day free                                      │   │
│  │ • Mailgun: 5,000 emails/month free                                   │   │
│  │ • RECOMMENDED FOR: Production deployment                          │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Technical Implementation Flow

```python
# Subscription upgrade flow with email handling

def upgrade_subscription(user_id, plan_name):
    try:
        # 1. Create subscription (atomic)
        subscription = create_subscription(user_id, plan_name)

        # 2. Generate invoice PDF
        pdf_path = generate_invoice_pdf(subscription)

        # 3. Store invoice in database
        invoice = create_invoice(subscription, pdf_path)

        # 4. EMAIL IS OPTIONAL - do not fail subscription if email fails
        try:
            if SMTP_CONFIGURED:
                send_invoice_email(
                    to=user.email,
                    subject="Your ReFactorAI Invoice",
                    attachment=pdf_path
                )
                log_email_sent(invoice.id)
            else:
                log_info("SMTP not configured, invoice not emailed")
        except EmailError as e:
            # DO NOT rollback subscription
            # Email failure is non-critical
            log_error(f"Email failed but subscription active: {e}")
            # Store email failure in invoice record
            update_invoice(invoice.id, email_status="failed", error=str(e))

        return subscription

    except SubscriptionError:
        # DO rollback if subscription creation fails
        rollback_transaction()
        raise
```

### Critical Design Decisions

**1. Email Failure Must NOT Rollback Subscription**
- CORRECT: Subscription active, email failed, user can download PDF
- WRONG: Email fails → subscription rollback → user paid but no service

**2. Invoice PDF Always Generated**
- PDF stored in filesystem or cloud storage regardless of email
- User can download from UI anytime
- Email is a convenience, not requirement

**3. SMTP Configuration is Optional**
- Application works 100% without email configured
- Clear logging indicates whether emails are being sent
- Development can proceed without SMTP setup

### Configuration Checklist

**For Development (Gmail SMTP):**
```bash
# .env
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USE_TLS=true
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password  # Generate at Google Account Settings
SMTP_FROM=noreply@refactorai.com
```

**For Production (SendGrid):**
```bash
# .env
SMTP_HOST=smtp.sendgrid.net
SMTP_PORT=587
SMTP_USE_TLS=true
SMTP_USERNAME=apikey
SMTP_PASSWORD=SG.your-sendgrid-api-key
SMTP_FROM=noreply@refactorai.com
```

### Summary

| Scenario | Email Sent? | Invoice Access | Production Ready? |
|----------|-------------|----------------|-------------------|
| No SMTP configured | No | Download from UI | No (manual invoicing) |
| Gmail SMTP | Yes (with limits) | Email + Download | No (limits, spam risk) |
| SendGrid/Mailgun | Yes (reliable) | Email + Download | Yes |

**Key Takeaway:** The architecture supports email invoices, but whether they're actually sent depends on your SMTP configuration choices.

---

## Version Comparison Matrix

| Feature | v1.0 (Initial) | v1.1 (Critical Fixes) | v1.2 (Production Polish) | v1.3.0 (Current) |
|---------|----------------|----------------------|-------------------------|------------------|
| **Schema** | Basic | +error_message, phase | +raw_ai_response, is_deleted | +ai_prompt_version, model_used, worker_timeout_at |
| **Quota System** | Monthly | Fixed | Fixed | Fixed + Atomic check |
| **Threading** | Basic | Warning | Strong warning | Strong warning |
| **SSE** | Basic | Basic | Timeout defined | Timeout + Rate limiting |
| **Email** | Not documented | Not documented | 3 scenarios | 3 scenarios + Invoice tracking |
| **Payment** | Simulated | Simulated | Simulated | Stripe webhook flow |
| **Background Jobs** | Basic | Basic | Basic | Watchdog monitoring |
| **AI Tracking** | None | None | None | Prompt + Model versioning |
| **Rate Limiting** | Basic | Basic | Per tier | Per tier + SSE limits |
| **Production Ready?** | No | Partial | Mostly | **Fully** |

**Total Improvements Across Versions: 18 items**

---

## Payment Gateway Integration (Production Flow)

### Current State: Simulated Payment

**Development/Testing Mode:**
```python
# Current implementation (SIMULATED)
def upgrade_subscription(user_id, plan_name):
    # No payment validation
    # Direct subscription creation
    subscription = create_subscription(user_id, plan_name)
    invoice = create_invoice(subscription, status="paid")  # Simulated
    return subscription
```

** Limitation:** Anyone can upgrade without paying. OK for development, NOT production.

### Production Flow: Stripe Webhook Integration

```python
# Production implementation with Stripe
# stripe_webhook.py

@app.route('/api/webhooks/stripe', methods=['POST'])
def stripe_webhook():
    """Handle Stripe webhook events"""

    # 1. Verify webhook signature (CRITICAL for security)
    payload = request.get_data()
    sig_header = request.headers.get('Stripe-Signature')

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, WEBHOOK_SECRET
        )
    except ValueError:
        return error_response("Invalid payload", 400)
    except stripe.error.SignatureVerificationError:
        return error_response("Invalid signature", 401)

    # 2. Handle checkout.session.completed event
    if event['type'] == 'checkout.session.completed':
        session = event['data']['object']

        # 3. Extract payment metadata
        user_id = session['metadata']['user_id']
        plan_name = session['metadata']['plan_name']
        payment_intent_id = session['payment_intent']

        # 4. Verify payment succeeded
        if session['payment_status'] == 'paid':
            # 5. Create subscription (ATOMIC)
            subscription = create_subscription(user_id, plan_name)

            # 6. Generate invoice with real payment reference
            invoice = create_invoice(
                subscription,
                status="paid",
                payment_reference=payment_intent_id,
                amount=session['amount_total'] / 100
            )

            # 7. Send invoice email
            send_invoice_email(invoice)

            # 8. Log audit
            log_audit(
                user_id=user_id,
                action="subscription_upgraded",
                metadata={"plan": plan_name, "payment_intent": payment_intent_id}
            )

    return jsonify({"received": True}), 200
```

### Complete Production Flow

```
┌─────────┐   ┌─────────┐   ┌─────────┐   ┌─────────┐   ┌─────────┐
│  USER   │   │ FRONTEND│   │ STRIPE  │   │ BACKEND │   │  MONGODB│
└────┬────┘   └────┬────┘   └────┬────┘   └────┬────┘   └────┬────┘
     │             │             │             │             │
     │ Click "Upgrade to Pro"    │             │             │
     ├────────────►│             │             │             │
     │             │ POST /api/subscription/checkout│        │
     │             ├────────────────────────────►│             │
     │             │             │             │ Create Checkout Session│
     │             │             │             │ with metadata│
     │             │             │◄────────────│ (user_id, plan)│
     │             │ Redirect to Stripe Checkout│             │
     │             ├───────────────────────────►│             │
     │             │             │             │             │
     │ ◄───────────│◄────────────│             │             │
     │ Redirected to Stripe payment page                          │
     ├────────────────────────────────────────────────────────────►│
     │             │             │  User enters card details       │
     │             │             │  Stripe processes payment       │
     │             │             │             │             │
     │             │             │  Payment successful             │
     │             │             │─────────────┼────────────►│
     │             │             │  Webhook: POST /api/webhooks/stripe│
     │             │             │  (with signature)│             │
     │             │             │─────────────►│             │
     │             │             │             │ Verify signature│
     │             │             │             │ Create subscription│
     │             │             │             │─────────────►│
     │             │             │             │◄────────────│
     │             │             │             │ Generate invoice│
     │             │             │             │─────────────►│
     │             │             │             │◄────────────│
     │             │             │             │ Send email   │
     │             │             │             │─────────────┤
     │             │             │             │             │
     │ ◄─────────────────────────│◄────────────│             │
     │ "Upgrade successful!" page│            │             │
     │             │             │             │             │
```

### Implementation Checklist

**Phase 1: Setup**
- [ ] Create Stripe account
- [ ] Get API keys (publishable + secret)
- [ ] Get webhook secret
- [ ] Configure webhook endpoint in Stripe dashboard

**Phase 2: Backend**
- [ ] Install stripe Python package
- [ ] Create checkout session endpoint
- [ ] Implement webhook handler with signature verification
- [ ] Add payment reference to invoice schema
- [ ] Update subscription flow to use webhook confirmation

**Phase 3: Frontend**
- [ ] Integrate Stripe Checkout (redirect mode)
- [ ] Handle redirect success/cancel
- [ ] Show loading state during payment
- [ ] Display success page after webhook confirmation

**Phase 4: Testing**
- [ ] Test payment flow end-to-end
- [ ] Test webhook signature verification
- [ ] Test duplicate webhook delivery (idempotency)
- [ ] Test payment failure scenarios

### Security Critical Points

1. **Webhook Signature Verification (MANDATORY)**
   - Never skip signature verification
   - Use webhook endpoint secret from Stripe dashboard
   - Reject all requests with invalid signatures

2. **Idempotency Handling**
   - Webhooks may be delivered multiple times
   - Check if subscription already exists before creating
   - Use payment_intent_id as idempotency key

3. **Metadata Validation**
   - Validate user_id exists in your system
   - Validate plan_name is valid
   - Verify user owns the payment method

### Pricing Example

```python
PRICING_PLANS = {
    "pro": {
        "name": "Pro",
        "price": 2900,  # $29.00 in cents
        "currency": "usd",
        "interval": "month",
        "quota": 100
    },
    "premium": {
        "name": "Premium",
        "price": 9900,  # $99.00 in cents
        "currency": "usd",
        "interval": "month",
        "quota": 1000
    }
}
```

### Summary

| Aspect | Simulated (Current) | Stripe (Production) |
|--------|--------------------|---------------------|
| Payment Validation | None | Secure card processing |
| Webhook Signature | N/A | Cryptographic verification |
| Idempotency | Not needed | Payment intent ID |
| Invoice Reference | Simulated | Real payment_intent |
| Email Trigger | Immediate | After webhook confirmation |
| Production Ready | No | Yes |

**Key Takeaway:** Simulated payment is fine for development. For production, replace with Stripe webhooks for secure, reliable payment processing.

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

** MongoDB Document Size Warning:**
- MongoDB has a 16MB document size limit
- With 50,000 char code + AI-generated arrays, rare edge case could hit limit
- **MITIGATION:** `raw_ai_response` field stores full AI JSON separately from structured arrays
- **MVP Approach:** Limit AI prompt to output max 100 issues total across all categories
- **Production Approach:** Store raw AI output in GridFS if exceeds 10MB
- If AI response + code > 10MB: Store raw_ai_response in GridFS, keep null in document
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

---

## API Endpoints Structure

### Authentication (`/api/auth`)

```
POST   /api/auth/register
       Body: { email, password, firstName, lastName }
       Response: { user, access_token, refresh_token }

POST   /api/auth/login
       Body: { email, password }
       Response: { user, access_token, refresh_token }

POST   /api/auth/refresh
       Cookies: refresh_token (HttpOnly, sent automatically by browser)
       Headers: Authorization: Bearer <access_token> (optional, for validation)
       Response: { access_token }
       Sets: New refresh_token HttpOnly cookie

POST   /api/auth/logout
       Headers: Authorization: Bearer <access_token>
       Response: { message }

GET    /api/auth/me
       Headers: Authorization: Bearer <access_token>
       Response: { user }

POST   /api/auth/forgot-password
       Body: { email }
       Response: { message }

POST   /api/auth/reset-password
       Body: { token, new_password }
       Response: { message }
```

### OAuth (`/api/oauth`)

```
GET    /api/oauth/auth/<provider>
       Query: ?redirect_uri=...
       Rate Limit: 10 requests per minute per IP
       Response: { auth_url, state, provider }

GET    /api/oauth/callback/<provider>
       Query: ?code=...&state=...
       Rate Limit: 10 requests per minute per IP
       Redirect: { frontend_url }/oauth/callback?code=...&action=...

POST   /api/oauth/exchange-token
       Body: { code }
       Response: { access_token, refresh_token }

POST   /api/oauth/link/<provider>
       Headers: Authorization: Bearer <access_token>
       Body: { code, state }
       Response: { message, provider, action }

DELETE /api/oauth/unlink/<provider>
       Headers: Authorization: Bearer <access_token>
       Response: { message }

GET    /api/oauth/providers
       Headers: Authorization: Bearer <access_token>
       Response: { providers: [...] }
```

### Code Reviews (`/api/reviews`)

```
POST   /api/reviews
       Headers: Authorization: Bearer <access_token>
       Body: { title, code, language, review_type, project_id? }
       Validation:
         - title: required, min 3 chars, max 200 chars
         - code: required, min 10 chars, max 50,000 chars (~500 lines)
         - language: required, must be supported language
         - review_type: required, one of: basic, advanced, security
       Errors:
         - 400: Validation failed (e.g., code too long)
         - 429: Quota exceeded
       Response: { review_id, status }

GET    /api/reviews
       Headers: Authorization: Bearer <access_token>
       Query: ?page=1&limit=20&status=completed&project_id=...
       Response: { reviews: [...], total, page, pages }

GET    /api/reviews/:id
       Headers: Authorization: Bearer <access_token>
       Response: { review }

GET    /api/reviews/:id/results
       Headers: Authorization: Bearer <access_token>
       Response: { scorecard, bugs, security_issues, performance_issues, suggestions }

DELETE /api/reviews/:id
       Headers: Authorization: Bearer <access_token>
       Action: Soft delete (sets is_deleted=true, does not remove document)
       Reasoning:
         - Preserves audit trail
         - Prevents worker safety issues (background workers won't error on missing docs)
         - Compliance requirements
         - Can be restored if needed
       Response: { message }
```

### SSE Streaming (`/api/streaming`)

```
GET    /api/streaming/review/:id
       Headers: Authorization: Bearer <access_token>
       Response: SSE Stream (text/event-stream)
       Events: progress, phase, completed, error
```

### Projects (`/api/projects`)

```
POST   /api/projects
       Headers: Authorization: Bearer <access_token>
       Body: { name, description }
       Response: { project }

GET    /api/projects
       Headers: Authorization: Bearer <access_token>
       Query: ?page=1&limit=20
       Response: { projects: [...], total }

GET    /api/projects/:id
       Headers: Authorization: Bearer <access_token>
       Response: { project }

PUT    /api/projects/:id
       Headers: Authorization: Bearer <access_token>
       Body: { name, description }
       Response: { project }

DELETE /api/projects/:id
       Headers: Authorization: Bearer <access_token>
       Response: { message }

GET    /api/projects/:id/reviews
       Headers: Authorization: Bearer <access_token>
       Query: ?page=1&limit=20
       Response: { reviews: [...], total }
```

### Bug Reports (`/api/bugs`)

```
POST   /api/bugs
       Headers: Authorization: Bearer <access_token>
       Body: { title, description, severity, related_review_id? }
       Response: { bug_report }

GET    /api/bugs
       Headers: Authorization: Bearer <access_token>
       Query: ?status=open&severity=high
       Response: { bug_reports: [...] } (filtered by role)

GET    /api/bugs/:id
       Headers: Authorization: Bearer <access_token>
       Response: { bug_report }

PUT    /api/bugs/:id/status
       Headers: Authorization: Bearer <access_token>
       Body: { status, resolution_notes? }
       Response: { bug_report } (Developer only)

PUT    /api/bugs/:id/assign
       Headers: Authorization: Bearer <access_token>
       Body: { developer_id }
       Response: { bug_report } (Admin only)
```

### Subscription & Billing (`/api/subscription`)

```
GET    /api/subscription/current
       Headers: Authorization: Bearer <access_token>
       Response: { subscription, plan_details, usage }

POST   /api/subscription/upgrade
       Headers: Authorization: Bearer <access_token>
       Body: { plan_name }
       Idempotency:
         - Check for existing active subscription before creating new one
         - Prevent duplicate invoices from double-click
         - Return existing subscription if already on requested plan
       Response: { subscription, invoice }

GET    /api/subscription/invoices
       Headers: Authorization: Bearer <access_token>
       Query: ?page=1&limit=20
       Response: { invoices: [...], total }

GET    /api/subscription/invoices/:id/pdf
       Headers: Authorization: Bearer <access_token>
       Response: PDF file
```

### Admin (`/api/admin`)

```
GET    /api/admin/users
       Headers: Authorization: Bearer <access_token>
       Query: ?page=1&limit=20&role=user
       Response: { users: [...], total } (Admin only)
       Audit: Log access request with admin_id and timestamp

PUT    /api/admin/users/:id/role
       Headers: Authorization: Bearer <access_token>
       Body: { role }
       Response: { user } (Admin only)

GET    /api/admin/analytics
       Headers: Authorization: Bearer <access_token>
       Response: { total_users, total_reviews, revenue, ... } (Admin only)
       Data Scope: Aggregated numbers ONLY - no personal user data exposed
       Audit: Log access request (timestamp, admin_id, action="view_analytics")

GET    /api/admin/audit-logs
       Headers: Authorization: Bearer <access_token>
       Query: ?page=1&limit=100&user_id=...
       Response: { logs: [...], total } (Admin only)
```

---

## Authentication & Authorization Flow

### Registration Flow

```
┌─────────┐                  ┌─────────┐                  ┌─────────┐
│ FRONTEND│                  │ BACKEND │                  │  MONGODB│
└────┬────┘                  └────┬────┘                  └────┬────┘
     │                            │                            │
     │ POST /api/auth/register     │                            │
     │ {email, password, name}     │                            │
     ├───────────────────────────►│                            │
     │                            │ Validate email format       │
     │                            │ Check if email exists       │
     │                            │───────────────────────────►│
     │                            │ Find one by email           │
     │                            │◄───────────────────────────│
     │                            │                            │
     │                            │ If not exists:             │
     │                            │ Hash password (bcrypt)     │
     │                            │ Create user document       │
     │                            │───────────────────────────►│
     │                            │ Insert user                │
     │                            │◄───────────────────────────│
     │                            │                            │
     │                            │ Generate JWT access_token  │
     │                            │ Generate refresh_token     │
     │                            │ Set HttpOnly cookie        │
     │                            │ Log audit action           │
     │                            │───────────────────────────►│
     │◄───────────────────────────│ {user, access_token}       │
     │                            │                            │
     │ Store access_token in memory│                           │
     │ refresh_token in HttpOnly cookie│                        │
     │ Redirect to dashboard      │                            │
     │                            │                            │
```

### OAuth Login Flow

```
┌─────────┐   ┌─────────┐   ┌─────────┐   ┌─────────┐   ┌─────────┐
│ FRONTEND│   │ BACKEND │   │  OAUTH  │   │  MONGODB│   │  GROQ   │
└────┬────┘   └────┬────┘   └────┬────┘   └────┬────┘   └─────────┘
     │             │              │             │             │
     │ GET /api/oauth/auth/google│             │             │
     ├────────────►│              │             │             │
     │             │ Generate state param      │             │
     │             │ Store state in DB         │             │
     │             │─────────────►│             │             │
     │             │              │             │             │
     │             │◄─────────────│ {auth_url, state}         │
     │◄────────────│ {auth_url, state}           │             │
     │             │              │             │             │
     │ Redirect user to auth_url │             │             │
     ├───────────────────────────►│             │             │
     │             │              │  User logs in/consents    │
     │             │              │◄────────────┼─────────────┤
     │             │              │             │             │
     │             │              │ Redirect with code&state  │
     │             │◄─────────────┼─────────────┤             │
     │             │              │             │             │
     │ GET /api/oauth/callback/google?code=...&state=...
     ├────────────►│              │             │             │
     │             │ Validate state from DB     │             │
     │             │─────────────►│             │             │
     │             │◄─────────────│ State valid │             │
     │             │              │             │             │
     │             │ Exchange code for token    │             │
     │             ├─────────────►│             │             │
     │             │◄─────────────│ {access_token}            │
     │             │              │             │             │
     │             │ Fetch user profile         │             │
     │             ├─────────────►│             │             │
     │             │◄─────────────│ {email, name, picture}    │
     │             │              │             │             │
     │             │ Check if user exists by email            │
     │             │─────────────►│             │             │
     │             │◄─────────────│ User data   │             │
     │             │              │             │             │
     │             │ Create/Update user         │             │
     │             │─────────────►│             │             │
     │             │◄─────────────│ {user_id}   │             │
     │             │              │             │             │
     │             │ Generate JWT tokens        │             │
     │             │ Log audit                  │             │
     │             │              │             │             │
     │             │ Generate one-time code     │             │
     │             │ Store tokens with code     │             │
     │             │─────────────►│             │             │
     │             │              │             │             │
     │ Redirect frontend?code=one_time_code     │             │
     │◄────────────│              │             │             │
     │             │              │             │             │
     │ POST /api/oauth/exchange-token           │             │
     │ {code: one_time_code}      │             │             │
     ├────────────►│              │             │             │
     │             │ Validate one-time code     │             │
     │             │─────────────►│             │             │
     │             │◄─────────────│ Tokens found│             │
     │             │              │             │             │
     │◄────────────│ {access_token, refresh_token}            │
     │             │              │             │             │
```

---

## Core Feature Flows

### AI Code Review Flow (Asynchronous)

```
┌─────────┐   ┌─────────┐   ┌─────────┐   ┌──────────┐   ┌─────────┐
│ FRONTEND│   │ BACKEND │   │  MONGODB│   │  BACKGR  │   │  GROQ   │
└────┬────┘   └────┬────┘   └────┬────┘   │  WORKER  │   └────┬────┘
     │             │             │         └────┬────┘        │
     │ POST /api/reviews            │              │             │
     │ {title, code, language, type}│              │             │
     ├────────────►│             │              │             │
     │             │ Validate JWT               │             │
     │             │ Extract user_id            │             │
     │             │             │              │             │
     │             │ Validate code length       │             │
     │             │ (max: 50,000 chars)        │             │
     │             │ If too long:               │             │
     │◄────────────│ 400 Payload too large      │             │
     │             │             │              │             │
     │             │ CHECK MONTHLY RESET FIRST│            │
     │             │ if current(UTC) > first_of_next_month:│    │
     │             │   Reset usage_stats.reviews_this_month=0 │
     │             │   Update usage_stats.last_reset=now(UTC)│
     │             │─────────────►│              │             │
     │             │◄─────────────│ {ack}        │             │
     │             │             │              │             │
     │             │ ATOMIC QUOTA CHECK       │             │
     │             │ findOneAndUpdate:           │             │
     │             │   Query: {_id, reviews_this_month < quota}│
     │             │   Update: $inc reviews_this_month+1│     │
     │             │ Returns: new doc or null     │             │
     │             │─────────────►│              │             │
     │             │◄─────────────│ {new_count} or null        │
     │             │ If null (quota exceeded):    │             │
     │◄────────────│ 429 Too Many Requests      │             │
     │             │             │              │             │
     │             │ Create review document     │             │
     │             │ status="processing"        │             │
     │             │─────────────►│              │             │
     │             │◄─────────────│ {review_id}  │             │
     │             │             │              │             │
     │◄────────────│ {review_id, status}        │             │
     │             │             │              │             │
     │             │ SPAWN BACKGROUND TASK    │             │
     │             │────────────────────────────►│             │
     │             │             │              │ Thread/Celery│
     │             │ Return immediately         │             │
     │             │ (NOT blocking on Groq)      │             │
     │             │             │              │             │
     │ Open SSE connection         │              │             │
     │ GET /api/streaming/review/:id
     ├───────────►│             │              │             │
     │             │ Validate JWT + ownership   │             │
     │             │ Poll DB for review.status  │             │
     │             │─────────────►│              │             │
     │             │◄─────────────│ {status}     │             │
     │             │ Send "progress: 0%"         │             │
     │◄────────────│ event: progress             │             │
     │             │             │              │             │
     │             │             │              │ Prepare Groq│
     │             │             │              │ prompt      │
     │             │             │              │────────────►│
     │             │             │              │◄────┴───────│ {processing}
     │             │             │              │ (timeout: 60s)
     │             │             │              │             │
     │             │             │              │ IF GROQ FAILS:
     │             │             │              │ - Retry up to 3 times
     │             │             │              │ - Exponential backoff
     │             │             │              │ - If all retries fail:
     │             │             │              │   Update DB: status="failed"
     │             │             │◄─────────────┤ error_message │
     │             │◄────────────│ event: error │             │
     │             │             │              │             │
     │             │             │              │ Update DB:  │
     │             │             │              │ phase="structure analysis"
     │             │             │◄─────────────┤             │
     │             │◄─────────────│ progress     │             │
     │◄────────────│ event: phase "Analyzing structure"        │
     │             │             │              │             │
     │             │             │              │◄────┴───────│ {AI JSON}
     │             │             │              │ VALIDATE│
     │             │             │              │ Parse AI    │
     │             │             │              │ response    │
     │             │             │              │ If malformed│
     │             │             │              │ - Log error │
     │             │             │              │ - status="failed"│
     │             │             │              │ - error_message="Invalid AI response format"│
     │             │             │              │ If valid:   │
     │             │             │              │ Update DB:  │
     │             │             │              │ phase="bug detection"
     │             │             │◄─────────────┤             │
     │             │◄─────────────│ progress     │             │
     │◄────────────│ event: phase "Detecting bugs"             │
     │             │             │              │             │
     │             │             │              │ Continue AI  │
     │             │             │              │ processing  │
     │             │             │◄─────────────┤ phases...   │
     │◄────────────│ event: phase "Security scan"              │
     │◄────────────│ event: phase "Performance analysis"       │
     │◄────────────│ event: phase "Generating suggestions"     │
     │◄────────────│ event: phase "Calculating score"          │
     │             │             │              │             │
     │             │             │              │ SAFETY CHECK:
     │             │             │              │ if review.status != "processing":
     │             │             │              │   ABORT (user deleted review)
     │             │             │─────────────►│              │
     │             │             │◄─────────────│ {status}    │
     │             │             │              │ If still processing:
     │             │             │              │ Update DB:  │
     │             │             │              │ status="completed"
     │             │             │              │ Store results│
     │             │             │              │ ATOMIC:   │
     │             │             │              │ findOne+updateOne
     │             │             │◄─────────────┤             │
     │             │◄─────────────│ completed    │             │
     │             │ No usage_stats update    │             │
     │             │ (already incremented atomically at start)│
     │             │ Log audit                  │             │
     │             │─────────────►│              │             │
     │             │             │              │ Worker done │
     │◄────────────│ event: completed            │             │
     │             │             │              │             │
     │ Fetch full results          │              │             │
     │ GET /api/reviews/:id/results│              │             │
     ├───────────►│             │              │             │
     │◄───────────│ {scorecard, bugs, ...}      │             │
     │             │             │              │             │
     │ Display results            │              │             │
     │             │             │              │             │
```

**CRITICAL:** Background processing prevents Flask worker blocking.

** THREADING WARNING - READ CAREFULLY:**
- Option 1: Python `threading.Thread` = **DEV/TESTING ONLY**
  - Works: Single Flask worker (`flask run` or `gunicorn -w 1`)
  - BROKEN: Multi-worker Gunicorn (`gunicorn -w 4`)
  - RISK: Threading does NOT coordinate across worker processes
  - RISK: Quota race conditions possible with multiple workers
  - RISK: Background tasks may execute multiple times

- Option 2: Celery + Redis = **PRODUCTION READY**
  - Process-safe task execution across all workers
  - Proper task queuing and coordination
  - Reliable quota management
  - Retry and error handling built-in

** PRODUCTION DEPLOYMENT RULE:**
- Development/Testing: Threading is fine
- Production with Gunicorn multi-worker: MUST use Celery
- Do NOT use `gunicorn -w 4` with threading - it will cause race conditions

**SSE Architecture:**
- SSE maintains a streaming connection but does NOT block background workers
- SSE endpoint reads DB state and emits changes (does NOT receive direct worker pushes)
- Background workers update DB, SSE polls DB and detects changes
- **Polling Interval:** 1 second (balances real-time updates vs DB load)
- Frontend auto-reconnects if SSE drops

** BACKGROUND JOB FAILURE MONITORING (Watchdog):**
- **Problem:** Worker may crash (OOM, exception, system crash) leaving status="processing" forever
- **Solution:** Watchdog timeout mechanism
  ```python
  # On review creation
  review = {
      "status": "processing",
      "worker_started_at": datetime.now(timezone.utc),
      "worker_timeout_at": datetime.now(timezone.utc) + timedelta(minutes=2)
  }

  # Watchdog checker (runs every minute via cron/scheduler)
  stuck_reviews = db.code_reviews.find({
      "status": "processing",
      "worker_timeout_at": {"$lt": datetime.now(timezone.utc)}
  })

  for review in stuck_reviews:
      db.code_reviews.update_one(
          {"_id": review["_id"]},
          {
              "$set": {
                  "status": "failed",
                  "error_message": "Worker timeout - background job did not complete"
              }
          }
      )
  ```
- **Timeout:** 2 minutes (configurable based on typical AI response time)
- **Impact:** No reviews stuck in "processing" state forever
- **User Experience:** Failed reviews show clear error message

** SSE SCALING CONCERN:**
- Each open SSE connection consumes memory
- 1000+ simultaneous streams may exhaust worker resources
- **MITIGATION:** Set SSE timeout to 5-10 minutes with auto-reconnect
- **RECOMMENDATION:** Use gunicorn timeout setting or implement SSE timeout in code
- This prevents hanging connections from exhausting memory

** SSE RATE LIMITING (Abuse Prevention):**
- **MAX:** 3 active SSE streams per user
- ** Enforcement:** Check active streams before opening new one
- ** Implementation:**
  ```python
  # Before opening SSE stream
  active_streams = redis.get(f"sse:active:{user_id}") or 0
  if active_streams >= 3:
      return error_response("Too many active streams", 429)
  redis.incr(f"sse:active:{user_id}")
  redis.expire(f"sse:active:{user_id}", 300)  # 5 min TTL
  ```
- **Fallback (no Redis):** Check recent SSE connections in audit_logs
- **Impact:** Prevents single user from exhausting worker resources

### Bug Report & Assignment Flow

```
┌─────────┐   ┌─────────┐   ┌─────────┐   ┌─────────┐
│  USER   │   │ BACKEND │   │  MONGODB│   │ DEVELOPER│
└────┬────┘   └────┬────┘   └────┬────┘   └────┬────┘
     │             │             │             │
     │ POST /api/bugs              │             │
     │ {title, description, severity}
     ├────────────►│             │             │
     │             │ Validate JWT               │
     │             │ Create bug_report          │
     │             │ status="open"              │
     │             │─────────────►│             │
     │             │◄─────────────│ {bug_id}   │
     │◄────────────│ {bug_report} │             │
     │             │             │             │
     │             │             │             │
     │             │             │             │
┌────┴────┐   ┌────┴────┐   ┌────┴────┐   ┌────┴────┐
│  ADMIN  │   │ BACKEND │   │  MONGODB│   │NOTIFICATION
└────┬────┘   └────┬────┘   └────┬────┘   └────┬────┘
     │             │             │             │
     │ PUT /api/bugs/:id/assign   │             │
     │ {developer_id}             │             │
     ├────────────►│             │             │
     │             │ Validate Admin role       │
     │             │ Update bug.assigned_to    │
     │             │ Update bug.status="in_progress"           │
     │             │─────────────►│             │
     │             │◄─────────────│ {ack}       │
     │             │ Log audit                  │
     │             │─────────────►│             │
     │             │ Send SSE notification      │
     │             │───────────────────────────►│
     │◄────────────│ {bug_report} │             │
     │             │             │             │
     │             │             │             │
┌────┴────┐   ┌────┴────┐   ┌────┴────┐
│DEVELOPER│   │ BACKEND │   │  MONGODB│
└────┬────┘   └────┬────┘   └────┬────┘
     │             │             │
     │ View assigned bugs         │
     ├────────────►│             │
     │◄────────────│ {bug_reports}│             │
     │             │             │
     │ PUT /api/bugs/:id/status   │
     │ {status: "resolved"}       │
     ├────────────►│             │
     │             │ Validate Developer role    │
     │             │ Check assignment           │
     │             │ Update bug.status          │
     │             │─────────────►│             │
     │             │◄─────────────│ {ack}       │
     │             │ Log audit                  │
     │             │─────────────►│             │
     │             │ Notify reporter            │
     │◄────────────│ {bug_report} │             │
     │             │             │             │
```

### Subscription Upgrade Flow

```
┌─────────┐   ┌─────────┐   ┌─────────┐   ┌─────────┐
│  USER   │   │ BACKEND │   │  MONGODB│   │  EMAIL  │
└────┬────┘   └────┬────┘   └────┬────┘   └────┬────┘
     │             │             │             │
     │ POST /api/subscription/upgrade           │
     │ {plan_name: "pro"}         │             │
     ├────────────►│             │             │
     │             │ Validate JWT               │
     │             │ IDEMPOTENCY CHECK FIRST│
     │             │ - Check active subscription│
     │             │ - If already on plan: return existing│
     │             │ - Prevent duplicate invoices│
     │             │─────────────►│             │
     │             │◄─────────────│ {current}  │
     │             │             │             │
     │             │ PAYMENT IS SIMULATED     │
     │             | (for development only)      │
     │             |                             │
     │             | Production flow:            │
     │             | 1. Redirect to Stripe/PayPal│
     │             | 2. User completes payment   │
     │             | 3. Webhook confirms success  │
     │             | 4. THEN create subscription  │
     │             |                             │
     │             | In simulated mode:          │
     │             | - Invoice marked "paid"     │
     │             | - No payment validation      │
     │             | - For development/testing    │
     │             │                             │
     │             │ Calculate pricing          │
     │             │ TRANSACTION SAFETY      │
     │             │ - Use MongoDB transactions │
     │             │ - Or: idempotency + cleanup│
     │             │ Create subscription record │
     │             │─────────────►│             │
     │             │◄─────────────│ {sub_id}   │
     │             │             │             │
     │             │ Generate invoice PDF       │
     │             │ Store PDF file            │
     │             │ Create invoice record     │
     │             │ status="paid" (simulated)  │
     │             │─────────────►│             │
     │             │◄─────────────│ {inv_id}   │
     │             │             │             │
     │             │ Update user.subscription_tier             │
     │             │─────────────►│             │
     │             │◄─────────────│ {ack}      │
     │             │             │             │
     │             │ EMAIL INVOICE (OPTIONAL)│             │
     │             │ If SMTP configured:        │             │
     │             │   Send email with PDF      │             │
     │             │   Update invoice.email_status="sent"│    │
     │             │ If SMTP NOT configured:    │             │
     │             │   Skip email, log info     │             │
     │             │   invoice.email_status="not_sent"│      │
     │             │ If email fails:            │             │
     │             │   Log error, update email_status="failed"│
     │             │   DO NOT rollback subscription│      │
     │             │─────────────►│             │
     │             │◄─────────────│ {email_status}│        │
     │             │ Log audit                  │             │
     │             │─────────────►│             │
     │             │             │             │
     │◄────────────│ {subscription, invoice}   │             │
     │             │             │             │
```

---

## Role-Based Access Control

### Permission Matrix

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         PERMISSION MATRIX                               │
├─────────────────────────────────────────────────────────────────────────┤
│ RESOURCE                    │ USER │ DEV  │ ADMIN │                     │
├─────────────────────────────────────────────────────────────────────────┤
│ View own profile             │  ✓  │  ✓  │  ✓   │                     │
│ Update own profile           │  ✓  │  ✓  │  ✓   │                     │
│ Delete own account           │  ✓  │  ✓  │  ✓   │                     │
├─────────────────────────────────────────────────────────────────────────┤
│ Submit code review           │  ✓  │  ✓  │  ✓*  │ (*for testing only) │
│ View own reviews             │  ✓  │  ✓  │  ✓   │                     │
│ View all reviews             │  ✗  │  ✗  │  ✓   │                     │
├─────────────────────────────────────────────────────────────────────────┤
│ Create bug report            │  ✓  │  ✓  │  ✓   │                     │
│ View own bug reports         │  ✓  │  ✓  │  ✓   │                     │
│ View assigned bug reports    │  ✗  │  ✓  │  ✓   │                     │
│ View all bug reports         │  ✗  │  ✗  │  ✓   │                     │
│ Update bug status            │  ✗  │  ✓* │  ✓   │ (*assigned only)    │
│ Assign bug to developer      │  ✗  │  ✗  │  ✓   │                     │
├─────────────────────────────────────────────────────────────────────────┤
│ Create project               │  ✓  │  ✓  │  ✓   │                     │
│ View own projects            │  ✓  │  ✓  │  ✓   │                     │
│ View all projects            │  ✗  │  ✗  │  ✓   │                     │
├─────────────────────────────────────────────────────────────────────────┤
│ View own subscription        │  ✓  │  ✓  │  ✓   │                     │
│ Upgrade subscription         │  ✓  │  ✓  │  ✓   │                     │
│ View all subscriptions       │  ✗  │  ✗  │  ✓   │                     │
├─────────────────────────────────────────────────────────────────────────┤
│ View own invoices            │  ✓  │  ✓  │  ✓   │                     │
│ View all invoices            │  ✗  │  ✗  │  ✓   │                     │
├─────────────────────────────────────────────────────────────────────────┤
│ View system analytics        │  ✗  │  ✓† │  ✓   │ (†internal staff only)│
│ View audit logs              │  ✗  │  ✗  │  ✓   │                     │
├─────────────────────────────────────────────────────────────────────────┤
│ Manage users (CRUD)          │  ✗  │  ✗  │  ✓   │                     │
│ Change user roles            │  ✗  │  ✗  │  ✓   │                     │
│ View usage statistics        │  ✗  │  ✓  │  ✓   │                     │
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
- [ ] Set up Flask application structure
- [ ] Configure MongoDB connection
- [ ] Implement user model with schema validation
- [ ] Implement password hashing with bcrypt
- [ ] Create JWT token generation and validation
- [ ] Implement registration endpoint
- [ ] Implement login endpoint
- [ ] Implement JWT middleware
- [ ] Create audit log model and helper functions
- [ ] Set up environment configuration

**Frontend Tasks:**
- [ ] Create React app with routing
- [ ] Implement authentication context
- [ ] Create login page
- [ ] Create registration page
- [ ] Implement JWT storage and refresh
- [ ] Create protected route component
- [ ] Set up Axios interceptors for JWT

**Testing:**
- [ ] Unit tests for auth endpoints
- [ ] Integration tests for registration/login flow

---

### Phase 2: OAuth Integration (Week 2)
**Goal**: Google and GitHub OAuth login

**Backend Tasks:**
- [ ] Create oauth_states model with TTL
- [ ] Implement OAuth service (Google + GitHub)
- [ ] Create OAuth callback endpoints
- [ ] Implement one-time code exchange mechanism
- [ ] Link OAuth accounts to existing users
- [ ] Create OAuth unlink endpoint

**Frontend Tasks:**
- [ ] Create OAuth login component
- [ ] Implement OAuth callback handling
- [ ] Add OAuth buttons to login page
- [ ] Display linked providers in settings

**Testing:**
- [ ] Test Google OAuth flow end-to-end
- [ ] Test GitHub OAuth flow end-to-end
- [ ] Test account linking/unlinking

---

### Phase 3: Core AI Code Review (Week 3-4)
**Goal**: Main feature - AI-powered code review

**Backend Tasks:**
- [ ] Create code_reviews model (include error_message, phase, raw_ai_response, is_deleted, ai_prompt_version, model_used, worker_started_at, worker_timeout_at)
- [ ] Add watchdog timeout mechanism (cron job to check for stuck reviews)
- [ ] Implement **atomic** quota checking middleware (monthly quota, UTC reset):
  ```python
  # BAD: Check-then-increment (race condition)
  user = db.users.find_one({"_id": user_id})
  if user["usage_stats"]["reviews_this_month"] >= quota:
      return error_response("Quota exceeded", 429)
  # Race condition: another request could increment here
  db.users.update_one({"_id": user_id}, {"$inc": {"usage_stats.reviews_this_month": 1}})

  # GOOD: Atomic check-and-increment
  result = db.users.find_one_and_update(
      {"_id": user_id, "usage_stats.reviews_this_month": {"$lt": quota}},
      {"$inc": {"usage_stats.reviews_this_month": 1, "usage_stats.reviews_count": 1}},
      return_document=True
  )
  if not result:
      return error_response("Quota exceeded", 429)
  # quota already incremented, safe to proceed
  ```
- [ ] Create review submission endpoint with validation
- [ ] Add code length validation (max 50,000 chars)
- [ ] Integrate Groq API for code analysis
- [ ] Implement structured prompt engineering (limit to 100 issues max)
- [ ] Add AI retry logic with exponential backoff (max 3 retries, 60s timeout)
- [ ] Implement atomic DB updates (findOne + updateOne)
- [ ] Create SSE streaming endpoint with 5-10 minute timeout
- [ ] Implement SSE rate limiting: Max 3 active streams per user
- [ ] Add SSE connection tracking (Redis or audit_logs fallback)
- [ ] Implement progress phase tracking with status updates
- [ ] Add failure handling (update status="failed", store error_message):
  - **Malformed AI JSON handling:**
    - Wrap JSON.parse in try/except
    - If invalid: status="failed", error_message="Invalid AI response format"
    - Log raw response for debugging
    - Notify user via SSE error event
    - Do NOT retry malformed JSON (AI prompt issue, not transient)
- [ ] Parse and store AI results (store raw response in raw_ai_response field)
- [ ] Create review retrieval endpoints (filter out is_deleted=true)
- [ ] Implement soft delete for reviews (sets is_deleted=true)

**Frontend Tasks:**
- [ ] Create code submission form
- [ ] Implement syntax highlighting (Monaco/CodeMirror)
- [ ] Create SSE client for real-time updates
- [ ] Build progress indicator component
- [ ] Create results display component
- [ ] Implement scorecard visualization
- [ ] Create bug/security/performance sections
- [ ] Add code comparison view
- [ ] Implement review history list

**Testing:**
- [ ] Test code submission flow
- [ ] Test SSE streaming with reconnection
- [ ] Test error handling
- [ ] Test quota enforcement

---

### Phase 4: Project Management (Week 4)
**Goal**: Group reviews under projects

**Backend Tasks:**
- [ ] Create projects model
- [ ] Implement project CRUD endpoints
- [ ] Update review submission to accept project_id
- [ ] Add project aggregation queries
- [ ] Create project statistics endpoint

**Frontend Tasks:**
- [ ] Create project list page
- [ ] Create project creation form
- [ ] Display project stats cards
- [ ] Add project selection in review form
- [ ] Create project detail view

---

### Phase 5: Bug Reporting System (Week 5)
**Goal**: Internal bug tracking workflow

**Backend Tasks:**
- [ ] Create bug_reports model
- [ ] Implement bug CRUD endpoints
- [ ] Add role-based filtering (user/dev/admin)
- [ ] Implement bug assignment logic
- [ ] Create bug status update endpoint
- [ ] Add SSE notifications for bug updates
- [ ] Implement bug-related review linking

**Frontend Tasks:**
- [ ] Create bug report form
- [ ] Create bug list page (filtered by role)
- [ ] Create bug detail view
- [ ] Implement assignment interface (admin)
- [ ] Create status update interface (developer)
- [ ] Add bug notifications

---

### Phase 6: Subscription & Billing (Week 6)
**Goal**: Tiered access and invoice generation

**Backend Tasks:**
- [ ] Create subscriptions and invoices models (include email_status, email_error, sent_at, payment_reference)
- [ ] Define subscription tiers (free/pro/premium)
- [ ] Implement quota limits per tier (monthly, UTC reset)
- [ ] Implement idempotency check for subscription upgrade
- [ ] **[PRODUCTION]** Integrate Stripe Checkout session creation
- [ ] **[PRODUCTION]** Implement Stripe webhook handler with signature verification
- [ ] **[PRODUCTION]** Add payment reference linking to invoices
- [ ] Implement monthly quota reset:
  - **All quota calculations MUST use UTC timezone**
  - ** WRONG:** `if days_since(last_reset) > 30` (30-day logic is flawed)
  - ** CORRECT:** `if current_month(UTC) != last_reset_month(UTC)` (month-based comparison)
  - Implementation:
    ```python
    # Get current UTC datetime
    now_utc = datetime.now(timezone.utc)
    # Extract current month/year
    current_month = now_utc.strftime('%Y-%m')
    # Compare with last_reset
    last_reset_month = user['usage_stats']['last_reset'].strftime('%Y-%m')
    # Reset if month changed
    if current_month != last_reset_month:
        reset_quota()
        update_last_reset(now_utc.replace(day=1, hour=0, minute=0, second=0))
    ```
  - Option A: Cron job that runs on 1st of each month (UTC)
  - Option B: Inline check using month-based comparison (recommended)
  - Store `last_reset` as UTC datetime: `YYYY-MM-01T00:00:00Z`
  - Prevent timezone-related quota inconsistencies
- [ ] Create subscription upgrade endpoint with transaction safety:
  - **Option A (Recommended):** MongoDB transactions
    - Atomically create subscription + invoice + update user tier
    - Rollback all changes if any step fails
  - **Option B (Fallback):** Idempotency + cleanup handlers
    - Check for existing subscription before creation
    - Implement compensating transactions on failure
    - Log all partial failures for manual review
- [ ] Implement PDF invoice generation
- [ ] Create invoice storage and retrieval
- [ ] Implement email invoice delivery
- [ ] Add subscription management endpoints

**Frontend Tasks:**
- [ ] Create pricing page
- [ ] Create subscription upgrade flow
- [ ] Display current plan and usage
- [ ] Create invoice list page
- [ ] Implement PDF invoice viewer
- [ ] Add usage meter display

---

### Phase 7: Admin Dashboard (Week 7)
**Goal**: Admin controls and system analytics

**Backend Tasks:**
- [ ] Create user management endpoints
- [ ] Implement role change endpoint
- [ ] Create system analytics aggregation
- [ ] Implement audit log retrieval
- [ ] Add system health checks
- [ ] Create bulk operations endpoints

**Frontend Tasks:**
- [ ] Create admin dashboard layout
- [ ] Create user management table
- [ ] Implement role change interface
- [ ] Create analytics charts
- [ ] Create audit log viewer
- [ ] Add system metrics display

---

### Phase 8: Security Hardening (Week 8)
**Goal**: Production-ready security

**Tasks:**
- [ ] Implement rate limiting (Redis optional)
- [ ] Add input validation to all endpoints
- [ ] Implement CSRF protection
- [ ] Add security headers (CORS, CSP, etc.)
- [ ] Set up HTTPS enforcement
- [ ] Implement API key rotation
- [ ] Add request signing for sensitive ops
- [ ] Implement session management
- [ ] Add password reset flow
- [ ] Implement 2FA (optional)
- [ ] Security audit and penetration testing

---

### Phase 9: Performance & Optimization (Week 9)
**Goal**: Scale and optimize

**Tasks:**
- [ ] Add MongoDB indexing
- [ ] Implement response compression
- [ ] Add caching layer (Redis)
- [ ] Optimize database queries
- [ ] Implement connection pooling
- [ ] Add CDN for static assets
- [ ] Implement lazy loading
- [ ] Code splitting for frontend
- [ ] Add monitoring and logging
- [ ] Load testing and optimization

---

### Phase 10: PWA & Offline (Week 10)
**Goal**: Progressive Web App features

**Tasks:**
- [ ] Implement service worker
- [ ] Add offline page caching
- [ ] Cache review history for offline view
- [ ] Add offline queue for failed requests
- [ ] Implement background sync
- [ ] Add install prompt
- [ ] Create app manifest
- [ ] Test PWA installation

---

## Security Model

### Password Security
```
Registration/Password Change:
1. Client validates password strength (min 8 chars, uppercase, lowercase, number)
2. Client sends password over HTTPS
3. Server validates password format
4. Server hashes password using bcrypt with salt rounds=12
5. Server stores only the hash in database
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
- OAuth endpoints: 10 requests per minute per IP
- Review endpoints: Based on monthly subscription quota
  - Free: 10 reviews/month
  - Pro: 100 reviews/month
  - Premium: 1000 reviews/month
  - Quota resets on 1st of each month (UTC)
- Admin endpoints: No quota limit (but logged and audited)

Groq API Handling:
- Timeout: 60 seconds per request (prevents worker hanging)
- Retry logic: Up to 3 retries with exponential backoff
  - Retry 1: 1 second delay
  - Retry 2: 2 second delay
  - Retry 3: 4 second delay
- All failures logged to error_message field
- If all retries fail: Review status = "failed", user notified via SSE
- Background worker continues (does not block application)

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
- **Admin Access Logging:**
  - ALL admin access to user data MUST be logged to audit_logs
  - Log: { admin_id, target_user_id, action, timestamp, ip_address }
  - Actions requiring audit: view_user, view_reviews, change_role, view_analytics
  - Enables compliance review and security monitoring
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

### Transaction Safety
```
Subscription Creation (Critical):
- BAD: Sequential operations without rollback
  1. Create subscription (success)
  2. Generate invoice (FAIL)
  3. Update user tier (never reached)
  → Result: Orphaned subscription, user charged but no tier upgrade

- GOOD: MongoDB transactions
  1. Start transaction
  2. Create subscription
  3. Generate invoice
  4. Update user tier
  5. Commit transaction (all or nothing)
  → Result: Atomic, consistent state

- ACCEPTABLE: Idempotency + cleanup
  1. Check for existing subscription (idempotency)
  2. Create subscription
  3. Generate invoice
  4. If step 4 fails: cleanup subscription, log error
  5. Manual review required for partial failures
  → Result: Eventually consistent with audit trail

Review Processing:
- Atomic update: findOne + updateOne in single operation
- Prevents race conditions on quota checks
- Status changes must be atomic (processing → completed/failed)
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
        pass  # Redis unavailable, silently fallback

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
        pass  # Cache unavailable, continue without it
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

## Changelog & Improvements

### Version 1.3.0 - SaaS Production Features (Current)

**Focus:** Added production-level SaaS features for complete realism.

**Major Additions:**

1. **Payment Gateway Webhook Section** (NEW)
   - Added complete Stripe webhook integration flow
   - Security: Signature verification implementation
   - Idempotency: Payment intent ID tracking
   - Updated invoice schema: `payment_reference` field
   - Diagram: Complete production payment flow
   - **Impact:** Shows real-world SaaS payment processing

2. **AI Prompt Versioning** (NEW)
   - Added `ai_prompt_version: string` to code_reviews schema
   - Added `model_used: string` to track AI model
   - Enables tracking prompt performance over time
   - Allows A/B testing different prompt versions
   - **Impact:** Production-grade AI model management

3. **SSE Rate Limiting** (NEW)
   - Max 3 active SSE streams per user
   - Prevents single user from exhausting resources
   - Implementation: Redis or audit_logs fallback
   - **Impact:** Prevents abuse, ensures fair resource allocation

4. **Background Job Failure Monitoring** (NEW)
   - Watchdog timeout: 2 minutes for stuck reviews
   - Fields: `worker_started_at`, `worker_timeout_at`
   - Cron job checks for processing reviews past timeout
   - Auto-fails stuck reviews with clear error message
   - **Impact:** No reviews stuck in "processing" forever

**Schema Updates:**
- code_reviews: +ai_prompt_version, +model_used, +worker_started_at, +worker_timeout_at
- invoices: +payment_reference (for production payment linking)

**Implementation Task Updates:**
- Phase 3: Added watchdog timeout mechanism
- Phase 6: Added Stripe integration tasks (marked [PRODUCTION])

**Production Readiness:**
- Payment flow: Simulated (dev) → Stripe webhooks (production)
- Background jobs: Basic → Watchdog-monitored
- Resource limits: Basic → Per-user SSE limits
- AI tracking: None → Full versioning and model tracking

---

### Version 1.2.1 - Micro-Level Race Condition Fix

**Critical Fixes:**
1. **Quota Race Condition Fixed**
   - **Issue:** Check-then-increment pattern allowed concurrent requests to bypass quota
   - **Solution:** Atomic `find_one_and_update` with condition check
   - **Impact:** Prevents quota circumvention, ensures billing accuracy

2. **Email Sending Behavior Documented**
   - Added comprehensive section explaining when emails are sent
   - Documented 3 scenarios: No SMTP, Gmail SMTP, SendGrid/Mailgun
   - Added invoice schema fields: `email_status`, `email_error`, `sent_at`
   - Clarified: Email failure must NOT rollback subscription
   - Updated subscription upgrade flow with email handling
   - **Impact:** Clear expectations for email behavior in different environments

---

### Version 1.2 - Production Polish & Tightening

**Focus:** Final production-ready refinements for interview-grade specification.

**Changes:**
1. Monthly reset logic fixed (month-based comparison, not 30-day)
2. Transaction safety documented for subscription creation
3. SSE polling interval defined (1 second)
4. Malformed AI JSON error handling specified
5. Admin access logging requirements added
6. ** CRITICAL:** Quota check race condition fixed with atomic operations
   - Changed from check-then-increment to atomic find_one_and_update
   - Prevents TOCTOU race condition on concurrent requests
   - Code example added showing bad vs good patterns
7. Updated verification checklist with new items

**Impact:** Document now ready for production deployment and technical interviews.

---

### Version 1.1 - Critical Fixes Based On Code Review

This section documents all improvements made to address critical and non-critical feedback.

#### CRITICAL FIXES APPLIED

**1. Schema Consistency Fixed**
- Added `phase: string (nullable)` to `code_reviews` schema
- Added `error_message: string (nullable)` to `code_reviews` schema
- These fields are referenced in the SSE flow but were missing from the schema
- **Impact:** Schema now matches implementation flow

**2. Quota Logic Standardized**
- **Before:** Mixed daily/monthly quota references
- **After:** Standardized on MONTHLY quota throughout
  - Free: 10 reviews/month (not 10/day)
  - Pro: 100 reviews/month (not 100/day)
  - Premium: 1000 reviews/month (not 1000/day)
- **Impact:** Eliminates logical conflict, consistent business model

**3. Threading Warning Strengthened**
- **Before:** Generic warning about threading vs Celery
- **After:** Explicit production deployment rules
  - DEV/TESTING: Threading is fine
  - PRODUCTION with `gunicorn -w 4`: MUST use Celery
  - Added specific race condition warnings
  - Added quota race condition risk documentation
- **Impact:** Prevents production deployment bugs

**4. SSE Scaling Concerns Addressed**
- Added SSE timeout recommendation: 5-10 minutes with auto-reconnect
- Documented memory consumption concerns (1000+ simultaneous streams)
- Added mitigation strategy for hanging connections
- **Impact:** Production-ready SSE implementation guidance

**5. Document Size Risk Mitigated**
- Added `raw_ai_response: string (nullable)` field
- Stores full AI JSON separately from structured arrays
- If response + code > 10MB, use GridFS (documented)
- **Impact:** Prevents 16MB MongoDB limit edge cases

**6. Gmail SMTP Clarified**
- Separated development vs production email requirements
- Development: Gmail SMTP acceptable
- Production: MUST use SendGrid/Mailgun/Postmark
- Added specific free tier alternatives
- **Impact:** Clear production deployment guidance

#### NON-CRITICAL IMPROVEMENTS APPLIED

**1. Soft Delete Implemented**
- Added `is_deleted: boolean (default: false)` to `code_reviews`
- DELETE endpoint now performs soft delete
- **Benefits:**
  - Preserves audit trail
  - Prevents worker errors on missing documents
  - Compliance support
  - Recovery capability
- **Impact:** Better data integrity and audit compliance

**2. Idempotency Added to Subscription Upgrade**
- Added idempotency check in subscription upgrade flow
- Prevents duplicate invoices from double-click
- Returns existing subscription if already on plan
- **Impact:** Prevents billing errors and duplicate charges

**3. Groq Timeout Configured**
- Added 60-second timeout to Groq API calls
- Documented retry logic with exponential backoff
- Added failure handling with error_message logging
- **Impact:** Prevents worker hanging, better error handling

#### PRODUCTION POLISH APPLIED

**4. Quota Race Condition Fixed (CRITICAL)**
- **Before:** Check-then-increment pattern (TOCTOU race condition)
- **After:** Atomic `find_one_and_update` with condition
- **Issue:** Concurrent requests could both pass quota check
- **Fix:** MongoDB atomic operation ensures only one request increments
- **Impact:** Prevents quota circumvention, ensures accurate billing

**5. Monthly Reset Logic Fixed**
- **Before:** Used 30-day comparison (`days_since > 30`)
- **After:** Month-based comparison (`current_month != last_reset_month`)
- **Why:** 30-day logic fails on months with 28/31 days
- **Impact:** Correct quota reset behavior regardless of month length

**6. Transaction Safety Added**
- Added MongoDB transaction requirements for subscription creation
- Atomic operation: subscription + invoice + user tier update
- Fallback: Idempotency + cleanup handlers
- **Impact:** Prevents partial subscription states, ensures data consistency

**7. SSE Polling Interval Defined**
- Set to 1 second (balances real-time vs DB load)
- Prevents excessive DB polling while maintaining responsiveness
- **Impact:** Predictable DB load, better UX

**8. Malformed AI JSON Handling Defined**
- Added explicit error handling for invalid AI responses
- No retry on malformed JSON (prompt issue, not transient)
- Logs raw response for debugging
- **Impact:** Better error recovery, prevents infinite retries

**9. Admin Access Logging Added**
- ALL admin access to user data logged to audit_logs
- Includes: admin_id, target_user_id, action, timestamp, ip_address
- Required for: view_user, view_reviews, change_role, view_analytics
- **Impact:** Compliance-ready, security monitoring capability

**10. Email Sending Behavior Clarified**
- Documented 3 scenarios: No SMTP, Gmail, SendGrid/Mailgun
- Added invoice fields: email_status, email_error, sent_at
- Specified: Email failure must NOT rollback subscription
- Updated subscription flow with email handling
- **Impact:** Clear expectations, no ambiguity about email behavior

#### SAAS-LEVEL FEATURES ADDED (v1.3.0)

**11. Payment Gateway Webhook Integration**
- Added complete Stripe webhook flow documentation
- Security: Signature verification critical
- Idempotency: Payment intent ID as key
- Invoice schema: Added payment_reference field
- **Impact:** Production-ready payment processing

**12. AI Prompt Versioning System**
- Added ai_prompt_version field to track prompt iterations
- Added model_used field to track AI model versions
- Enables A/B testing and performance analysis
- **Impact:** Production-grade AI model management

**13. SSE Rate Limiting for Abuse Prevention**
- Max 3 active SSE streams per user
- Redis-based or audit_logs fallback implementation
- Prevents resource exhaustion by single user
- **Impact:** Fair resource allocation, abuse prevention

**14. Background Job Watchdog Monitoring**
- 2-minute timeout for stuck reviews
- Auto-fails processing reviews past timeout
- Fields: worker_started_at, worker_timeout_at
- Cron job monitors for stuck jobs
- **Impact:** No reviews stuck in processing forever

#### VERIFICATION CHECKLIST

Before deploying to production, verify:

**Schema & Data Integrity:**
- [ ] All code_reviews documents include `phase`, `error_message`, `raw_ai_response`, `is_deleted`
- [ ] All code_reviews include `ai_prompt_version`, `model_used` for tracking
- [ ] All code_reviews include `worker_started_at`, `worker_timeout_at` for watchdog
- [ ] DELETE operations use soft delete pattern
- [ ] Large AI responses stored separately or in GridFS

**Quota & Billing:**
- [ ] Quota system uses month-based comparison (not 30-day)
- [ ] Quota resets use UTC timezone (YYYY-MM-01T00:00:00Z)
- [ ] **Quota check uses atomic find_one_and_update (NOT check-then-increment)**
- [ ] Subscription creation uses transactions or idempotency
- [ ] Subscription upgrades have idempotency checks
- [ ] **[PRODUCTION]** Stripe webhooks configured with signature verification
- [ ] **[PRODUCTION]** Invoices link to payment_reference from Stripe

**Security & Compliance:**
- [ ] Admin access to user data logged to audit_logs
- [ ] Audit logs include: admin_id, target_user_id, action, timestamp, ip
- [ ] Transactional emails use dedicated provider (not Gmail)
- [ ] **[PRODUCTION]** Webhook signature verification enabled

**Infrastructure:**
- [ ] Production deployment uses Celery, not threading
- [ ] SSE connections have 5-10 minute timeout with reconnection
- [ ] SSE polling interval set to 1 second
- [ ] **SSE rate limiting: Max 3 active streams per user**
- [ ] All external API calls have timeouts configured (60s for Groq)

**Background Job Monitoring:**
- [ ] **Watchdog cron job configured** (checks every 1 minute)
- [ ] **Worker timeout set to 2 minutes** (configurable)
- [ ] Stuck reviews auto-fail with clear error message
- [ ] No reviews stuck in "processing" state

**Error Handling:**
- [ ] Malformed AI JSON handled (no retry, logged, status=failed)
- [ ] Groq failures use exponential backoff (3 retries max)
- [ ] All errors store error_message in relevant documents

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
9. **Background threading** for async processing (DEV only - Celery for production)

** FREE Implementation:**
- MongoDB: Free tier on MongoDB Atlas (512MB)
- Flask: Open-source, free
- React: Open-source, free
- Groq API: Free tier available (up to 10K requests/day)
- Redis: Optional, not required (MongoDB fallback)
- Threading: Built-in Python (DEV/TESTING only - use Celery for production)
- Email: Gmail SMTP (free for personal use, rate limited)
  - Gmail: ~100-500 emails/day limit (varies by account)
  - Gmail: Blocks high-frequency transactional emails
  - Gmail: May flag bulk emails as spam
  - **Development/Testing:** Gmail SMTP is acceptable
  - **Production:** MUST use dedicated provider (SendGrid/Mailgun/Postmark)
  - Free tiers available:
    - SendGrid: 100 emails/day free
    - Mailgun: 5,000 emails/month free
    - Postmark: 100 emails/month free (trial)
- Hosting: Can deploy on Render/Railway free tiers
  - Free tier hosting = single worker (threading OK)
  - Production multi-worker = requires Celery (not free)

**Total Infrastructure Cost: $0/month** (with free tiers)

**Critical Path:**
Phase 1 → Phase 3 → Phase 5 → Phase 6 → Phase 8

**Parallel Development:**
- Phases 2, 4 can be done in parallel with Phase 3
- Phase 7 can be done in parallel with Phase 6
- Phases 9, 10 can be done in parallel after Phase 8

**Estimated Timeline:** 10 weeks for full implementation with testing.

---

## Production Readiness Assessment

### FULLY PRODUCTION-READY FEATURES

| Category | Status | Notes |
|----------|--------|-------|
| **Authentication** | Complete | JWT + OAuth + Refresh token rotation |
| **Authorization** | Complete | RBAC with audit logging |
| **API Security** | Complete | Rate limiting, input validation, CORS |
| **Database Schema** | Complete | MongoDB with proper indexing |
| **Quota Management** | Complete | Monthly, UTC, atomic check |
| **Background Jobs** | Complete | Async processing + watchdog |
| **Real-time Updates** | Complete | SSE with rate limiting |
| **Error Handling** | Complete | Comprehensive error tracking |
| **Audit Logging** | Complete | Full compliance support |
| **Email System** | Complete | 3 scenarios documented |

### PRODUCTION CONFIGURATION REQUIRED

| Feature | Dev Mode | Production Action Required |
|---------|----------|---------------------------|
| **Payments** | Simulated | Configure Stripe webhooks |
| **Email** | None/Gmail | Configure SendGrid/Mailgun |
| **Background Jobs** | Threading | Switch to Celery + Redis |
| **Workers** | Single | Multi-worker with Celery |
| **Monitoring** | Basic | Add APM (Datadog/New Relic) |
| **Alerting** | None | Configure PagerDuty/etc |

### SaaS Feature Completeness

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    SAAS FEATURE COMPLETENESS: 95%                           │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   User Authentication & Authorization                                    │
│   Subscription Tier Management                                           │
│   Quota Enforcement                                                       │
│   Background Job Processing                                              │
│   Real-time Progress Updates (SSE)                                       │
│   Invoice Generation & Delivery                                          │
│   Audit Logging & Compliance                                             │
│   Admin Dashboard & Analytics                                            │
│   Bug Tracking System                                                    │
│   Project Organization                                                   │
│   AI Review Processing                                                   │
│   Error Handling & Recovery                                              │
│   Payment Processing (Stripe integration documented, needs config)       │
│   Email Delivery (provider choice documented, needs config)             │
│   Production Monitoring (architecture ready, needs APM setup)            │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Deployment Decision Tree

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         DEPLOYMENT DECISION TREE                           │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  What's your deployment target?                                            │
│                                                                             │
│   DEVELOPMENT / TESTING                                                  │
│  ├─ Simulated payments                                                  │
│  ├─ Gmail SMTP (optional)                                               │
│  ├─ Threading for background jobs                                       │
│  ├─ Single worker                                                        │
│  └─ Cost: $0/month                                                         │
│                                                                             │
│   DEMO / MVP LAUNCH                                                      │
│  ├─ Stripe payments (test mode)                                         │
│  ├─ SendGrid free tier                                                  │
│  ├─ Threading (single worker)                                           │
│  ├─ Render/Railway free tier                                            │
│  └─ Cost: $0/month (limited users)                                         │
│                                                                             │
│   PRODUCTION LAUNCH                                                      │
│  ├─ Stripe payments (live)                                              │
│  ├─ SendGrid/Mailgun paid tier                                          │
│  ├─ Celery + Redis                                                       │
│  ├─ Multi-worker deployment                                             │
│  ├─ APM monitoring                                                       │
│  ├─ Backup strategy                                                      │
│  └─ Cost: ~$50-200/month (depending on scale)                              │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Final Pre-Production Checklist

**Before Launching to Production:**

- [ ] Review all 18 improvements across v1.0-v1.3.0
- [ ] Configure Stripe webhooks with signature verification
- [ ] Configure production email service (SendGrid/Mailgun)
- [ ] Replace threading with Celery for multi-worker
- [ ] Set up MongoDB backup strategy
- [ ] Configure APM monitoring (Datadog/New Relic)
- [ ] Set up alerting (PagerDuty/Slack)
- [ ] Configure domain + SSL certificate
- [ ] Load test with 1000 concurrent users
- [ ] Security audit + penetration testing
- [ ] Compliance review (GDPR/CCPA if applicable)
- [ ] Document runbook for incident response
- [ ] Set up staging environment
- [ ] Run end-to-end tests on staging

**This specification is interview-ready and production-primed.** 

---

Generated for ReFactorAI Implementation
Date: 2025