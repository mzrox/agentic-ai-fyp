# FYP Agentic AI Chatbot - Setup Guide

## Prerequisites

- Docker and Docker Compose installed
- Access to your Supabase project
- Gemini API key (can be configured via frontend)

## Quick Start

1. **Clone/Download the project**

2. **Set up environment variables**
   - Copy `.env.example` to `.env` (if not already present)
   - The `.env` file should already contain your Supabase credentials

3. **Run the database migration**
   - In your Supabase dashboard, go to SQL Editor
   - Run the migration file: `supabase/migrations/001_create_agent_config.sql`
   - This creates the `agent_config` table for dynamic configuration

4. **Build and run with Docker**
   ```bash
   docker compose up --build
   ```

5. **Access the application**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Documentation: http://localhost:8000/docs

## First Time Setup

1. **Login**
   - Use your Supabase user credentials (supervisor or manager role)
   - Only users with `supervisor` or `manager` role can access the chatbot

2. **Configure the Chatbot (Managers only)**
   - Click "Show Config" in the header
   - Enter your Gemini API key (if different from default)
   - Adjust model settings (temperature, max tokens, etc.)
   - Set a custom system prompt if needed
   - Click "Save Configuration"

3. **Start Chatting**
   - Type natural language commands like:
     - "Show me all pending projects"
     - "Create a meeting for project X"
     - "Update student CGPA for registration number Y"
     - "Delete project Z"

## Features

### Dynamic Configuration
- All settings stored in Supabase `agent_config` table
- No hardcoded values
- Managers can update configuration via frontend
- Changes take effect immediately

### Database Operations
The chatbot can perform:
- **Projects**: Create, read, update, delete
- **Students**: View, update CGPA and details
- **Supervisors**: View, update information
- **Meetings**: Create, update, view
- **Documents**: View uploads, update marks/reviews
- **Proposals**: View, update status
- **Notifications**: Create notifications
- **Teams**: View and add team members

### Security
- Role-based access control (supervisors and managers only)
- JWT token authentication via Supabase
- All operations logged in audit_logs table

## Docker Caching

Docker will cache layers for faster subsequent builds:
- Dependencies are cached after first build
- Only changed files trigger rebuilds
- Use `docker compose up --build` to force rebuild if needed

## Troubleshooting

### Backend not starting
- Check if port 8000 is available
- Verify Supabase credentials in `.env`
- Check Docker logs: `docker compose logs backend`

### Frontend not starting
- Check if port 3000 is available
- Verify environment variables
- Check Docker logs: `docker compose logs frontend`

### Chatbot not responding
- Verify Gemini API key is configured
- Check backend logs for errors
- Ensure `agent_config` table exists in Supabase

### Authentication issues
- Verify user has supervisor or manager role
- Check Supabase auth is working
- Verify JWT token is being sent correctly

## Development

### Backend Development
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
```

### Frontend Development
```bash
cd frontend
npm install
npm run dev
```

## Architecture

- **Backend**: FastAPI (Python) with Gemini AI
- **Frontend**: Next.js with React and Tailwind CSS
- **Database**: Supabase (PostgreSQL)
- **AI Model**: Google Gemini (configurable)

## Notes

- All configuration is dynamic and stored in Supabase
- No hardcoded API keys or model names
- Docker volumes ensure data persistence
- Conversation history is stored in memory (can be moved to DB)

