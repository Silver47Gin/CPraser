"""
语义分析器 (Semantic Analyzer)
进行类型检查、作用域验证和语义分析
"""

from typing import List, Optional, Dict, Any
from ast_nodes import *
from symbol_table import SymbolTable, Symbol, SymbolType, DataType, TypeChecker, string_to_data_type


class SemanticError(Exception):
    def __init__(self, message: str, line: int, column: int):
        super().__init__(f"Semantic error at line {line}, column {column}: {message}")
        self.line = line
        self.column = column


class SemanticAnalyzer(Visitor):
    """语义分析器"""
    
    def __init__(self):
        self.symbol_table = SymbolTable()
        self.errors: List[SemanticError] = []
        self.current_function: Optional[Symbol] = None
        self.in_loop = False
    
    def analyze(self, program: Program) -> bool:
        """分析程序并返回是否成功"""
        try:
            program.accept(self)
            return len(self.errors) == 0
        except Exception as e:
            print(f"Unexpected error during semantic analysis: {e}")
            return False
    
    def add_error(self, message: str, line: int, column: int):
        """添加语义错误"""
        error = SemanticError(message, line, column)
        self.errors.append(error)
        print(f"Semantic error: {error}")
    
    def get_errors(self) -> List[SemanticError]:
        """获取所有语义错误"""
        return self.errors
    
    def visit_program(self, node: Program) -> Any:
        """访问程序节点"""
        # 预先声明所有函数（支持前向引用）
        for decl in node.declarations:
            if isinstance(decl, FunctionDeclaration):
                self.declare_function(decl)
        
        # 分析所有声明
        for decl in node.declarations:
            decl.accept(self)
        
        # 检查是否有main函数
        main_func = self.symbol_table.lookup_symbol("main")
        if not main_func:
            self.add_error("No main function found", 0, 0)
        elif main_func.symbol_type != SymbolType.FUNCTION:
            self.add_error("'main' is not a function", main_func.line, main_func.column)
    
    def declare_function(self, node: FunctionDeclaration):
        """预声明函数"""
        return_type = string_to_data_type(node.return_type)
        
        # 转换参数类型
        param_symbols = []
        for param in node.parameters:
            param_type = string_to_data_type(param.type_name)
            param_symbol = Symbol(
                name=param.name,
                symbol_type=SymbolType.PARAMETER,
                data_type=param_type,
                line=node.line,
                column=node.column
            )
            param_symbols.append(param_symbol)
        
        # 检查函数是否已声明
        existing = self.symbol_table.lookup_local(node.name)
        if existing:
            self.add_error(f"Function '{node.name}' already declared", node.line, node.column)
            return
        
        # 添加函数符号
        success = self.symbol_table.define_symbol(
            name=node.name,
            symbol_type=SymbolType.FUNCTION,
            data_type=return_type,
            line=node.line,
            column=node.column,
            parameters=param_symbols,
            return_type=return_type
        )
        
        if not success:
            self.add_error(f"Failed to declare function '{node.name}'", node.line, node.column)
    
    def visit_function_declaration(self, node: FunctionDeclaration) -> Any:
        """访问函数声明节点"""
        func_symbol = self.symbol_table.lookup_symbol(node.name)
        if not func_symbol:
            self.add_error(f"Function '{node.name}' not found in symbol table", node.line, node.column)
            return
        
        self.current_function = func_symbol
        
        # 进入函数作用域
        self.symbol_table.enter_scope(f"function_{node.name}")
        
        # 添加参数到作用域
        for param in node.parameters:
            param_type = string_to_data_type(param.type_name)
            success = self.symbol_table.define_symbol(
                name=param.name,
                symbol_type=SymbolType.PARAMETER,
                data_type=param_type,
                line=node.line,
                column=node.column
            )
            if not success:
                self.add_error(f"Parameter '{param.name}' already defined", node.line, node.column)
        
        # 分析函数体
        if node.body:
            node.body.accept(self)
        
        # 退出函数作用域
        self.symbol_table.exit_scope()
        self.current_function = None
    
    def visit_variable_declaration(self, node: VariableDeclaration) -> Any:
        """访问变量声明节点"""
        # 检查变量是否已在当前作用域声明
        existing = self.symbol_table.lookup_local(node.name)
        if existing:
            self.add_error(f"Variable '{node.name}' already declared in current scope", 
                         node.line, node.column)
            return
        
        var_type = string_to_data_type(node.type_name)
        
        # 检查初始化表达式
        if node.initializer:
            init_type = node.initializer.accept(self)
            if init_type and not TypeChecker.are_compatible(init_type, var_type):
                self.add_error(f"Cannot initialize variable of type '{var_type}' with type '{init_type}'",
                             node.line, node.column)
        
        # 添加变量到符号表
        success = self.symbol_table.define_symbol(
            name=node.name,
            symbol_type=SymbolType.VARIABLE,
            data_type=var_type,
            line=node.line,
            column=node.column,
            is_initialized=node.initializer is not None
        )
        
        if not success:
            self.add_error(f"Failed to declare variable '{node.name}'", node.line, node.column)
    
    def visit_array_declaration(self, node: ArrayDeclaration) -> Any:
        """访问数组声明节点"""
        # 检查数组是否已声明
        existing = self.symbol_table.lookup_local(node.name)
        if existing:
            self.add_error(f"Array '{node.name}' already declared in current scope",
                         node.line, node.column)
            return
        
        array_type = string_to_data_type(node.type_name)
        
        # 检查数组大小
        array_size = None
        if node.size:
            size_type = node.size.accept(self)
            if size_type != DataType.INT:
                self.add_error("Array size must be an integer", node.line, node.column)
            
            # 如果是字面量，获取大小值
            if isinstance(node.size, IntegerLiteral):
                array_size = node.size.value
                if array_size <= 0:
                    self.add_error("Array size must be positive", node.line, node.column)
        
        # 检查初始化器
        if node.initializer:
            for i, init_expr in enumerate(node.initializer):
                init_type = init_expr.accept(self)
                if init_type and not TypeChecker.are_compatible(init_type, array_type):
                    self.add_error(f"Array initializer element {i} type mismatch",
                                 node.line, node.column)
        
        # 添加数组到符号表
        success = self.symbol_table.define_symbol(
            name=node.name,
            symbol_type=SymbolType.ARRAY,
            data_type=DataType.ARRAY,
            line=node.line,
            column=node.column,
            size=array_size
        )
        
        if not success:
            self.add_error(f"Failed to declare array '{node.name}'", node.line, node.column)
    
    def visit_block(self, node: Block) -> Any:
        """访问代码块节点"""
        # 进入新的作用域
        self.symbol_table.enter_scope("block")
        
        # 分析所有语句
        for stmt in node.statements:
            stmt.accept(self)
        
        # 退出作用域
        self.symbol_table.exit_scope()
    
    def visit_if_statement(self, node: IfStatement) -> Any:
        """访问if语句节点"""
        # 检查条件表达式
        condition_type = node.condition.accept(self)
        if condition_type and condition_type not in [DataType.INT, DataType.CHAR]:
            self.add_error("If condition must be of integer or character type",
                         node.line, node.column)
        
        # 分析then分支
        node.then_stmt.accept(self)
        
        # 分析else分支
        if node.else_stmt:
            node.else_stmt.accept(self)
    
    def visit_while_statement(self, node: WhileStatement) -> Any:
        """访问while语句节点"""
        # 检查条件表达式
        condition_type = node.condition.accept(self)
        if condition_type and condition_type not in [DataType.INT, DataType.CHAR]:
            self.add_error("While condition must be of integer or character type",
                         node.line, node.column)
        
        # 进入循环
        old_in_loop = self.in_loop
        self.in_loop = True
        
        # 分析循环体
        node.body.accept(self)
        
        # 退出循环
        self.in_loop = old_in_loop
    
    def visit_for_statement(self, node: ForStatement) -> Any:
        """访问for语句节点"""
        # 进入新作用域（for循环变量的作用域）
        self.symbol_table.enter_scope("for")
        
        # 分析初始化
        if node.init:
            node.init.accept(self)
        
        # 分析条件
        if node.condition:
            condition_type = node.condition.accept(self)
            if condition_type and condition_type not in [DataType.INT, DataType.CHAR]:
                self.add_error("For condition must be of integer or character type",
                             node.line, node.column)
        
        # 分析更新表达式
        if node.update:
            node.update.accept(self)
        
        # 进入循环
        old_in_loop = self.in_loop
        self.in_loop = True
        
        # 分析循环体
        node.body.accept(self)
        
        # 退出循环和作用域
        self.in_loop = old_in_loop
        self.symbol_table.exit_scope()
    
    def visit_return_statement(self, node: ReturnStatement) -> Any:
        """访问return语句节点"""
        if not self.current_function:
            self.add_error("Return statement outside function", node.line, node.column)
            return
        
        expected_type = self.current_function.return_type
        
        if node.value:
            # 有返回值
            return_type = node.value.accept(self)
            if expected_type == DataType.VOID:
                self.add_error("Void function should not return a value", node.line, node.column)
            elif return_type and not TypeChecker.are_compatible(return_type, expected_type):
                self.add_error(f"Return type mismatch: expected {expected_type}, got {return_type}",
                             node.line, node.column)
        else:
            # 无返回值
            if expected_type != DataType.VOID:
                self.add_error(f"Function should return a value of type {expected_type}",
                             node.line, node.column)
    
    def visit_break_statement(self, node: BreakStatement) -> Any:
        """访问break语句节点"""
        if not self.in_loop:
            self.add_error("Break statement outside loop", node.line, node.column)
    
    def visit_continue_statement(self, node: ContinueStatement) -> Any:
        """访问continue语句节点"""
        if not self.in_loop:
            self.add_error("Continue statement outside loop", node.line, node.column)
    
    def visit_expression_statement(self, node: ExpressionStatement) -> Any:
        """访问表达式语句节点"""
        if node.expression:
            node.expression.accept(self)
    
    def visit_binary_operation(self, node: BinaryOperation) -> DataType:
        """访问二元运算节点"""
        left_type = node.left.accept(self)
        right_type = node.right.accept(self)
        
        if not left_type or not right_type:
            return DataType.INT  # 默认类型
        
        # 检查类型兼容性
        if node.operator in ['+', '-', '*', '/', '%']:
            # 算术运算
            if not TypeChecker.are_compatible(left_type, DataType.INT) or \
               not TypeChecker.are_compatible(right_type, DataType.INT):
                self.add_error(f"Invalid operands for operator '{node.operator}'",
                             node.line, node.column)
            return TypeChecker.get_result_type(left_type, right_type, node.operator)
        
        elif node.operator in ['==', '!=', '<', '>', '<=', '>=']:
            # 比较运算
            if not TypeChecker.are_compatible(left_type, right_type):
                self.add_error(f"Cannot compare {left_type} with {right_type}",
                             node.line, node.column)
            return DataType.INT  # 比较结果为整数（0或1）
        
        elif node.operator in ['&&', '||']:
            # 逻辑运算
            return DataType.INT
        
        return DataType.INT
    
    def visit_unary_operation(self, node: UnaryOperation) -> DataType:
        """访问一元运算节点"""
        operand_type = node.operand.accept(self)
        
        if node.operator == '!':
            return DataType.INT
        elif node.operator in ['+', '-']:
            if operand_type and not TypeChecker.are_compatible(operand_type, DataType.INT):
                self.add_error(f"Invalid operand for unary '{node.operator}'",
                             node.line, node.column)
            return operand_type or DataType.INT
        
        return DataType.INT
    
    def visit_assignment(self, node: Assignment) -> DataType:
        """访问赋值节点"""
        target_type = node.target.accept(self)
        value_type = node.value.accept(self)
        
        if target_type and value_type:
            if not TypeChecker.are_compatible(value_type, target_type):
                self.add_error(f"Cannot assign {value_type} to {target_type}",
                             node.line, node.column)
        
        # 检查是否为左值
        if not isinstance(node.target, (Identifier, ArrayAccess)):
            self.add_error("Invalid left-hand side in assignment", node.line, node.column)
        
        return target_type or DataType.INT
    
    def visit_identifier(self, node: Identifier) -> DataType:
        """访问标识符节点"""
        symbol = self.symbol_table.lookup_symbol(node.name)
        if not symbol:
            self.add_error(f"Undefined identifier '{node.name}'", node.line, node.column)
            return DataType.INT
        
        return symbol.data_type
    
    def visit_literal(self, node: Literal) -> DataType:
        """访问字面量节点"""
        if isinstance(node, IntegerLiteral):
            return DataType.INT
        elif isinstance(node, FloatLiteral):
            return DataType.FLOAT
        elif isinstance(node, CharLiteral):
            return DataType.CHAR
        elif isinstance(node, StringLiteral):
            return DataType.POINTER  # 字符串是字符指针
        
        return DataType.INT
    
    def visit_function_call(self, node: FunctionCall) -> DataType:
        """访问函数调用节点"""
        if not isinstance(node.function, Identifier):
            self.add_error("Invalid function call", node.line, node.column)
            return DataType.INT
        
        func_name = node.function.name
        func_symbol = self.symbol_table.lookup_symbol(func_name)
        
        if not func_symbol:
            self.add_error(f"Undefined function '{func_name}'", node.line, node.column)
            return DataType.INT
        
        if func_symbol.symbol_type != SymbolType.FUNCTION:
            self.add_error(f"'{func_name}' is not a function", node.line, node.column)
            return DataType.INT
        
        # 检查参数数量
        expected_params = len(func_symbol.parameters or [])
        actual_args = len(node.arguments)
        
        if actual_args != expected_params:
            self.add_error(f"Function '{func_name}' expects {expected_params} arguments, got {actual_args}",
                         node.line, node.column)
            return func_symbol.return_type or DataType.INT
        
        # 检查参数类型
        for i, (arg, param) in enumerate(zip(node.arguments, func_symbol.parameters or [])):
            arg_type = arg.accept(self)
            if arg_type and not TypeChecker.are_compatible(arg_type, param.data_type):
                self.add_error(f"Argument {i+1} type mismatch in call to '{func_name}'",
                             node.line, node.column)
        
        return func_symbol.return_type or DataType.INT
    
    def visit_array_access(self, node: ArrayAccess) -> DataType:
        """访问数组访问节点"""
        array_type = node.array.accept(self)
        index_type = node.index.accept(self)
        
        # 检查索引类型
        if index_type and index_type != DataType.INT:
            self.add_error("Array index must be an integer", node.line, node.column)
        
        # 检查数组类型
        if isinstance(node.array, Identifier):
            symbol = self.symbol_table.lookup_symbol(node.array.name)
            if symbol and symbol.symbol_type == SymbolType.ARRAY:
                # 返回数组元素类型（需要从符号表获取）
                return string_to_data_type(symbol.name)  # 这里需要改进
        
        return DataType.INT  # 默认返回类型


def main():
    """测试语义分析器"""
    from lexer import Lexer
    from parser import Parser
    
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
    
    # 词法分析
    lexer = Lexer(source_code)
    tokens = lexer.tokenize()
    
    # 语法分析
    parser = Parser(tokens)
    ast = parser.parse()
    
    # 语义分析
    analyzer = SemanticAnalyzer()
    success = analyzer.analyze(ast)
    
    print(f"Semantic analysis {'passed' if success else 'failed'}")
    
    if analyzer.errors:
        print("\nSemantic errors:")
        for error in analyzer.errors:
            print(f"  {error}")
    
    print("\nSymbol Table:")
    analyzer.symbol_table.print_symbol_table()


if __name__ == "__main__":
    main()
