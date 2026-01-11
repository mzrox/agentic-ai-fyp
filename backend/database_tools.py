from typing import Dict, Any, List, Optional
from supabase import Client
from config_manager import ConfigManager
import uuid
from datetime import datetime
import os


class DatabaseTools:
    """Tools for database operations that the chatbot can use"""
    
    def __init__(self, config_manager: ConfigManager):
        self.config_manager = config_manager
        self.client: Client = config_manager.client
        
        # Initialize schema analyzer with the CSV file
        try:
            from schema_analyzer import SchemaAnalyzer
            from dynamic_query_builder import DynamicQueryBuilder
            
            schema_csv_path = os.path.join(os.path.dirname(__file__), "..", "Supabase Snippet Public Schema Table and Column Metadata.csv")
            self.schema_analyzer = SchemaAnalyzer(schema_csv_path)
            self.query_builder = DynamicQueryBuilder(self.client, self.schema_analyzer)
            self.schema_knowledge = self.schema_analyzer.get_schema_knowledge()
        except Exception as e:
            print(f"Warning: Schema analyzer initialization failed: {e}")
            self.schema_analyzer = None
            self.query_builder = None
            self.schema_knowledge = "Schema knowledge unavailable"
    
    def get_tools_definitions(self) -> List[Dict[str, Any]]:
        """Get function definitions for Gemini function calling"""
        return [
            {
                "name": "get_projects_with_team",
                "description": "Get projects with their team members (students). This automatically joins projects -> project_team_members -> students -> users to get complete project and team information. Perfect for queries like 'show me students in project X' or 'get all team members for a project'.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "project_id": {"type": "string", "description": "Optional: specific project UUID"},
                        "filters": {"type": "object", "description": "Optional: additional filters for projects (e.g., {'status': 'active'})"},
                        "limit": {"type": "integer", "description": "Maximum number of results"}
                    }
                }
            },
            {
                "name": "get_students_with_projects",
                "description": "Get students with all their projects. Automatically joins students -> project_team_members -> projects to show which projects each student is working on. Perfect for queries like 'show me all projects for student X'.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "student_id": {"type": "string", "description": "Optional: specific student UUID"},
                        "reg_number": {"type": "string", "description": "Optional: filter by registration number"},
                        "name": {"type": "string", "description": "Optional: filter by student name"},
                        "limit": {"type": "integer", "description": "Maximum number of results"}
                    }
                }
            },
            {
                "name": "execute_complex_query",
                "description": "Execute complex queries with joins across multiple tables. Use this for queries that need data from multiple related tables. Specify the main table and related tables to join.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "main_table": {"type": "string", "description": "Main table to query from (e.g., 'projects', 'students')"},
                        "joins": {"type": "array", "description": "Array of related tables to join (e.g., ['users', 'supervisors']) - the system will automatically join based on foreign keys"},
                        "filters": {"type": "object", "description": "Filter conditions as key-value pairs (e.g., {'project_id': 'uuid', 'status': 'active'})"},
                        "select_fields": {"type": "array", "description": "Optional: specific fields to select. If not provided, selects all fields"},
                        "limit": {"type": "integer", "description": "Maximum number of results"}
                    },
                    "required": ["main_table"]
                }
            },
            {
                "name": "get_related_data",
                "description": "Get data from a table with automatic joins to related tables. For example, get projects with their team members (students), or get students with their projects. The system automatically figures out relationships.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "table": {"type": "string", "description": "Main table name"},
                        "include_relations": {"type": "array", "description": "Related tables to include (e.g., ['users', 'projects'] for students table)"},
                        "filters": {"type": "object", "description": "Filter conditions"},
                        "limit": {"type": "integer", "description": "Maximum number of results"}
                    },
                    "required": ["table"]
                }
            },
            {
                "name": "create_record",
                "description": "Create a new record in ANY table. Specify the table name and the data fields as a JSON object.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "table_name": {"type": "string", "description": "Name of the table to insert into (e.g., 'projects', 'students', 'meetings')"},
                        "data": {"type": "object", "description": "JSON object with field names and values to insert"}
                    },
                    "required": ["table_name", "data"]
                }
            },
            {
                "name": "update_record",
                "description": "Update records in ANY table. Specify table name, filter criteria, and update data.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "table_name": {"type": "string", "description": "Name of the table to update"},
                        "filter": {"type": "object", "description": "JSON object with field:value pairs to filter records (e.g., {'project_id': 'uuid-here'})"},
                        "data": {"type": "object", "description": "JSON object with field names and new values to update"}
                    },
                    "required": ["table_name", "filter", "data"]
                }
            },
            {
                "name": "delete_record",
                "description": "Delete records from ANY table. Specify table name and filter criteria. Use with caution!",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "table_name": {"type": "string", "description": "Name of the table to delete from"},
                        "filter": {"type": "object", "description": "JSON object with field:value pairs to filter records to delete (e.g., {'project_id': 'uuid-here'})"}
                    },
                    "required": ["table_name", "filter"]
                }
            },
            {
                "name": "get_table_schema",
                "description": "Get the schema/structure of any table. Returns column names, types, and constraints. Use this to understand what fields are available before creating/updating records.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "table_name": {"type": "string", "description": "Name of the table to get schema for"}
                    },
                    "required": ["table_name"]
                }
            },
            {
                "name": "get_all_tables",
                "description": "Get a list of all available tables in the database. Use this to see what tables you can work with.",
                "parameters": {
                    "type": "object",
                    "properties": {}
                }
            },
            {
                "name": "get_projects",
                "description": "Retrieve projects with optional filters. Can filter by status, supervisor, semester, student_id, or search by title. Use student_id to find all projects a student is working on. By default attempts to include team members, but falls back to basic data if relationships are complex.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "status": {"type": "string", "description": "Project status filter"},
                        "proposal_status": {"type": "string", "description": "Proposal status filter"},
                        "supervisor_id": {"type": "string", "description": "Filter by supervisor UUID"},
                        "student_id": {"type": "string", "description": "Filter by student UUID - finds all projects this student is part of"},
                        "current_semester": {"type": "string", "description": "Filter by semester"},
                        "search": {"type": "string", "description": "Search in project title"},
                        "include_team": {"type": "boolean", "description": "Attempt to include team members (default: true, falls back if fails)"},
                        "limit": {"type": "integer", "description": "Maximum number of results"}
                    }
                }
            },
            {
                "name": "get_project_team_members",
                "description": "Get all team members (students) for a specific project. Use this after get_projects to fetch student details if they weren't included automatically.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "project_id": {"type": "string", "description": "Project UUID", "required": True}
                    },
                    "required": ["project_id"]
                }
            },
            {
                "name": "create_project",
                "description": "Create a new project",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "title": {"type": "string", "description": "Project title"},
                        "description": {"type": "string", "description": "Project description"},
                        "supervisor_id": {"type": "string", "description": "Supervisor UUID"},
                        "current_semester": {"type": "string", "description": "Current semester"},
                        "status": {"type": "string", "description": "Project status"},
                        "proposal_status": {"type": "string", "description": "Proposal status"}
                    },
                    "required": ["title", "description"]
                }
            },
            {
                "name": "update_project",
                "description": "Update an existing project",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "project_id": {"type": "string", "description": "Project UUID"},
                        "title": {"type": "string", "description": "Updated title"},
                        "description": {"type": "string", "description": "Updated description"},
                        "status": {"type": "string", "description": "Updated status"},
                        "proposal_status": {"type": "string", "description": "Updated proposal status"},
                        "final_grade": {"type": "string", "description": "Final grade"},
                        "current_semester": {"type": "string", "description": "Updated semester"},
                        "supervisor_id": {"type": "string", "description": "Updated supervisor UUID"}
                    },
                    "required": ["project_id"]
                }
            },
            {
                "name": "delete_project",
                "description": "Delete a project (use with caution)",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "project_id": {"type": "string", "description": "Project UUID to delete"}
                    },
                    "required": ["project_id"]
                }
            },
            {
                "name": "get_students",
                "description": "Retrieve students with optional filters. Can search by name, registration number, degree program, or student ID. Returns student_id which can be used to find their projects.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "reg_number": {"type": "string", "description": "Filter by registration number"},
                        "degree_program": {"type": "string", "description": "Filter by degree program"},
                        "student_id": {"type": "string", "description": "Get specific student by UUID"},
                        "name": {"type": "string", "description": "Search by student name (searches in users.name field)"},
                        "search": {"type": "string", "description": "General search term - searches in name, registration number, or degree program"},
                        "limit": {"type": "integer", "description": "Maximum number of results"}
                    }
                }
            },
            {
                "name": "update_student",
                "description": "Update student information",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "student_id": {"type": "string", "description": "Student UUID"},
                        "reg_number": {"type": "string", "description": "Updated registration number"},
                        "degree_program": {"type": "string", "description": "Updated degree program"},
                        "cgpa": {"type": "number", "description": "Updated CGPA"}
                    },
                    "required": ["student_id"]
                }
            },
            {
                "name": "get_supervisors",
                "description": "Retrieve supervisors with optional filters",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "supervisor_id": {"type": "string", "description": "Get specific supervisor by UUID"},
                        "status": {"type": "string", "description": "Filter by status"},
                        "designation": {"type": "string", "description": "Filter by designation"},
                        "limit": {"type": "integer", "description": "Maximum number of results"}
                    }
                }
            },
            {
                "name": "update_supervisor",
                "description": "Update supervisor information",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "supervisor_id": {"type": "string", "description": "Supervisor UUID"},
                        "designation": {"type": "string", "description": "Updated designation"},
                        "specialization": {"type": "string", "description": "Updated specialization"},
                        "status": {"type": "string", "description": "Updated status"},
                        "Office_Hours": {"type": "string", "description": "Updated office hours"},
                        "Office": {"type": "string", "description": "Updated office location"}
                    },
                    "required": ["supervisor_id"]
                }
            },
            {
                "name": "get_meetings",
                "description": "Retrieve meetings with optional filters",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "project_id": {"type": "string", "description": "Filter by project UUID"},
                        "supervisor_id": {"type": "string", "description": "Filter by supervisor UUID"},
                        "status": {"type": "string", "description": "Filter by meeting status"},
                        "limit": {"type": "integer", "description": "Maximum number of results"}
                    }
                }
            },
            {
                "name": "create_meeting",
                "description": "Create a new meeting",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "project_id": {"type": "string", "description": "Project UUID"},
                        "title": {"type": "string", "description": "Meeting title"},
                        "date": {"type": "string", "description": "Meeting date/time (ISO format)"},
                        "supervisor_id": {"type": "string", "description": "Supervisor UUID"},
                        "meeting_link": {"type": "string", "description": "Meeting link"},
                        "duration_minutes": {"type": "integer", "description": "Duration in minutes"},
                        "summary": {"type": "string", "description": "Meeting summary"}
                    },
                    "required": ["project_id", "title", "date"]
                }
            },
            {
                "name": "update_meeting",
                "description": "Update an existing meeting",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "meeting_id": {"type": "string", "description": "Meeting UUID"},
                        "title": {"type": "string", "description": "Updated title"},
                        "date": {"type": "string", "description": "Updated date/time"},
                        "status": {"type": "string", "description": "Updated status"},
                        "summary": {"type": "string", "description": "Updated summary"},
                        "meeting_link": {"type": "string", "description": "Updated meeting link"}
                    },
                    "required": ["meeting_id"]
                }
            },
            {
                "name": "get_document_uploads",
                "description": "Retrieve document uploads with optional filters",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "project_id": {"type": "string", "description": "Filter by project UUID"},
                        "slot_id": {"type": "string", "description": "Filter by document slot UUID"},
                        "limit": {"type": "integer", "description": "Maximum number of results"}
                    }
                }
            },
            {
                "name": "update_document_marks",
                "description": "Update marks and reviews for a document",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "slot_id": {"type": "string", "description": "Document slot UUID"},
                        "project_id": {"type": "string", "description": "Project UUID"},
                        "marks": {"type": "number", "description": "Marks to assign"},
                        "reviews": {"type": "string", "description": "Review comments"}
                    },
                    "required": ["slot_id", "project_id"]
                }
            },
            {
                "name": "get_proposals",
                "description": "Retrieve proposals with optional filters",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "proposal_id": {"type": "string", "description": "Get specific proposal by UUID"},
                        "student_id": {"type": "string", "description": "Filter by student UUID"},
                        "supervisor_id": {"type": "string", "description": "Filter by supervisor UUID"},
                        "status": {"type": "string", "description": "Filter by status"},
                        "limit": {"type": "integer", "description": "Maximum number of results"}
                    }
                }
            },
            {
                "name": "update_proposal_status",
                "description": "Update proposal status",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "proposal_id": {"type": "string", "description": "Proposal UUID"},
                        "status": {"type": "string", "description": "New status"},
                        "notes": {"type": "string", "description": "Additional notes"}
                    },
                    "required": ["proposal_id", "status"]
                }
            },
            {
                "name": "create_notification",
                "description": "Create a notification for a user",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "user_id": {"type": "string", "description": "User UUID"},
                        "message": {"type": "string", "description": "Notification message"},
                        "trigger": {"type": "string", "description": "What triggered this notification"},
                        "proposal_id": {"type": "string", "description": "Related proposal UUID if applicable"}
                    },
                    "required": ["user_id", "message"]
                }
            },
            {
                "name": "get_project_team",
                "description": "Get team members for a project",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "project_id": {"type": "string", "description": "Project UUID"}
                    },
                    "required": ["project_id"]
                }
            },
            {
                "name": "add_team_member",
                "description": "Add a student to a project team",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "project_id": {"type": "string", "description": "Project UUID"},
                        "student_id": {"type": "string", "description": "Student UUID"},
                        "role": {"type": "string", "description": "Team role"},
                        "is_leader": {"type": "boolean", "description": "Is team leader"},
                        "contribution_description": {"type": "string", "description": "Contribution description"}
                    },
                    "required": ["project_id", "student_id"]
                }
            }
        ]
    
    def execute_tool(self, tool_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a database tool"""
        try:
            # Use dynamic query builder for execute_complex_query
            if tool_name == "execute_complex_query" and self.query_builder:
                return self.query_builder.execute_dynamic_query(parameters)
            elif tool_name == "get_project_team_members":
                return self._get_project_team_members(parameters)
            elif tool_name == "get_projects_with_team":
                return self._get_projects_with_team(parameters)
            elif tool_name == "get_students_with_projects":
                return self._get_students_with_projects(parameters)
            elif tool_name == "execute_complex_query":
                # Fallback if query builder not available
                return self._execute_complex_query(parameters)
            elif tool_name == "get_related_data":
                return self._get_related_data(parameters)
            elif tool_name == "create_record":
                return self._create_record(parameters)
            elif tool_name == "update_record":
                return self._update_record(parameters)
            elif tool_name == "delete_record":
                return self._delete_record(parameters)
            elif tool_name == "get_table_schema":
                return self._get_table_schema(parameters)
            elif tool_name == "get_all_tables":
                return self._get_all_tables(parameters)
            elif tool_name == "get_projects":
                return self._get_projects(parameters)
            elif tool_name == "create_project":
                return self._create_project(parameters)
            elif tool_name == "update_project":
                return self._update_project(parameters)
            elif tool_name == "delete_project":
                return self._delete_project(parameters)
            elif tool_name == "get_students":
                return self._get_students(parameters)
            elif tool_name == "update_student":
                return self._update_student(parameters)
            elif tool_name == "get_supervisors":
                return self._get_supervisors(parameters)
            elif tool_name == "update_supervisor":
                return self._update_supervisor(parameters)
            elif tool_name == "get_meetings":
                return self._get_meetings(parameters)
            elif tool_name == "create_meeting":
                return self._create_meeting(parameters)
            elif tool_name == "update_meeting":
                return self._update_meeting(parameters)
            elif tool_name == "get_document_uploads":
                return self._get_document_uploads(parameters)
            elif tool_name == "update_document_marks":
                return self._update_document_marks(parameters)
            elif tool_name == "get_proposals":
                return self._get_proposals(parameters)
            elif tool_name == "update_proposal_status":
                return self._update_proposal_status(parameters)
            elif tool_name == "create_notification":
                return self._create_notification(parameters)
            elif tool_name == "get_project_team":
                return self._get_project_team(parameters)
            elif tool_name == "add_team_member":
                return self._add_team_member(parameters)
            else:
                return {"error": f"Unknown tool: {tool_name}"}
        except Exception as e:
            return {"error": str(e)}
    
    # Implementation methods for each tool
    
    def _execute_query(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a custom query - uses table methods flexibly"""
        try:
            query_desc = params.get("query", "").strip()
            table_name = params.get("table_name", "")
            
            if not query_desc:
                return {"error": "Query description is required. Describe what data you need."}
            
            # Since Supabase client doesn't support raw SQL, we'll use RPC if available
            # For now, return guidance on how to use the flexible tools
            return {
                "message": "For complex queries, use the specific tools (get_projects, get_students, etc.) or use create_record/update_record/delete_record with any table. Describe what you need and I'll use the appropriate tool combination.",
                "available_operations": [
                    "Use get_projects/get_students/etc. with filters for reads",
                    "Use create_record with any table_name and data for inserts",
                    "Use update_record with table_name, filter, and data for updates",
                    "Use delete_record with table_name and filter for deletes",
                    "All operations work on ANY table - no restrictions!"
                ]
            }
        except Exception as e:
            return {"error": str(e)}
    
    def _create_record(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Create a record in any table"""
        try:
            table_name = params.get("table_name")
            data = params.get("data", {})
            
            if not table_name:
                return {"error": "table_name is required"}
            if not data:
                return {"error": "data is required"}
            
            # Add timestamps if they exist in the table
            if "created_at" not in data:
                data["created_at"] = datetime.now().isoformat()
            if "updated_at" not in data:
                data["updated_at"] = datetime.now().isoformat()
            
            result = self.client.table(table_name).insert(data).execute()
            return {"success": True, "data": result.data[0] if result.data else None, "message": f"Record created in {table_name}"}
        except Exception as e:
            return {"error": str(e), "details": f"Failed to create record in {params.get('table_name', 'unknown table')}"}
    
    def _update_record(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Update records in any table"""
        try:
            table_name = params.get("table_name")
            filter_dict = params.get("filter", {})
            data = params.get("data", {})
            
            if not table_name:
                return {"error": "table_name is required"}
            if not filter_dict:
                return {"error": "filter is required to identify which records to update"}
            if not data:
                return {"error": "data is required"}
            
            # Add updated_at timestamp
            data["updated_at"] = datetime.now().isoformat()
            
            # Build query with filters
            query = self.client.table(table_name).update(data)
            for key, value in filter_dict.items():
                query = query.eq(key, value)
            
            result = query.execute()
            return {"success": True, "data": result.data, "count": len(result.data), "message": f"Updated {len(result.data)} record(s) in {table_name}"}
        except Exception as e:
            return {"error": str(e), "details": f"Failed to update records in {params.get('table_name', 'unknown table')}"}
    
    def _delete_record(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Delete records from any table"""
        try:
            table_name = params.get("table_name")
            filter_dict = params.get("filter", {})
            
            if not table_name:
                return {"error": "table_name is required"}
            if not filter_dict:
                return {"error": "filter is required to identify which records to delete"}
            
            # Build query with filters
            query = self.client.table(table_name).delete()
            for key, value in filter_dict.items():
                query = query.eq(key, value)
            
            result = query.execute()
            return {"success": True, "data": result.data, "count": len(result.data), "message": f"Deleted {len(result.data)} record(s) from {table_name}"}
        except Exception as e:
            return {"error": str(e), "details": f"Failed to delete records from {params.get('table_name', 'unknown table')}"}
    
    def _get_table_schema(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Get schema information for a table"""
        try:
            table_name = params.get("table_name")
            if not table_name:
                return {"error": "table_name is required"}
            
            # Try to get a sample record to infer schema
            sample = self.client.table(table_name).select("*").limit(1).execute()
            
            if sample.data and len(sample.data) > 0:
                # Return the keys as column names
                columns = list(sample.data[0].keys())
                return {
                    "success": True,
                    "table_name": table_name,
                    "columns": columns,
                    "sample_record": sample.data[0],
                    "message": f"Found {len(columns)} columns in {table_name}"
                }
            else:
                return {
                    "success": True,
                    "table_name": table_name,
                    "columns": [],
                    "message": f"Table {table_name} exists but is empty"
                }
        except Exception as e:
            return {"error": str(e), "details": f"Failed to get schema for {params.get('table_name', 'unknown table')}"}
    
    def _get_all_tables(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Get list of all available tables"""
        # Known tables from the schema
        tables = [
            "users", "students", "supervisors", "fyp_managers",
            "projects", "project_team_members", "proposals",
            "meetings", "document_slots", "document_upload",
            "plagiarism_reports", "notifications", "chat_messages",
            "audit_logs", "agent_config"
        ]
        return {
            "success": True,
            "tables": tables,
            "count": len(tables),
            "message": f"Found {len(tables)} tables in the database"
        }
    
    def _get_project_team_members(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Get team members for a specific project"""
        try:
            project_id = params.get("project_id")
            if not project_id:
                return {"error": "project_id is required"}
            
            # Query project_team_members with student and user info
            result = self.client.table("project_team_members").select(
                "*, students(*, users(*))"
            ).eq("project_id", project_id).execute()
            
            if not result.data:
                return {"success": True, "data": [], "count": 0, "message": "No team members found for this project"}
            
            return {"success": True, "data": result.data, "count": len(result.data)}
        except Exception as e:
            return {"error": str(e), "details": "Failed to get project team members"}
    
    def _get_projects_with_team(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Get projects with their team members - uses dynamic query builder"""
        try:
            # Use the dynamic query builder instead of hardcoded query
            if self.query_builder:
                return self.query_builder.execute_dynamic_query({
                    'main_table': 'projects',
                    'joins': ['project_team_members', 'students', 'users'],
                    'filters': params.get('filters', {}),
                    'limit': params.get('limit', 50)
                })
            
            # Fallback if query builder not available
            project_id = params.get("project_id")
            filters = params.get("filters", {})
            limit = params.get("limit", 50)
            
            # Use explicit FK hint to avoid ambiguity
            # From error: use project_team_members!project_team_members_project_id_fkey
            select_str = "*, project_team_members!project_team_members_project_id_fkey(*, students(*, users(*)))"
            
            query = self.client.table("projects").select(select_str)
            
            if project_id:
                query = query.eq("project_id", project_id)
            
            # Apply additional filters
            for key, value in filters.items():
                query = query.eq(key, value)
            
            query = query.limit(limit)
            
            result = query.execute()
            return {"success": True, "data": result.data, "count": len(result.data)}
        except Exception as e:
            error_msg = str(e)
            return {
                "error": error_msg, 
                "details": "Failed to get projects with team members. Try using execute_complex_query instead."
            }
    
    def _get_students_with_projects(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Get students with all their projects - complex join query"""
        try:
            student_id = params.get("student_id")
            reg_number = params.get("reg_number")
            name = params.get("name")
            limit = params.get("limit", 50)
            
            # Build complex query: students -> project_team_members -> projects
            # Also include user info
            select_str = "*, users(*), project_team_members(*, projects(*))"
            
            query = self.client.table("students").select(select_str)
            
            if student_id:
                query = query.eq("student_id", student_id)
            if reg_number:
                query = query.eq("reg_number", reg_number)
            
            query = query.limit(limit * 2)  # Get more to filter by name if needed
            
            result = query.execute()
            
            # Filter by name if provided
            if name:
                filtered_data = [
                    student for student in result.data
                    if student.get("users") and name.lower() in student["users"].get("name", "").lower()
                ]
                return {"success": True, "data": filtered_data[:limit], "count": len(filtered_data[:limit])}
            
            return {"success": True, "data": result.data[:limit], "count": len(result.data[:limit])}
        except Exception as e:
            return {"error": str(e), "details": "Failed to get students with projects"}
    
    def _get_table_relationships(self) -> Dict[str, List[str]]:
        """Get known table relationships based on foreign keys"""
        return {
            "projects": ["supervisors", "project_team_members"],
            "project_team_members": ["projects", "students"],
            "students": ["users", "project_team_members"],
            "supervisors": ["users", "projects"],
            "fyp_managers": ["users"],
            "meetings": ["projects", "supervisors"],
            "proposals": ["students", "supervisors"],
            "document_upload": ["projects", "document_slots"],
            "plagiarism_reports": ["students", "document_upload"],
            "notifications": ["users", "proposals"],
            "chat_messages": ["projects", "users"]
        }
    
    def _execute_complex_query(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute complex queries with automatic joins"""
        try:
            main_table = params.get("main_table")
            joins = params.get("joins", [])
            filters = params.get("filters", {})
            select_fields = params.get("select_fields", ["*"])
            limit = params.get("limit", 50)
            
            if not main_table:
                return {"error": "main_table is required"}
            
            # Build select string with joins
            # Supabase PostgREST syntax: table.select("*, related_table(*)")
            select_str = ", ".join(select_fields) if select_fields != ["*"] else "*"
            
            # Add joins to select string
            for join_table in joins:
                select_str += f", {join_table}(*)"
            
            # Start query
            query = self.client.table(main_table).select(select_str)
            
            # Apply filters
            for key, value in filters.items():
                if isinstance(value, dict):
                    # Handle operators like {"gt": 3.5} or {"ilike": "%search%"}
                    for op, op_value in value.items():
                        if op == "gt":
                            query = query.gt(key, op_value)
                        elif op == "lt":
                            query = query.lt(key, op_value)
                        elif op == "gte":
                            query = query.gte(key, op_value)
                        elif op == "lte":
                            query = query.lte(key, op_value)
                        elif op == "ilike":
                            query = query.ilike(key, f"%{op_value}%")
                        elif op == "in":
                            query = query.in_(key, op_value)
                else:
                    query = query.eq(key, value)
            
            query = query.limit(limit)
            
            result = query.execute()
            return {"success": True, "data": result.data, "count": len(result.data)}
        except Exception as e:
            return {"error": str(e), "details": "Failed to execute complex query"}
    
    def _get_related_data(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Get data with automatic relationship joins"""
        try:
            table = params.get("table")
            include_relations = params.get("include_relations", [])
            filters = params.get("filters", {})
            limit = params.get("limit", 50)
            
            if not table:
                return {"error": "table is required"}
            
            # Get known relationships
            relationships = self._get_table_relationships()
            
            # Build select with automatic joins
            select_parts = ["*"]
            
            # Add requested relations
            for rel in include_relations:
                select_parts.append(f"{rel}(*)")
            
            # Auto-add common relationships if not specified
            if table in relationships and not include_relations:
                for rel in relationships[table]:
                    if rel not in select_parts:
                        select_parts.append(f"{rel}(*)")
            
            select_str = ", ".join(select_parts)
            
            # Build query
            query = self.client.table(table).select(select_str)
            
            # Apply filters
            for key, value in filters.items():
                query = query.eq(key, value)
            
            query = query.limit(limit)
            
            result = query.execute()
            return {"success": True, "data": result.data, "count": len(result.data)}
        except Exception as e:
            return {"error": str(e), "details": f"Failed to get related data from {params.get('table', 'unknown table')}"}
    
    def _get_projects(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Get projects with optional team members - uses dynamic query builder when possible"""
        try:
            # Use dynamic query builder for complex queries
            include_team = params.get("include_team", True)
            
            if include_team and self.query_builder:
                # Build joins list
                joins = ['project_team_members', 'students', 'users'] if include_team else []
                
                # Build filters
                filters = {}
                if params.get("status"):
                    filters["status"] = params["status"]
                if params.get("proposal_status"):
                    filters["proposal_status"] = params["proposal_status"]
                if params.get("supervisor_id"):
                    filters["supervisor_id"] = params["supervisor_id"]
                if params.get("current_semester"):
                    filters["current_semester"] = params["current_semester"]
                if params.get("search"):
                    filters["title"] = {"ilike": params["search"]}
                
                # Handle student_id filtering
                if params.get("student_id"):
                    # Get project IDs for this student first
                    team_members = self.client.table("project_team_members").select("project_id").eq("student_id", params["student_id"]).execute()
                    if not team_members.data:
                        return {"success": True, "data": [], "count": 0, "message": "No projects found for this student"}
                    project_ids = [tm["project_id"] for tm in team_members.data]
                    filters["project_id"] = {"in": project_ids}
                
                # Use dynamic query builder
                return self.query_builder.execute_dynamic_query({
                    'main_table': 'projects',
                    'joins': joins,
                    'filters': filters,
                    'limit': params.get('limit', 50)
                })
            
            # Fallback to simple query without joins
            query = self.client.table("projects").select("*")
            
            if params.get("status"):
                query = query.eq("status", params["status"])
            if params.get("proposal_status"):
                query = query.eq("proposal_status", params["proposal_status"])
            if params.get("supervisor_id"):
                query = query.eq("supervisor_id", params["supervisor_id"])
            if params.get("current_semester"):
                query = query.eq("current_semester", params["current_semester"])
            if params.get("search"):
                query = query.ilike("title", f"%{params['search']}%")
            
            limit = params.get("limit", 50)
            query = query.limit(limit)
            
            result = query.execute()
            return {"success": True, "data": result.data, "count": len(result.data)}
            
        except Exception as e:
            return {"error": str(e), "details": "Failed to get projects"}
    
    def _create_project(self, params: Dict[str, Any]) -> Dict[str, Any]:
        project_data = {
            "title": params["title"],
            "description": params["description"],
            "supervisor_id": params.get("supervisor_id"),
            "current_semester": params.get("current_semester"),
            "status": params.get("status", "draft"),
            "proposal_status": params.get("proposal_status", "pending")
        }
        
        result = self.client.table("projects").insert(project_data).execute()
        return {"success": True, "data": result.data[0] if result.data else None}
    
    def _update_project(self, params: Dict[str, Any]) -> Dict[str, Any]:
        project_id = params.pop("project_id")
        params["updated_at"] = datetime.now().isoformat()
        
        result = self.client.table("projects").update(params).eq("project_id", project_id).execute()
        return {"success": True, "data": result.data[0] if result.data else None}
    
    def _delete_project(self, params: Dict[str, Any]) -> Dict[str, Any]:
        project_id = params["project_id"]
        result = self.client.table("projects").delete().eq("project_id", project_id).execute()
        return {"success": True, "message": f"Project {project_id} deleted"}
    
    def _get_students(self, params: Dict[str, Any]) -> Dict[str, Any]:
        query = self.client.table("students").select("*, users(*)")
        
        if params.get("student_id"):
            query = query.eq("student_id", params["student_id"])
        if params.get("reg_number"):
            query = query.eq("reg_number", params["reg_number"])
        if params.get("degree_program"):
            query = query.eq("degree_program", params["degree_program"])
        
        # Search by name - need to filter through the users relationship
        if params.get("name"):
            name_search = params["name"].lower()
            # First get all students with users, then filter in Python
            # (Supabase doesn't easily support filtering on nested fields)
            result = query.execute()
            filtered_data = [
                student for student in result.data
                if student.get("users") and name_search in student["users"].get("name", "").lower()
            ]
            limit = params.get("limit", 50)
            return {"success": True, "data": filtered_data[:limit], "count": len(filtered_data[:limit])}
        
        # General search - searches in name, reg_number, or degree_program
        if params.get("search"):
            search_term = params["search"].lower()
            result = query.execute()
            filtered_data = [
                student for student in result.data
                if (
                    (student.get("users") and search_term in student["users"].get("name", "").lower()) or
                    search_term in student.get("reg_number", "").lower() or
                    search_term in student.get("degree_program", "").lower()
                )
            ]
            limit = params.get("limit", 50)
            return {"success": True, "data": filtered_data[:limit], "count": len(filtered_data[:limit])}
        
        limit = params.get("limit", 50)
        query = query.limit(limit)
        
        result = query.execute()
        return {"success": True, "data": result.data, "count": len(result.data)}
    
    def _update_student(self, params: Dict[str, Any]) -> Dict[str, Any]:
        student_id = params.pop("student_id")
        params["updated_at"] = datetime.now().isoformat()
        
        result = self.client.table("students").update(params).eq("student_id", student_id).execute()
        return {"success": True, "data": result.data[0] if result.data else None}
    
    def _get_supervisors(self, params: Dict[str, Any]) -> Dict[str, Any]:
        query = self.client.table("supervisors").select("*, users(*)")
        
        if params.get("supervisor_id"):
            query = query.eq("supervisor_id", params["supervisor_id"])
        if params.get("status"):
            query = query.eq("status", params["status"])
        if params.get("designation"):
            query = query.eq("designation", params["designation"])
        
        limit = params.get("limit", 50)
        query = query.limit(limit)
        
        result = query.execute()
        return {"success": True, "data": result.data, "count": len(result.data)}
    
    def _update_supervisor(self, params: Dict[str, Any]) -> Dict[str, Any]:
        supervisor_id = params.pop("supervisor_id")
        params["updated_at"] = datetime.now().isoformat()
        
        result = self.client.table("supervisors").update(params).eq("supervisor_id", supervisor_id).execute()
        return {"success": True, "data": result.data[0] if result.data else None}
    
    def _get_meetings(self, params: Dict[str, Any]) -> Dict[str, Any]:
        query = self.client.table("meetings").select("*")
        
        if params.get("project_id"):
            query = query.eq("project_id", params["project_id"])
        if params.get("supervisor_id"):
            query = query.eq("supervisor_id", params["supervisor_id"])
        if params.get("status"):
            query = query.eq("status", params["status"])
        
        limit = params.get("limit", 50)
        query = query.limit(limit)
        
        result = query.execute()
        return {"success": True, "data": result.data, "count": len(result.data)}
    
    def _create_meeting(self, params: Dict[str, Any]) -> Dict[str, Any]:
        meeting_data = {
            "project_id": params["project_id"],
            "title": params["title"],
            "date": params["date"],
            "supervisor_id": params.get("supervisor_id"),
            "meeting_link": params.get("meeting_link"),
            "duration_minutes": params.get("duration_minutes"),
            "summary": params.get("summary"),
            "status": "scheduled"
        }
        
        result = self.client.table("meetings").insert(meeting_data).execute()
        return {"success": True, "data": result.data[0] if result.data else None}
    
    def _update_meeting(self, params: Dict[str, Any]) -> Dict[str, Any]:
        meeting_id = params.pop("meeting_id")
        params["updated_at"] = datetime.now().isoformat()
        
        result = self.client.table("meetings").update(params).eq("meeting_id", meeting_id).execute()
        return {"success": True, "data": result.data[0] if result.data else None}
    
    def _get_document_uploads(self, params: Dict[str, Any]) -> Dict[str, Any]:
        query = self.client.table("document_upload").select("*")
        
        if params.get("project_id"):
            query = query.eq("project_id", params["project_id"])
        if params.get("slot_id"):
            query = query.eq("slot_id", params["slot_id"])
        
        limit = params.get("limit", 50)
        query = query.limit(limit)
        
        result = query.execute()
        return {"success": True, "data": result.data, "count": len(result.data)}
    
    def _update_document_marks(self, params: Dict[str, Any]) -> Dict[str, Any]:
        slot_id = params.pop("slot_id")
        project_id = params.pop("project_id")
        
        result = self.client.table("document_upload").update(params).eq("slot_id", slot_id).eq("project_id", project_id).execute()
        return {"success": True, "data": result.data[0] if result.data else None}
    
    def _get_proposals(self, params: Dict[str, Any]) -> Dict[str, Any]:
        query = self.client.table("proposals").select("*")
        
        if params.get("proposal_id"):
            query = query.eq("proposal_id", params["proposal_id"])
        if params.get("student_id"):
            query = query.eq("student_id", params["student_id"])
        if params.get("supervisor_id"):
            query = query.eq("supervisor_id", params["supervisor_id"])
        if params.get("status"):
            query = query.eq("status", params["status"])
        
        limit = params.get("limit", 50)
        query = query.limit(limit)
        
        result = query.execute()
        return {"success": True, "data": result.data, "count": len(result.data)}
    
    def _update_proposal_status(self, params: Dict[str, Any]) -> Dict[str, Any]:
        proposal_id = params.pop("proposal_id")
        
        result = self.client.table("proposals").update(params).eq("proposal_id", proposal_id).execute()
        return {"success": True, "data": result.data[0] if result.data else None}
    
    def _create_notification(self, params: Dict[str, Any]) -> Dict[str, Any]:
        notification_data = {
            "user_id": params["user_id"],
            "message": params["message"],
            "trigger": params.get("trigger"),
            "proposal_id": params.get("proposal_id"),
            "status": "unread"
        }
        
        result = self.client.table("notifications").insert(notification_data).execute()
        return {"success": True, "data": result.data[0] if result.data else None}
    
    def _get_project_team(self, params: Dict[str, Any]) -> Dict[str, Any]:
        project_id = params["project_id"]
        result = self.client.table("project_team_members").select("*, students(*, users(*))").eq("project_id", project_id).execute()
        return {"success": True, "data": result.data, "count": len(result.data)}
    
    def _add_team_member(self, params: Dict[str, Any]) -> Dict[str, Any]:
        team_data = {
            "project_id": params["project_id"],
            "student_id": params["student_id"],
            "role": params.get("role", "member"),
            "is_leader": params.get("is_leader", False),
            "contribution_description": params.get("contribution_description")
        }
        
        result = self.client.table("project_team_members").insert(team_data).execute()
        return {"success": True, "data": result.data[0] if result.data else None}

