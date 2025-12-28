# Deployment Guide

## Deploying to Vercel

This application consists of a React frontend and a Flask backend. To deploy to Vercel, you'll need to deploy the frontend separately from the backend.

### Frontend Deployment (to Vercel)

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
   - Navigate to the `frontend` directory: `cd frontend`
   - Run `vercel` and follow the prompts to deploy
   - Or run from the project root: `vercel frontend/`

3. **Deploy to Vercel using GitHub integration:**
   - Push your code to the GitHub repository
   - Go to vercel.com and connect your GitHub account
   - Import your project from GitHub
   - Set the root directory to `frontend`
   - Set the build command to: `cd frontend && npm install && npm run build`
   - Set the output directory to: `frontend/build`
   - Add environment variables in the Vercel dashboard

4. **Configure API rewrites in Vercel:**
   - The `vercel.json` file in the root directory handles API rewrites
   - Update the rewrite destination in `vercel.json` to point to your backend:
     ```json
     {
       "rewrites": [
         {
           "source": "/api/(.*)",
           "destination": "https://your-backend-domain.com/api/$1"
         }
       ]
     }
     ```

### Backend Deployment

The Flask backend needs to be deployed separately. You can deploy it to:

- **Heroku:**
  1. Create a `Procfile` with: `web: gunicorn app:app`
  2. Add `gunicorn` to your `requirements.txt` (already done)
  3. Deploy using the Heroku CLI or GitHub integration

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

### Environment Variables

Make sure to set these environment variables in your deployment environments:

**Backend (.env):**
- `SECRET_KEY` - Flask secret key
- `JWT_SECRET_KEY` - JWT secret key
- `MONGODB_URI` - MongoDB connection string
- `MONGODB_DB_NAME` - MongoDB database name
- `GROQ_API_KEY` - Groq API key (optional)
- `PORT` - Port number (default: 5000)

**Frontend (.env.production):**
- `REACT_APP_API_URL` - Base URL for your backend API

### Important Notes

1. The backend and frontend must be deployed separately
2. Update the API URL in both `vercel.json` and frontend environment variables to match your backend deployment
3. Ensure CORS is properly configured if your frontend and backend are on different domains
4. For production, use a proper database (MongoDB Atlas recommended) rather than local storage
5. Use environment variables for all sensitive configuration

### Sample Production Setup

**Frontend (Vercel):**
- Domain: `https://ai-code-reviewer.vercel.app`
- API rewrites to: `https://ai-code-reviewer-backend.herokuapp.com`

**Backend (Heroku):**
- Domain: `https://ai-code-reviewer-backend.herokuapp.com`
- Database: MongoDB Atlas

### Step-by-Step Vercel Deployment

1. Make sure your GitHub repository is up to date with the latest code
2. Go to [vercel.com](https://vercel.com) and create an account or login
3. Click "New Project" and select your GitHub repository
4. Configure the project settings:
   - Framework: Create React App (or None if it doesn't detect properly)
   - Root Directory: `frontend`
   - Build Command: `cd frontend && npm install && npm run build`
   - Output Directory: `frontend/build`
5. Add environment variables in the "Environment Variables" section:
   - `REACT_APP_API_URL`: Your backend API URL
6. Click "Deploy" and wait for the build to complete
7. Your frontend will be deployed and accessible at the provided URL
8. Update the `vercel.json` file with your actual backend URL for API rewrites