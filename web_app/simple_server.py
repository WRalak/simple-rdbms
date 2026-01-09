"""
Simple HTTP server for the RDBMS web interface
"""

import http.server
import socketserver
import os
import json
import sys
from urllib.parse import urlparse, parse_qs

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rdbms.lexer import SQLLexer
from rdbms.parser import SQLParser
from rdbms.storage import StorageEngine
from rdbms.query_engine import QueryEngine


class WebRDBMS:
    """Database wrapper for web app"""
    
    def __init__(self):
        self.storage = StorageEngine("web_data")
        self.engine = QueryEngine(self.storage)
    
    def execute_sql(self, sql):
        """Execute SQL and return results"""
        try:
            lexer = SQLLexer(sql)
            tokens = lexer.tokenize()
            parser = SQLParser(tokens)
            stmt = parser.parse()
            result = self.engine.execute(stmt)
            return {"success": True, "result": result, "error": None}
        except Exception as e:
            return {"success": False, "result": None, "error": str(e)}


# Initialize database
db = WebRDBMS()


def init_demo_tables():
    """Initialize demo tables"""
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
    
    for sql in [create_users, create_posts]:
        result = db.execute_sql(sql)
        if not result["success"] and "already exists" not in result["error"]:
            print(f"Warning: {result['error']}")


init_demo_tables()


