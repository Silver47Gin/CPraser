"""
语法分析器 (Parser)
使用递归下降分析法将token流转换为抽象语法树(AST)
"""

from typing import List, Optional, Union
from lexer import Token, TokenType, Lexer
from ast_nodes import *


class ParseError(Exception):
    def __init__(self, message: str, token: Token):
        super().__init__(f"Parse error at line {token.line}, column {token.column}: {message}")
        self.token = token


class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.current = 0
    
    def is_at_end(self) -> bool:
        """检查是否到达token流末尾"""
        return self.peek().type == TokenType.EOF
    
    def peek(self) -> Token:
        """查看当前token"""
        return self.tokens[self.current]
    
    def previous(self) -> Token:
        """获取前一个token"""
        return self.tokens[self.current - 1]
    
    def advance(self) -> Token:
        """消费当前token并返回"""
        if not self.is_at_end():
            self.current += 1
        return self.previous()
    
    def check(self, token_type: TokenType) -> bool:
        """检查当前token类型"""
        if self.is_at_end():
            return False
        return self.peek().type == token_type
    
    def match(self, *token_types: TokenType) -> bool:
        """检查当前token是否匹配任一给定类型"""
        for token_type in token_types:
            if self.check(token_type):
                self.advance()
                return True
        return False
    
    def consume(self, token_type: TokenType, message: str) -> Token:
        """消费指定类型的token，否则抛出错误"""
        if self.check(token_type):
            return self.advance()
        
        current_token = self.peek()
        raise ParseError(f"{message}. Got {current_token.type.name}", current_token)
    
    def synchronize(self):
        """错误恢复：同步到下一个语句"""
        self.advance()
        
        while not self.is_at_end():
            if self.previous().type == TokenType.SEMICOLON:
                return
            
            if self.peek().type in [TokenType.IF, TokenType.FOR, TokenType.WHILE,
                                  TokenType.RETURN, TokenType.INT, TokenType.FLOAT_KW,
                                  TokenType.CHAR_KW, TokenType.VOID]:
                return
            
            self.advance()
    
    def parse(self) -> Program:
        """解析程序"""
        declarations = []
        
        while not self.is_at_end():
            try:
                decl = self.declaration()
                if decl:
                    declarations.append(decl)
            except ParseError as error:
                print(f"Parse error: {error}")
                self.synchronize()
        
        return Program(declarations)
    
    def declaration(self) -> Optional[Declaration]:
        """解析声明"""
        try:
            # 检查类型说明符
            if self.check(TokenType.INT) or self.check(TokenType.FLOAT_KW) or \
               self.check(TokenType.CHAR_KW) or self.check(TokenType.VOID):
                return self.var_or_func_declaration()
            
            # 如果不是声明，尝试解析语句
            stmt = self.statement()
            if isinstance(stmt, Statement):
                # 将语句包装为表达式语句声明
                return None
            
        except ParseError:
            raise
        
        return None
    
    def var_or_func_declaration(self) -> Declaration:
        """解析变量或函数声明"""
        type_token = self.advance()
        type_name = type_token.value
        
        name_token = self.consume(TokenType.IDENTIFIER, "Expected identifier")
        name = name_token.value
        
        # 检查是否为函数声明
        if self.check(TokenType.LPAREN):
            return self.function_declaration(type_name, name, name_token.line, name_token.column)
        
        # 检查是否为数组声明
        if self.check(TokenType.LBRACKET):
            return self.array_declaration(type_name, name, name_token.line, name_token.column)
        
        # 变量声明
        initializer = None
        if self.match(TokenType.ASSIGN):
            initializer = self.expression()
        
        self.consume(TokenType.SEMICOLON, "Expected ';' after variable declaration")
        return VariableDeclaration(type_name, name, initializer, name_token.line, name_token.column)
    
    def function_declaration(self, return_type: str, name: str, line: int, column: int) -> FunctionDeclaration:
        """解析函数声明"""
        self.consume(TokenType.LPAREN, "Expected '(' after function name")
        
        parameters = []
        if not self.check(TokenType.RPAREN):
            parameters = self.parameter_list()
        
        self.consume(TokenType.RPAREN, "Expected ')' after parameters")
        
        # 函数体（可选，可能只是声明）
        body = None
        if self.check(TokenType.LBRACE):
            body = self.block_statement()
        else:
            self.consume(TokenType.SEMICOLON, "Expected ';' after function declaration")
        
        return FunctionDeclaration(return_type, name, parameters, body, line, column)
    
    def parameter_list(self) -> List[Parameter]:
        """解析参数列表"""
        parameters = []
        
        # 第一个参数
        type_token = self.consume_type()
        name_token = self.consume(TokenType.IDENTIFIER, "Expected parameter name")
        parameters.append(Parameter(type_token.value, name_token.value))
        
        # 其余参数
        while self.match(TokenType.COMMA):
            type_token = self.consume_type()
            name_token = self.consume(TokenType.IDENTIFIER, "Expected parameter name")
            parameters.append(Parameter(type_token.value, name_token.value))
        
        return parameters
    
    def consume_type(self) -> Token:
        """消费类型token"""
        if self.match(TokenType.INT, TokenType.FLOAT_KW, TokenType.CHAR_KW, TokenType.VOID):
            return self.previous()
        
        raise ParseError("Expected type specifier", self.peek())
    
    def array_declaration(self, type_name: str, name: str, line: int, column: int) -> ArrayDeclaration:
        """解析数组声明"""
        self.consume(TokenType.LBRACKET, "Expected '[' for array declaration")
        
        size = None
        if not self.check(TokenType.RBRACKET):
            size = self.expression()
        
        self.consume(TokenType.RBRACKET, "Expected ']' after array size")
        
        # 数组初始化（可选）
        initializer = []
        if self.match(TokenType.ASSIGN):
            self.consume(TokenType.LBRACE, "Expected '{' for array initializer")
            
            if not self.check(TokenType.RBRACE):
                initializer.append(self.expression())
                while self.match(TokenType.COMMA):
                    initializer.append(self.expression())
            
            self.consume(TokenType.RBRACE, "Expected '}' after array initializer")
        
        self.consume(TokenType.SEMICOLON, "Expected ';' after array declaration")
        return ArrayDeclaration(type_name, name, size, initializer, line, column)
    
    def statement(self) -> Statement:
        """解析语句"""
        if self.match(TokenType.IF):
            return self.if_statement()
        
        if self.match(TokenType.WHILE):
            return self.while_statement()
        
        if self.match(TokenType.FOR):
            return self.for_statement()
        
        if self.match(TokenType.RETURN):
            return self.return_statement()
        
        if self.match(TokenType.BREAK):
            line, col = self.previous().line, self.previous().column
            self.consume(TokenType.SEMICOLON, "Expected ';' after 'break'")
            return BreakStatement(line, col)
        
        if self.match(TokenType.CONTINUE):
            line, col = self.previous().line, self.previous().column
            self.consume(TokenType.SEMICOLON, "Expected ';' after 'continue'")
            return ContinueStatement(line, col)
        
        if self.check(TokenType.LBRACE):
            return self.block_statement()
        
        return self.expression_statement()
    
    def if_statement(self) -> IfStatement:
        """解析if语句"""
        line, col = self.previous().line, self.previous().column
        
        self.consume(TokenType.LPAREN, "Expected '(' after 'if'")
        condition = self.expression()
        self.consume(TokenType.RPAREN, "Expected ')' after if condition")
        
        then_stmt = self.statement()
        else_stmt = None
        
        if self.match(TokenType.ELSE):
            else_stmt = self.statement()
        
        return IfStatement(condition, then_stmt, else_stmt, line, col)
    
    def while_statement(self) -> WhileStatement:
        """解析while语句"""
        line, col = self.previous().line, self.previous().column
        
        self.consume(TokenType.LPAREN, "Expected '(' after 'while'")
        condition = self.expression()
        self.consume(TokenType.RPAREN, "Expected ')' after while condition")
        
        body = self.statement()
        return WhileStatement(condition, body, line, col)
    
    def for_statement(self) -> ForStatement:
        """解析for语句"""
        line, col = self.previous().line, self.previous().column
        
        self.consume(TokenType.LPAREN, "Expected '(' after 'for'")
        
        # for循环初始化
        init = None
        if self.match(TokenType.SEMICOLON):
            init = None
        elif self.match(TokenType.INT, TokenType.FLOAT_KW, TokenType.CHAR_KW):
            # 变量声明
            type_name = self.previous().value
            name_token = self.consume(TokenType.IDENTIFIER, "Expected variable name")
            initializer = None
            if self.match(TokenType.ASSIGN):
                initializer = self.expression()
            init = VariableDeclaration(type_name, name_token.value, initializer, 
                                     name_token.line, name_token.column)
            self.consume(TokenType.SEMICOLON, "Expected ';' after for loop initializer")
        else:
            init = self.expression_statement()
        
        # for循环条件
        condition = None
        if not self.check(TokenType.SEMICOLON):
            condition = self.expression()
        self.consume(TokenType.SEMICOLON, "Expected ';' after for loop condition")
        
        # for循环更新
        update = None
        if not self.check(TokenType.RPAREN):
            update = self.expression()
        self.consume(TokenType.RPAREN, "Expected ')' after for clauses")
        
        body = self.statement()
        return ForStatement(init, condition, update, body, line, col)
    
    def return_statement(self) -> ReturnStatement:
        """解析return语句"""
        line, col = self.previous().line, self.previous().column
        
        value = None
        if not self.check(TokenType.SEMICOLON):
            value = self.expression()
        
        self.consume(TokenType.SEMICOLON, "Expected ';' after return value")
        return ReturnStatement(value, line, col)
    
    def block_statement(self) -> Block:
        """解析代码块"""
        line, col = self.peek().line, self.peek().column
        self.consume(TokenType.LBRACE, "Expected '{'")
        
        statements = []
        while not self.check(TokenType.RBRACE) and not self.is_at_end():
            # 尝试解析声明
            if self.check(TokenType.INT) or self.check(TokenType.FLOAT_KW) or \
               self.check(TokenType.CHAR_KW) or self.check(TokenType.VOID):
                decl = self.declaration()
                if decl:
                    statements.append(decl)
            else:
                stmt = self.statement()
                statements.append(stmt)
        
        self.consume(TokenType.RBRACE, "Expected '}' after block")
        return Block(statements, line, col)
    
    def expression_statement(self) -> ExpressionStatement:
        """解析表达式语句"""
        line, col = self.peek().line, self.peek().column
        
        expr = None
        if not self.check(TokenType.SEMICOLON):
            expr = self.expression()
        
        self.consume(TokenType.SEMICOLON, "Expected ';' after expression")
        return ExpressionStatement(expr, line, col)
    
    def expression(self) -> Expression:
        """解析表达式"""
        return self.assignment()
    
    def assignment(self) -> Expression:
        """解析赋值表达式"""
        expr = self.logical_or()
        
        if self.match(TokenType.ASSIGN):
            value = self.assignment()
            return Assignment(expr, value, expr.line, expr.column)
        
        return expr
    
    def logical_or(self) -> Expression:
        """解析逻辑或表达式"""
        expr = self.logical_and()
        
        while self.match(TokenType.LOGICAL_OR):
            operator = self.previous().value
            right = self.logical_and()
            expr = BinaryOperation(expr, operator, right, expr.line, expr.column)
        
        return expr
    
    def logical_and(self) -> Expression:
        """解析逻辑与表达式"""
        expr = self.equality()
        
        while self.match(TokenType.LOGICAL_AND):
            operator = self.previous().value
            right = self.equality()
            expr = BinaryOperation(expr, operator, right, expr.line, expr.column)
        
        return expr
    
    def equality(self) -> Expression:
        """解析相等性表达式"""
        expr = self.comparison()
        
        while self.match(TokenType.EQUAL, TokenType.NOT_EQUAL):
            operator = self.previous().value
            right = self.comparison()
            expr = BinaryOperation(expr, operator, right, expr.line, expr.column)
        
        return expr
    
    def comparison(self) -> Expression:
        """解析比较表达式"""
        expr = self.term()
        
        while self.match(TokenType.GREATER, TokenType.GREATER_EQUAL,
                         TokenType.LESS, TokenType.LESS_EQUAL):
            operator = self.previous().value
            right = self.term()
            expr = BinaryOperation(expr, operator, right, expr.line, expr.column)
        
        return expr
    
    def term(self) -> Expression:
        """解析加减表达式"""
        expr = self.factor()
        
        while self.match(TokenType.MINUS, TokenType.PLUS):
            operator = self.previous().value
            right = self.factor()
            expr = BinaryOperation(expr, operator, right, expr.line, expr.column)
        
        return expr
    
    def factor(self) -> Expression:
        """解析乘除表达式"""
        expr = self.unary()
        
        while self.match(TokenType.DIVIDE, TokenType.MULTIPLY, TokenType.MODULO):
            operator = self.previous().value
            right = self.unary()
            expr = BinaryOperation(expr, operator, right, expr.line, expr.column)
        
        return expr
    
    def unary(self) -> Expression:
        """解析一元表达式"""
        if self.match(TokenType.LOGICAL_NOT, TokenType.MINUS, TokenType.PLUS):
            operator = self.previous().value
            right = self.unary()
            return UnaryOperation(operator, right, self.previous().line, self.previous().column)
        
        return self.postfix()
    
    def postfix(self) -> Expression:
        """解析后缀表达式"""
        expr = self.primary()
        
        while True:
            if self.match(TokenType.LBRACKET):
                # 数组访问
                index = self.expression()
                self.consume(TokenType.RBRACKET, "Expected ']' after array index")
                expr = ArrayAccess(expr, index, expr.line, expr.column)
            elif self.match(TokenType.LPAREN):
                # 函数调用
                args = []
                if not self.check(TokenType.RPAREN):
                    args.append(self.expression())
                    while self.match(TokenType.COMMA):
                        args.append(self.expression())
                
                self.consume(TokenType.RPAREN, "Expected ')' after arguments")
                expr = FunctionCall(expr, args, expr.line, expr.column)
            else:
                break
        
        return expr
    
    def primary(self) -> Expression:
        """解析基本表达式"""
        line, col = self.peek().line, self.peek().column
        
        if self.match(TokenType.INTEGER):
            return IntegerLiteral(int(self.previous().value), line, col)
        
        if self.match(TokenType.FLOAT):
            return FloatLiteral(float(self.previous().value), line, col)
        
        if self.match(TokenType.STRING):
            return StringLiteral(self.previous().value, line, col)
        
        if self.match(TokenType.CHAR):
            return CharLiteral(self.previous().value, line, col)
        
        if self.match(TokenType.IDENTIFIER):
            return Identifier(self.previous().value, line, col)
        
        if self.match(TokenType.LPAREN):
            expr = self.expression()
            self.consume(TokenType.RPAREN, "Expected ')' after expression")
            return expr
        
        raise ParseError("Expected expression", self.peek())


def main():
    """测试语法分析器"""
    source_code = '''
    int factorial(int n) {
        if (n <= 1) {
            return 1;
        }
        return n * factorial(n - 1);
    }
    
    int main() {
        int x = 5;
        int result = factorial(x);
        return 0;
    }
    '''
    
    lexer = Lexer(source_code)
    tokens = lexer.tokenize()
    
    parser = Parser(tokens)
    ast = parser.parse()
    
    print("AST parsed successfully!")
    print(f"Program has {len(ast.declarations)} declarations")


if __name__ == "__main__":
    main()
