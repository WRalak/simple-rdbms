"""
SQL Lexer - Tokenizes SQL statements
"""

import re
from enum import Enum
from typing import List, Tuple, Optional


class TokenType(Enum):
    # Keywords
    SELECT = "SELECT"
    FROM = "FROM"
    WHERE = "WHERE"
    INSERT = "INSERT"
    INTO = "INTO"
    VALUES = "VALUES"
    UPDATE = "UPDATE"
    DELETE = "DELETE"
    CREATE = "CREATE"
    TABLE = "TABLE"
    DROP = "DROP"
    PRIMARY = "PRIMARY"
    KEY = "KEY"
    UNIQUE = "UNIQUE"
    NOT = "NOT"
    NULL = "NULL"
    AND = "AND"
    OR = "OR"
    JOIN = "JOIN"
    ON = "ON"
    INNER = "INNER"
    LEFT = "LEFT"
    RIGHT = "RIGHT"
    SET = "SET"
    ORDER = "ORDER"
    BY = "BY"
    ASC = "ASC"
    DESC = "DESC"
    LIMIT = "LIMIT"
    DEFAULT = "DEFAULT"
    
    # Data types
    INT = "INT"
    INTEGER = "INTEGER"
    FLOAT = "FLOAT"
    STRING = "STRING"
    BOOLEAN = "BOOLEAN"
    DATETIME = "DATETIME"
    TEXT = "TEXT"
    
    # Operators
    EQ = "EQ"
    NEQ = "NEQ"
    LT = "LT"
    GT = "GT"
    LTE = "LTE"
    GTE = "GTE"
    PLUS = "PLUS"
    MINUS = "MINUS"
    MULT = "MULT"
    DIV = "DIV"
    
    # Symbols
    COMMA = "COMMA"
    SEMICOLON = "SEMICOLON"
    LPAREN = "LPAREN"
    RPAREN = "RPAREN"
    STAR = "STAR"
    
    # Literals
    IDENTIFIER = "IDENTIFIER"
    NUMBER = "NUMBER"
    STRING_LIT = "STRING_LIT"
    BOOLEAN_LIT = "BOOLEAN_LIT"
    
    # Misc
    EOF = "EOF"


class Token:
    def __init__(self, type: TokenType, value: str, line: int, column: int):
        self.type = type
        self.value = value
        self.line = line
        self.column = column
    
    def __repr__(self):
        return f"Token({self.type.value}, '{self.value}', line={self.line}, col={self.column})"


