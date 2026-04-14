# ReFactorAI - Role-Based Access Control (RBAC) Documentation

## Overview

ReFactorAI implements a **three-tier role-based access control system** to manage user permissions and access to features.

| Role | Badge Color | Description | Access Level |
|------|------------|-------------|--------------|
| **User** | 🟢 Green | Default role for all registered users | Basic access |
| **Developer** | 🟣 Purple | Extended access for development team | Enhanced access |
| **Admin** | 🔴 Red | Full system administration | Complete access |

---

## Role Assignment

### Automatic Email-Based Assignment

Roles are **automatically assigned** during registration based on email:

```env
# Backend Configuration (backend/.env)
ADMIN_EMAIL=admin@refactor.ai
DEVELOPER_EMAILS=dev@refactor.ai
```

| Registered Email | Assigned Role |
|------------------|---------------|
| `admin@refactor.ai` (exact match) | **Admin** |
| `dev@refactor.ai` (in DEVELOPER_EMAILS) | **Developer** |
| Any other email | **User** (default) |

---

## Complete Permissions Matrix

### Core Features

| Feature | User | Developer | Admin |
|---------|------|-----------|-------|
| **Dashboard** | ✅ View own dashboard | ✅ View own dashboard | ✅ View own dashboard |
| **Code Editor** | ✅ Submit code for review | ✅ Submit code for review | ✅ Submit code for review |
| **Review Results** | ✅ View own reviews | ✅ View own reviews | ✅ View own reviews |
| **AI Assistant** | ✅ Access AI chat | ✅ Access AI chat | ✅ Access AI chat |
| **AI Generator** | ✅ Generate code | ✅ Generate code | ✅ Generate code |
| **Review History** | ✅ View own history | ✅ View own history | ✅ View own history |
| **Custom Rules** | ✅ Create rules | ✅ Create rules | ✅ Create rules |
| **Subscription** | ✅ Manage plan | ✅ Manage plan | ✅ Manage plan |
| **Support Tickets** | ✅ Submit tickets | ✅ Submit tickets | ✅ Submit tickets |
| **Settings** | ✅ Edit profile | ✅ Edit profile | ✅ Edit profile |

### Developer+ Features

| Feature | User | Developer | Admin |
|---------|------|-----------|-------|
| **Bug Reports** (`/bugs`) | ❌ Hidden | ✅ Full access | ✅ Full access |
| **Analytics** (`/admin/analytics`) | ❌ Hidden | ✅ View analytics | ✅ View analytics |
| **System Logs** | ❌ Hidden | ❌ Hidden | ✅ View logs |

### Admin-Only Features

| Feature | User | Developer | Admin |
|---------|------|-----------|-------|
| **Admin Panel** (`/admin`) | ❌ Hidden | ❌ Hidden | ✅ Full access |
| **User Management** (`/admin/users`) | ❌ Hidden | ❌ Hidden | ✅ Manage users |
| **Admin Tickets** (`/admin/tickets`) | ❌ Hidden | ❌ Hidden | ✅ Manage all tickets |

---

## UI Differentiation by Role

### Visual Role Indicators

Each role has distinct visual treatment in the UI:

#### User Role
```
Badge: 🟢 User
Color: Green (#10b981)
Sidebar Icon: 🚀 Rocket
Header Display: No badge (default state)
```

#### Developer Role
```
Badge: 🟣 Developer
Color: Purple (#8b5cf6)
Sidebar Icon: 💻 Code
Header Display: Purple badge "Developer" next to name
```

#### Admin Role
```
Badge: 🔴 Admin
Color: Red (#ef4444)
Sidebar Icon: 🛡️ Shield
Header Display: Red badge "Admin" next to name
```

### Sidebar Navigation by Role

#### All Users See:
- Dashboard
- Code Editor
- AI Assistant
- AI Generator
- Review History
- Subscription
- Support Tickets
- Settings
- Theme Toggle
- Logout

#### Developers Also See:
- **Bug Reports** (🟣 highlighted)
- **Analytics** (🟣 highlighted)

#### Admins Also See:
- **Bug Reports** (🔴 highlighted)
- **Analytics** (🔴 highlighted)
- --- Admin Section ---
- **Admin Panel** (🔴 admin-only)
- **User Management** (🔴 admin-only)
- **Ticket Management** (🔴 admin-only)

