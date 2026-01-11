"""
Dynamic Query Builder - Constructs Supabase queries on the fly based on schema knowledge
"""
from typing import Dict, List, Any, Optional
from supabase import Client
from schema_analyzer import SchemaAnalyzer


class DynamicQueryBuilder:
    """Builds and executes dynamic queries based on natural language intent and schema knowledge"""
    
    def __init__(self, supabase_client: Client, schema_analyzer: SchemaAnalyzer):
        self.client = supabase_client
        self.schema = schema_analyzer
    
    def execute_dynamic_query(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute a dynamic query based on parameters
        
        CRITICAL: Supabase PostgREST uses NESTED selects, NOT SQL-style qualified names!
        Correct: "*, project_team_members(*, students(*, users(*)))"
        WRONG: "projects.title, students.reg_number"
        """
        try:
            main_table = params.get('main_table')
            if not main_table:
                return {"error": "main_table is required"}
            
            # Build select string with auto-detected joins - SUPABASE STYLE
            select_str = self._build_supabase_select(
                main_table,
                params.get('joins', [])
            )
            
            # Start query
            query = self.client.table(main_table).select(select_str)
            
            # Apply filters
            filters = params.get('filters', {})
            query = self._apply_filters(query, filters)
            
            # Apply limit
            limit = params.get('limit', 50)
            query = query.limit(limit)
            
            # Execute
            result = query.execute()
            
            return {
                "success": True,
                "data": result.data,
                "count": len(result.data),
                "query_info": {
                    "main_table": main_table,
                    "select": select_str,
                    "filters": filters
                }
            }
            
        except Exception as e:
            error_msg = str(e)
            return {
                "error": error_msg,
                "details": f"Failed to execute dynamic query on {params.get('main_table')}",
                "hint": "Make sure to use Supabase nested select syntax, not SQL-style qualified names"
            }
    
    def _build_supabase_select(self, main_table: str, join_tables: List[str]) -> str:
        """
        Build Supabase PostgREST select string with nested syntax
        
        Example output: "*, project_team_members(*, students(*, users(*)))"
        NOT: "projects.title, students.reg_number" (this is SQL syntax, not Supabase!)
        """
        if not join_tables:
            return "*"
        
        # Start with all fields from main table
        select_parts = ["*"]
        
        # Build nested selects for joins
        nested_selects = self._build_nested_selects(main_table, join_tables)
        if nested_selects:
            select_parts.extend(nested_selects)
        
        return ", ".join(select_parts)
    
    def _build_nested_selects(self, main_table: str, join_tables: List[str]) -> List[str]:
        """
        Build nested select strings for Supabase
        
        For projects -> project_team_members -> students -> users:
        Returns: ["project_team_members(*, students(*, users(*)))"]
        """
        nested_parts = []
        
        # Find direct relationships from main table
        for join_table in join_tables:
            # Check if it's a direct relationship
            direct_fks = [
                fk for fk in self.schema.foreign_keys
                if (fk['from_table'] == main_table and fk['to_table'] == join_table) or
                   (fk['from_table'] == join_table and fk['to_table'] == main_table)
            ]
            
            if direct_fks:
                # Direct relationship - add it
                fk = direct_fks[0]
                fk_hint = self._get_fkey_hint(fk, main_table, join_table)
                nested_parts.append(f"{join_table}{fk_hint}(*)")
        
        # Find paths through junction tables
        junction_tables = self._find_junction_tables(main_table)
        for junction in junction_tables:
            if junction not in join_tables:
                continue
                
            # Build nested path through junction
            nested_path = self._build_junction_path(main_table, junction, join_tables)
            if nested_path:
                nested_parts.append(nested_path)
        
        return nested_parts
    
    def _build_junction_path(self, main_table: str, junction_table: str, target_tables: List[str]) -> str:
        """
        Build nested select through a junction table
        
        For projects -> project_team_members -> students:
        Returns: "project_team_members!project_team_members_project_id_fkey(*, students(*, users(*)))"
        """
        # Get FK from main to junction
        main_to_junction = [
            fk for fk in self.schema.foreign_keys
            if fk['from_table'] == junction_table and fk['to_table'] == main_table
        ]
        
        if not main_to_junction:
            return ""
        
        fk = main_to_junction[0]
        fk_hint = self._get_fkey_hint(fk, main_table, junction_table)
        
        # Build nested selects for tables reachable from junction
        nested_from_junction = []
        for target in target_tables:
            if target == junction_table or target == main_table:
                continue
            
            # Check if target is reachable from junction
            junction_to_target = [
                fk for fk in self.schema.foreign_keys
                if (fk['from_table'] == junction_table and fk['to_table'] == target) or
                   (fk['from_table'] == target and fk['to_table'] == junction_table)
            ]
            
            if junction_to_target:
                # Target is directly reachable
                target_fk = junction_to_target[0]
                
                # Check if target has further relationships (e.g., students -> users)
                further_targets = self._find_related_tables(target, target_tables)
                if further_targets:
                    # Build recursive nested select
                    nested_from_junction.append(self._build_recursive_select(target, further_targets))
                else:
                    nested_from_junction.append(f"{target}(*)")
        
        # Combine
        inner_selects = ", ".join(["*"] + nested_from_junction)
        return f"{junction_table}{fk_hint}({inner_selects})"
    
    def _build_recursive_select(self, table: str, related_tables: List[str]) -> str:
        """Build recursive nested select"""
        nested = []
        for related in related_tables:
            if related == table:
                continue
            nested.append(f"{related}(*)")
        
        if nested:
            return f"{table}(*, {', '.join(nested)})"
        return f"{table}(*)"
    
    def _find_related_tables(self, table: str, available_tables: List[str]) -> List[str]:
        """Find tables that are directly related to the given table"""
        related = []
        for avail in available_tables:
            if avail == table:
                continue
            
            # Check for FK relationship
            has_fk = any(
                (fk['from_table'] == table and fk['to_table'] == avail) or
                (fk['from_table'] == avail and fk['to_table'] == table)
                for fk in self.schema.foreign_keys
            )
            
            if has_fk:
                related.append(avail)
        
        return related
    
    def _find_junction_tables(self, main_table: str) -> List[str]:
        """Find junction tables (many-to-many) related to main table"""
        junctions = []
        for table_name in self.schema.tables.keys():
            # A junction table typically has multiple foreign keys
            fks_from_table = [
                fk for fk in self.schema.foreign_keys
                if fk['from_table'] == table_name
            ]
            
            # Check if one of them points to main_table
            if len(fks_from_table) >= 2:
                for fk in fks_from_table:
                    if fk['to_table'] == main_table:
                        junctions.append(table_name)
                        break
        
        return junctions
    
    def _get_fkey_hint(self, fk: Dict[str, str], main_table: str, join_table: str) -> str:
        """Get foreign key hint to avoid ambiguity"""
        # Check if there are multiple FKs between these tables
        fk_count = sum(
            1 for f in self.schema.foreign_keys
            if (f['from_table'] == fk['from_table'] and f['to_table'] == fk['to_table'])
        )
        
        if fk_count > 1:
            # Multiple FKs - need hint
            return f"!{fk['from_table']}_{fk['from_column']}_fkey"
        
        return ""
    
    def _apply_filters(self, query, filters: Dict[str, Any]):
        """Apply filters to query"""
        for key, value in filters.items():
            if isinstance(value, dict):
                # Handle operators
                for op, op_value in value.items():
                    if op == 'eq':
                        query = query.eq(key, op_value)
                    elif op == 'gt':
                        query = query.gt(key, op_value)
                    elif op == 'lt':
                        query = query.lt(key, op_value)
                    elif op == 'gte':
                        query = query.gte(key, op_value)
                    elif op == 'lte':
                        query = query.lte(key, op_value)
                    elif op == 'like' or op == 'ilike':
                        query = query.ilike(key, f"%{op_value}%")
                    elif op == 'in':
                        query = query.in_(key, op_value)
                    elif op == 'is':
                        query = query.is_(key, op_value)
            else:
                # Direct equality
                query = query.eq(key, value)
        
        return query
    
    def get_related_records(
        self,
        table: str,
        record_id: str,
        id_column: str,
        include_relations: List[str]
    ) -> Dict[str, Any]:
        """Get a record with all its related data"""
        return self.execute_dynamic_query({
            'main_table': table,
            'joins': include_relations,
            'filters': {id_column: record_id},
            'limit': 1
        })

