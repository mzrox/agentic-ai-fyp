# FYP Agentic AI Chatbot - Project Summary

## Overview

A fully dynamic, Docker-based agentic AI chatbot system for the FYP Management Portal that allows supervisors and managers to interact with the database through natural language commands.

## Key Features

### ✅ Fully Dynamic Configuration
- **No hardcoded values** - Everything is configurable via frontend
- Configuration stored in Supabase `agent_config` table
- Settings include:
  - Gemini API key
  - Model name (e.g., gemini-2.5-flash)
  - Temperature, max tokens
  - Custom system prompts
  - Enable/disable chatbot

### ✅ Agentic Capabilities
- Natural language understanding
- Function calling for database operations
- Context-aware conversations
- Action execution with confirmation

### ✅ Database Operations
The chatbot can perform CRUD operations on:
- **Projects**: Create, read, update, delete, filter by status/semester
- **Students**: View, update CGPA, filter by registration number
- **Supervisors**: View, update information, filter by status
- **Meetings**: Create, update, view, filter by project/supervisor
- **Documents**: View uploads, update marks and reviews
- **Proposals**: View, update status, filter by student/supervisor
- **Notifications**: Create notifications for users
- **Teams**: View project teams, add team members

### ✅ Security & Access Control
- JWT authentication via Supabase
- Role-based access (supervisors and managers only)
- Token verification on every request
- Audit logging support

### ✅ Docker-Based Deployment
- Single command deployment: `docker compose up --build`
- Layer caching for faster rebuilds
- Volume persistence
- Network isolation

## Architecture

```
┌─────────────────┐
│   Frontend      │  Next.js + React + Tailwind
│   (Port 3000)   │  - Chat Interface
└────────┬────────┘  - Config Panel
         │
         │ HTTP/REST
         │
┌────────▼────────┐
│   Backend API    │  FastAPI (Python)
│   (Port 8000)    │  - Chat endpoint
└────────┬────────┘  - Config management
         │           - Authentication
         │
         │ Supabase Client
         │
┌────────▼────────┐
│   Supabase      │  PostgreSQL Database
│   Database      │  - All FYP tables
└────────┬────────┘  - agent_config table
         │           - Auth system
         │
         │ Gemini API
         │
┌────────▼────────┐
│   Google Gemini │  AI Model
│   (gemini-2.5)  │  - Function calling
└─────────────────┘  - Natural language
```

## File Structure

```
FYP_AGENTIC_AI/
├── docker-compose.yml          # Docker orchestration
├── .env                        # Environment variables
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── main.py                # FastAPI app
│   ├── config_manager.py      # Dynamic config management
│   ├── chatbot_service.py     # Gemini AI integration
│   ├── database_tools.py      # Database operation tools
│   └── models.py              # Pydantic models
├── frontend/
│   ├── Dockerfile
│   ├── package.json
│   ├── app/
│   │   ├── page.tsx           # Main page
│   │   ├── layout.tsx
│   │   └── globals.css
│   ├── components/
│   │   ├── ChatInterface.tsx  # Chat UI
│   │   └── ConfigPanel.tsx    # Config UI
│   └── lib/
│       └── supabase.ts        # Supabase client
├── supabase/
│   └── migrations/
│       └── 001_create_agent_config.sql
└── README.md
```

## How It Works

1. **User Authentication**
   - User logs in via Supabase Auth
   - JWT token stored in session
   - Role verified (supervisor/manager)

2. **Configuration Loading**
   - Backend loads config from `agent_config` table
   - Falls back to environment variables if table empty
   - Config includes API keys, model settings, etc.

3. **Chat Interaction**
   - User sends natural language message
   - Backend sends to Gemini with:
     - Available tools/functions
     - Conversation history
     - System prompt
   - Gemini determines which tools to use
   - Backend executes database operations
   - Results sent back to Gemini for final response
   - Response displayed to user

4. **Configuration Updates**
   - Manager updates settings via frontend
   - Changes saved to `agent_config` table
   - Backend reloads config
   - Chatbot service reinitialized

## Database Schema Addition

New table: `agent_config`
- Stores all chatbot configuration
- Managed via frontend (managers only)
- Supports RLS policies

## Security Considerations

- ✅ JWT token authentication
- ✅ Role-based access control
- ✅ Input validation
- ✅ SQL injection protection (via Supabase client)
- ✅ CORS configuration
- ✅ Environment variable security

## Future Enhancements

- Store conversation history in database
- Add more sophisticated function calling
- Implement audit logging for all actions
- Add rate limiting
- Support for file uploads via chatbot
- Multi-language support
- Voice interface

## Testing

To test the system:
1. Start with `docker compose up --build`
2. Login as supervisor/manager
3. Try commands like:
   - "Show me all projects"
   - "Create a new project titled 'AI Research'"
   - "Update student with reg number X to have CGPA 3.5"
   - "Delete project with ID Y"

## Notes

- All configuration is dynamic - no code changes needed
- Docker caching ensures fast rebuilds
- Supabase handles authentication and database
- Gemini handles natural language understanding
- FastAPI provides REST API layer

