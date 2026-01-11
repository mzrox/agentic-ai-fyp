"""
Schema Analyzer - Parses database schema and provides relationship intelligence
"""
import csv
from typing import Dict, List, Set, Tuple, Any
from pathlib import Path


class SchemaAnalyzer:
    """Analyzes database schema to understand tables, columns, and relationships"""
    
    def __init__(self, schema_csv_path: str = None):
        self.tables: Dict[str, Dict[str, Any]] = {}
        self.foreign_keys: List[Dict[str, str]] = []
        self.primary_keys: Dict[str, List[str]] = {}
        
        if schema_csv_path:
            self.load_schema_from_csv(schema_csv_path)
    
    def load_schema_from_csv(self, csv_path: str):
        """Load schema metadata from CSV file"""
        try:
            with open(csv_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                
                for row in reader:
                    table_name = row['table_name']
                    column_name = row['column_name']
                    data_type = row['data_type']
                    constraint_type = row.get('constraint_type', '')
                    
                    # Initialize table if not exists
                    if table_name not in self.tables:
                        self.tables[table_name] = {
                            'columns': {},
                            'primary_keys': [],
                            'foreign_keys': []
                        }
                    
                    # Add column info
                    self.tables[table_name]['columns'][column_name] = {
                        'data_type': data_type,
                        'is_nullable': row['is_nullable'] == 'YES',
                        'constraint_type': constraint_type
                    }
                    
                    # Track primary keys
                    if 'PRIMARY KEY' in constraint_type:
                        self.tables[table_name]['primary_keys'].append(column_name)
                        if table_name not in self.primary_keys:
                            self.primary_keys[table_name] = []
                        if column_name not in self.primary_keys[table_name]:
                            self.primary_keys[table_name].append(column_name)
                    
                    # Track foreign keys
                    if 'FOREIGN KEY' in constraint_type:
                        self.tables[table_name]['foreign_keys'].append(column_name)
                        # Infer referenced table from column name pattern
                        referenced_table = self._infer_referenced_table(column_name)
                        if referenced_table:
                            self.foreign_keys.append({
                                'from_table': table_name,
                                'from_column': column_name,
                                'to_table': referenced_table,
                                'to_column': column_name  # Usually same name or with _id
                            })
        
        except Exception as e:
            print(f"Error loading schema: {e}")
    
    def _infer_referenced_table(self, column_name: str) -> str:
        """Infer referenced table from foreign key column name"""
        # Common patterns: user_id -> users, project_id -> projects, student_id -> students
        if column_name.endswith('_id'):
            base_name = column_name[:-3]  # Remove '_id'
            
            # Handle common pluralization
            if base_name == 'student':
                return 'students'
            elif base_name == 'supervisor':
                return 'supervisors'
            elif base_name == 'user':
                return 'users'
            elif base_name == 'project':
                return 'projects'
            elif base_name == 'proposal':
                return 'proposals'
            elif base_name == 'document':
                return 'document_slots'
            elif base_name == 'slot':
                return 'document_slots'
            elif base_name == 'manager':
                return 'fyp_managers'
            else:
                # Try adding 's' for plural
                return base_name + 's'
        
        return None
    
    def get_schema_knowledge(self) -> str:
        """Generate comprehensive schema knowledge for the AI"""
        knowledge = []
        
        knowledge.append("=== DATABASE SCHEMA KNOWLEDGE ===\n")
        
        # List all tables
        knowledge.append(f"TABLES: {', '.join(sorted(self.tables.keys()))}\n")
        
        # Detailed table information
        for table_name in sorted(self.tables.keys()):
            table_info = self.tables[table_name]
            knowledge.append(f"\n{table_name.upper()}:")
            
            # Columns
            knowledge.append(f"  Columns: {', '.join(table_info['columns'].keys())}")
            
            # Primary keys
            if table_info['primary_keys']:
                knowledge.append(f"  Primary Key: {', '.join(table_info['primary_keys'])}")
            
            # Foreign keys with relationships
            if table_info['foreign_keys']:
                fks = []
                for fk in table_info['foreign_keys']:
                    ref_table = self._infer_referenced_table(fk)
                    if ref_table:
                        fks.append(f"{fk} → {ref_table}")
                    else:
                        fks.append(fk)
                knowledge.append(f"  Foreign Keys: {', '.join(fks)}")
        
        # Relationship mapping
        knowledge.append("\n\n=== RELATIONSHIPS ===")
        knowledge.append(self._generate_relationship_map())
        
        return '\n'.join(knowledge)
    
    def _generate_relationship_map(self) -> str:
        """Generate a map of table relationships"""
        relationships = []
        
        # Many-to-many relationships
        relationships.append("\nMany-to-Many:")
        relationships.append("  projects ↔ students (via project_team_members)")
        
        # One-to-many relationships
        relationships.append("\nOne-to-Many:")
        for fk in self.foreign_keys:
            if fk['from_table'] != 'project_team_members':  # Skip junction table
                relationships.append(f"  {fk['to_table']} → {fk['from_table']} (via {fk['from_column']})")
        
        return '\n'.join(relationships)
    
    def find_join_path(self, from_table: str, to_table: str) -> List[Dict[str, str]]:
        """Find the path to join two tables"""
        # Direct relationship
        for fk in self.foreign_keys:
            if fk['from_table'] == from_table and fk['to_table'] == to_table:
                return [fk]
            if fk['from_table'] == to_table and fk['to_table'] == from_table:
                return [fk]
        
        # Through junction table (e.g., projects -> project_team_members -> students)
        for junction_fk in self.foreign_keys:
            if junction_fk['to_table'] == from_table:
                for target_fk in self.foreign_keys:
                    if target_fk['from_table'] == junction_fk['from_table'] and target_fk['to_table'] == to_table:
                        return [junction_fk, target_fk]
        
        return []
    
    def get_table_columns(self, table_name: str) -> List[str]:
        """Get all columns for a table"""
        if table_name in self.tables:
            return list(self.tables[table_name]['columns'].keys())
        return []
    
    def get_foreign_key_relationships(self, table_name: str) -> List[Dict[str, str]]:
        """Get all foreign key relationships for a table"""
        return [fk for fk in self.foreign_keys if fk['from_table'] == table_name or fk['to_table'] == table_name]


