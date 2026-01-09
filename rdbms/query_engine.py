"""
Query execution engine
"""

from typing import List, Dict, Any, Optional, Union
from .parser import (
    SelectStmt, InsertStmt, UpdateStmt, DeleteStmt, 
    CreateTableStmt, DropTableStmt, JoinClause, OrderByClause,
    BinaryExpression, Literal
)
from .datatypes import ColumnDef, DataType
from .storage import StorageEngine
from .table import Table
from .constraints import ConstraintValidator


class QueryEngine:
    """Executes SQL queries"""
    
    def __init__(self, storage: StorageEngine):
        self.storage = storage
        self.tables = {}
        self.constraint_validator = ConstraintValidator()
        self._load_tables()
    
    def _load_tables(self):
        """Load all tables from storage"""
        for table_name in self.storage.metadata["tables"]:
            self.tables[table_name] = Table(table_name, self.storage)
    
    def execute(self, stmt: Any) -> Union[List[Dict], int, str]:
        """Execute a parsed SQL statement"""
        if isinstance(stmt, CreateTableStmt):
            return self.execute_create_table(stmt)
        elif isinstance(stmt, SelectStmt):
            return self.execute_select(stmt)
        elif isinstance(stmt, InsertStmt):
            return self.execute_insert(stmt)
        elif isinstance(stmt, UpdateStmt):
            return self.execute_update(stmt)
        elif isinstance(stmt, DeleteStmt):
            return self.execute_delete(stmt)
        elif isinstance(stmt, DropTableStmt):
            return self.execute_drop_table(stmt)
        else:
            raise ValueError(f"Unsupported statement type: {type(stmt)}")
    
    def execute_create_table(self, stmt: CreateTableStmt) -> str:
        """Execute CREATE TABLE"""
        # Convert ColumnDefinition to ColumnDef
        columns = []
        for col_def in stmt.columns:
            column = ColumnDef(
                name=col_def.name,
                data_type=col_def.data_type,
                nullable=col_def.nullable,
                default=col_def.default
            )
            columns.append(column)
        
        # Create table in storage
        self.storage.create_table(stmt.table_name, columns, stmt.primary_key)
        
        # Load table into memory
        self.tables[stmt.table_name] = Table(stmt.table_name, self.storage)
        
        return f"Table '{stmt.table_name}' created successfully"
    
    def execute_select(self, stmt: SelectStmt) -> List[Dict]:
        """Execute SELECT"""
        if stmt.table not in self.tables:
            raise ValueError(f"Table '{stmt.table}' does not exist")
        
        table = self.tables[stmt.table]
        
        # Execute joins if any
        if stmt.joins:
            return self.execute_join(stmt)
        
        # Convert where clause to evaluatable form
        where_clause = self._parse_expression(stmt.where) if stmt.where else None
        
        # Convert order by
        order_by = None
        if stmt.order_by:
            order_by = [(ob.column, ob.direction) for ob in stmt.order_by]
        
        # Execute query
        results = table.select(
            columns=stmt.columns,
            where_clause=where_clause,
            order_by=order_by,
            limit=stmt.limit
        )
        
        return results
    
    def execute_join(self, stmt: SelectStmt) -> List[Dict]:
        """Execute SELECT with JOINs"""
        # Simple nested loop join implementation
        main_table = self.tables[stmt.table]
        results = []
        
        # Get main table results
        main_results = main_table.select(stmt.columns, None)
        
        for join in stmt.joins:
            if join.table not in self.tables:
                raise ValueError(f"Table '{join.table}' does not exist")
            
            join_table = self.tables[join.table]
            join_results = join_table.select(['*'], None)
            
            # Parse join condition
            condition = self._parse_expression(join.condition)
            
            # Perform join
            new_results = []
            for left_row in main_results:
                for right_row in join_results:
                    # Create combined row
                    combined_row = left_row.copy()
                    for key, value in right_row.items():
                        combined_key = f"{join.table}.{key}"
                        combined_row[combined_key] = value
                    
                    # Evaluate join condition
                    if self._evaluate_row_expression(combined_row, condition):
                        new_results.append(combined_row)
            
            results = new_results
        
        return results
    
    def execute_insert(self, stmt: InsertStmt) -> str:
        """Execute INSERT"""
        if stmt.table_name not in self.tables:
            raise ValueError(f"Table '{stmt.table_name}' does not exist")
        
        table = self.tables[stmt.table_name]
        inserted_count = 0
        
        for row_values in stmt.values:
            # Map values to columns
            if stmt.columns:
                # Column list specified
                if len(stmt.columns) != len(row_values):
                    raise ValueError(f"Column count ({len(stmt.columns)}) doesn't match value count ({len(row_values)})")
                row_dict = dict(zip(stmt.columns, row_values))
            else:
                # No column list - use all columns in order
                column_names = table.get_column_names()
                if len(column_names) != len(row_values):
                    raise ValueError(f"Table has {len(column_names)} columns but {len(row_values)} values provided")
                row_dict = dict(zip(column_names, row_values))
            
            # Insert row
            table.insert(row_dict)
            inserted_count += 1
        
        return f"{inserted_count} row(s) inserted"
    
    def execute_update(self, stmt: UpdateStmt) -> str:
        """Execute UPDATE"""
        if stmt.table_name not in self.tables:
            raise ValueError(f"Table '{stmt.table_name}' does not exist")
        
        table = self.tables[stmt.table_name]
        
        # Parse where clause
        where_clause = self._parse_expression(stmt.where) if stmt.where else None
        
        # Execute update
        updated_count = table.update(where_clause, stmt.set_clauses)
        
        return f"{updated_count} row(s) updated"
    
    def execute_delete(self, stmt: DeleteStmt) -> str:
        """Execute DELETE"""
        if stmt.table_name not in self.tables:
            raise ValueError(f"Table '{stmt.table_name}' does not exist")
        
        table = self.tables[stmt.table_name]
        
        # Parse where clause
        where_clause = self._parse_expression(stmt.where) if stmt.where else None
        
        # Execute delete
        deleted_count = table.delete(where_clause)
        
        return f"{deleted_count} row(s) deleted"
    
    def execute_drop_table(self, stmt: DropTableStmt) -> str:
        """Execute DROP TABLE"""
        if stmt.table_name not in self.tables:
            raise ValueError(f"Table '{stmt.table_name}' does not exist")
        
        # Drop from storage
        self.storage.drop_table(stmt.table_name)
        
        # Remove from memory
        if stmt.table_name in self.tables:
            del self.tables[stmt.table_name]
        
        return f"Table '{stmt.table_name}' dropped"
    
    def _parse_expression(self, expr: Any) -> Any:
        """Parse an expression from AST to evaluatable form"""
        if expr is None:
            return None
        
        if isinstance(expr, BinaryExpression):
            left = self._parse_expression(expr.left)
            right = self._parse_expression(expr.right)
            return (expr.operator, left, right)
        elif isinstance(expr, Literal):
            return expr.value
        elif isinstance(expr, str):
            return expr
        else:
            raise ValueError(f"Unsupported expression type: {type(expr)}")
    
    def _evaluate_row_expression(self, row: Dict, expr: Any) -> bool:
        """Evaluate expression against a row"""
        if expr is None:
            return True
        
        if isinstance(expr, tuple):
            op, left, right = expr
            
            # Get left value
            if isinstance(left, str):
                left_val = row.get(left)
            else:
                left_val = left
            
            # Get right value
            if isinstance(right, str):
                right_val = row.get(right)
            else:
                right_val = right
            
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
                return (self._evaluate_row_expression(row, left) and 
                       self._evaluate_row_expression(row, right))
            elif op == 'OR':
                return (self._evaluate_row_expression(row, left) or 
                       self._evaluate_row_expression(row, right))
        
        return False
    
    def get_table_info(self) -> Dict[str, Dict]:
        """Get information about all tables"""
        return self.storage.get_table_info()