"""
Table operations and management
"""

from typing import List, Dict, Any, Optional, Union
import json
from pathlib import Path
from .datatypes import ColumnDef, DataType
from .storage import StorageEngine
from .index import BTreeIndex
from .constraints import ConstraintValidator


class Table:
    """Represents a database table"""
    
    def __init__(self, name: str, storage: StorageEngine):
        self.name = name
        self.storage = storage
        self.schema = self.storage.load_table_schema(name)
        self.columns = self._parse_columns()
        self.rows = self.storage.load_rows(name)
        self.indexes = {}
        self.constraint_validator = ConstraintValidator()
        self._load_indexes()
        self._load_constraints()
    
    def _parse_columns(self) -> List[ColumnDef]:
        """Parse column definitions from schema"""
        columns = []
        for col_def in self.schema["columns"]:
            data_type = DataType(col_def["type"])
            col = ColumnDef(
                name=col_def["name"],
                data_type=data_type,
                nullable=col_def["nullable"],
                default=col_def.get("default")
            )
            columns.append(col)
        return columns
    
    def _load_indexes(self):
        """Load indexes for this table"""
        index_dir = Path(self.storage.metadata["tables"][self.name]["index_dir"])
        if index_dir.exists():
            for idx_file in index_dir.glob("*.idx"):
                column_name = idx_file.stem
                self.indexes[column_name] = BTreeIndex(
                    column_name, self.name, index_dir
                )
    
    def _load_constraints(self):
        """Load constraints for this table"""
        # Convert schema columns to ColumnDef with constraint info
        column_defs = []
        for col_schema in self.schema["columns"]:
            col_def = ColumnDef(
                name=col_schema["name"],
                data_type=DataType(col_schema["type"]),
                nullable=col_schema["nullable"],
                default=col_schema.get("default")
            )
            # Note: We would need to store constraint info in schema
            # For now, we'll extract from primary_key field
            column_defs.append(col_def)
        
        self.constraint_validator.add_table_constraints(
            self.name,
            column_defs,
            self.schema["primary_key"]
        )
    
    def create_index(self, column_name: str):
        """Create an index on a column"""
        if column_name not in [col.name for col in self.columns]:
            raise ValueError(f"Column '{column_name}' does not exist")
        
        if column_name in self.indexes:
            return  # Index already exists
        
        index_dir = Path(self.storage.metadata["tables"][self.name]["index_dir"])
        self.indexes[column_name] = BTreeIndex(column_name, self.name, index_dir)
        
        # Build index from existing data
        for i, row in enumerate(self.rows):
            if column_name in row:
                self.indexes[column_name].insert(row[column_name], i)
    
    def insert(self, values: Dict[str, Any]) -> int:
        """Insert a new row into the table"""
        # Validate and convert values
        validated_row = {}
        for column in self.columns:
            col_name = column.name
            if col_name in values:
                validated_row[col_name] = column.validate(values[col_name])
            elif column.default is not None:
                validated_row[col_name] = column.default
            elif not column.nullable:
                raise ValueError(f"Column '{col_name}' cannot be NULL and has no default")
            else:
                validated_row[col_name] = None
        
        # Validate constraints
        errors = self.constraint_validator.validate_insert(
            self.name, validated_row, self.rows
        )
        if errors:
            raise ValueError(f"Constraint violations: {', '.join(errors)}")
        
        # Add row
        row_id = len(self.rows)
        self.rows.append(validated_row)
        
        # Update indexes
        for col_name, index in self.indexes.items():
            if col_name in validated_row:
                index.insert(validated_row[col_name], row_id)
        
        # Update row count in schema
        self.schema["row_count"] = len(self.rows)
        self.storage.save_table_schema(self.name, self.schema)
        self.storage.save_rows(self.name, self.rows)
        
        return row_id
    
    def update(self, where_clause: Optional[Any], updates: Dict[str, Any]) -> int:
        """Update rows matching where clause"""
        updated_count = 0
        
        for i, row in enumerate(self.rows):
            if where_clause is None or self._evaluate_where(row, where_clause):
                # Validate updates
                validated_updates = {}
                for col_name, value in updates.items():
                    column = next((c for c in self.columns if c.name == col_name), None)
                    if column is None:
                        raise ValueError(f"Column '{col_name}' does not exist")
                    validated_updates[col_name] = column.validate(value)
                
                # Validate constraints
                errors = self.constraint_validator.validate_update(
                    self.name, i, validated_updates, self.rows
                )
                if errors:
                    raise ValueError(f"Constraint violations: {', '.join(errors)}")
                
                # Update indexes (remove old values)
                for col_name, index in self.indexes.items():
                    if col_name in row and col_name in validated_updates:
                        if row[col_name] != validated_updates[col_name]:
                            index.delete(row[col_name], i)
                
                # Update row
                self.rows[i].update(validated_updates)
                updated_count += 1
                
                # Update indexes (add new values)
                for col_name, index in self.indexes.items():
                    if col_name in validated_updates:
                        index.insert(validated_updates[col_name], i)
        
        if updated_count > 0:
            self.storage.save_rows(self.name, self.rows)
        
        return updated_count
    
    def delete(self, where_clause: Optional[Any]) -> int:
        """Delete rows matching where clause"""
        rows_to_delete = []
        
        for i, row in enumerate(self.rows):
            if where_clause is None or self._evaluate_where(row, where_clause):
                rows_to_delete.append((i, row))
        
        # Delete in reverse order to preserve indices
        for i, row in reversed(rows_to_delete):
            # Remove from indexes
            for col_name, index in self.indexes.items():
                if col_name in row:
                    index.delete(row[col_name], i)
            
            del self.rows[i]
        
        # Update indices for remaining rows
        for col_name, index in self.indexes.items():
            # Rebuild index
            index_dir = Path(self.storage.metadata["tables"][self.name]["index_dir"])
            self.indexes[col_name] = BTreeIndex(col_name, self.name, index_dir)
            for i, row in enumerate(self.rows):
                if col_name in row:
                    self.indexes[col_name].insert(row[col_name], i)
        
        deleted_count = len(rows_to_delete)
        if deleted_count > 0:
            self.schema["row_count"] = len(self.rows)
            self.storage.save_table_schema(self.name, self.schema)
            self.storage.save_rows(self.name, self.rows)
        
        return deleted_count
    
    def select(self, columns: List[str], where_clause: Optional[Any] = None,
               order_by: Optional[List[Any]] = None, limit: Optional[int] = None) -> List[Dict]:
        """Select rows from the table"""
        results = []
        
        # Use index if available for where clause
        use_index = False
        indexed_rows = None
        
        if where_clause is not None and isinstance(where_clause, tuple):
            op, left, right = where_clause
            if op == '=' and isinstance(left, str) and left in self.indexes:
                # Use index for equality search
                indexed_rows = self.indexes[left].search(right)
                use_index = True
        
        if use_index and indexed_rows is not None:
            # Use indexed results
            for row_id in indexed_rows:
                if row_id < len(self.rows):
                    row = self.rows[row_id]
                    if self._evaluate_where(row, where_clause):
                        results.append(self._project_row(row, columns))
        else:
            # Full table scan
            for row in self.rows:
                if where_clause is None or self._evaluate_where(row, where_clause):
                    results.append(self._project_row(row, columns))
        
        # Apply ordering
        if order_by:
            for order in reversed(order_by):
                column, direction = order
                reverse = (direction.upper() == 'DESC')
                results.sort(key=lambda x: x.get(column), reverse=reverse)
        
        # Apply limit
        if limit is not None:
            results = results[:limit]
        
        return results
    
    def _project_row(self, row: Dict, columns: List[str]) -> Dict:
        """Project specific columns from a row"""
        if columns == ['*']:
            return row.copy()
        return {col: row.get(col) for col in columns}
    
    def _evaluate_where(self, row: Dict, where_clause: Any) -> bool:
        """Evaluate WHERE clause against a row"""
        if where_clause is None:
            return True
        
        if isinstance(where_clause, tuple):
            # Binary expression
            left, op, right = where_clause
            
            # Get left value
            if isinstance(left, str):
                left_val = row.get(left)
            else:
                left_val = left.value if hasattr(left, 'value') else left
            
            # Get right value
            if isinstance(right, str):
                right_val = row.get(right)
            elif hasattr(right, 'value'):
                right_val = right.value
            else:
                right_val = right
            
            # Handle NULL comparisons
            if left_val is None or right_val is None:
                if op == '=':
                    return left_val is None and right_val is None
                elif op in ('!=', '<>'):
                    return left_val is not None or right_val is not None
                else:
                    return False
            
            # Apply operator
            if op == '=':
                return left_val == right_val
            elif op in ('!=', '<>'):
                return left_val != right_val
            elif op == '<':
                return left_val < right_val
            elif op == '>':
                return left_val > right_val
            elif op == '<=':
                return left_val <= right_val
            elif op == '>=':
                return left_val >= right_val
            elif op == 'AND':
                return (self._evaluate_where(row, left) and 
                       self._evaluate_where(row, right))
            elif op == 'OR':
                return (self._evaluate_where(row, left) or 
                       self._evaluate_where(row, right))
        
        return False
    
    def get_column_names(self) -> List[str]:
        """Get list of column names"""
        return [col.name for col in self.columns]
    
    def count(self) -> int:
        """Get row count"""
        return len(self.rows)