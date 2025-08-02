"""
抽象语法树节点定义
定义了C编译器中使用的各种AST节点类型
"""

from abc import ABC, abstractmethod
from typing import List, Optional, Any


class ASTNode(ABC):
    """AST节点基类"""
    
    def __init__(self, line: int = 0, column: int = 0):
        self.line = line
        self.column = column
    
    @abstractmethod
    def accept(self, visitor):
        """访问者模式接口"""
        pass


class Expression(ASTNode):
    """表达式基类"""
    pass


class Statement(ASTNode):
    """语句基类"""
    pass


class Declaration(ASTNode):
    """声明基类"""
    pass


# 表达式节点
class BinaryOperation(Expression):
    """二元运算表达式"""
    
    def __init__(self, left: Expression, operator: str, right: Expression, line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.left = left
        self.operator = operator
        self.right = right
    
    def accept(self, visitor):
        return visitor.visit_binary_operation(self)


class UnaryOperation(Expression):
    """一元运算表达式"""
    
    def __init__(self, operator: str, operand: Expression, line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.operator = operator
        self.operand = operand
    
    def accept(self, visitor):
        return visitor.visit_unary_operation(self)


class Identifier(Expression):
    """标识符"""
    
    def __init__(self, name: str, line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.name = name
    
    def accept(self, visitor):
        return visitor.visit_identifier(self)


class Literal(Expression):
    """字面量基类"""
    
    def __init__(self, value: Any, line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.value = value
    
    def accept(self, visitor):
        return visitor.visit_literal(self)


class IntegerLiteral(Literal):
    """整数字面量"""
    
    def __init__(self, value: int, line: int = 0, column: int = 0):
        super().__init__(value, line, column)


class FloatLiteral(Literal):
    """浮点数字面量"""
    
    def __init__(self, value: float, line: int = 0, column: int = 0):
        super().__init__(value, line, column)


class StringLiteral(Literal):
    """字符串字面量"""
    
    def __init__(self, value: str, line: int = 0, column: int = 0):
        super().__init__(value, line, column)


class CharLiteral(Literal):
    """字符字面量"""
    
    def __init__(self, value: str, line: int = 0, column: int = 0):
        super().__init__(value, line, column)


class Assignment(Expression):
    """赋值表达式"""
    
    def __init__(self, target: Expression, value: Expression, line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.target = target
        self.value = value
    
    def accept(self, visitor):
        return visitor.visit_assignment(self)


class FunctionCall(Expression):
    """函数调用"""
    
    def __init__(self, function: Expression, arguments: List[Expression], line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.function = function
        self.arguments = arguments
    
    def accept(self, visitor):
        return visitor.visit_function_call(self)


class ArrayAccess(Expression):
    """数组访问"""
    
    def __init__(self, array: Expression, index: Expression, line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.array = array
        self.index = index
    
    def accept(self, visitor):
        return visitor.visit_array_access(self)


# 语句节点
class ExpressionStatement(Statement):
    """表达式语句"""
    
    def __init__(self, expression: Optional[Expression], line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.expression = expression
    
    def accept(self, visitor):
        return visitor.visit_expression_statement(self)


class Block(Statement):
    """代码块"""
    
    def __init__(self, statements: List[Statement], line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.statements = statements
    
    def accept(self, visitor):
        return visitor.visit_block(self)


class IfStatement(Statement):
    """if语句"""
    
    def __init__(self, condition: Expression, then_stmt: Statement, 
                 else_stmt: Optional[Statement] = None, line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.condition = condition
        self.then_stmt = then_stmt
        self.else_stmt = else_stmt
    
    def accept(self, visitor):
        return visitor.visit_if_statement(self)


class WhileStatement(Statement):
    """while语句"""
    
    def __init__(self, condition: Expression, body: Statement, line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.condition = condition
        self.body = body
    
    def accept(self, visitor):
        return visitor.visit_while_statement(self)


class ForStatement(Statement):
    """for语句"""
    
    def __init__(self, init: Optional[Statement], condition: Optional[Expression],
                 update: Optional[Expression], body: Statement, line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.init = init
        self.condition = condition
        self.update = update
        self.body = body
    
    def accept(self, visitor):
        return visitor.visit_for_statement(self)


class ReturnStatement(Statement):
    """return语句"""
    
    def __init__(self, value: Optional[Expression] = None, line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.value = value
    
    def accept(self, visitor):
        return visitor.visit_return_statement(self)


class BreakStatement(Statement):
    """break语句"""
    
    def __init__(self, line: int = 0, column: int = 0):
        super().__init__(line, column)
    
    def accept(self, visitor):
        return visitor.visit_break_statement(self)


class ContinueStatement(Statement):
    """continue语句"""
    
    def __init__(self, line: int = 0, column: int = 0):
        super().__init__(line, column)
    
    def accept(self, visitor):
        return visitor.visit_continue_statement(self)


# 声明节点
class VariableDeclaration(Declaration):
    """变量声明"""
    
    def __init__(self, type_name: str, name: str, initializer: Optional[Expression] = None,
                 line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.type_name = type_name
        self.name = name
        self.initializer = initializer
    
    def accept(self, visitor):
        return visitor.visit_variable_declaration(self)


class ArrayDeclaration(Declaration):
    """数组声明"""
    
    def __init__(self, type_name: str, name: str, size: Optional[Expression] = None,
                 initializer: Optional[List[Expression]] = None, line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.type_name = type_name
        self.name = name
        self.size = size
        self.initializer = initializer or []
    
    def accept(self, visitor):
        return visitor.visit_array_declaration(self)


class Parameter:
    """函数参数"""
    
    def __init__(self, type_name: str, name: str):
        self.type_name = type_name
        self.name = name


class FunctionDeclaration(Declaration):
    """函数声明"""
    
    def __init__(self, return_type: str, name: str, parameters: List[Parameter],
                 body: Optional[Block] = None, line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.return_type = return_type
        self.name = name
        self.parameters = parameters
        self.body = body
    
    def accept(self, visitor):
        return visitor.visit_function_declaration(self)


class Program(ASTNode):
    """程序根节点"""
    
    def __init__(self, declarations: List[Declaration], line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.declarations = declarations
    
    def accept(self, visitor):
        return visitor.visit_program(self)


# 访问者接口
class Visitor(ABC):
    """AST访问者接口"""
    
    @abstractmethod
    def visit_binary_operation(self, node: BinaryOperation):
        pass
    
    @abstractmethod
    def visit_unary_operation(self, node: UnaryOperation):
        pass
    
    @abstractmethod
    def visit_identifier(self, node: Identifier):
        pass
    
    @abstractmethod
    def visit_literal(self, node: Literal):
        pass
    
    @abstractmethod
    def visit_assignment(self, node: Assignment):
        pass
    
    @abstractmethod
    def visit_function_call(self, node: FunctionCall):
        pass
    
    @abstractmethod
    def visit_array_access(self, node: ArrayAccess):
        pass
    
    @abstractmethod
    def visit_expression_statement(self, node: ExpressionStatement):
        pass
    
    @abstractmethod
    def visit_block(self, node: Block):
        pass
    
    @abstractmethod
    def visit_if_statement(self, node: IfStatement):
        pass
    
    @abstractmethod
    def visit_while_statement(self, node: WhileStatement):
        pass
    
    @abstractmethod
    def visit_for_statement(self, node: ForStatement):
        pass
    
    @abstractmethod
    def visit_return_statement(self, node: ReturnStatement):
        pass
    
    @abstractmethod
    def visit_break_statement(self, node: BreakStatement):
        pass
    
    @abstractmethod
    def visit_continue_statement(self, node: ContinueStatement):
        pass
    
    @abstractmethod
    def visit_variable_declaration(self, node: VariableDeclaration):
        pass
    
    @abstractmethod
    def visit_array_declaration(self, node: ArrayDeclaration):
        pass
    
    @abstractmethod
    def visit_function_declaration(self, node: FunctionDeclaration):
        pass
    
    @abstractmethod
    def visit_program(self, node: Program):
        pass
