"""
SQL Parser - Parses tokens into AST
"""

from typing import List, Dict, Any, Optional, Union
from dataclasses import dataclass
from .lexer import Token, TokenType, SQLLexer
from .datatypes import DataType


@dataclass
class ColumnDefinition:
    name: str
    data_type: DataType
    nullable: bool = True
    default: Any = None
    is_primary: bool = False
    is_unique: bool = False


@dataclass
class CreateTableStmt:
    table_name: str
    columns: List[ColumnDefinition]
    primary_key: Optional[List[str]] = None


@dataclass
class SelectStmt:
    columns: List[str]  # '*' for all columns
    table: str
    joins: List['JoinClause'] = None
    where: Optional['Expression'] = None
    order_by: Optional[List['OrderByClause']] = None
    limit: Optional[int] = None


@dataclass
class InsertStmt:
    table_name: str
    columns: List[str]
    values: List[List[Any]]


@dataclass
class UpdateStmt:
    table_name: str
    set_clauses: Dict[str, Any]
    where: Optional['Expression'] = None


@dataclass
class DeleteStmt:
    table_name: str
    where: Optional['Expression'] = None


@dataclass
class DropTableStmt:
    table_name: str


@dataclass
class JoinClause:
    table: str
    join_type: str  # 'INNER', 'LEFT', 'RIGHT'
    condition: 'Expression'


@dataclass
class OrderByClause:
    column: str
    direction: str  # 'ASC' or 'DESC'


@dataclass
class BinaryExpression:
    left: Any
    operator: str
    right: Any


@dataclass
class Literal:
    value: Any


Expression = Union[BinaryExpression, Literal, str]


