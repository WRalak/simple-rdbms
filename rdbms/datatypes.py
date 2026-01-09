"""
Data type definitions for the RDBMS
"""

from enum import Enum
from datetime import datetime
from typing import Any, Union


class DataType(Enum):
    """Supported SQL data types"""
    INTEGER = "INTEGER"
    FLOAT = "FLOAT"
    STRING = "STRING"
    BOOLEAN = "BOOLEAN"
    DATETIME = "DATETIME"
    TEXT = "TEXT"


class ColumnDef:
    """Column definition with type and constraints"""
    
    def __init__(self, name: str, data_type: DataType, 
                 nullable: bool = True, default: Any = None):
        self.name = name
        self.data_type = data_type
        self.nullable = nullable
        self.default = default
        
    def validate(self, value: Any) -> Any:
        """Validate and convert value to proper type"""
        if value is None:
            if not self.nullable:
                raise ValueError(f"Column '{self.name}' cannot be NULL")
            return None
            
        try:
            if self.data_type == DataType.INTEGER:
                return int(value)
            elif self.data_type == DataType.FLOAT:
                return float(value)
            elif self.data_type == DataType.BOOLEAN:
                if isinstance(value, str):
                    return value.lower() in ('true', '1', 't', 'yes')
                return bool(value)
            elif self.data_type == DataType.DATETIME:
                if isinstance(value, str):
                    return datetime.fromisoformat(value.replace('Z', '+00:00'))
                return value
            elif self.data_type in (DataType.STRING, DataType.TEXT):
                return str(value)
        except (ValueError, TypeError) as e:
            raise ValueError(f"Invalid value '{value}' for type {self.data_type.value}: {e}")
        
        return value
    
    def __repr__(self):
        return f"ColumnDef(name='{self.name}', type={self.data_type.value}, nullable={self.nullable})"