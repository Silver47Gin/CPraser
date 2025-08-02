"""
代码生成器 (Code Generator)
将抽象语法树转换为目标代码（三地址码或汇编代码）
"""

from typing import List, Dict, Optional, Any, Tuple
from ast_nodes import *
from symbol_table import DataType, SymbolType
from semantic_analyzer import SemanticAnalyzer
import os


class Instruction:
    """指令基类"""
    def __str__(self):
        return ""


class ThreeAddressCode(Instruction):
    """三地址码指令"""
    def __init__(self, op: str, arg1: str = "", arg2: str = "", result: str = ""):
        self.op = op
        self.arg1 = arg1
        self.arg2 = arg2
        self.result = result
    
    def __str__(self):
        if self.op in ['LABEL', 'GOTO', 'CALL', 'RET', 'PARAM', 'POP']:
            if self.arg1:
                return f"{self.op} {self.arg1}"
            else:
                return self.op
        elif self.op == 'ASSIGN':
            return f"{self.result} = {self.arg1}"
        elif self.op in ['IFFALSE', 'IFTRUE']:
            return f"{self.op} {self.arg1} GOTO {self.result}"
        elif self.arg2:
            return f"{self.result} = {self.arg1} {self.op} {self.arg2}"
        else:
            return f"{self.result} = {self.op} {self.arg1}"


