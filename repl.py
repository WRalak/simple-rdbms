#!/usr/bin/env python3
"""
Interactive REPL for the Simple RDBMS
"""

import sys
import os
from typing import Optional
from rdbms.lexer import SQLLexer
from rdbms.parser import SQLParser
from rdbms.storage import StorageEngine
from rdbms.query_engine import QueryEngine


class SimpleRDBMS:
    """Main database class"""
    
    def __init__(self, data_dir: str = "data"):
        self.storage = StorageEngine(data_dir)
        self.query_engine = QueryEngine(self.storage)
    
    def execute_sql(self, sql: str) -> Optional[str]:
        """Execute SQL statement"""
        try:
            # Tokenize
            lexer = SQLLexer(sql)
            tokens = lexer.tokenize()
            
            # Parse
            parser = SQLParser(tokens)
            stmt = parser.parse()
            
            # Execute
            result = self.query_engine.execute(stmt)
            
            # Format output
            if isinstance(result, list):
                if not result:
                    return "Empty result set"
                
                # Display as table
                headers = list(result[0].keys())
                rows = [[str(row.get(h, '')) for h in headers] for row in result]
                
                # Calculate column widths
                col_widths = [len(h) for h in headers]
                for row in rows:
                    for i, cell in enumerate(row):
                        col_widths[i] = max(col_widths[i], len(cell))
                
                # Build table
                lines = []
                
                # Header
                header_line = " | ".join(h.ljust(col_widths[i]) for i, h in enumerate(headers))
                lines.append(header_line)
                lines.append("-" * len(header_line))
                
                # Rows
                for row in rows:
                    lines.append(" | ".join(cell.ljust(col_widths[i]) for i, cell in enumerate(row)))
                
                lines.append(f"\n{len(result)} row(s) returned")
                return "\n".join(lines)
            
            elif isinstance(result, str):
                return result
            
            elif isinstance(result, int):
                return str(result)
            
            else:
                return repr(result)
                
        except Exception as e:
            return f"Error: {e}"


def repl():
    """Run the REPL"""
    print("Simple RDBMS v0.1.0")
    print("Type 'exit;' or 'quit;' to exit")
    print("Type 'help;' for help\n")
    
    db = SimpleRDBMS()
    
    while True:
        try:
            # Get input
            lines = []
            print("sql> ", end="")
            
            while True:
                line = input()
                lines.append(line)
                # Check if we have a complete statement (ends with semicolon)
                if ';' in line:
                    break
                print("  -> ", end="")
            
            sql = " ".join(lines).strip()
            
            # Check for exit commands
            if sql.lower() in ('exit;', 'quit;', 'exit', 'quit'):
                print("Goodbye!")
                break
            
            # Check for help
            if sql.lower() == 'help;':
                print("\nSupported SQL commands:")
                print("  CREATE TABLE table_name (col1 type, col2 type, ...);")
                print("  DROP TABLE table_name;")
                print("  SELECT * FROM table_name [WHERE condition];")
                print("  INSERT INTO table_name VALUES (val1, val2, ...);")
                print("  UPDATE table_name SET col1 = val1 WHERE condition;")
                print("  DELETE FROM table_name WHERE condition;")
                print("\nData types: INTEGER, FLOAT, STRING, TEXT, BOOLEAN, DATETIME")
                print("\nExamples:")
                print("  CREATE TABLE users (id INTEGER PRIMARY KEY, name STRING NOT NULL);")
                print("  INSERT INTO users VALUES (1, 'Alice');")
                print("  SELECT * FROM users WHERE id = 1;")
                print()
                continue
            
            # Check for special commands
            if sql.lower() == 'tables;':
                tables = db.storage.get_table_info()
                if not tables:
                    print("No tables in database")
                else:
                    print("\nTables:")
                    for table_name, info in tables.items():
                        print(f"  {table_name}: {info['row_count']} rows")
                        for col in info['columns']:
                            null_str = " NOT NULL" if not col['nullable'] else ""
                            print(f"    {col['name']} {col['type']}{null_str}")
                print()
                continue
            
            # Execute SQL
            result = db.execute_sql(sql)
            if result:
                print(result)
            print()
            
        except KeyboardInterrupt:
            print("\nInterrupted. Type 'exit;' to quit.")
            print()
        except EOFError:
            print("\nGoodbye!")
            break
        except Exception as e:
            print(f"Error: {e}\n")


if __name__ == "__main__":
    repl()