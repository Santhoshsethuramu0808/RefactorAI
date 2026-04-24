// services/api.js
import axios from 'axios';

// Create an axios instance
const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:5000/api';

// ============================================================================
// RESPONSE CACHE & REQUEST DEDUPLICATION
// ============================================================================
const responseCache = new Map();
const inflightRequests = new Map();
const DEFAULT_TTL = 60000; // 60 seconds

function getCookie(name) {
  if (typeof document === 'undefined') return null;
  const value = `; ${document.cookie}`;
  const parts = value.split(`; ${name}=`);
  if (parts.length === 2) {
    return parts.pop().split(';').shift();
  }
  return null;
}

/**
 * Generate cache key from URL and params safely
 */
function getCacheKey(url, params) {
  try {
    return url + JSON.stringify(params || {});
  } catch (e) {
    // Fallback for circular structures
    return url + (params ? '-complex-params' : '');
  }
}

/**
 * Clear API cache entries
 * @param {string|null} urlFragment - Optional URL fragment to selectively clear
 */
export function clearApiCache(urlFragment = null) {
  if (urlFragment) {
    // Clear only matching entries
    for (const key of responseCache.keys()) {
      if (key.includes(urlFragment)) {
        responseCache.delete(key);
        inflightRequests.delete(key);
      }
    }
  } else {
    // Clear all cache
    responseCache.clear();
    inflightRequests.clear();
  }
}

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000, // Reduced from 30s to 15s for faster failover
  withCredentials: true,
  headers: {
    'Content-Type': 'application/json',
  },
});

let refreshPromise = null;

