import os
from typing import Dict, Any, Optional
from datetime import datetime
from supabase import create_client, Client
import json


class ConfigManager:
    """Manages dynamic configuration stored in Supabase"""
    
    def __init__(self):
        self.supabase_url = os.getenv("SUPABASE_URL")
        self.supabase_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
        
        if not self.supabase_url or not self.supabase_key:
            raise ValueError("Supabase credentials not found in environment")
        
        self.client: Client = create_client(self.supabase_url, self.supabase_key)
        self.config_table = "agent_config"
        self._ensure_config_table()
    
    def _ensure_config_table(self):
        """Ensure config table exists (create if not)"""
        # This will be handled by Supabase migrations
        # For now, we'll try to read/write and handle errors gracefully
        pass
    
    def get_config(self) -> Dict[str, Any]:
        """Get current configuration from database"""
        try:
            # Try to get config from database
            response = self.client.table(self.config_table).select("*").limit(1).execute()
            
            if response.data and len(response.data) > 0:
                config = response.data[0]
                # Support both new and legacy fields
                api_key = config.get("api_key") or config.get("gemini_api_key")
                provider = config.get("provider", "gemini")
                
                return {
                    "provider": provider,
                    "api_key": api_key,
                    "model_name": config.get("model_name", "gemini-2.5-flash"),
                    "temperature": float(config.get("temperature", 0.7)),
                    "max_tokens": int(config.get("max_tokens", 2048)),
                    "system_prompt": config.get("system_prompt", ""),
                    "enabled": config.get("enabled", True),
                    "updated_at": config.get("updated_at"),
                    "updated_by": config.get("updated_by"),
                    # Legacy support
                    "gemini_api_key": api_key if provider == "gemini" else None
                }
        except Exception as e:
            # Table doesn't exist or other error - use defaults
            error_msg = str(e)
            if "Could not find the table" in error_msg or "PGRST205" in error_msg:
                print(f"Config table '{self.config_table}' does not exist. Using default config. Please run the migration SQL.")
            else:
                print(f"Error reading config from DB: {e}")
        
        # Return default config if not found in DB
        default_api_key = os.getenv("GEMINI_API_KEY")
        return {
            "provider": "gemini",
            "api_key": default_api_key,
            "model_name": os.getenv("MODEL_NAME", "gemini-2.5-flash"),
            "temperature": float(os.getenv("TEMPERATURE", "0.7")),
            "max_tokens": int(os.getenv("MAX_TOKENS", "2048")),
            "system_prompt": os.getenv("SYSTEM_PROMPT", ""),
            "enabled": True,
            "updated_at": None,
            "updated_by": None,
            # Legacy support
            "gemini_api_key": default_api_key
        }
    
    async def get_config_async(self) -> Dict[str, Any]:
        """Async wrapper for get_config"""
        return self.get_config()
    
    def update_config(self, updates: Dict[str, Any]) -> Dict[str, Any]:
        """Update configuration in database"""
        try:
            # Handle legacy gemini_api_key field
            if "gemini_api_key" in updates and "api_key" not in updates:
                updates["api_key"] = updates["gemini_api_key"]
                if "provider" not in updates:
                    updates["provider"] = "gemini"
            
            # Check if config exists
            existing = self.client.table(self.config_table).select("*").limit(1).execute()
            
            updates["updated_at"] = datetime.now().isoformat()
            
            if existing.data and len(existing.data) > 0:
                # Update existing config
                response = self.client.table(self.config_table).update(updates).eq("id", existing.data[0]["id"]).execute()
            else:
                # Create new config with defaults
                if "provider" not in updates:
                    updates["provider"] = "gemini"
                if "model_name" not in updates:
                    updates["model_name"] = "gemini-2.5-flash"
                response = self.client.table(self.config_table).insert(updates).execute()
            
            return self.get_config()
        except Exception as e:
            # If table doesn't exist, store in a simple JSON file as fallback
            print(f"Error updating config in DB: {e}")
            import traceback
            traceback.print_exc()
            # For now, we'll use environment variables as fallback
            # In production, ensure the table exists via migrations
            return self.get_config()
    
    async def update_config_async(self, updates: Dict[str, Any]) -> Dict[str, Any]:
        """Async wrapper for update_config"""
        return self.update_config(updates)
    
    def verify_token(self, token: str) -> Dict[str, Any]:
        """Verify Supabase JWT token and get user info"""
        try:
            # Use Supabase auth to verify token
            user_response = self.client.auth.get_user(token)
            
            if not user_response or not user_response.user:
                raise ValueError("Invalid token: No user found")
            
            user = user_response.user
            
            # Get user role from users table
            try:
                # First get user data without joins to avoid ambiguity
                user_data = self.client.table("users").select("*").eq("user_id", user.id).execute()
                
                if not user_data.data or len(user_data.data) == 0:
                    raise ValueError("User not found in database")
                
                user_info = user_data.data[0]
                role = user_info.get("role", "").lower()
                
                # If role is empty or student, try to determine from related tables
                if not role or role == "student":
                    # Check if user is in supervisors table
                    try:
                        sup_data = self.client.table("supervisors").select("supervisor_id").eq("user_id", user.id).limit(1).execute()
                        if sup_data.data and len(sup_data.data) > 0:
                            role = "supervisor"
                    except:
                        pass
                    
                    # Check if user is in managers table
                    if role != "supervisor":
                        try:
                            mgr_data = self.client.table("fyp_managers").select("manager_id").eq("user_id", user.id).limit(1).execute()
                            if mgr_data.data and len(mgr_data.data) > 0:
                                role = "manager"
                        except:
                            pass
                    
                    # If still no role, use default from user table or default to supervisor for testing
                    if not role or role == "student":
                        role = user_info.get("role", "supervisor").lower()
                
                return {
                    "user_id": user.id,
                    "email": user.email,
                    "name": user_info.get("name", user.email),
                    "role": role
                }
            except Exception as db_error:
                # If database query fails, return basic user info
                print(f"Database query error: {db_error}")
                return {
                    "user_id": user.id,
                    "email": user.email,
                    "name": user.email,
                    "role": "supervisor"  # Default to supervisor for testing
                }
        except Exception as e:
            import traceback
            traceback.print_exc()
            raise ValueError(f"Token verification failed: {str(e)}")

