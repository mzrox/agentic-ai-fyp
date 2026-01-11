from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class ChatRequest(BaseModel):
    message: str = Field(..., description="User's message to the chatbot")
    conversation_id: Optional[str] = Field(None, description="Conversation ID for context")


class ChatResponse(BaseModel):
    response: str = Field(..., description="Chatbot's response")
    conversation_id: str = Field(..., description="Conversation ID")
    actions_taken: Optional[List[Dict[str, Any]]] = Field(
        None, description="List of database actions performed"
    )
    timestamp: datetime = Field(default_factory=datetime.now)


class ConfigUpdate(BaseModel):
    provider: Optional[str] = Field(None, description="AI Provider (gemini, openai, anthropic)")
    api_key: Optional[str] = Field(None, description="API key for the provider")
    model_name: Optional[str] = Field(None, description="Model name")
    temperature: Optional[float] = Field(None, ge=0.0, le=2.0, description="Model temperature")
    max_tokens: Optional[int] = Field(None, gt=0, description="Max tokens for response")
    system_prompt: Optional[str] = Field(None, description="System prompt for the chatbot")
    enabled: Optional[bool] = Field(None, description="Enable/disable chatbot")
    # Legacy support
    gemini_api_key: Optional[str] = Field(None, description="Gemini API key (legacy)")


class ConfigResponse(BaseModel):
    provider: Optional[str] = "gemini"
    api_key: Optional[str] = None
    model_name: str = "gemini-2.5-flash"
    temperature: float = 0.7
    max_tokens: int = 2048
    system_prompt: str = ""
    enabled: bool = True
    updated_at: Optional[datetime] = None
    updated_by: Optional[str] = None
    # Legacy support
    gemini_api_key: Optional[str] = None