// Request interceptor to add auth token and handle caching
api.interceptors.request.use(
  async (config) => {
    // Add auth token
    const token = localStorage.getItem('access_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }

    // Attach CSRF token for state-changing requests (double-submit cookie pattern)
    const method = (config.method || 'get').toLowerCase();
    if (['post', 'put', 'patch', 'delete'].includes(method)) {
      let csrfToken = getCookie('csrf_token');

      // Self-heal missing CSRF cookie by requesting a fresh token once.
      // This avoids 403s for users with older sessions/tokens.
      if (!csrfToken && !config.url?.includes('/auth/csrf-token')) {
        const hasAuthToken = !!token;
        if (hasAuthToken) {
          try {
            await api.get('/auth/csrf-token');
            csrfToken = getCookie('csrf_token');
          } catch (csrfError) {
            console.warn('Failed to bootstrap CSRF token:', csrfError);
          }
        }
      }

      if (csrfToken) {
        config.headers['X-CSRF-Token'] = csrfToken;
      }
    }

    // Handle GET request caching and deduplication
    if (config.method === 'get') {
      const cacheKey = getCacheKey(config.url, config.params);
      const now = Date.now();

      // Check for cached response
      const cached = responseCache.get(cacheKey);
      if (cached && now - cached.timestamp < DEFAULT_TTL) {
        // Return cached data immediately by rejecting with a special marker
        console.log(`[API Cache ✓ HIT] ${config.url} - Age: ${Math.round((Date.now() - cached.timestamp) / 1000)}s`);
        const cacheError = {
          cached: true,
          data: cached.data,
          config: config
        };
        // Store original promise for potential chaining
        cacheError.promise = Promise.reject(cacheError);
        return cacheError.promise;
      }

      // Track new request

      console.log(`[API Cache ✗ MISS] ${config.url} - Fetching from server`);
    }

    return config;
  },
  async (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor to handle caching and common errors
api.interceptors.response.use(
  (response) => {
    // Cache successful GET responses
    if (response.config.method === 'get' && response.status === 200) {
      const cacheKey = getCacheKey(response.config.url, response.config.params);
      responseCache.set(cacheKey, {
        data: response.data,
        timestamp: Date.now()
      });
      console.log(`[API Cache + STORED] ${response.config.url} - Cached for 60s`);
      // Clean up in-flight request tracking
      inflightRequests.delete(cacheKey);
    }
    return response;
  },
  async (error) => {
    // Handle cached response marker
    if (error.cached) {
      return {
        data: error.data,
        status: 200,
        statusText: 'OK (from cache)',
        headers: {},
        config: error.config,
        request: {}
      };
    }

    // Clean up in-flight request on error
    if (error.config) {
      const cacheKey = getCacheKey(error.config.url, error.config.params);
      inflightRequests.delete(cacheKey);
    }

    // Handle 401 unauthorized - attempt token refresh first
    if (error.response?.status === 401) {
      const originalRequest = error.config || {};
      const isAuthEndpoint =
        originalRequest.url?.includes('/auth/login') ||
        originalRequest.url?.includes('/auth/register') ||
        originalRequest.url?.includes('/auth/forgot-password') ||
        originalRequest.url?.includes('/auth/reset-password') ||
        originalRequest.url?.includes('/auth/verify-reset-token');

      // Avoid infinite refresh loops
      if (isAuthEndpoint || originalRequest.url?.includes('/auth/refresh') || originalRequest._retry) {
        localStorage.removeItem('access_token');
        localStorage.removeItem('user');
        responseCache.clear();
        if (!isAuthEndpoint) {
          window.location.href = '/login';
        }
        return Promise.reject(error);
      }

      originalRequest._retry = true;

      try {
        if (!refreshPromise) {
          refreshPromise = api.post('/auth/refresh', {}).finally(() => {
            refreshPromise = null;
          });
        }

        const response = await refreshPromise;
        const newAccessToken = response.data.access_token;
        localStorage.setItem('access_token', newAccessToken);

        return api.request(originalRequest);
      } catch (refreshError) {
        console.error('Token refresh failed:', refreshError);
        localStorage.removeItem('access_token');
        localStorage.removeItem('user');
        responseCache.clear();
        window.location.href = '/login';
        return Promise.reject(error);
      }
    }

    return Promise.reject(error);
  }
);

// Auth API calls
export const authAPI = {
  login: (email, password) => api.post('/auth/login', { email, password }),
  getCsrfToken: () => api.get('/auth/csrf-token'),
  register: (userData) => api.post('/auth/register', userData),
  getProfile: () => api.get('/auth/profile'),
  getMe: () => api.get('/auth/me'),
  updateProfile: (profileData) => api.put('/auth/profile', profileData),
  forgotPassword: (email) => api.post('/auth/forgot-password', { email }),
  resetPassword: (token, newPassword) => api.post('/auth/reset-password', { token, new_password: newPassword }),
  verifyResetToken: (token) => api.post('/auth/verify-reset-token', { token }),
  refreshToken: () => api.post('/auth/refresh', {}),
};

// OAuth API calls
export const oauthAPI = {
  getAuthUrl: (provider, redirectUri) =>
    api.get(`/oauth/auth/${provider}`, { params: { redirect_uri: redirectUri } }),
  exchangeToken: (code) => api.post('/oauth/exchange-token', { code }),
  linkAccount: (provider, code, state) =>
    api.post(`/oauth/link/${provider}`, { code, state }),
  unlinkAccount: (provider) => api.delete(`/oauth/unlink/${provider}`),
  getProviders: () => api.get('/oauth/providers'),
};

// Code review API calls
export const reviewAPI = {
  // Submit code for review
  submitCode: (codeData) => api.post('/reviews/submit', codeData),

  // Trigger AI review for a submission
  triggerReview: (submissionId) => api.post(`/reviews/review/${submissionId}`),

  // Retry a failed review (no quota cost)
  retryReview: (submissionId) => api.post(`/reviews/retry/${submissionId}`),

  // Get user's submissions
  getSubmissions: (page = 1, perPage = 10) =>
    api.get(`/reviews/submissions?page=${page}&per_page=${perPage}`),

  // Get a specific submission
  getSubmission: (submissionId) => api.get(`/reviews/submission/${submissionId}`),

  // Download review report
  downloadReport: (submissionId) => api.get(`/reviews/report/${submissionId}`, {
    responseType: 'blob',
  }),

  // Generate a public share link for a completed review
  shareReview: (submissionId) => api.post(`/reviews/share/${submissionId}`),

  // Fetch a publicly shared review (no auth required)
  getSharedReview: (shareToken) => api.get(`/reviews/shared/${shareToken}`),

  // Personal insights / analytics
  getInsights: () => api.get('/reviews/insights'),
};

// Project API calls
export const projectAPI = {
  createProject: (projectData) => api.post('/projects', projectData),
  getProjects: (page = 1, perPage = 10) =>
    api.get(`/projects?page=${page}&per_page=${perPage}`),
  getProject: (projectId) => api.get(`/projects/${projectId}`),
  updateProject: (projectId, projectData) => api.put(`/projects/${projectId}`, projectData),
  deleteProject: (projectId) => api.delete(`/projects/${projectId}`),
  getProjectReviews: (projectId, page = 1, perPage = 10) =>
    api.get(`/projects/${projectId}/reviews?page=${page}&per_page=${perPage}`),
};

// Team API calls
export const teamAPI = {
  createTeam: (teamData) => api.post('/teams', teamData),
  getTeams: () => api.get('/teams'),
  getTeam: (teamId) => api.get(`/teams/${teamId}`),
  updateTeam: (teamId, teamData) => api.put(`/teams/${teamId}`, teamData),
  deleteTeam: (teamId) => api.delete(`/teams/${teamId}`),
  addTeamMember: (teamId, memberData) => api.post(`/teams/${teamId}/members`, memberData),
  removeTeamMember: (teamId, userId) => api.delete(`/teams/${teamId}/members/${userId}`),
  leaveTeam: (teamId) => api.post(`/teams/${teamId}/leave`),
  getTeamReviews: (teamId) => api.get(`/teams/${teamId}/reviews`),
};

// Admin API calls
export const adminAPI = {
  getUsers: (page = 1, perPage = 10, search = '') =>
    api.get(`/admin/users?page=${page}&per_page=${perPage}&search=${search}`),
  updateUser: (userId, userData) => api.put(`/admin/users/${userId}`, userData),
  deleteUser: (userId) => api.delete(`/admin/users/${userId}`),
  getAnalytics: () => api.get('/admin/analytics'),
  getUserReport: (userId) => api.get(`/admin/reports/users/${userId}`),
  getHealth: () => api.get('/admin/health'),
  getApiKeys: (params = {}) => api.get('/admin/api-keys', { params }),
  revokeApiKey: (keyId) => api.delete(`/admin/api-keys/${keyId}`),
};

// GitHub API calls
export const githubAPI = {
  connect: (token) => api.post('/github/connect', { github_token: token }),
  getRepositories: (page = 1, perPage = 30, type = 'all') =>
    api.get(`/github/repositories?page=${page}&per_page=${perPage}&type=${type}`),
  getRepoFiles: (owner, repo, path = '') =>
    api.get(`/github/repositories/${owner}/${repo}/files?path=${path}`),
  requestReview: (reviewData) => api.post('/github/review-request', reviewData),
};

// Ticket API calls
export const ticketAPI = {
  // Submit a new ticket
  submitTicket: (ticketData) => api.post('/tickets/submit', ticketData),

  // Get user's tickets
  getUserTickets: (page = 1, perPage = 10) =>
    api.get(`/tickets/my-tickets?page=${page}&per_page=${perPage}`),

  // Get all tickets (admin only)
  getAllTickets: (page = 1, perPage = 10, filters = {}) => {
    const params = new URLSearchParams();
    params.append('page', page);
    params.append('per_page', perPage);
    Object.keys(filters).forEach(key => {
      if (filters[key]) {
        params.append(key, filters[key]);
      }
    });
    return api.get(`/tickets/admin/tickets?${params.toString()}`);
  },

  // Update ticket status (admin only)
  updateTicket: (ticketId, updateData) => api.put(`/tickets/admin/ticket/${ticketId}/update`, updateData),
};

// Custom Review Rules API calls
export const rulesAPI = {
  getRules: () => api.get('/rules/'),
  createRule: (data) => api.post('/rules/', data),
  updateRule: (id, data) => api.put(`/rules/${id}`, data),
  deleteRule: (id) => api.delete(`/rules/${id}`),
};

// Subscription / billing API calls
export const subscriptionAPI = {
  getCurrent: () => api.get('/subscription/current'),
  getPlans: () => api.get('/subscription/plans'),
  getQuota: (type = 'reviews') => api.get(`/subscription/quota?type=${type}`),
  getInvoices: (page = 1, perPage = 20) =>
    api.get(`/subscription/invoices?page=${page}&per_page=${perPage}`),
  getInvoicePdf: (invoiceId) =>
    api.get(`/subscription/invoices/${invoiceId}/pdf`, { responseType: 'blob' }),
  // Dummy (mock) payment — upgrades plan without real payment processing
  mockCheckout: (tier) => api.post('/subscription/mock-checkout', { tier }),
  // Stripe checkout session — returns {checkout_url} or {demo_mode: true, success: true}
  createCheckout: (tier) => api.post('/subscription/checkout/create', { tier }),
};

// AI Settings API
export const settingsAPI = {
  getAiProvider: () => api.get('/settings/ai-provider'),
  updateAiProvider: (data) => api.put('/settings/ai-provider', data),
};

// Scheduled Reviews API
export const schedulesAPI = {
  list: () => api.get('/schedules/'),
  create: (data) => api.post('/schedules/', data),
  get: (id) => api.get(`/schedules/${id}`),
  update: (id, data) => api.put(`/schedules/${id}`, data),
  delete: (id) => api.delete(`/schedules/${id}`),
  runNow: (id) => api.post(`/schedules/${id}/run`),
};

// Offline Sync API
export const syncAPI = {
  batch: (submissions) => api.post('/sync/batch', { submissions }),
};

// Review Comments API
export const commentsAPI = {
  list: (reviewId) => api.get(`/comments/${reviewId}`),
  create: (reviewId, data) => api.post(`/comments/${reviewId}`, data),
  update: (reviewId, commentId, data) => api.put(`/comments/${reviewId}/${commentId}`, data),
  delete: (reviewId, commentId) => api.delete(`/comments/${reviewId}/${commentId}`),
  resolve: (reviewId, commentId, resolved) => api.post(`/comments/${reviewId}/${commentId}/resolve`, { resolved }),
};

// PR Auto-Assignment API
export const prAssignmentAPI = {
  listRules: () => api.get('/pr-assignment/rules'),
  createRule: (data) => api.post('/pr-assignment/rules', data),
  updateRule: (id, data) => api.put(`/pr-assignment/rules/${id}`, data),
  deleteRule: (id) => api.delete(`/pr-assignment/rules/${id}`),
  preview: (filePaths) => api.post('/pr-assignment/preview', { file_paths: filePaths }),
};

// API Keys
export const apiKeysAPI = {
  list: () => api.get('/api-keys'),
  // Accept either a name string or a full payload object {name, expires_in_days}
  create: (nameOrPayload) =>
    api.post('/api-keys', typeof nameOrPayload === 'string' ? { name: nameOrPayload } : nameOrPayload),
  revoke: (id) => api.delete(`/api-keys/${id}`),
  getUsage: (id) => api.get(`/api-keys/${id}/usage`),
};

// Bulk Review
export const bulkReviewAPI = {
  upload: (formData) => api.post('/bulk-review/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  }),
};

// Badge URL helper (public, no auth)
export const badgeAPI = {
  reviewBadgeUrl: (reviewId) => `${api.defaults.baseURL}/badge/review/${reviewId}`,
};

// Team invites
export const teamInviteAPI = {
  invite: (teamId, email, role = 'member') => api.post(`/teams/${teamId}/invite`, { email, role }),
};

export default api;