---

## Frontend Routes Access

| Route | User | Developer | Admin |
|-------|------|-----------|-------|
| `/dashboard` | ✅ | ✅ | ✅ |
| `/editor` | ✅ | ✅ | ✅ |
| `/review/:id` | ✅ | ✅ | ✅ |
| `/chat` | ✅ | ✅ | ✅ |
| `/ai-generator` | ✅ | ✅ | ✅ |
| `/review-history` | ✅ | ✅ | ✅ |
| `/custom-rules` | ✅ | ✅ | ✅ |
| `/subscription` | ✅ | ✅ | ✅ |
| `/submit-ticket` | ✅ | ✅ | ✅ |
| `/my-tickets` | ✅ | ✅ | ✅ |
| `/settings` | ✅ | ✅ | ✅ |
| `/profile` | ✅ | ✅ | ✅ |
| `/bugs` | ❌ → `/dashboard` | ✅ | ✅ |
| `/admin/analytics` | ❌ → `/dashboard` | ✅ | ✅ |
| `/admin` | ❌ → `/dashboard` | ❌ → `/dashboard` | ✅ |
| `/admin/users` | ❌ → `/dashboard` | ❌ → `/dashboard` | ✅ |
| `/admin/tickets` | ❌ → `/dashboard` | ❌ → `/dashboard` | ✅ |
| `/admin/logs` | ❌ → `/dashboard` | ❌ → `/dashboard` | ✅ |

**Legend:** ✅ = Accessible, ❌ = Redirects to Dashboard

---

## API Endpoints by Role

### Public Endpoints
```
POST /api/auth/register       - Create new account
POST /api/auth/login          - Login
POST /api/auth/logout         - Logout
POST /api/auth/forgot-password - Forgot password
POST /api/auth/reset-password  - Reset password
```

### Authenticated Endpoints (All Roles)
```
GET  /api/auth/me              - Get current user
PUT  /api/auth/profile         - Update profile
PUT  /api/auth/change-password - Change password
```

### Code Review Endpoints (All Roles)
```
POST /api/reviews/submit              - Submit code
GET  /api/reviews/submissions         - Get submissions
GET  /api/reviews/submission/:id      - Get submission details
POST /api/reviews/review/:id          - Trigger AI review
GET  /api/reviews/report/:id          - Download PDF
```

### Developer+ Endpoints
```
GET    /api/bugs                       - List bugs
POST   /api/bugs                       - Create bug
PUT    /api/bugs/:id                   - Update bug
DELETE /api/bugs/:id                   - Delete bug
PATCH  /api/bugs/:id/status            - Change status
GET    /api/admin/analytics            - View analytics
```

### Admin-Only Endpoints
```
GET    /api/admin                     - Admin dashboard
GET    /api/admin/users                - List all users
GET    /api/admin/users/:id            - Get user details
PUT    /api/admin/users/:id            - Update user
DELETE /api/admin/users/:id            - Delete user
GET    /api/admin/logs                 - System logs
GET    /api/admin/tickets             - All support tickets
PUT    /api/admin/tickets/:id          - Manage tickets
```

---

## Testing Accounts

| Role | Email | Password | Purpose |
|------|-------|----------|---------|
| **Admin** | `admin@refactor.ai` | *(you choose)* | Full system access |
| **Developer** | `dev@refactor.ai` | *(you choose)* | Dev + bug tracking |
| **User** | `user@test.com` | *(you choose)* | Basic features only |

### Password Requirements
- Minimum 6 characters
- At least 2 of: uppercase, lowercase, numbers, special characters
- Not a common password (e.g., "password", "123456")

**Good examples:** `Admin123!`, `DevPass@2026`, `MySecure#123`

---

## Implementation Checklist

### Backend (Python/Flask)
- [x] `backend/.env` - RBAC email configuration
- [x] `backend/services/auth_service.py` - Auto-assign role at registration
- [x] `backend/services/admin_service.py` - Validate developer role
- [ ] `backend/routes/` - Add role checks to protected endpoints
- [ ] `backend/middleware/` - Role verification middleware