class SQLParser:
    """Parser for SQL-like language"""
    
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0
        self.current_token = self.tokens[0] if tokens else None
    
    def error(self, message: str, token: Token = None):
        token = token or self.current_token
        raise SyntaxError(f"Parser error at line {token.line}, column {token.column}: {message}")
    
    def eat(self, token_type: TokenType):
        """Consume current token if it matches expected type"""
        if self.current_token.type == token_type:
            self.pos += 1
            if self.pos < len(self.tokens):
                self.current_token = self.tokens[self.pos]
            else:
                self.current_token = Token(TokenType.EOF, '', self.current_token.line, self.current_token.column)
        else:
            self.error(f"Expected {token_type.value}, got {self.current_token.type.value}")
    
    def parse(self):
        """Parse SQL statement"""
        if self.current_token.type == TokenType.CREATE:
            return self.parse_create_table()
        elif self.current_token.type == TokenType.SELECT:
            return self.parse_select()
        elif self.current_token.type == TokenType.INSERT:
            return self.parse_insert()
        elif self.current_token.type == TokenType.UPDATE:
            return self.parse_update()
        elif self.current_token.type == TokenType.DELETE:
            return self.parse_delete()
        elif self.current_token.type == TokenType.DROP:
            return self.parse_drop_table()
        else:
            self.error(f"Unexpected token: {self.current_token.type.value}")
    
    def parse_create_table(self) -> CreateTableStmt:
        """Parse CREATE TABLE statement"""
        self.eat(TokenType.CREATE)
        self.eat(TokenType.TABLE)
        
        table_name = self.current_token.value
        self.eat(TokenType.IDENTIFIER)
        self.eat(TokenType.LPAREN)
        
        columns = []
        primary_key = None
        
        while self.current_token.type != TokenType.RPAREN:
            col_def = self.parse_column_definition()
            columns.append(col_def)
            
            if self.current_token.type == TokenType.COMMA:
                self.eat(TokenType.COMMA)
        
        self.eat(TokenType.RPAREN)
        
        # Check for PRIMARY KEY clause
        if self.current_token.type == TokenType.PRIMARY:
            self.eat(TokenType.PRIMARY)
            self.eat(TokenType.KEY)
            self.eat(TokenType.LPAREN)
            
            primary_key = []
            while self.current_token.type != TokenType.RPAREN:
                primary_key.append(self.current_token.value)
                self.eat(TokenType.IDENTIFIER)
                if self.current_token.type == TokenType.COMMA:
                    self.eat(TokenType.COMMA)
            
            self.eat(TokenType.RPAREN)
        
        # Optional semicolon
        if self.current_token.type == TokenType.SEMICOLON:
            self.eat(TokenType.SEMICOLON)
        
        return CreateTableStmt(table_name, columns, primary_key)
    
    def parse_column_definition(self) -> ColumnDefinition:
        """Parse a single column definition"""
        col_name = self.current_token.value
        self.eat(TokenType.IDENTIFIER)
        
        # Parse data type
        if self.current_token.type not in (TokenType.INT, TokenType.INTEGER, TokenType.FLOAT,
                                          TokenType.STRING, TokenType.TEXT, TokenType.BOOLEAN,
                                          TokenType.DATETIME):
            self.error(f"Expected data type, got {self.current_token.value}")
        
        type_token = self.current_token
        self.eat(self.current_token.type)
        
        # Map token to DataType
        type_map = {
            TokenType.INT: DataType.INTEGER,
            TokenType.INTEGER: DataType.INTEGER,
            TokenType.FLOAT: DataType.FLOAT,
            TokenType.STRING: DataType.STRING,
            TokenType.TEXT: DataType.TEXT,
            TokenType.BOOLEAN: DataType.BOOLEAN,
            TokenType.DATETIME: DataType.DATETIME,
        }
        
        data_type = type_map[type_token.type]
        
        # Parse constraints
        nullable = True
        is_primary = False
        is_unique = False
        default = None
        
        while self.current_token.type in (TokenType.NOT, TokenType.NULL, TokenType.PRIMARY,
                                         TokenType.KEY, TokenType.UNIQUE, TokenType.DEFAULT):
            if self.current_token.type == TokenType.NOT:
                self.eat(TokenType.NOT)
                self.eat(TokenType.NULL)
                nullable = False
            elif self.current_token.type == TokenType.NULL:
                self.eat(TokenType.NULL)
                nullable = True
            elif self.current_token.type == TokenType.PRIMARY:
                self.eat(TokenType.PRIMARY)
                self.eat(TokenType.KEY)
                is_primary = True
            elif self.current_token.type == TokenType.UNIQUE:
                self.eat(TokenType.UNIQUE)
                is_unique = True
            elif self.current_token.type == TokenType.DEFAULT:
                self.eat(TokenType.DEFAULT)
                default = self.parse_literal().value
        
        return ColumnDefinition(col_name, data_type, nullable, default, is_primary, is_unique)
    
    def parse_select(self) -> SelectStmt:
        """Parse SELECT statement"""
        self.eat(TokenType.SELECT)
        
        # Parse columns
        columns = []
        if self.current_token.type == TokenType.STAR:
            columns.append('*')
            self.eat(TokenType.STAR)
        else:
            while True:
                columns.append(self.current_token.value)
                self.eat(TokenType.IDENTIFIER)
                if self.current_token.type != TokenType.COMMA:
                    break
                self.eat(TokenType.COMMA)
        
        # FROM clause
        self.eat(TokenType.FROM)
        table = self.current_token.value
        self.eat(TokenType.IDENTIFIER)
        
        # Parse JOINs
        joins = []
        while self.current_token.type in (TokenType.INNER, TokenType.LEFT, TokenType.RIGHT, TokenType.JOIN):
            join_type = 'INNER'
            if self.current_token.type in (TokenType.INNER, TokenType.LEFT, TokenType.RIGHT):
                join_type = self.current_token.value.upper()
                self.eat(self.current_token.type)
                if self.current_token.type == TokenType.JOIN:
                    self.eat(TokenType.JOIN)
            else:
                self.eat(TokenType.JOIN)
            
            join_table = self.current_token.value
            self.eat(TokenType.IDENTIFIER)
            
            self.eat(TokenType.ON)
            condition = self.parse_expression()
            
            joins.append(JoinClause(join_table, join_type, condition))
        
        # WHERE clause
        where = None
        if self.current_token.type == TokenType.WHERE:
            self.eat(TokenType.WHERE)
            where = self.parse_expression()
        
        # ORDER BY clause
        order_by = None
        if self.current_token.type == TokenType.ORDER:
            self.eat(TokenType.ORDER)
            self.eat(TokenType.BY)
            
            order_by = []
            while True:
                column = self.current_token.value
                self.eat(TokenType.IDENTIFIER)
                
                direction = 'ASC'
                if self.current_token.type in (TokenType.ASC, TokenType.DESC):
                    direction = self.current_token.value.upper()
                    self.eat(self.current_token.type)
                
                order_by.append(OrderByClause(column, direction))
                
                if self.current_token.type != TokenType.COMMA:
                    break
                self.eat(TokenType.COMMA)
        
        # LIMIT clause
        limit = None
        if self.current_token.type == TokenType.LIMIT:
            self.eat(TokenType.LIMIT)
            limit = int(self.current_token.value)
            self.eat(TokenType.NUMBER)
        
        # Optional semicolon
        if self.current_token.type == TokenType.SEMICOLON:
            self.eat(TokenType.SEMICOLON)
        
        return SelectStmt(columns, table, joins, where, order_by, limit)
    
    def parse_insert(self) -> InsertStmt:
        """Parse INSERT statement"""
        self.eat(TokenType.INSERT)
        self.eat(TokenType.INTO)
        
        table_name = self.current_token.value
        self.eat(TokenType.IDENTIFIER)
        
        # Parse column list (optional)
        columns = []
        if self.current_token.type == TokenType.LPAREN:
            self.eat(TokenType.LPAREN)
            while self.current_token.type != TokenType.RPAREN:
                columns.append(self.current_token.value)
                self.eat(TokenType.IDENTIFIER)
                if self.current_token.type == TokenType.COMMA:
                    self.eat(TokenType.COMMA)
            self.eat(TokenType.RPAREN)
        
        self.eat(TokenType.VALUES)
        
        # Parse values
        values = []
        self.eat(TokenType.LPAREN)
        
        row_values = []
        while self.current_token.type != TokenType.RPAREN:
            value = self.parse_literal().value
            row_values.append(value)
            if self.current_token.type == TokenType.COMMA:
                self.eat(TokenType.COMMA)
        
        self.eat(TokenType.RPAREN)
        values.append(row_values)
        
        # Additional rows (comma separated)
        while self.current_token.type == TokenType.COMMA:
            self.eat(TokenType.COMMA)
            self.eat(TokenType.LPAREN)
            
            row_values = []
            while self.current_token.type != TokenType.RPAREN:
                value = self.parse_literal().value
                row_values.append(value)
                if self.current_token.type == TokenType.COMMA:
                    self.eat(TokenType.COMMA)
            
            self.eat(TokenType.RPAREN)
            values.append(row_values)
        
        # Optional semicolon
        if self.current_token.type == TokenType.SEMICOLON:
            self.eat(TokenType.SEMICOLON)
        
        return InsertStmt(table_name, columns, values)
    
    def parse_update(self) -> UpdateStmt:
        """Parse UPDATE statement"""
        self.eat(TokenType.UPDATE)
        
        table_name = self.current_token.value
        self.eat(TokenType.IDENTIFIER)
        
        self.eat(TokenType.SET)
        
        set_clauses = {}
        while True:
            column = self.current_token.value
            self.eat(TokenType.IDENTIFIER)
            
            self.eat(TokenType.EQ)
            
            value = self.parse_literal().value
            set_clauses[column] = value
            
            if self.current_token.type != TokenType.COMMA:
                break
            self.eat(TokenType.COMMA)
        
        # WHERE clause
        where = None
        if self.current_token.type == TokenType.WHERE:
            self.eat(TokenType.WHERE)
            where = self.parse_expression()
        
        # Optional semicolon
        if self.current_token.type == TokenType.SEMICOLON:
            self.eat(TokenType.SEMICOLON)
        
        return UpdateStmt(table_name, set_clauses, where)
    
    def parse_delete(self) -> DeleteStmt:
        """Parse DELETE statement"""
        self.eat(TokenType.DELETE)
        self.eat(TokenType.FROM)
        
        table_name = self.current_token.value
        self.eat(TokenType.IDENTIFIER)
        
        # WHERE clause
        where = None
        if self.current_token.type == TokenType.WHERE:
            self.eat(TokenType.WHERE)
            where = self.parse_expression()
        
        # Optional semicolon
        if self.current_token.type == TokenType.SEMICOLON:
            self.eat(TokenType.SEMICOLON)
        
        return DeleteStmt(table_name, where)
    
    def parse_drop_table(self) -> DropTableStmt:
        """Parse DROP TABLE statement"""
        self.eat(TokenType.DROP)
        self.eat(TokenType.TABLE)
        
        table_name = self.current_token.value
        self.eat(TokenType.IDENTIFIER)
        
        # Optional semicolon
        if self.current_token.type == TokenType.SEMICOLON:
            self.eat(TokenType.SEMICOLON)
        
        return DropTableStmt(table_name)
    
    def parse_expression(self) -> Expression:
        """Parse a WHERE expression"""
        return self.parse_and_expression()
    
    def parse_and_expression(self) -> Expression:
        """Parse AND expressions"""
        node = self.parse_or_expression()
        
        while self.current_token.type == TokenType.AND:
            operator = self.current_token.value
            self.eat(TokenType.AND)
            right = self.parse_or_expression()
            node = BinaryExpression(node, operator, right)
        
        return node
    
    def parse_or_expression(self) -> Expression:
        """Parse OR expressions"""
        node = self.parse_comparison()
        
        while self.current_token.type == TokenType.OR:
            operator = self.current_token.value
            self.eat(TokenType.OR)
            right = self.parse_comparison()
            node = BinaryExpression(node, operator, right)
        
        return node
    
    def parse_comparison(self) -> Expression:
        """Parse comparison expressions"""
        node = self.parse_term()
        
        while self.current_token.type in (TokenType.EQ, TokenType.NEQ, TokenType.LT,
                                         TokenType.GT, TokenType.LTE, TokenType.GTE):
            operator = self.current_token.value
            self.eat(self.current_token.type)
            right = self.parse_term()
            node = BinaryExpression(node, operator, right)
        
        return node
    
    def parse_term(self) -> Expression:
        """Parse addition/subtraction"""
        node = self.parse_factor()
        
        while self.current_token.type in (TokenType.PLUS, TokenType.MINUS):
            operator = self.current_token.value
            self.eat(self.current_token.type)
            right = self.parse_factor()
            node = BinaryExpression(node, operator, right)
        
        return node
    
    def parse_factor(self) -> Expression:
        """Parse multiplication/division"""
        node = self.parse_atom()
        
        while self.current_token.type in (TokenType.MULT, TokenType.DIV):
            operator = self.current_token.value
            self.eat(self.current_token.type)
            right = self.parse_atom()
            node = BinaryExpression(node, operator, right)
        
        return node
    
    def parse_atom(self) -> Expression:
        """Parse atomic expressions (literals, identifiers, parentheses)"""
        token = self.current_token
        
        if token.type == TokenType.NUMBER:
            self.eat(TokenType.NUMBER)
            # Try to parse as float first, then int
            try:
                value = float(token.value)
                if value.is_integer():
                    value = int(value)
            except ValueError:
                value = token.value
            return Literal(value)
        
        elif token.type == TokenType.STRING_LIT:
            self.eat(TokenType.STRING_LIT)
            return Literal(token.value)
        
        elif token.type == TokenType.BOOLEAN_LIT:
            self.eat(TokenType.BOOLEAN_LIT)
            return Literal(token.value == 'true')
        
        elif token.type == TokenType.IDENTIFIER:
            self.eat(TokenType.IDENTIFIER)
            return token.value
        
        elif token.type == TokenType.LPAREN:
            self.eat(TokenType.LPAREN)
            node = self.parse_expression()
            self.eat(TokenType.RPAREN)
            return node
        
        else:
            self.error(f"Unexpected token in expression: {token.type.value}")
    
    def parse_literal(self) -> Literal:
        """Parse a literal value"""
        token = self.current_token
        
        if token.type == TokenType.NUMBER:
            self.eat(TokenType.NUMBER)
            try:
                value = float(token.value)
                if value.is_integer():
                    value = int(value)
            except ValueError:
                value = token.value
            return Literal(value)
        
        elif token.type == TokenType.STRING_LIT:
            self.eat(TokenType.STRING_LIT)
            return Literal(token.value)
        
        elif token.type == TokenType.BOOLEAN_LIT:
            self.eat(TokenType.BOOLEAN_LIT)
            return Literal(token.value == 'true')
        
        elif token.type == TokenType.NULL:
            self.eat(TokenType.NULL)
            return Literal(None)
        
        else:
            self.error(f"Expected literal, got {token.type.value}")