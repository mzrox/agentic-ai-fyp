import google.generativeai as genai
from typing import Dict, Any, List, Optional
from config_manager import ConfigManager
from database_tools import DatabaseTools
import json
import uuid
from datetime import datetime


class ChatbotService:
    """Agentic chatbot service using Gemini with function calling"""
    
    def __init__(self, config_manager: ConfigManager, database_tools: DatabaseTools):
        self.config_manager = config_manager
        self.database_tools = database_tools
        self.conversations: Dict[str, List[Dict[str, Any]]] = {}
        self.model = None
        self._initialize_model()
    
    def _initialize_model(self):
        """Initialize AI model with current configuration"""
        config = self.config_manager.get_config()
        
        if not config.get("enabled", True):
            return
        
        provider = config.get("provider", "gemini")
        api_key = config.get("api_key") or config.get("gemini_api_key")
        
        if not api_key:
            print("Warning: API key not configured")
            return
        
        if provider == "gemini":
            genai.configure(api_key=api_key)
            model_name = config.get("model_name", "gemini-2.5-flash")
            self.model = genai.GenerativeModel(model_name)
        else:
            # Future: Add support for other providers (OpenAI, Anthropic, etc.)
            raise ValueError(f"Provider {provider} not yet supported. Only 'gemini' is supported.")
    
    async def process_message(
        self,
        message: str,
        conversation_id: Optional[str],
        user_id: str,
        user_name: str,
        user_role: str
    ) -> Dict[str, Any]:
        """Process a user message and return response"""
        # Get or create conversation
        if not conversation_id:
            conversation_id = str(uuid.uuid4())
        
        if conversation_id not in self.conversations:
            self.conversations[conversation_id] = []
        
        # Get system prompt from config
        config = self.config_manager.get_config()
        system_prompt = config.get("system_prompt", "") or self._get_default_system_prompt(user_role)
        
        # Add user message to conversation
        self.conversations[conversation_id].append({
            "role": "user",
            "content": message,
            "timestamp": datetime.now().isoformat()
        })
        
        # Prepare conversation history
        conversation_history = self._format_conversation_history(
            self.conversations[conversation_id],
            system_prompt
        )
        
        # Get available tools
        tools = self.database_tools.get_tools_definitions()
        
        # Prepare function calling configuration for Gemini
        # Note: Gemini uses a different format than OpenAI
        actions_taken = []
        
        try:
            # Use Gemini's function calling capability
            # For Gemini, we need to use the chat interface with tools
            response = await self._call_gemini_with_tools(
                message,
                conversation_history,
                tools,
                config
            )
            
            # Parse response and execute any function calls
            if isinstance(response, dict) and "function_calls" in response:
                for func_call in response["function_calls"]:
                    tool_name = func_call.get("name")
                    parameters = func_call.get("arguments", {})
                    
                    # Execute the tool (database_tools methods are sync, but we're in async context)
                    import asyncio
                    loop = asyncio.get_event_loop()
                    tool_result = await loop.run_in_executor(
                        None,
                        lambda: self.database_tools.execute_tool(tool_name, parameters)
                    )
                    actions_taken.append({
                        "tool": tool_name,
                        "parameters": parameters,
                        "result": tool_result
                    })
                    
                    # Get final response from model with tool results
                    final_response = await self._get_final_response(
                        message,
                        conversation_history,
                        actions_taken,
                        config
                    )
            else:
                final_response = response if isinstance(response, str) else response.get("text", "I apologize, but I couldn't process your request.")
            
            # Add assistant response to conversation
            self.conversations[conversation_id].append({
                "role": "assistant",
                "content": final_response,
                "actions_taken": actions_taken,
                "timestamp": datetime.now().isoformat()
            })
            
            return {
                "response": final_response,
                "conversation_id": conversation_id,
                "actions_taken": actions_taken,
                "timestamp": datetime.now()
            }
            
        except Exception as e:
            error_message = f"I encountered an error: {str(e)}. Please try rephrasing your request."
            self.conversations[conversation_id].append({
                "role": "assistant",
                "content": error_message,
                "timestamp": datetime.now().isoformat()
            })
            
            return {
                "response": error_message,
                "conversation_id": conversation_id,
                "actions_taken": [],
                "timestamp": datetime.now()
            }
    
    async def _call_gemini_with_tools(
        self,
        message: str,
        conversation_history: List[Dict[str, Any]],
        tools: List[Dict[str, Any]],
        config: Dict[str, Any],
        schema_knowledge: str = ""
    ) -> Any:
        """Call Gemini with function calling support"""
        # For Gemini 2.5 Flash, we'll use the chat interface
        # Note: Gemini's function calling works differently than OpenAI
        
        # Build the prompt with available tools
        tools_description = self._format_tools_description(tools)
        
        full_prompt = f"""You are a POWERFUL AI assistant for the FYP Management Portal with FULL database access and complete schema knowledge.

{schema_knowledge}

USER ROLE: {conversation_history[0].get('role', 'user') if conversation_history else 'user'}

YOUR CAPABILITIES:
- You KNOW the complete database schema including all tables, columns, primary keys, and foreign keys
- Execute ANY database query by dynamically constructing joins based on schema knowledge
- Automatically detect relationships between tables using foreign key information
- Perform complex joins, aggregations, and data analysis
- Create, read, update, or delete records in ANY table
- NO PRE-DEFINED QUERIES - you build queries on the fly based on what's needed

AVAILABLE TOOLS:
{tools_description}

CRITICAL: DYNAMIC QUERY CONSTRUCTION WITH SUPABASE
- Supabase uses NESTED SELECT syntax, NOT SQL-style qualified names!
- CORRECT: execute_complex_query({{"main_table": "projects", "joins": ["project_team_members", "students", "users"]}})
  Result: "*, project_team_members(*, students(*, users(*)))"
- WRONG: NEVER use "projects.title, students.reg_number" - this is SQL syntax, NOT Supabase!
- WRONG: NEVER specify select_fields with table qualifiers
- Just specify which tables to join - the system fetches ALL fields (*) automatically

HOW TO USE execute_complex_query:
1. "Get students in project X":
   {{"main_table": "projects", "joins": ["project_team_members", "students", "users"], "filters": {{"title": {{"ilike": "X"}}}}}}
2. "Get projects for student Y":
   {{"main_table": "students", "joins": ["project_team_members", "projects"], "filters": {{"reg_number": "42915"}}}}
3. "Get meetings with supervisor and project info":
   {{"main_table": "meetings", "joins": ["supervisors", "users", "projects"]}}

The system automatically:
- Detects junction tables (project_team_members is a junction between projects and students)
- Builds nested selects (projects -> project_team_members -> students -> users)
- Handles FK ambiguity with hints
- Returns ALL fields from ALL joined tables

NEVER specify individual fields - always use "*" (automatic)!

SMART QUERY STRATEGY:
1. For "students in project X": execute_complex_query with main_table="projects", joins=["project_team_members", "students", "users"]
2. For "projects for student Y": execute_complex_query with main_table="students", joins=["project_team_members", "projects"]  
3. For any relationship query: identify tables needed, use execute_complex_query with joins
4. The system handles ALL foreign key detection and join construction automatically

RESPONSE FORMAT:
{{
    "function_calls": [
        {{"name": "tool_name", "arguments": {{"param": "value"}}}}
    ],
    "text": "Explanation and results"
}}

Conversation history:
{self._format_history_for_prompt(conversation_history)}

User message: {message}

Your response:"""
        
        # Call Gemini (synchronous call, but we're in async context)
        import asyncio
        generation_config = {
            "temperature": config.get("temperature", 0.7),
            "max_output_tokens": config.get("max_tokens", 2048),
        }
        
        # Run in executor to avoid blocking
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            lambda: self.model.generate_content(full_prompt, generation_config=generation_config)
        )
        
        # Try to parse JSON response
        response_text = response.text.strip()
        
        # Check if response contains function calls
        if "function_calls" in response_text or "{" in response_text:
            try:
                # Try to extract JSON from response
                json_start = response_text.find("{")
                json_end = response_text.rfind("}") + 1
                if json_start >= 0 and json_end > json_start:
                    json_str = response_text[json_start:json_end]
                    parsed = json.loads(json_str)
                    return parsed
            except:
                pass
        
        return {"text": response_text}
    
    async def _get_final_response(
        self,
        original_message: str,
        conversation_history: List[Dict[str, Any]],
        actions_taken: List[Dict[str, Any]],
        config: Dict[str, Any]
    ) -> str:
        """Get final response after tool execution"""
        actions_summary = "\n".join([
            f"- {action['tool']}: {json.dumps(action['result'])}"
            for action in actions_taken
        ])
        
        prompt = f"""Based on the user's request and the actions I took, provide a clear, helpful response.

User request: {original_message}

Actions taken:
{actions_summary}

Provide a natural, conversational response explaining what was done."""
        
        generation_config = {
            "temperature": config.get("temperature", 0.7),
            "max_output_tokens": config.get("max_tokens", 2048),
        }
        
        # Run in executor to avoid blocking
        import asyncio
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            lambda: self.model.generate_content(prompt, generation_config=generation_config)
        )
        return response.text
    
    def _format_tools_description(self, tools: List[Dict[str, Any]]) -> str:
        """Format tools for prompt"""
        descriptions = []
        for tool in tools:
            desc = f"- {tool['name']}: {tool['description']}"
            if 'parameters' in tool and 'properties' in tool['parameters']:
                params = tool['parameters']['properties']
                param_list = ", ".join([f"{k} ({v.get('type', 'string')})" for k, v in params.items()])
                desc += f"\n  Parameters: {param_list}"
            descriptions.append(desc)
        return "\n".join(descriptions)
    
    def _format_conversation_history(
        self,
        history: List[Dict[str, Any]],
        system_prompt: str
    ) -> List[Dict[str, Any]]:
        """Format conversation history for model"""
        formatted = []
        if system_prompt:
            formatted.append({"role": "system", "content": system_prompt})
        
        for msg in history:
            formatted.append({
                "role": msg["role"],
                "content": msg["content"]
            })
        
        return formatted
    
    def _format_history_for_prompt(self, history: List[Dict[str, Any]]) -> str:
        """Format history as text for prompt"""
        lines = []
        for msg in history:
            role = msg["role"].upper()
            content = msg["content"]
            lines.append(f"{role}: {content}")
        return "\n".join(lines)
    
    def _get_default_system_prompt(self, user_role: str, schema_knowledge: str = "") -> str:
        """Get default system prompt based on user role"""
        schema_section = f"\n{schema_knowledge}\n" if schema_knowledge else ""
        
        return f"""You are a POWERFUL AI assistant for the FYP (Final Year Project) Management Portal. You have FULL, UNRESTRICTED access to the database and COMPLETE SCHEMA KNOWLEDGE.
{schema_section}
YOU CAN DO ANYTHING:
- You KNOW the complete database schema: all tables, columns, data types, primary keys, and foreign keys
- Build queries DYNAMICALLY based on schema knowledge - no pre-defined queries
- Automatically detect and construct joins using foreign key relationships
- Execute ANY database query, no matter how complex
- Create, read, update, or delete records in ANY table
- No restrictions - if the user asks for it, you can do it

AVAILABLE TOOLS:
- execute_complex_query: **MOST POWERFUL** - Use this for ANY multi-table query. Just specify tables to join, system auto-detects relationships
- get_projects: Get projects (tries to include team members)
- get_project_team_members: Get students for a specific project
- create_record, update_record, delete_record: CRUD on ANY table
- get_table_schema: Get structure of any table
- Plus other specific tools

DYNAMIC QUERY STRATEGY:
For "Which students are in project X?":
1. Use execute_complex_query:
   {{
     "main_table": "projects",
     "joins": ["project_team_members", "students", "users"],
     "filters": {{"title": {{"ilike": "X"}}}}
   }}
2. System automatically constructs: projects JOIN project_team_members ON project_id JOIN students ON student_id JOIN users ON user_id
3. Extract student names from response

You are assisting a {user_role}. Be smart, adaptive, and leverage the full schema knowledge to build ANY query dynamically.
"""

    async def get_conversations(self, user_id: str) -> List[Dict[str, Any]]:
        """Get user's conversation history"""
        # In a real implementation, this would be stored in the database
        # For now, return all conversations (should be filtered by user_id)
        return [
            {
                "conversation_id": conv_id,
                "messages": messages,
                "last_message": messages[-1] if messages else None
            }
            for conv_id, messages in self.conversations.items()
        ]