### Frontend (React)
- [ ] `frontend/src/components/Header.js` - Add role badge display
- [ ] `frontend/src/components/Sidebar.js` - Hide/show items by role
- [ ] `frontend/src/components/Sidebar.js` - Add role badge in sidebar
- [ ] `frontend/src/App.js` - Route guards (DeveloperRoute, AdminRoute)
- [ ] `frontend/src/components/Dashboard.js` - Role-based quick actions
- [ ] `frontend/src/styles/Theme.css` - Role badge styles

---

## UI Differentiation Specification

### 1. Header Role Badge

Location: Top-right user dropdown

**Admin:**
```jsx
<span className="role-badge role-admin">🔴 Admin</span>
```

**Developer:**
```jsx
<span className="role-badge role-developer">🟣 Developer</span>
```

**User:**
```jsx
<!-- No badge shown -->
```

### 2. Sidebar Role Indicator

Location: Below brand logo in sidebar

**All Roles:**
```jsx
<div className="sidebar-role-indicator">
  <span className={`role-badge-${user.role}`}>
    {getRoleLabel(user.role)}
  </span>
</div>
```

### 3. Navigation Item Styling

**Developer+ items** (Bug Reports, Analytics):
- Purple accent border
- Purple icon glow

**Admin-only items** (Admin Panel, User Management):
- Red accent border
- Red icon glow
- Separated by divider

### 4. Role Badge CSS

```css
.role-badge {
  padding: 2px 8px;
  border-radius: 12px;
  font-size: 0.7rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.role-badge-admin {
  background: rgba(239, 68, 68, 0.15);
  color: #ef4444;
  border: 1px solid rgba(239, 68, 68, 0.3);
}

.role-badge-developer {
  background: rgba(139, 92, 246, 0.15);
  color: #8b5cf6;
  border: 1px solid rgba(139, 92, 246, 0.3);
}

.role-badge-user {
  background: rgba(16, 185, 129, 0.15);
  color: #10b981;
  border: 1px solid rgba(16, 185, 129, 0.3);
}
```

---

## Detailed Role Definitions

### 1. User Role

**Default role** assigned to all new registrations.

**Can Do:**
- Submit code for AI review
- View and manage own reviews
- Use AI Assistant and AI Generator
- Create custom review rules
- Manage subscription
- Submit support tickets
- Edit profile

**Cannot Do:**
- Access bug tracking system
- View analytics dashboard
- Access admin panel
- Manage other users
- View system logs

**UI Appearance:**
- No visible badge (clean interface)
- Standard navigation
- Green accent for "active" states

---

### 2. Developer Role

**Extended role** for development team members.

**Can Do (everything User can, plus):**
- **Bug Tracking**
  - Submit bug reports
  - View all bug reports
  - Update bug status
  - Delete bugs
- **Analytics**
  - View system-wide analytics
  - See usage statistics
  - View performance metrics
- **Debugging**
  - Access error logs
  - View system health

**Cannot Do:**
- Access admin panel
- Manage other users
- Modify system configuration

**UI Appearance:**
- 🟣 Purple "Developer" badge in header
- 🟣 Purple badge in sidebar
- Bug Reports and Analytics items highlighted
- Purple accent for Developer+ features

---

### 3. Admin Role

**Highest privilege** role for platform administration.

**Can Do (everything Developer can, plus):**
- **User Management**
  - View all users
  - Update user roles
  - Activate/deactivate users
  - Delete users
- **Admin Panel**
  - Access full admin dashboard
  - System configuration
  - Platform settings
- **System Logs**
  - View all activity logs
  - Audit trail
- **Ticket Management**
  - Manage all support tickets
  - Assign tickets
  - Close tickets

**UI Appearance:**
- 🔴 Red "Admin" badge in header
- 🔴 Red badge in sidebar
- Admin section with divider
- Red accent for admin-only features
- All Developer features also included

---

## Security Notes

### Email-Based Role Assignment
⚠️ **Important Security Considerations:**

1. **Email Domain Ownership**
   - Only add emails to `DEVELOPER_EMAILS` from domains you control
   - Verify email ownership before adding to configuration

2. **Admin Email Security**
   - Use a secure, company-controlled domain for admin email
   - Never use personal Gmail/Yahoo addresses for production admin
   - Consider using admin@yourcompany.com format

