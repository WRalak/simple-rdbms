"""
Flask web application demonstrating the RDBMS
"""

from flask import Flask, render_template, request, jsonify
import os
import sys

# Add parent directory to path to import rdbms
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rdbms.lexer import SQLLexer
from rdbms.parser import SQLParser
from rdbms.storage import StorageEngine
from rdbms.query_engine import QueryEngine


app = Flask(__name__)
app.secret_key = 'simple-rdbms-demo'

# Initialize database
db_storage = StorageEngine("web_data")
db_engine = QueryEngine(db_storage)


class WebRDBMS:
    """Database wrapper for web app"""
    
    def __init__(self):
        self.storage = db_storage
        self.engine = db_engine
    
    def execute_sql(self, sql):
        """Execute SQL and return results"""
        try:
            # Tokenize
            lexer = SQLLexer(sql)
            tokens = lexer.tokenize()
            
            # Parse
            parser = SQLParser(tokens)
            stmt = parser.parse()
            
            # Execute
            result = self.engine.execute(stmt)
            return {"success": True, "result": result, "error": None}
        except Exception as e:
            return {"success": False, "result": None, "error": str(e)}


# Create demo tables if they don't exist
def init_demo_tables():
    """Initialize demo tables"""
    db = WebRDBMS()
    
    # Create users table
    create_users = """
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY,
        username STRING NOT NULL UNIQUE,
        email STRING NOT NULL UNIQUE,
        age INTEGER,
        active BOOLEAN DEFAULT true,
        created_at STRING
    );
    """
    
    # Create posts table
    create_posts = """
    CREATE TABLE IF NOT EXISTS posts (
        id INTEGER PRIMARY KEY,
        user_id INTEGER NOT NULL,
        title STRING NOT NULL,
        content TEXT,
        created_at STRING,
        views INTEGER DEFAULT 0
    );
    """
    
    # Try to create tables
    for sql in [create_users, create_posts]:
        result = db.execute_sql(sql)
        if not result["success"] and "already exists" not in result["error"]:
            print(f"Warning: {result['error']}")
    
    # Insert sample data if tables are empty
    check_users = db.execute_sql("SELECT COUNT(*) as count FROM users;")
    if check_users["success"] and check_users["result"] and check_users["result"][0]["count"] == 0:
        sample_users = """
        INSERT INTO users VALUES 
            (1, 'alice', 'alice@example.com', 28, true, '2023-01-15'),
            (2, 'bob', 'bob@example.com', 35, true, '2023-02-20'),
            (3, 'charlie', 'charlie@example.com', 42, false, '2023-03-10');
        """
        db.execute_sql(sample_users)


# Initialize demo data
init_demo_tables()


@app.route('/')
def index():
    """Home page"""
    return render_template('index.html')


@app.route('/tables')
def tables():
    """List all tables"""
    db = WebRDBMS()
    tables_info = db.storage.get_table_info()
    return render_template('tables.html', tables=tables_info)


@app.route('/table/<table_name>')
def table_view(table_name):
    """View table data"""
    db = WebRDBMS()
    
    # Get table info
    tables_info = db.storage.get_table_info()
    if table_name not in tables_info:
        return "Table not found", 404
    
    # Get table data
    result = db.execute_sql(f"SELECT * FROM {table_name} LIMIT 100;")
    
    if result["success"]:
        data = result["result"] if result["result"] else []
        columns = list(data[0].keys()) if data else []
        return render_template('table_view.html', 
                             table_name=table_name,
                             columns=columns,
                             rows=data,
                             table_info=tables_info[table_name])
    else:
        return f"Error: {result['error']}", 500


