# OAuth 2.0 Setup Guide

## OAuth Flow Architecture

The ReFactorAI OAuth flow uses a **backend callback** pattern:

```
┌─────────────────────────────────────────────────────────────────────────┐
│                            OAuth Flow                                    │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  1. Frontend (Login.js)                                                  │
│     │                                                                    │
│     ├─ Calls: GET /api/oauth/auth/google?redirect_uri=                  │
│     │           http://localhost:5000/api/oauth/callback/google         │
│     │                                                                    │
│  2. Backend (oauth_service.py)                                           │
│     │                                                                    │
│     ├─ Generates auth URL with the provided redirect_uri                │
│     ├─ Stores redirect_uri in MongoDB state document                    │
│     │                                                                    │
│  3. User Browser → Google/GitHub                                         │
│     │                                                                    │
│     ├─ User authorizes the app                                          │
│     │                                                                    │
│  4. Google/GitHub → Backend Callback                                     │
│     │                                                                    │
│     ├─ Redirects to: http://localhost:5000/api/oauth/callback/google    │
│     ├─ Backend exchanges code using stored redirect_uri (FIXED!)        │
│     ├─ Generates one-time code                                          │
│     │                                                                    │
│  5. Backend → Frontend                                                   │
│     │                                                                    │
│     ├─ Redirects to: http://localhost:3000/oauth/callback?code=XXX      │
│     │                                                                    │
│  6. Frontend (OAuthCallback.js)                                          │
│     │                                                                    │
│     ├─ Exchanges one-time code for JWT                                  │
│     ├─ Stores tokens, redirects to dashboard                            │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

## Critical Bug Fix

**Issue**: The `exchange_code_for_token()` function was using `OAUTH_REDIRECT_URI` from `.env` instead of the redirect_uri stored in the state document. This caused a mismatch because:
- Frontend sent: `http://localhost:5000/api/oauth/callback/google`
- Token exchange used: `http://localhost:3000/oauth/callback` (from env)

**Fix Applied** (`backend/services/oauth_service.py`):
1. `exchange_code_for_token()` now accepts optional `redirect_uri` parameter
2. `handle_oauth_callback()` passes `redirect_uri` from state document
3. `link_oauth_account()` passes `redirect_uri` from state document

## Required OAuth App Configuration

### Google Cloud Console

1. Go to: https://console.cloud.google.com/apis/credentials
2. Select your OAuth 2.0 Client ID
3. Add to **Authorized redirect URIs**:
   ```
   http://localhost:5000/api/oauth/callback/google
   ```

### GitHub OAuth App

1. Go to: https://github.com/settings/developers
2. Select your OAuth App
3. Set **Authorization callback URL**:
   ```
   http://localhost:5000/api/oauth/callback/github
   ```

## Environment Variables

```bash
# Frontend URL (for final redirect after OAuth completes)
FRONTEND_URL=http://localhost:3000

# Fallback redirect_uri (only used if not provided in request)
OAUTH_REDIRECT_URI=http://localhost:3000/oauth/callback

# Google OAuth
GOOGLE_OAUTH_CLIENT_ID=your-client-id.apps.googleusercontent.com
GOOGLE_OAUTH_CLIENT_SECRET=your-client-secret

# GitHub OAuth
GITHUB_OAUTH_CLIENT_ID=your-client-id
GITHUB_OAUTH_CLIENT_SECRET=your-client-secret
```

## Testing the OAuth Flow

1. Start backend: `python backend/app.py`
2. Start frontend: `cd frontend && npm start`
3. Navigate to: `http://localhost:3000/login`
4. Click "Continue with Google" or "Continue with GitHub"
5. Verify successful login and redirect to dashboard

## Troubleshooting

| Error | Cause | Solution |
|-------|-------|----------|
| `redirect_uri_mismatch` | OAuth app has wrong redirect URI | Register backend callback URL in provider console |
| `Invalid OAuth state` | State expired or invalid | Try again (states expire in 5 minutes) |
| `Failed to exchange code` | Token exchange failed | Check `OAUTH_REDIRECT_URI` and provider credentials |

## Security Notes

- State parameters are stored in MongoDB with 5-minute TTL
- One-time codes are single-use and expire in 5 minutes
- Refresh tokens are stored in HttpOnly cookies
- Access tokens are stored in localStorage (consider refactoring to more secure storage)