3. **Role Promotion After Registration**
   - Currently only assigned at registration
   - Admin can update roles via User Management page
   - Direct database modification possible (not recommended)

### Token-Based Security
- All protected endpoints require valid JWT token
- Role verified server-side on every request
- Tokens expire after 1 hour (configurable)

---

## Configuration

### Backend Environment Variables

File: `backend/.env`

```env
# =============================================================================
# RBAC Configuration
# =============================================================================

# Single admin email (exact match required)
ADMIN_EMAIL=admin@refactor.ai

# Developer emails (comma-separated, case-insensitive)
DEVELOPER_EMAILS=dev@refactor.ai,dev2@refactor.ai
```

### Adding More Developers

```env
DEVELOPER_EMAILS=dev1@refactor.ai,dev2@refactor.ai,dev3@refactor.ai
```

---

## Troubleshooting

### Issue: Wrong role assigned after registration

**Symptoms:**
- Registered with `dev@refactor.ai` but got "user" role

**Solutions:**
1. Check `.env` file exists in `backend/` directory
2. Verify email matches exactly (case-insensitive, trimmed)
3. Restart backend server
4. Check for typos in `.env` file

### Issue: 500 error on registration

**Symptoms:**
- Registration fails with server error

**Solutions:**
1. Ensure `load_dotenv()` is called in `auth_service.py`
2. Verify `.env` file format (no trailing commas)
3. Check backend console for specific error

### Issue: Can access restricted pages

**Symptoms:**
- Regular user can access `/bugs` or `/admin`

**Solutions:**
1. Check frontend route guards are implemented
2. Clear browser localStorage and login again
3. Verify JWT token contains correct role

### Issue: Role badge not showing

**Symptoms:**
- Logged in as admin/dev but no badge visible

**Solutions:**
1. Check `user.role` value in localStorage
2. Verify CSS is loaded for role badges
3. Check browser console for errors

---

## Testing Checklist

### User Role Testing

1. **Register** with `user@test.com`
2. **Login** and verify:
   - [ ] Dashboard accessible
   - [ ] Can submit code for review
   - [ ] Can access AI Assistant
   - [ ] `/bugs` redirects to `/dashboard`
   - [ ] `/admin` redirects to `/dashboard`
   - [ ] `/admin/analytics` redirects to `/dashboard`
   - [ ] No role badge visible in header
   - [ ] No "Bug Reports" in sidebar

### Developer Role Testing

1. **Register** with `dev@refactor.ai`
2. **Login** and verify:
   - [ ] Dashboard accessible
   - [ ] `/bugs` accessible
   - [ ] `/admin/analytics` accessible
   - [ ] 🟣 "Developer" badge in header
   - [ ] 🟣 "Developer" badge in sidebar
   - [ ] "Bug Reports" visible in sidebar (purple)
   - [ ] "Analytics" visible in sidebar (purple)
   - [ ] `/admin` redirects to `/dashboard`
   - [ ] No "Admin Panel" in sidebar

### Admin Role Testing

1. **Register** with `admin@refactor.ai`
2. **Login** and verify:
   - [ ] All routes accessible
   - [ ] 🔴 "Admin" badge in header
   - [ ] 🔴 "Admin" badge in sidebar
   - [ ] "Admin Panel" visible in sidebar (red)
   - [ ] "User Management" visible (red)
   - [ ] "Bug Reports" visible (red)
   - [ ] "Analytics" visible (red)

---

## File Reference

### Backend Files
- `backend/.env` - RBAC configuration
- `backend/services/auth_service.py` - Role assignment logic
- `backend/services/admin_service.py` - Role validation
- `backend/routes/` - Protected endpoints

### Frontend Files
- `frontend/src/App.js` - Route guards (DeveloperRoute, AdminRoute)
- `frontend/src/components/Header.js` - Role badge in dropdown
- `frontend/src/components/Sidebar.js` - Role-based navigation
- `frontend/src/components/Dashboard.js` - Role-based quick actions
- `frontend/src/contexts/AuthContext.js` - User role state

---

## Document Information

- **Version:** 2.0.0
- **Last Updated:** 2026-02-28
- **Project:** ReFactorAI - AI Code Reviewer
- **Status:** Ready for Implementation