@app.route('/query', methods=['GET', 'POST'])
def query():
    """Execute SQL query"""
    db = WebRDBMS()
    
    if request.method == 'POST':
        sql = request.form.get('sql', '').strip()
        
        if not sql:
            return jsonify({"success": False, "error": "No SQL provided"})
        
        result = db.execute_sql(sql)
        
        # Format result for display
        if result["success"]:
            if isinstance(result["result"], list):
                return jsonify({
                    "success": True,
                    "type": "query",
                    "data": result["result"],
                    "count": len(result["result"])
                })
            else:
                return jsonify({
                    "success": True,
                    "type": "command",
                    "message": str(result["result"])
                })
        else:
            return jsonify({"success": False, "error": result["error"]})
    
    # Get table info for sidebar
    tables_info = db.storage.get_table_info()
    return render_template('query.html', tables_info=tables_info)


@app.route('/api/users', methods=['GET', 'POST', 'PUT', 'DELETE'])
def users_api():
    """REST API for users table"""
    db = WebRDBMS()
    
    if request.method == 'GET':
        # Get all users or specific user
        user_id = request.args.get('id')
        if user_id:
            result = db.execute_sql(f"SELECT * FROM users WHERE id = {user_id};")
        else:
            result = db.execute_sql("SELECT * FROM users ORDER BY id;")
        
        if result["success"]:
            return jsonify({"success": True, "users": result["result"]})
        else:
            return jsonify({"success": False, "error": result["error"]}), 400
    
    elif request.method == 'POST':
        # Create new user
        data = request.json
        if not data:
            return jsonify({"success": False, "error": "No data provided"}), 400
        
        # Build SQL
        columns = []
        values = []
        for key, value in data.items():
            columns.append(key)
            if isinstance(value, str):
                values.append(f"'{value}'")
            elif value is None:
                values.append("NULL")
            else:
                values.append(str(value))
        
        sql = f"INSERT INTO users ({', '.join(columns)}) VALUES ({', '.join(values)});"
        result = db.execute_sql(sql)
        
        if result["success"]:
            return jsonify({"success": True, "message": "User created"})
        else:
            return jsonify({"success": False, "error": result["error"]}), 400
    
    elif request.method == 'PUT':
        # Update user
        data = request.json
        user_id = request.args.get('id')
        
        if not user_id:
            return jsonify({"success": False, "error": "User ID required"}), 400
        
        if not data:
            return jsonify({"success": False, "error": "No data provided"}), 400
        
        # Build SET clause
        set_clauses = []
        for key, value in data.items():
            if isinstance(value, str):
                set_clauses.append(f"{key} = '{value}'")
            elif value is None:
                set_clauses.append(f"{key} = NULL")
            else:
                set_clauses.append(f"{key} = {value}")
        
        sql = f"UPDATE users SET {', '.join(set_clauses)} WHERE id = {user_id};"
        result = db.execute_sql(sql)
        
        if result["success"]:
            return jsonify({"success": True, "message": "User updated"})
        else:
            return jsonify({"success": False, "error": result["error"]}), 400
    
    elif request.method == 'DELETE':
        # Delete user
        user_id = request.args.get('id')
        
        if not user_id:
            return jsonify({"success": False, "error": "User ID required"}), 400
        
        sql = f"DELETE FROM users WHERE id = {user_id};"
        result = db.execute_sql(sql)
        
        if result["success"]:
            return jsonify({"success": True, "message": "User deleted"})
        else:
            return jsonify({"success": False, "error": result["error"]}), 400


@app.route('/demo')
def demo():
    """Demo page with sample queries"""
    return render_template('demo.html')


if __name__ == '__main__':
    # Try different ports if 5000 is blocked
    port = 5000
    for alt_port in [5000, 5001, 8080, 3000]:
        try:
            print(f"Starting Simple RDBMS Web Interface on http://localhost:{alt_port}")
            app.run(debug=True, port=alt_port, host='0.0.0.0')
            break
        except OSError as e:
            if "access" in str(e) or "permission" in str(e):
                print(f"Port {alt_port} is blocked, trying next port...")
                port = alt_port + 1
            else:
                raise