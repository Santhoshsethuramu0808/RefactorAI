# Deployment Guide

## Deploying to Vercel

This application consists of a React frontend and a Flask backend. Vercel primarily supports frontend applications, so there are two approaches for deployment:

### Approach 1: Frontend on Vercel, Backend on a separate service (Recommended)

This is the most reliable approach for complex Flask applications.

#### Frontend Deployment (to Vercel)

1. **Prepare the frontend for deployment:**
   - Navigate to the `frontend` directory
   - Update the `.env.production` file with your backend API URL:
     ```
     REACT_APP_API_URL=https://your-backend-domain.com
     ```
   - Build the frontend:
     ```bash
     npm run build
     ```

2. **Deploy to Vercel using the CLI:**
   - Install Vercel CLI: `npm i -g vercel`
   - Login to your Vercel account: `vercel login`
   - Navigate to the project root: `cd .`
   - Run `vercel` and follow the prompts to deploy
   - Vercel will use the configuration in `vercel.json`

3. **Deploy to Vercel using GitHub integration:**
   - Push your code to the GitHub repository
   - Go to vercel.com and connect your GitHub account
   - Import your project from GitHub
   - Vercel will use the `vercel.json` configuration
   - Add environment variables in the Vercel dashboard

4. **Configure API routes in Vercel:**
   - The `vercel.json` file in the root directory handles API routing
   - Update the route destination in `vercel.json` to point to your backend:
     ```json
     {
       "routes": [
         {
           "src": "/api/(.*)",
           "dest": "https://your-backend-domain.com/api/$1"
         }
       ]
     }
     ```

#### Backend Deployment

The Flask backend needs to be deployed separately. You can deploy it to:

- **Heroku:**
  1. Create a `Procfile` with: `web: gunicorn app:app`
  2. Add `gunicorn` to your `requirements.txt` (already done)
  3. Deploy using the Heroku CLI or GitHub integration

- **Render:**
  1. Connect your GitHub repository to Render
  2. Create a new Web Service
  3. Set the runtime to Python
  4. Set the build command to: `pip install -r requirements.txt`
  5. Set the start command to: `gunicorn app:app`

- **Railway:**
  1. Connect your GitHub repository to Railway
  2. Set the build command to `pip install -r requirements.txt`
  3. Set the start command to `gunicorn app:app`

- **DigitalOcean App Platform:**
  1. Connect your GitHub repository
  2. Configure as a Web Service
  3. Set the run command to `gunicorn -w 4 -b 0.0.0.0:$PORT app:app`

- **AWS, Google Cloud, Azure:**
  Deploy as a standard Python web application

### Approach 2: Deploying both frontend and backend on Vercel (Advanced)

Vercel supports Python serverless functions, but complex Flask applications with database connections and multiple blueprints may require significant refactoring to work properly in a serverless environment. This approach is not recommended for this application due to:

- Database connection management in serverless environment
- Complex routing with Flask blueprints
- Session management
- File uploads and processing
- Long-running processes

### Environment Variables

Make sure to set these environment variables in your deployment environments:

**Backend (.env):**
- `SECRET_KEY` - Flask secret key
- `JWT_SECRET_KEY` - JWT secret key
- `MONGODB_URI` - MongoDB connection string
- `MONGODB_DB_NAME` - MongoDB database name
- `GROQ_API_KEY` - Groq API key (optional)
- `PORT` - Port number (default: 5000)

**Frontend (Vercel Environment Variables):**
- `REACT_APP_API_URL` - Base URL for your backend API

### Important Notes

1. For the recommended approach, the backend and frontend must be deployed separately
2. Update the API URL in both `vercel.json` and Vercel environment variables to match your backend deployment
3. Ensure CORS is properly configured if your frontend and backend are on different domains
4. For production, use a proper database (MongoDB Atlas recommended) rather than local storage
5. Use environment variables for all sensitive configuration

### Sample Production Setup

**Frontend (Vercel):**
- Domain: `https://ai-code-reviewer.vercel.app`
- API routes to: `https://ai-code-reviewer-backend.onrender.com`

**Backend (Render):**
- Domain: `https://ai-code-reviewer-backend.onrender.com`
- Database: MongoDB Atlas

### Step-by-Step Vercel Deployment (Recommended Approach)

1. Deploy your backend first to a service like Render, Heroku, or Railway
2. Make sure your GitHub repository is up to date with the latest code
3. Go to [vercel.com](https://vercel.com) and create an account or login
4. Click "New Project" and select your GitHub repository
5. Vercel will automatically use the configuration in `vercel.json`
6. Add environment variables in the "Environment Variables" section:
   - `REACT_APP_API_URL`: Your backend API URL (e.g., `https://your-backend.onrender.com`)
7. Click "Deploy" and wait for the build to complete
8. Your frontend will be deployed and accessible at the provided URL
9. The `vercel.json` file will route API requests to your backend service