class RDBMSHandler(http.server.SimpleHTTPRequestHandler):
    """Custom HTTP handler for RDBMS web interface"""
    
    def do_GET(self):
        """Handle GET requests"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        if path == '/' or path == '/index.html':
            self.serve_file('index.html')
        elif path == '/tables':
            self.serve_tables()
        elif path.startswith('/table/'):
            table_name = path.split('/')[-1]
            self.serve_table(table_name)
        elif path == '/query':
            self.serve_file('query.html')
        elif path == '/demo':
            self.serve_file('demo.html')
        elif path.startswith('/api/'):
            self.handle_api(parsed_path)
        else:
            # Try to serve static files
            if os.path.exists('.' + path):
                super().do_GET()
            else:
                self.serve_file('index.html')
    
    def do_POST(self):
        """Handle POST requests"""
        parsed_path = urlparse(self.path)
        
        if parsed_path.path == '/query':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length).decode('utf-8')
            params = parse_qs(post_data)
            
            sql = params.get('sql', [''])[0].strip()
            if sql:
                result = db.execute_sql(sql)
                
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                
                response = json.dumps(result).encode('utf-8')
                self.wfile.write(response)
            else:
                self.send_error(400, "No SQL provided")
        else:
            self.send_error(404, "Not found")
    
    def serve_file(self, filename):
        """Serve HTML file"""
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                content = f.read()
            
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(content.encode('utf-8'))
        except FileNotFoundError:
            self.send_error(404, "File not found")
    
    def serve_tables(self):
        """Serve tables page"""
        tables_info = db.storage.get_table_info()
        
        with open('tables.html', 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Inject table data
        if tables_info:
            tables_html = ''
            for table_name, info in tables_info.items():
                tables_html += f'''
                <div class="table-card">
                    <div class="table-header">
                        <h3>{table_name}</h3>
                        <span class="badge">{info['row_count']} rows</span>
                    </div>
                    <div class="table-columns">
                        <h4>Columns:</h4>
                        <ul>'''
                
                for col in info['columns']:
                    tables_html += f'''
                            <li>
                                <strong>{col['name']}</strong>
                                <span class="type">{col['type']}</span>
                                {'' if col['nullable'] else '<span class="constraint">NOT NULL</span>'}
                            </li>'''
                
                tables_html += f'''
                        </ul>
                    </div>
                    <div class="table-actions">
                        <a href="/table/{table_name}" class="btn btn-small">
                            <i class="fas fa-eye"></i> View Data
                        </a>
                    </div>
                </div>'''
        else:
            tables_html = '''
            <div class="empty-state">
                <i class="fas fa-database fa-3x"></i>
                <h3>No tables found</h3>
                <p>Create your first table using the SQL query interface</p>
                <a href="/query" class="btn">Go to SQL Query</a>
            </div>'''
        
        content = content.replace('<!-- TABLES_PLACEHOLDER -->', tables_html)
        
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(content.encode('utf-8'))
    
    def serve_table(self, table_name):
        """Serve table data page"""
        tables_info = db.storage.get_table_info()
        
        if table_name not in tables_info:
            self.send_error(404, f"Table '{table_name}' not found")
            return
        
        # Get table data
        result = db.execute_sql(f"SELECT * FROM {table_name} LIMIT 100;")
        
        with open('table_view.html', 'r', encoding='utf-8') as f:
            content = f.read()
        
        table_info = tables_info[table_name]
        
        # Replace placeholders
        content = content.replace('{{ table_name }}', table_name)
        
        # Schema table
        schema_rows = ''
        for col in table_info['columns']:
            schema_rows += f'''
            <tr>
                <td><strong>{col['name']}</strong></td>
                <td><code>{col['type']}</code></td>
                <td>{'Yes' if col['nullable'] else '<strong>No</strong>'}</td>
                <td>{f'<code>{col["default"]}</code>' if col.get('default') else '-'}</td>
            </tr>'''
        content = content.replace('<!-- SCHEMA_ROWS -->', schema_rows)
        
        # Data table
        if result["success"] and result["result"]:
            data = result["result"]
            columns = list(data[0].keys()) if data else []
            
            # Header
            header_row = ''.join(f'<th>{col}</th>' for col in columns)
            content = content.replace('<!-- HEADER_ROW -->', header_row)
            
            # Data rows
            data_rows = ''
            for row in data:
                data_rows += '<tr>'
                for col in columns:
                    value = row.get(col)
                    if value is None:
                        data_rows += '<td><span class="null-value">NULL</span></td>'
                    else:
                        data_rows += f'<td>{value}</td>'
                data_rows += '</tr>'
            content = content.replace('<!-- DATA_ROWS -->', data_rows)
            
            row_count = f'<p class="row-count">Showing {len(data)} of {table_info["row_count"]} rows</p>'
            content = content.replace('<!-- ROW_COUNT -->', row_count)
        else:
            content = content.replace('<!-- DATA_TABLE -->', '''
            <div class="empty-state">
                <i class="fas fa-inbox fa-2x"></i>
                <p>No data in this table</p>
            </div>''')
            content = content.replace('<!-- ROW_COUNT -->', '')
        
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(content.encode('utf-8'))
    
    def handle_api(self, parsed_path):
        """Handle API requests"""
        path = parsed_path.path
        
        if path == '/api/users':
            params = parse_qs(parsed_path.query)
            user_id = params.get('id', [None])[0]
            
            if user_id:
                result = db.execute_sql(f"SELECT * FROM users WHERE id = {user_id};")
            else:
                result = db.execute_sql("SELECT * FROM users ORDER BY id;")
            
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            response = json.dumps(result).encode('utf-8')
            self.wfile.write(response)
        else:
            self.send_error(404, "API endpoint not found")
    
    def log_message(self, format, *args):
        """Override to disable default logging"""
        pass


def main():
    """Start the HTTP server"""
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
    # Create static directory if it doesn't exist
    if not os.path.exists('static'):
        os.makedirs('static')
    
    # Copy style.css if it doesn't exist
    if not os.path.exists('static/style.css'):
        with open('static/style.css', 'w') as f:
            f.write('''
/* Simple styles for RDBMS web interface */
body {
    font-family: Arial, sans-serif;
    margin: 0;
    padding: 20px;
    background: #f5f5f5;
}

.container {
    max-width: 1200px;
    margin: 0 auto;
    background: white;
    padding: 20px;
    border-radius: 5px;
    box-shadow: 0 2px 5px rgba(0,0,0,0.1);
}

.navbar {
    background: #333;
    color: white;
    padding: 10px;
    margin-bottom: 20px;
    border-radius: 5px;
}

.nav-links a {
    color: white;
    text-decoration: none;
    margin-right: 15px;
}

.btn {
    display: inline-block;
    background: #007bff;
    color: white;
    padding: 8px 16px;
    text-decoration: none;
    border-radius: 4px;
    border: none;
    cursor: pointer;
}

.btn:hover {
    background: #0056b3;
}

.table-container {
    overflow-x: auto;
    margin: 20px 0;
}

table {
    width: 100%;
    border-collapse: collapse;
    margin: 20px 0;
}

th, td {
    padding: 10px;
    border: 1px solid #ddd;
    text-align: left;
}

th {
    background: #f8f9fa;
    font-weight: bold;
}

tr:hover {
    background: #f5f5f5;
}

.code-block {
    background: #f8f9fa;
    padding: 15px;
    border-radius: 4px;
    margin: 15px 0;
    overflow-x: auto;
}

pre {
    margin: 0;
    font-family: 'Courier New', monospace;
}

textarea {
    width: 100%;
    padding: 10px;
    border: 1px solid #ddd;
    border-radius: 4px;
    font-family: 'Courier New', monospace;
    min-height: 150px;
}

.result-container {
    margin-top: 20px;
    padding: 15px;
    background: #f8f9fa;
    border-radius: 4px;
    min-height: 100px;
}

.loading {
    color: #666;
    text-align: center;
    padding: 20px;
}

.success {
    background: #d4edda;
    color: #155724;
    padding: 10px;
    border-radius: 4px;
    margin: 10px 0;
}

.error {
    background: #f8d7da;
    color: #721c24;
    padding: 10px;
    border-radius: 4px;
    margin: 10px 0;
}
''')
    
    port = 8080
    for alt_port in [8080, 8000, 3000, 5001]:
        try:
            handler = RDBMSHandler
            with socketserver.TCPServer(("", alt_port), handler) as httpd:
                print(f"Simple RDBMS Web Interface running at http://localhost:{alt_port}")
                print("Press Ctrl+C to stop")
                httpd.serve_forever()
            break
        except OSError as e:
            if "access" in str(e) or "permission" in str(e):
                print(f"Port {alt_port} is blocked, trying port {alt_port + 1}...")
                continue
            else:
                raise


if __name__ == '__main__':
    main()