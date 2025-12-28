// services/api.js
import axios from 'axios';

// Create an axios instance
const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:5000/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000, // 30 seconds timeout
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor to add auth token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('access_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor to handle common errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Token expired or invalid - redirect to login
      localStorage.removeItem('access_token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// Auth API calls
export const authAPI = {
  login: (email, password) => api.post('/auth/login', { email, password }),
  register: (userData) => api.post('/auth/register', userData),
  getProfile: () => api.get('/auth/profile'),
  updateProfile: (profileData) => api.put('/auth/profile', profileData),
};

// Code review API calls
export const reviewAPI = {
  // Submit code for review
  submitCode: (codeData) => api.post('/reviews/submit', codeData),
  
  // Trigger AI review for a submission
  triggerReview: (submissionId) => api.post(`/reviews/review/${submissionId}`),
  
  // Get user's submissions
  getSubmissions: (page = 1, perPage = 10) => 
    api.get(`/reviews/submissions?page=${page}&per_page=${perPage}`),
  
  // Get a specific submission
  getSubmission: (submissionId) => api.get(`/reviews/submission/${submissionId}`),
  
  // Download review report
  downloadReport: (submissionId) => api.get(`/reviews/report/${submissionId}`, {
    responseType: 'blob' // For downloading files
  }),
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
};

// Admin API calls
export const adminAPI = {
  getUsers: (page = 1, perPage = 10, search = '') =>
    api.get(`/admin/users?page=${page}&per_page=${perPage}&search=${search}`),
  updateUser: (userId, userData) => api.put(`/admin/users/${userId}`, userData),
  deleteUser: (userId) => api.delete(`/admin/users/${userId}`),
  getAnalytics: () => api.get('/admin/analytics'),
  getUserReport: (userId) => api.get(`/admin/reports/users/${userId}`),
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

export default api;