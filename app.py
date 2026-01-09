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

# Initialize database with a different data directory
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
            # Remove IF NOT EXISTS for compatibility
            sql = sql.replace('IF NOT EXISTS', '')
            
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


# Create demo tables
def init_demo_tables():
    """Initialize demo tables"""
    db = WebRDBMS()
    
    # First check if tables exist
    tables = db.storage.get_table_info()
    
    if 'users' not in tables:
        # Create users table
        create_users = """
        CREATE TABLE users (
            id INTEGER PRIMARY KEY,
            username STRING NOT NULL,
            email STRING NOT NULL,
            age INTEGER,
            active BOOLEAN DEFAULT true
        );
        """
        result = db.execute_sql(create_users)
        print(f"Created users table: {result}")
        
        # Insert sample data
        sample_users = """
        INSERT INTO users VALUES 
            (1, 'alice', 'alice@example.com', 28, true),
            (2, 'bob', 'bob@example.com', 35, true),
            (3, 'charlie', 'charlie@example.com', 42, false);
        """
        db.execute_sql(sample_users)
    
    if 'products' not in tables:
        # Create products table
        create_products = """
        CREATE TABLE products (
            id INTEGER PRIMARY KEY,
            name STRING NOT NULL,
            price FLOAT,
            category STRING
        );
        """
        result = db.execute_sql(create_products)
        print(f"Created products table: {result}")
        
        # Insert sample data
        sample_products = """
        INSERT INTO products VALUES 
            (1, 'Laptop', 999.99, 'Electronics'),
            (2, 'Mouse', 29.99, 'Electronics'),
            (3, 'Desk Chair', 199.99, 'Furniture'),
            (4, 'Notebook', 9.99, 'Stationery');
        """
        db.execute_sql(sample_products)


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
    result = db.execute_sql(f"SELECT * FROM {table_name};")
    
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


@app.route('/api/sql', methods=['POST'])
def sql_api():
    """Generic SQL API endpoint"""
    db = WebRDBMS()
    data = request.json
    
    if not data or 'sql' not in data:
        return jsonify({"success": False, "error": "No SQL provided"}), 400
    
    sql = data['sql'].strip()
    result = db.execute_sql(sql)
    
    return jsonify(result)


if __name__ == '__main__':
    # Use a different port
    port = 5050
    print(f"Starting Simple RDBMS Web Interface on http://localhost:{port}")
    print("Press Ctrl+C to stop")
    
    try:
        app.run(debug=False, port=port, host='0.0.0.0')
    except OSError as e:
        print(f"Error: {e}")
        print("\nTrying alternative ports...")
        for alt_port in [5051, 5052, 5053, 5054]:
            try:
                print(f"Trying port {alt_port}...")
                app.run(debug=False, port=alt_port, host='0.0.0.0')
                break
            except OSError:
                continue