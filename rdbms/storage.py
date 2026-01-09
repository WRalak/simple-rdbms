"""
File-based storage for tables
"""

import os
import json
import pickle
from typing import Dict, List, Any, Optional
from pathlib import Path
from .datatypes import ColumnDef, DataType


class StorageEngine:
    """Manages file-based storage for tables"""
    
    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)
        self.metadata_file = self.data_dir / "metadata.json"
        self.metadata = self.load_metadata()
    
    def load_metadata(self) -> Dict:
        """Load database metadata"""
        if self.metadata_file.exists():
            with open(self.metadata_file, 'r') as f:
                return json.load(f)
        return {"tables": {}}
    
    def save_metadata(self):
        """Save database metadata"""
        with open(self.metadata_file, 'w') as f:
            json.dump(self.metadata, f, indent=2)
    
    def table_exists(self, table_name: str) -> bool:
        """Check if table exists"""
        return table_name in self.metadata["tables"]
    
    def create_table(self, table_name: str, columns: List[ColumnDef], 
                    primary_key: Optional[List[str]] = None):
        """Create a new table"""
        if self.table_exists(table_name):
            raise ValueError(f"Table '{table_name}' already exists")
        
        # Create table directory
        table_dir = self.data_dir / table_name
        table_dir.mkdir(exist_ok=True)
        
        # Save table schema
        schema = {
            "name": table_name,
            "columns": [
                {
                    "name": col.name,
                    "type": col.data_type.value,
                    "nullable": col.nullable,
                    "default": col.default
                }
                for col in columns
            ],
            "primary_key": primary_key or [],
            "row_count": 0
        }
        
        schema_file = table_dir / "schema.json"
        with open(schema_file, 'w') as f:
            json.dump(schema, f, indent=2)
        
        # Create data file
        data_file = table_dir / "data.bin"
        with open(data_file, 'wb') as f:
            # Write empty list
            pickle.dump([], f)
        
        # Create index directory
        index_dir = table_dir / "indexes"
        index_dir.mkdir(exist_ok=True)
        
        # Update metadata
        self.metadata["tables"][table_name] = {
            "schema_file": str(schema_file),
            "data_file": str(data_file),
            "index_dir": str(index_dir)
        }
        self.save_metadata()
    
    def load_table_schema(self, table_name: str) -> Dict:
        """Load table schema"""
        if not self.table_exists(table_name):
            raise ValueError(f"Table '{table_name}' does not exist")
        
        schema_file = Path(self.metadata["tables"][table_name]["schema_file"])
        with open(schema_file, 'r') as f:
            return json.load(f)
    
    def save_table_schema(self, table_name: str, schema: Dict):
        """Save table schema"""
        schema_file = Path(self.metadata["tables"][table_name]["schema_file"])
        with open(schema_file, 'w') as f:
            json.dump(schema, f, indent=2)
    
    def load_rows(self, table_name: str) -> List[Dict]:
        """Load all rows from table"""
        if not self.table_exists(table_name):
            raise ValueError(f"Table '{table_name}' does not exist")
        
        data_file = Path(self.metadata["tables"][table_name]["data_file"])
        with open(data_file, 'rb') as f:
            return pickle.load(f)
    
    def save_rows(self, table_name: str, rows: List[Dict]):
        """Save rows to table"""
        if not self.table_exists(table_name):
            raise ValueError(f"Table '{table_name}' does not exist")
        
        data_file = Path(self.metadata["tables"][table_name]["data_file"])
        with open(data_file, 'wb') as f:
            pickle.dump(rows, f)
    
    def drop_table(self, table_name: str):
        """Drop a table and all its files"""
        if not self.table_exists(table_name):
            raise ValueError(f"Table '{table_name}' does not exist")
        
        # Remove table directory
        table_dir = self.data_dir / table_name
        if table_dir.exists():
            import shutil
            shutil.rmtree(table_dir)
        
        # Remove from metadata
        del self.metadata["tables"][table_name]
        self.save_metadata()
    
    def get_table_info(self) -> Dict[str, Dict]:
        """Get information about all tables"""
        result = {}
        for table_name, info in self.metadata["tables"].items():
            schema = self.load_table_schema(table_name)
            result[table_name] = {
                "columns": schema["columns"],
                "primary_key": schema["primary_key"],
                "row_count": schema["row_count"]
            }
        return result