class CodeGenerator(Visitor):
    """代码生成器"""
    
    def __init__(self, semantic_analyzer: SemanticAnalyzer):
        self.semantic_analyzer = semantic_analyzer
        self.instructions: List[ThreeAddressCode] = []
        self.temp_counter = 0
        self.label_counter = 0
        self.variable_map: Dict[str, str] = {}  # 变量名映射
        self.current_function = ""
        self.break_stack: List[str] = []  # break标签栈
        self.continue_stack: List[str] = []  # continue标签栈
    
    def generate_temp(self) -> str:
        """生成临时变量"""
        temp = f"t{self.temp_counter}"
        self.temp_counter += 1
        return temp
    
    def generate_label(self) -> str:
        """生成标签"""
        label = f"L{self.label_counter}"
        self.label_counter += 1
        return label
    
    def emit(self, op: str, arg1: str = "", arg2: str = "", result: str = ""):
        """发射指令"""
        instruction = ThreeAddressCode(op, arg1, arg2, result)
        self.instructions.append(instruction)
        return instruction
    
    def generate(self, program: Program) -> List[ThreeAddressCode]:
        """生成代码"""
        program.accept(self)
        return self.instructions
    
    def visit_program(self, node: Program) -> Any:
        """访问程序节点"""
        # 生成全局变量初始化代码
        self.emit("LABEL", "GLOBAL_INIT")
        
        # 处理所有声明
        for decl in node.declarations:
            decl.accept(self)
        
        # 程序结束
        self.emit("HALT")
    
    def visit_function_declaration(self, node: FunctionDeclaration) -> Any:
        """访问函数声明节点"""
        self.current_function = node.name
        
        # 函数标签
        self.emit("LABEL", f"FUNC_{node.name}")
        
        # 函数入口代码
        self.emit("ENTER", node.name)
        
        # 参数处理
        for i, param in enumerate(node.parameters):
            param_var = f"{node.name}_{param.name}"
            self.variable_map[param.name] = param_var
            self.emit("PARAM", param_var)
        
        # 生成函数体代码
        if node.body:
            node.body.accept(self)
        
        # 如果函数没有显式返回，添加默认返回
        if node.return_type == "void":
            self.emit("RET")
        else:
            self.emit("RET", "0")  # 默认返回0
        
        # 函数结束
        self.emit("LEAVE", node.name)
        
        self.current_function = ""
    
    def visit_variable_declaration(self, node: VariableDeclaration) -> Any:
        """访问变量声明节点"""
        var_name = f"{self.current_function}_{node.name}" if self.current_function else node.name
        self.variable_map[node.name] = var_name
        
        # 变量声明
        self.emit("DECLARE", var_name, node.type_name)
        
        # 初始化
        if node.initializer:
            value = node.initializer.accept(self)
            self.emit("ASSIGN", value, "", var_name)
    
    def visit_array_declaration(self, node: ArrayDeclaration) -> Any:
        """访问数组声明节点"""
        array_name = f"{self.current_function}_{node.name}" if self.current_function else node.name
        self.variable_map[node.name] = array_name
        
        # 数组大小
        size = "0"
        if node.size:
            size = node.size.accept(self)
        
        # 数组声明
        self.emit("DECLARE_ARRAY", array_name, node.type_name, size)
        
        # 数组初始化
        if node.initializer:
            for i, init_expr in enumerate(node.initializer):
                value = init_expr.accept(self)
                index_temp = self.generate_temp()
                self.emit("ASSIGN", str(i), "", index_temp)
                self.emit("ARRAY_ASSIGN", array_name, index_temp, value)
    
    def visit_block(self, node: Block) -> Any:
        """访问代码块节点"""
        for stmt in node.statements:
            stmt.accept(self)
    
    def visit_expression_statement(self, node: ExpressionStatement) -> Any:
        """访问表达式语句节点"""
        if node.expression:
            node.expression.accept(self)
    
    def visit_if_statement(self, node: IfStatement) -> Any:
        """访问if语句节点"""
        condition = node.condition.accept(self)
        
        else_label = self.generate_label()
        end_label = self.generate_label()
        
        # 条件跳转
        self.emit("IFFALSE", condition, "", else_label)
        
        # then分支
        node.then_stmt.accept(self)
        self.emit("GOTO", end_label)
        
        # else分支
        self.emit("LABEL", else_label)
        if node.else_stmt:
            node.else_stmt.accept(self)
        
        # 结束标签
        self.emit("LABEL", end_label)
    
    def visit_while_statement(self, node: WhileStatement) -> Any:
        """访问while语句节点"""
        start_label = self.generate_label()
        end_label = self.generate_label()
        
        # 保存break和continue标签
        self.break_stack.append(end_label)
        self.continue_stack.append(start_label)
        
        # 循环开始
        self.emit("LABEL", start_label)
        
        # 条件检查
        condition = node.condition.accept(self)
        self.emit("IFFALSE", condition, "", end_label)
        
        # 循环体
        node.body.accept(self)
        
        # 跳回循环开始
        self.emit("GOTO", start_label)
        
        # 循环结束
        self.emit("LABEL", end_label)
        
        # 恢复break和continue标签
        self.break_stack.pop()
        self.continue_stack.pop()
    
    def visit_for_statement(self, node: ForStatement) -> Any:
        """访问for语句节点"""
        start_label = self.generate_label()
        condition_label = self.generate_label()
        update_label = self.generate_label()
        end_label = self.generate_label()
        
        # 保存break和continue标签
        self.break_stack.append(end_label)
        self.continue_stack.append(update_label)
        
        # 初始化
        if node.init:
            node.init.accept(self)
        
        # 跳转到条件检查
        self.emit("GOTO", condition_label)
        
        # 循环体开始
        self.emit("LABEL", start_label)
        node.body.accept(self)
        
        # 更新表达式
        self.emit("LABEL", update_label)
        if node.update:
            node.update.accept(self)
        
        # 条件检查
        self.emit("LABEL", condition_label)
        if node.condition:
            condition = node.condition.accept(self)
            self.emit("IFTRUE", condition, "", start_label)
        else:
            # 无条件循环
            self.emit("GOTO", start_label)
        
        # 循环结束
        self.emit("LABEL", end_label)
        
        # 恢复break和continue标签
        self.break_stack.pop()
        self.continue_stack.pop()
    
    def visit_return_statement(self, node: ReturnStatement) -> Any:
        """访问return语句节点"""
        if node.value:
            value = node.value.accept(self)
            self.emit("RET", value)
        else:
            self.emit("RET")
    
    def visit_break_statement(self, node: BreakStatement) -> Any:
        """访问break语句节点"""
        if self.break_stack:
            self.emit("GOTO", self.break_stack[-1])
    
    def visit_continue_statement(self, node: ContinueStatement) -> Any:
        """访问continue语句节点"""
        if self.continue_stack:
            self.emit("GOTO", self.continue_stack[-1])
    
    def visit_assignment(self, node: Assignment) -> str:
        """访问赋值节点"""
        value = node.value.accept(self)
        
        if isinstance(node.target, Identifier):
            target = self.variable_map.get(node.target.name, node.target.name)
            self.emit("ASSIGN", value, "", target)
            return target
        elif isinstance(node.target, ArrayAccess):
            array = node.target.array.accept(self)
            index = node.target.index.accept(self)
            self.emit("ARRAY_ASSIGN", array, index, value)
            return value
        
        return value
    
    def visit_binary_operation(self, node: BinaryOperation) -> str:
        """访问二元运算节点"""
        left = node.left.accept(self)
        right = node.right.accept(self)
        
        result = self.generate_temp()
        self.emit(node.operator, left, right, result)
        
        return result
    
    def visit_unary_operation(self, node: UnaryOperation) -> str:
        """访问一元运算节点"""
        operand = node.operand.accept(self)
        
        result = self.generate_temp()
        self.emit(node.operator, operand, "", result)
        
        return result
    
    def visit_identifier(self, node: Identifier) -> str:
        """访问标识符节点"""
        return self.variable_map.get(node.name, node.name)
    
    def visit_literal(self, node: Literal) -> str:
        """访问字面量节点"""
        if isinstance(node, StringLiteral):
            # 字符串常量需要特殊处理
            string_label = self.generate_label()
            self.emit("STRING", string_label, str(node.value))
            return string_label
        else:
            return str(node.value)
    
    def visit_function_call(self, node: FunctionCall) -> str:
        """访问函数调用节点"""
        # 准备参数（逆序压栈）
        args = []
        for arg in reversed(node.arguments):
            arg_value = arg.accept(self)
            args.append(arg_value)
            self.emit("PUSH", arg_value)
        
        # 函数调用
        if isinstance(node.function, Identifier):
            func_name = node.function.name
            result = self.generate_temp()
            self.emit("CALL", func_name, str(len(node.arguments)), result)
            
            # 清理参数栈
            for _ in args:
                self.emit("POP")
            
            return result
        
        return ""
    
    def visit_array_access(self, node: ArrayAccess) -> str:
        """访问数组访问节点"""
        array = node.array.accept(self)
        index = node.index.accept(self)
        
        result = self.generate_temp()
        self.emit("ARRAY_ACCESS", array, index, result)
        
        return result


