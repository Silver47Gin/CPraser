"""
词法分析器 (Lexer)
将C源代码转换为token流
"""

import re
from enum import Enum, auto
from typing import List, Optional, Iterator
from dataclasses import dataclass


class TokenType(Enum):
    # 字面量
    INTEGER = auto()
    FLOAT = auto()
    STRING = auto()
    CHAR = auto()
    
    # 标识符
    IDENTIFIER = auto()
    
    # 关键字
    INT = auto()
    FLOAT_KW = auto()
    CHAR_KW = auto()
    VOID = auto()
    IF = auto()
    ELSE = auto()
    WHILE = auto()
    FOR = auto()
    RETURN = auto()
    BREAK = auto()
    CONTINUE = auto()
    
    # 运算符
    PLUS = auto()           # +
    MINUS = auto()          # -
    MULTIPLY = auto()       # *
    DIVIDE = auto()         # /
    MODULO = auto()         # %
    
    # 赋值运算符
    ASSIGN = auto()         # =
    PLUS_ASSIGN = auto()    # +=
    MINUS_ASSIGN = auto()   # -=
    MULT_ASSIGN = auto()    # *=
    DIV_ASSIGN = auto()     # /=
    
    # 比较运算符
    EQUAL = auto()          # ==
    NOT_EQUAL = auto()      # !=
    LESS = auto()           # <
    LESS_EQUAL = auto()     # <=
    GREATER = auto()        # >
    GREATER_EQUAL = auto()  # >=
    
    # 逻辑运算符
    LOGICAL_AND = auto()    # &&
    LOGICAL_OR = auto()     # ||
    LOGICAL_NOT = auto()    # !
    
    # 位运算符
    BITWISE_AND = auto()    # &
    BITWISE_OR = auto()     # |
    BITWISE_XOR = auto()    # ^
    BITWISE_NOT = auto()    # ~
    LEFT_SHIFT = auto()     # <<
    RIGHT_SHIFT = auto()    # >>
    
    # 分隔符
    SEMICOLON = auto()      # ;
    COMMA = auto()          # ,
    DOT = auto()            # .
    ARROW = auto()          # ->
    
    # 括号
    LPAREN = auto()         # (
    RPAREN = auto()         # )
    LBRACE = auto()         # {
    RBRACE = auto()         # }
    LBRACKET = auto()       # [
    RBRACKET = auto()       # ]
    
    # 指针和地址
    POINTER = auto()        # * (在声明中)
    ADDRESS = auto()        # & (取地址)
    
    # 增减运算符
    INCREMENT = auto()      # ++
    DECREMENT = auto()      # --
    
    # 特殊
    NEWLINE = auto()
    EOF = auto()
    COMMENT = auto()


@dataclass
class Token:
    type: TokenType
    value: str
    line: int
    column: int


class LexerError(Exception):
    def __init__(self, message: str, line: int, column: int):
        super().__init__(f"Lexer error at line {line}, column {column}: {message}")
        self.line = line
        self.column = column


