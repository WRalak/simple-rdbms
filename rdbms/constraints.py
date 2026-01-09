"""
Primary and unique key constraints
"""

from typing import List, Dict, Any, Optional, Set
from .datatypes import ColumnDef


class ConstraintValidator:
    """Validates primary key and unique constraints"""
    
    def __init__(self):
        self.table_constraints = {}  # table_name -> constraints
    
    def add_table_constraints(self, table_name: str, 
                             columns: List[ColumnDef],
                             primary_key: Optional[List[str]] = None):
        """Add constraints for a table"""
        constraints = {
            "primary_key": primary_key or [],
            "unique_columns": [col.name for col in columns if getattr(col, 'is_unique', False)],
            "not_null_columns": [col.name for col in columns if not col.nullable]
        }
        self.table_constraints[table_name] = constraints
    
    def validate_insert(self, table_name: str, row: Dict[str, Any], 
                       existing_rows: List[Dict]) -> List[str]:
        """Validate constraints for a new row"""
        errors = []
        
        if table_name not in self.table_constraints:
            return errors
        
        constraints = self.table_constraints[table_name]
        
        # Check NOT NULL constraints
        for col_name in constraints["not_null_columns"]:
            if col_name in row and row[col_name] is None:
                errors.append(f"Column '{col_name}' cannot be NULL")
        
        # Check PRIMARY KEY constraints
        if constraints["primary_key"]:
            pk_values = tuple(row.get(col) for col in constraints["primary_key"])
            
            # Check for NULL in primary key
            if any(v is None for v in pk_values):
                errors.append("Primary key columns cannot contain NULL")
            
            # Check for uniqueness
            for existing_row in existing_rows:
                existing_pk = tuple(existing_row.get(col) for col in constraints["primary_key"])
                if pk_values == existing_pk:
                    errors.append(f"Duplicate primary key: {pk_values}")
                    break
        
        # Check UNIQUE constraints
        for col_name in constraints["unique_columns"]:
            if col_name in row:
                value = row[col_name]
                if value is not None:
                    for existing_row in existing_rows:
                        if existing_row.get(col_name) == value:
                            errors.append(f"Duplicate value in unique column '{col_name}': {value}")
                            break
        
        return errors
    
    def validate_update(self, table_name: str, row_id: int, 
                       updates: Dict[str, Any], 
                       existing_rows: List[Dict]) -> List[str]:
        """Validate constraints for an updated row"""
        errors = []
        
        if table_name not in self.table_constraints:
            return errors
        
        constraints = self.table_constraints[table_name]
        target_row = existing_rows[row_id]
        updated_row = {**target_row, **updates}
        
        # Check NOT NULL constraints
        for col_name in constraints["not_null_columns"]:
            if col_name in updated_row and updated_row[col_name] is None:
                errors.append(f"Column '{col_name}' cannot be NULL")
        
        # Check PRIMARY KEY constraints
        if constraints["primary_key"]:
            pk_values = tuple(updated_row.get(col) for col in constraints["primary_key"])
            
            # Check for NULL in primary key
            if any(v is None for v in pk_values):
                errors.append("Primary key columns cannot contain NULL")
            
            # Check for uniqueness (excluding the row being updated)
            for i, existing_row in enumerate(existing_rows):
                if i == row_id:
                    continue
                existing_pk = tuple(existing_row.get(col) for col in constraints["primary_key"])
                if pk_values == existing_pk:
                    errors.append(f"Duplicate primary key: {pk_values}")
                    break
        
        # Check UNIQUE constraints
        for col_name in constraints["unique_columns"]:
            if col_name in updated_row:
                value = updated_row[col_name]
                if value is not None:
                    for i, existing_row in enumerate(existing_rows):
                        if i == row_id:
                            continue
                        if existing_row.get(col_name) == value:
                            errors.append(f"Duplicate value in unique column '{col_name}': {value}")
                            break
        
        return errors