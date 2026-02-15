# AI Code Reviewer

A comprehensive AI-powered code review application that provides automated code analysis, bug detection, security scanning, and improvement suggestions for multiple programming languages.

## Features

### For Users
- **Multi-language Support**: Python, Java, C/C++, JavaScript, PHP, HTML/CSS, SQL
- **Review Types**: Quick Review, Deep Review, Security Review, Performance Review, Bug Fix Review
- **AI-Powered Analysis**: Automated code review with detailed suggestions using Groq AI
- **Code Editor**: Integrated Monaco Editor with syntax highlighting
- **File Upload**: Support for uploading code files
- **Review Reports**: Downloadable PDF reports
- **Version History**: Track code changes and review history
- **Personalized Suggestions**: AI learns from user patterns
- **Usage Insights**: Statistics on reviews and languages used
- **AI Chat Assistant**: Interactive AI assistant for debugging and explanations

### For Admins
- **User Management**: Add, edit, deactivate, delete users
- **Analytics Dashboard**: System-wide statistics and trends
- **Activity Monitoring**: Track user actions and login history
- **Report Generation**: Generate reports for users or system-wide
- **System Configuration**: Manage AI settings and allowed languages

## Tech Stack

### Backend
- **Python Flask** REST API
- **MongoDB** for database
- **JWT** for authentication
- **Groq AI** for code review and chat
- **ReportLab** for PDF generation
- **Werkzeug** for file uploads

### Frontend
- **React.js** with React Router
- **Monaco Editor** for code editing
- **Bootstrap** for UI components
- **Axios** for API calls

## Installation & Setup

### Prerequisites
- Python 3.8 or higher
- MongoDB (recommended) or local fallback (for easy testing)
- Groq API Key (from https://console.groq.com/) - optional for basic functionality
- WhatsApp Business Account (optional, for WhatsApp notifications)

### Backend Setup

1. Navigate to the backend directory:
   ```bash
   cd backend
   ```

2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. **Database Setup Options:**

   **Option A: MongoDB (Recommended for production)**
   - Set up a MongoDB Atlas account or run a local MongoDB instance
   - Update the MONGODB_URI in the .env file

   **Option B: Local fallback (Easier for development/testing)**
   - No setup required! The app will automatically use a local MongoDB connection if no MONGODB_URI is provided
   - Just skip this step and proceed to environment configuration

5. Create a `.env` file in the backend directory:
   ```env
   SECRET_KEY=your-secret-key-here
   JWT_SECRET_KEY=jwt-secret-key-here
   MONGODB_URI=mongodb://localhost:27017/
   MONGODB_DB_NAME=ai_code_reviewer
   GROQ_API_KEY=your-groq-api-key-here
   PORT=5000
   ```

6. Test database connection (optional):
   ```bash
   python test_mongodb_connection.py
   ```

7. Initialize the database:
   ```bash
   python init_db.py
   ```

7. Start the backend server:
   ```bash
   python app.py
   ```

### Frontend Setup

1. Navigate to the frontend directory:
   ```bash
   cd frontend
   ```

2. Install dependencies:
   ```bash
   npm install
   ```

3. Start the development server:
   ```bash
   npm start
   ```

The application will be available at `http://localhost:3000`

## Default Admin Account

After running `python init_db.py`, you can login with:
- **Email**: admin@example.com
- **Password**: password123

## WhatsApp Integration Setup (Optional)

The admin panel uses WhatsApp's click-to-chat feature to send reports to developers. This opens WhatsApp with pre-filled messages without requiring server-side API configuration.

When you click "Report to Devs" in the admin panel, it will open WhatsApp with a pre-filled message to these default numbers:
- +91 84897 35823
- +91 78100 20211
- +91 86676 64878
- +91 90426 43515

To change these numbers, update the `developerNumbers` array in the frontend components:
- `frontend/src/components/AdminDashboard.js`
- `frontend/src/components/AdminTickets.js`

For detailed information, see [WHATSAPP_SETUP.md](WHATSAPP_SETUP.md).

## Usage

### For Users
1. **Register/Login**: Create an account or login with existing credentials
2. **Submit Code**: Use the code editor to write/paste code or upload files
3. **AI Review**: Select review type and get comprehensive analysis
4. **View Results**: See suggestions, improved code, and test cases
5. **Chat with AI**: Get help with debugging and programming questions
6. **Download Reports**: Get PDF reports of your reviews

### For Admins
1. **Dashboard**: Monitor system statistics and recent activity
2. **User Management**: Manage user accounts and permissions
3. **Analytics**: View detailed usage statistics and reports
4. **System Settings**: Configure AI models and review parameters

## Usage

### First Time Setup
1. Register as a new user or login with existing credentials
2. If registering as admin, set role to 'admin' during registration

### For Users
1. **Submit Code**: Use the code editor to write/paste code or upload a file
2. **Select Review Type**: Choose from Quick, Deep, Security, Performance, or Bug Fix review
3. **AI Review**: The system will analyze your code and provide suggestions
4. **View Results**: See side-by-side comparison, scorecard, and test cases
5. **Download Reports**: Get PDF reports of the review results

### For Admins
1. **Dashboard**: View system analytics and recent activity
2. **User Management**: Add, edit, or deactivate user accounts
3. **Analytics**: Monitor usage trends and generate reports

## API Endpoints

### Authentication
- `POST /api/auth/register` - Register new user
- `POST /api/auth/login` - User login
- `GET /api/auth/profile` - Get user profile
- `PUT /api/auth/profile` - Update user profile

### Code Reviews
- `POST /api/reviews/submit` - Submit code for review
- `GET /api/reviews/submissions` - Get user's submissions
- `GET /api/reviews/submission/:id` - Get specific submission and review
- `POST /api/reviews/review/:id` - Trigger AI review
- `GET /api/reviews/report/:id` - Download review report

### Admin
- `GET /api/admin/users` - Get all users
- `PUT /api/admin/users/:id` - Update user
- `DELETE /api/admin/users/:id` - Delete user
- `GET /api/admin/analytics` - Get system analytics
- `GET /api/admin/reports/users/:id` - Get user report

## Project Structure

```
ai-code-reviewer/
├── backend/
│   ├── models.py        # SQLAlchemy database models
│   ├── routes/          # Flask API routes
│   ├── utils/           # AI and utility functions
│   ├── uploads/         # Uploaded files
│   ├── app.py           # Main Flask application
│   ├── init_db.py       # Database initialization
│   ├── test_db.py       # Database testing script
│   ├── requirements.txt # Python dependencies
│   └── .env            # Environment configuration
├── frontend/
│   ├── src/
│   │   ├── components/  # React components
│   │   ├── contexts/    # React contexts
│   │   ├── services/    # API services
│   │   ├── utils/       # Utility functions
│   │   └── styles/      # CSS styles
│   ├── public/          # Static files
│   └── package.json
├── database/            # Database schemas/scripts
└── README.md
```

## Security Features

- JWT-based authentication
- Password hashing with bcrypt
- Input validation and sanitization
- File upload restrictions
- Rate limiting (can be added)
- CORS configuration
- Helmet for security headers

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is licensed under the MIT License.

## Support

For support or questions, please open an issue in the repository.