class AssemblyGenerator:
    """汇编代码生成器"""
    
    def __init__(self, instructions: List[ThreeAddressCode]):
        self.instructions = instructions
        self.assembly_code: List[str] = []
        self.data_section: List[str] = []
        self.text_section: List[str] = []
        self.register_map: Dict[str, str] = {}  # 变量到寄存器的映射
        self.next_register = 0
    
    def get_register(self, var: str) -> str:
        """为变量分配寄存器"""
        if var not in self.register_map:
            if var.isdigit() or var.startswith('"'):
                # 立即数，不需要寄存器
                return var
            
            reg = f"R{self.next_register}"
            self.register_map[var] = reg
            self.next_register += 1
        
        return self.register_map[var]
    
    def generate_assembly(self) -> str:
        """生成汇编代码"""
        self.data_section.append(".data")
        self.text_section.append(".text")
        self.text_section.append(".global main")
        
        for instruction in self.instructions:
            self.translate_instruction(instruction)
        
        # 合并代码段
        assembly_lines = self.data_section + [""] + self.text_section
        return "\n".join(assembly_lines)
    
    def translate_instruction(self, instr: ThreeAddressCode):
        """翻译单条指令"""
        op = instr.op
        
        if op == "LABEL":
            self.text_section.append(f"{instr.arg1}:")
        
        elif op == "GOTO":
            self.text_section.append(f"    jmp {instr.arg1}")
        
        elif op == "ASSIGN":
            src = self.get_register(instr.arg1)
            dst = self.get_register(instr.result)
            if src.isdigit():
                self.text_section.append(f"    mov {dst}, #{src}")
            else:
                self.text_section.append(f"    mov {dst}, {src}")
        
        elif op in ["+", "-", "*", "/"]:
            arg1 = self.get_register(instr.arg1)
            arg2 = self.get_register(instr.arg2)
            result = self.get_register(instr.result)
            
            asm_op = {"+" : "add", "-": "sub", "*": "mul", "/": "div"}[op]
            
            self.text_section.append(f"    {asm_op} {result}, {arg1}, {arg2}")
        
        elif op == "IFFALSE":
            cond = self.get_register(instr.arg1)
            label = instr.result
            self.text_section.append(f"    cmp {cond}, #0")
            self.text_section.append(f"    beq {label}")
        
        elif op == "IFTRUE":
            cond = self.get_register(instr.arg1)
            label = instr.result
            self.text_section.append(f"    cmp {cond}, #0")
            self.text_section.append(f"    bne {label}")
        
        elif op == "CALL":
            func_name = instr.arg1
            self.text_section.append(f"    bl {func_name}")
        
        elif op == "RET":
            if instr.arg1:
                ret_val = self.get_register(instr.arg1)
                self.text_section.append(f"    mov R0, {ret_val}")
            self.text_section.append("    bx lr")
        
        elif op == "HALT":
            self.text_section.append("    mov R7, #1")
            self.text_section.append("    swi 0")


def main():
    """测试代码生成器"""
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
        return result;
    }
    '''
    
    # 编译流程
    print("=== C Compiler Demo ===")
    
    # 1. 词法分析
    print("1. Lexical Analysis...")
    lexer = Lexer(source_code)
    tokens = lexer.tokenize()
    print(f"   Generated {len(tokens)} tokens")
    
    # 2. 语法分析
    print("2. Syntax Analysis...")
    parser = Parser(tokens)
    ast = parser.parse()
    print(f"   Generated AST with {len(ast.declarations)} declarations")
    
    # 3. 语义分析
    print("3. Semantic Analysis...")
    semantic_analyzer = SemanticAnalyzer()
    success = semantic_analyzer.analyze(ast)
    
    if not success:
        print("   Semantic analysis failed!")
        for error in semantic_analyzer.get_errors():
            print(f"   Error: {error}")
        return
    
    print("   Semantic analysis passed")
    
    # 4. 代码生成
    print("4. Code Generation...")
    code_generator = CodeGenerator(semantic_analyzer)
    instructions = code_generator.generate(ast)
    
    print(f"   Generated {len(instructions)} instructions")
    print("\n=== Three Address Code ===")
    for i, instr in enumerate(instructions):
        print(f"{i:3d}: {instr}")
    
    # 5. 汇编代码生成
    print("\n5. Assembly Generation...")
    asm_generator = AssemblyGenerator(instructions)
    assembly_code = asm_generator.generate_assembly()
    
    print("\n=== Assembly Code ===")
    print(assembly_code)


if __name__ == "__main__":
    main()