class Lexer:
    def __init__(self, source_code: str):
        self.source = source_code
        self.position = 0
        self.line = 1
        self.column = 1
        
        # 关键字映射
        self.keywords = {
            'int': TokenType.INT,
            'float': TokenType.FLOAT_KW,
            'char': TokenType.CHAR_KW,
            'void': TokenType.VOID,
            'if': TokenType.IF,
            'else': TokenType.ELSE,
            'while': TokenType.WHILE,
            'for': TokenType.FOR,
            'return': TokenType.RETURN,
            'break': TokenType.BREAK,
            'continue': TokenType.CONTINUE,
        }
        
        # 运算符模式（按长度排序，长的在前）
        self.operators = [
            ('&&', TokenType.LOGICAL_AND),
            ('||', TokenType.LOGICAL_OR),
            ('==', TokenType.EQUAL),
            ('!=', TokenType.NOT_EQUAL),
            ('<=', TokenType.LESS_EQUAL),
            ('>=', TokenType.GREATER_EQUAL),
            ('<<', TokenType.LEFT_SHIFT),
            ('>>', TokenType.RIGHT_SHIFT),
            ('++', TokenType.INCREMENT),
            ('--', TokenType.DECREMENT),
            ('->', TokenType.ARROW),
            ('+=', TokenType.PLUS_ASSIGN),
            ('-=', TokenType.MINUS_ASSIGN),
            ('*=', TokenType.MULT_ASSIGN),
            ('/=', TokenType.DIV_ASSIGN),
            ('+', TokenType.PLUS),
            ('-', TokenType.MINUS),
            ('*', TokenType.MULTIPLY),
            ('/', TokenType.DIVIDE),
            ('%', TokenType.MODULO),
            ('=', TokenType.ASSIGN),
            ('<', TokenType.LESS),
            ('>', TokenType.GREATER),
            ('!', TokenType.LOGICAL_NOT),
            ('&', TokenType.BITWISE_AND),
            ('|', TokenType.BITWISE_OR),
            ('^', TokenType.BITWISE_XOR),
            ('~', TokenType.BITWISE_NOT),
        ]
        
        # 分隔符
        self.delimiters = {
            ';': TokenType.SEMICOLON,
            ',': TokenType.COMMA,
            '.': TokenType.DOT,
            '(': TokenType.LPAREN,
            ')': TokenType.RPAREN,
            '{': TokenType.LBRACE,
            '}': TokenType.RBRACE,
            '[': TokenType.LBRACKET,
            ']': TokenType.RBRACKET,
        }
    
    def current_char(self) -> Optional[str]:
        """获取当前字符"""
        if self.position >= len(self.source):
            return None
        return self.source[self.position]
    
    def peek_char(self, offset: int = 1) -> Optional[str]:
        """预览后续字符"""
        pos = self.position + offset
        if pos >= len(self.source):
            return None
        return self.source[pos]
    
    def advance(self) -> None:
        """向前移动一个字符"""
        if self.position < len(self.source):
            if self.source[self.position] == '\n':
                self.line += 1
                self.column = 1
            else:
                self.column += 1
            self.position += 1
    
    def skip_whitespace(self) -> None:
        """跳过空白字符"""
        while self.current_char() and self.current_char() in ' \t\r':
            self.advance()
    
    def skip_comment(self) -> None:
        """跳过注释"""
        char = self.current_char()
        if char == '/' and self.peek_char() == '/':
            # 单行注释
            while self.current_char() and self.current_char() != '\n':
                self.advance()
        elif char == '/' and self.peek_char() == '*':
            # 多行注释
            self.advance()  # 跳过 /
            self.advance()  # 跳过 *
            
            while self.current_char():
                if self.current_char() == '*' and self.peek_char() == '/':
                    self.advance()  # 跳过 *
                    self.advance()  # 跳过 /
                    break
                self.advance()
    
    def read_string(self) -> str:
        """读取字符串字面量"""
        quote_char = self.current_char()  # " 或 '
        self.advance()  # 跳过开始引号
        
        value = ''
        while self.current_char() and self.current_char() != quote_char:
            char = self.current_char()
            if char == '\\':
                # 处理转义字符
                self.advance()
                escape_char = self.current_char()
                if escape_char in 'nrtb\\\'\"':
                    escape_map = {
                        'n': '\n', 'r': '\r', 't': '\t',
                        'b': '\b', '\\': '\\', '\'': '\'', '\"': '\"'
                    }
                    value += escape_map[escape_char]
                else:
                    value += escape_char
            else:
                value += char
            self.advance()
        
        if not self.current_char():
            raise LexerError("Unterminated string literal", self.line, self.column)
        
        self.advance()  # 跳过结束引号
        return value
    
    def read_number(self) -> Token:
        """读取数字字面量"""
        start_line = self.line
        start_column = self.column
        
        value = ''
        is_float = False
        
        # 读取整数部分
        while self.current_char() and self.current_char().isdigit():
            value += self.current_char()
            self.advance()
        
        # 检查小数点
        if self.current_char() == '.' and self.peek_char() and self.peek_char().isdigit():
            is_float = True
            value += self.current_char()
            self.advance()
            
            # 读取小数部分
            while self.current_char() and self.current_char().isdigit():
                value += self.current_char()
                self.advance()
        
        # 检查科学计数法
        if self.current_char() and self.current_char().lower() == 'e':
            is_float = True
            value += self.current_char()
            self.advance()
            
            if self.current_char() and self.current_char() in '+-':
                value += self.current_char()
                self.advance()
            
            while self.current_char() and self.current_char().isdigit():
                value += self.current_char()
                self.advance()
        
        token_type = TokenType.FLOAT if is_float else TokenType.INTEGER
        return Token(token_type, value, start_line, start_column)
    
    def read_identifier(self) -> Token:
        """读取标识符或关键字"""
        start_line = self.line
        start_column = self.column
        
        value = ''
        while (self.current_char() and 
               (self.current_char().isalnum() or self.current_char() == '_')):
            value += self.current_char()
            self.advance()
        
        # 检查是否为关键字
        token_type = self.keywords.get(value, TokenType.IDENTIFIER)
        return Token(token_type, value, start_line, start_column)
    
    def read_operator(self) -> Optional[Token]:
        """读取运算符"""
        start_line = self.line
        start_column = self.column
        
        # 按长度排序，优先匹配长的运算符
        for op_str, token_type in self.operators:
            if self.source[self.position:].startswith(op_str):
                for _ in range(len(op_str)):
                    self.advance()
                return Token(token_type, op_str, start_line, start_column)
        
        return None
    
    def next_token(self) -> Token:
        """获取下一个token"""
        while self.current_char():
            start_line = self.line
            start_column = self.column
            
            # 跳过空白字符
            if self.current_char() in ' \t\r':
                self.skip_whitespace()
                continue
            
            # 处理换行
            if self.current_char() == '\n':
                self.advance()
                return Token(TokenType.NEWLINE, '\n', start_line, start_column)
            
            # 处理注释
            if (self.current_char() == '/' and 
                self.peek_char() in ['/', '*']):
                self.skip_comment()
                continue
            
            # 处理字符串字面量
            if self.current_char() == '"':
                value = self.read_string()
                return Token(TokenType.STRING, value, start_line, start_column)
            
            # 处理字符字面量
            if self.current_char() == "'":
                value = self.read_string()
                return Token(TokenType.CHAR, value, start_line, start_column)
            
            # 处理数字
            if self.current_char().isdigit():
                return self.read_number()
            
            # 处理标识符和关键字
            if self.current_char().isalpha() or self.current_char() == '_':
                return self.read_identifier()
            
            # 处理分隔符
            if self.current_char() in self.delimiters:
                char = self.current_char()
                self.advance()
                return Token(self.delimiters[char], char, start_line, start_column)
            
            # 处理运算符
            operator_token = self.read_operator()
            if operator_token:
                return operator_token
            
            # 未知字符
            raise LexerError(f"Unknown character: '{self.current_char()}'", 
                           self.line, self.column)
        
        # 文件结束
        return Token(TokenType.EOF, '', self.line, self.column)
    
    def tokenize(self) -> List[Token]:
        """将整个源代码标记化"""
        tokens = []
        while True:
            token = self.next_token()
            if token.type != TokenType.NEWLINE:  # 跳过换行符
                tokens.append(token)
            if token.type == TokenType.EOF:
                break
        return tokens


def main():
    """测试词法分析器"""
    source_code = '''
    int main() {
        int x = 42;
        float y = 3.14;
        char c = 'a';
        
        if (x > 0) {
            printf("Hello, World!");
        }
        
        return 0;
    }
    '''
    
    lexer = Lexer(source_code)
    tokens = lexer.tokenize()
    
    for token in tokens:
        print(f"{token.type.name:15} {token.value:10} Line: {token.line}, Col: {token.column}")


if __name__ == "__main__":
    main()