class SQLLexer:
    """Lexer for SQL-like language"""
    
    KEYWORDS = {
        'SELECT': TokenType.SELECT,
        'FROM': TokenType.FROM,
        'WHERE': TokenType.WHERE,
        'INSERT': TokenType.INSERT,
        'INTO': TokenType.INTO,
        'VALUES': TokenType.VALUES,
        'UPDATE': TokenType.UPDATE,
        'DELETE': TokenType.DELETE,
        'CREATE': TokenType.CREATE,
        'TABLE': TokenType.TABLE,
        'DROP': TokenType.DROP,
        'PRIMARY': TokenType.PRIMARY,
        'KEY': TokenType.KEY,
        'UNIQUE': TokenType.UNIQUE,
        'NOT': TokenType.NOT,
        'NULL': TokenType.NULL,
        'AND': TokenType.AND,
        'OR': TokenType.OR,
        'JOIN': TokenType.JOIN,
        'ON': TokenType.ON,
        'INNER': TokenType.INNER,
        'LEFT': TokenType.LEFT,
        'RIGHT': TokenType.RIGHT,
        'SET': TokenType.SET,
        'ORDER': TokenType.ORDER,
        'BY': TokenType.BY,
        'ASC': TokenType.ASC,
        'DESC': TokenType.DESC,
        'LIMIT': TokenType.LIMIT,
        'DEFAULT': TokenType.DEFAULT,
        'INT': TokenType.INT,
        'INTEGER': TokenType.INTEGER,
        'FLOAT': TokenType.FLOAT,
        'STRING': TokenType.STRING,
        'BOOLEAN': TokenType.BOOLEAN,
        'DATETIME': TokenType.DATETIME,
        'TEXT': TokenType.TEXT,
    }
    
    def __init__(self, text: str):
        self.text = text
        self.pos = 0
        self.line = 1
        self.column = 1
        self.current_char = self.text[0] if text else None
    
    def error(self, message: str):
        raise SyntaxError(f"Lexer error at line {self.line}, column {self.column}: {message}")
    
    def advance(self):
        """Advance to next character"""
        if self.current_char == '\n':
            self.line += 1
            self.column = 0
        
        self.pos += 1
        self.column += 1
        
        if self.pos >= len(self.text):
            self.current_char = None
        else:
            self.current_char = self.text[self.pos]
    
    def peek(self):
        """Look at next character without advancing"""
        pos = self.pos + 1
        if pos >= len(self.text):
            return None
        return self.text[pos]
    
    def skip_whitespace(self):
        """Skip whitespace characters"""
        while self.current_char is not None and self.current_char.isspace():
            self.advance()
    
    def skip_comment(self):
        """Skip SQL comments (-- style)"""
        if self.current_char == '-' and self.peek() == '-':
            while self.current_char is not None and self.current_char != '\n':
                self.advance()
            self.advance()  # Skip the newline
    
    def number(self) -> Token:
        """Parse a number (integer or float)"""
        result = ''
        start_column = self.column
        
        while self.current_char is not None and (self.current_char.isdigit() or self.current_char == '.'):
            result += self.current_char
            self.advance()
        
        if '.' in result:
            return Token(TokenType.NUMBER, result, self.line, start_column)
        else:
            return Token(TokenType.NUMBER, result, self.line, start_column)
    
    def string(self) -> Token:
        """Parse a string literal"""
        result = ''
        start_column = self.column
        quote_char = self.current_char
        self.advance()  # Skip opening quote
        
        while self.current_char is not None and self.current_char != quote_char:
            if self.current_char == '\\' and self.peek() == quote_char:
                self.advance()  # Skip backslash
                result += quote_char
            else:
                result += self.current_char
            self.advance()
        
        if self.current_char != quote_char:
            self.error("Unterminated string literal")
        
        self.advance()  # Skip closing quote
        return Token(TokenType.STRING_LIT, result, self.line, start_column)
    
    def identifier(self) -> Token:
        """Parse an identifier or keyword"""
        result = ''
        start_column = self.column
        
        while self.current_char is not None and (self.current_char.isalnum() or self.current_char == '_'):
            result += self.current_char
            self.advance()
        
        # Check if it's a keyword
        token_type = self.KEYWORDS.get(result.upper())
        if token_type:
            return Token(token_type, result, self.line, start_column)
        elif result.upper() in ('TRUE', 'FALSE'):
            return Token(TokenType.BOOLEAN_LIT, result.lower(), self.line, start_column)
        else:
            return Token(TokenType.IDENTIFIER, result, self.line, start_column)
    
    def get_next_token(self) -> Token:
        """Get the next token from input"""
        while self.current_char is not None:
            # Skip whitespace
            if self.current_char.isspace():
                self.skip_whitespace()
                continue
            
            # Skip comments
            if self.current_char == '-' and self.peek() == '-':
                self.skip_comment()
                continue
            
            # Identifiers and keywords
            if self.current_char.isalpha() or self.current_char == '_':
                return self.identifier()
            
            # Numbers
            if self.current_char.isdigit():
                return self.number()
            
            # Strings
            if self.current_char in ('"', "'"):
                return self.string()
            
            # Operators and symbols
            start_column = self.column
            char = self.current_char
            
            if char == '=':
                self.advance()
                return Token(TokenType.EQ, '=', self.line, start_column)
            elif char == '<':
                self.advance()
                if self.current_char == '=':
                    self.advance()
                    return Token(TokenType.LTE, '<=', self.line, start_column)
                elif self.current_char == '>':
                    self.advance()
                    return Token(TokenType.NEQ, '<>', self.line, start_column)
                else:
                    return Token(TokenType.LT, '<', self.line, start_column)
            elif char == '>':
                self.advance()
                if self.current_char == '=':
                    self.advance()
                    return Token(TokenType.GTE, '>=', self.line, start_column)
                else:
                    return Token(TokenType.GT, '>', self.line, start_column)
            elif char == '!':
                self.advance()
                if self.current_char == '=':
                    self.advance()
                    return Token(TokenType.NEQ, '!=', self.line, start_column)
                else:
                    self.error(f"Unexpected character: {char}")
            elif char == '+':
                self.advance()
                return Token(TokenType.PLUS, '+', self.line, start_column)
            elif char == '-':
                self.advance()
                return Token(TokenType.MINUS, '-', self.line, start_column)
            elif char == '*':
                self.advance()
                return Token(TokenType.STAR, '*', self.line, start_column)
            elif char == '/':
                self.advance()
                return Token(TokenType.DIV, '/', self.line, start_column)
            elif char == ',':
                self.advance()
                return Token(TokenType.COMMA, ',', self.line, start_column)
            elif char == ';':
                self.advance()
                return Token(TokenType.SEMICOLON, ';', self.line, start_column)
            elif char == '(':
                self.advance()
                return Token(TokenType.LPAREN, '(', self.line, start_column)
            elif char == ')':
                self.advance()
                return Token(TokenType.RPAREN, ')', self.line, start_column)
            else:
                self.error(f"Unexpected character: {char}")
        
        return Token(TokenType.EOF, '', self.line, self.column)
    
    def tokenize(self) -> List[Token]:
        """Tokenize the entire input"""
        tokens = []
        while True:
            token = self.get_next_token()
            tokens.append(token)
            if token.type == TokenType.EOF:
                break
        return tokens