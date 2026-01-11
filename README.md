# FYP Management Portal - Agentic AI Chatbot

An intelligent agentic chatbot that allows supervisors and managers to interact with the FYP Management Portal database through natural language prompts.

## Features

- 🤖 **Agentic AI Chatbot** - Natural language interface for database operations
- ⚙️ **Fully Dynamic Configuration** - All settings configurable via frontend (API keys, models, etc.)
- 🔐 **Role-Based Access** - Supervisor and Manager access control
- 🐳 **Docker-Based** - Easy deployment with Docker Compose
- 📊 **Full Database Integration** - CRUD operations on all Supabase tables

## Quick Start

1. **Copy environment file:**
   ```bash
   cp .env.example .env
   ```

2. **Build and run:**
   ```bash
   docker compose up --build
   ```

3. **Access the application:**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs

## Configuration

All settings (API keys, model names, etc.) can be configured dynamically through the frontend interface. No hardcoded values!

## Architecture

- **Backend**: FastAPI (Python) with Gemini AI integration
- **Frontend**: Next.js with React
- **Database**: Supabase (PostgreSQL)
- **AI Model**: Google Gemini (configurable)

