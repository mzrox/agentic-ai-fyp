from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from typing import Optional, Dict, Any
import os
from contextlib import asynccontextmanager
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from config_manager import ConfigManager
from chatbot_service import ChatbotService
from database_tools import DatabaseTools
from models import ChatRequest, ChatResponse, ConfigUpdate, ConfigResponse

# Initialize config manager
config_manager = ConfigManager()
chatbot_service = None
database_tools = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize services on startup"""
    global chatbot_service, database_tools
    
    # Initialize database tools
    database_tools = DatabaseTools(config_manager)
    
    # Initialize chatbot service
    chatbot_service = ChatbotService(config_manager, database_tools)
    
    yield
    
    # Cleanup on shutdown
    pass


app = FastAPI(
    title="FYP Agentic AI Chatbot API",
    description="Agentic chatbot API for FYP Management Portal",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware - Allow all origins for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,  # Set to False when using *
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["*"],
)


async def verify_user_role(authorization: Optional[str] = Header(None)) -> Dict[str, Any]:
    """Verify user authentication and role"""
    if not authorization:
        raise HTTPException(status_code=401, detail="Authorization header required")
    
    try:
        # Extract token from "Bearer <token>"
        token = authorization.replace("Bearer ", "").strip()
        
        # Verify token with Supabase
        user_info = config_manager.verify_token(token)
        
        # Check if user is supervisor or manager
        role = user_info.get("role", "").lower()
        if role not in ["supervisor", "manager"]:
            raise HTTPException(
                status_code=403,
                detail=f"Only supervisors and managers can access this chatbot. Your role: {role}"
            )
        
        return user_info
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=401, detail=f"Authentication failed: {str(e)}")


@app.get("/")
async def root():
    return {"message": "FYP Agentic AI Chatbot API", "status": "running"}


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "chatbot-api"}

@app.get("/api/test")
async def test_endpoint():
    """Test endpoint without authentication"""
    return {
        "status": "ok",
        "message": "Backend is running",
        "config_manager": "initialized" if config_manager else "not initialized"
    }

@app.options("/api/{path:path}")
async def options_handler(path: str):
    """Handle CORS preflight requests"""
    return JSONResponse(
        content={},
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS",
            "Access-Control-Allow-Headers": "*",
        }
    )


@app.get("/api/config")
async def get_config(user: Dict[str, Any] = Depends(verify_user_role)):
    """Get current chatbot configuration"""
    try:
        config = await config_manager.get_config_async()
        # Ensure all required fields are present
        config.setdefault("provider", "gemini")
        config.setdefault("api_key", config.get("gemini_api_key"))
        config.setdefault("model_name", "gemini-2.5-flash")
        config.setdefault("temperature", 0.7)
        config.setdefault("max_tokens", 2048)
        config.setdefault("system_prompt", "")
        config.setdefault("enabled", True)
        config.setdefault("gemini_api_key", config.get("api_key"))
        return config
    except Exception as e:
        # Return default config on error instead of failing
        import traceback
        traceback.print_exc()
        print(f"Error loading config: {e}")
        default_config = {
            "provider": "gemini",
            "api_key": None,
            "gemini_api_key": None,
            "model_name": "gemini-2.5-flash",
            "temperature": 0.7,
            "max_tokens": 2048,
            "system_prompt": "",
            "enabled": True,
            "updated_at": None,
            "updated_by": None
        }
        return default_config


@app.put("/api/config")
async def update_config(
    config_update: ConfigUpdate,
    user: Dict[str, Any] = Depends(verify_user_role)
):
    """Update chatbot configuration (only managers)"""
    if user.get("role") != "manager":
        raise HTTPException(
            status_code=403,
            detail="Only managers can update configuration"
        )
    
    try:
        updates = config_update.dict(exclude_unset=True)
        updated_config = await config_manager.update_config_async(updates)
        # Reinitialize chatbot service with new config
        global chatbot_service
        chatbot_service = ChatbotService(config_manager, database_tools)
        
        return updated_config
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    user: Dict[str, Any] = Depends(verify_user_role)
):
    """Chat with the agentic chatbot"""
    if not chatbot_service:
        raise HTTPException(status_code=503, detail="Chatbot service not initialized")
    
    try:
        response = await chatbot_service.process_message(
            message=request.message,
            conversation_id=request.conversation_id,
            user_id=user.get("user_id"),
            user_name=user.get("name"),
            user_role=user.get("role")
        )
        
        return ChatResponse(**response)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/conversations")
async def get_conversations(user: Dict[str, Any] = Depends(verify_user_role)):
    """Get user's conversation history"""
    try:
        conversations = await chatbot_service.get_conversations(user.get("user_id"))
        return {"conversations": conversations}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

