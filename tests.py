"""
测试框架
用于测试C编译器的各个组件
"""

import unittest
import os
import sys
from io import StringIO

# 添加当前目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lexer import Lexer, TokenType, LexerError
from parser import Parser, ParseError
from semantic_analyzer import SemanticAnalyzer
from code_generator import CodeGenerator
from main import CCompiler


class TestLexer(unittest.TestCase):
    """词法分析器测试"""
    
    def test_basic_tokens(self):
        """测试基本token识别"""
        source = "int x = 42;"
        lexer = Lexer(source)
        tokens = lexer.tokenize()
        
        expected_types = [TokenType.INT, TokenType.IDENTIFIER, TokenType.ASSIGN, 
                         TokenType.INTEGER, TokenType.SEMICOLON, TokenType.EOF]
        
        actual_types = [token.type for token in tokens]
        self.assertEqual(actual_types, expected_types)
    
    def test_operators(self):
        """测试运算符识别"""
        source = "+ - * / == != <= >= && ||"
        lexer = Lexer(source)
        tokens = lexer.tokenize()
        
        expected_types = [
            TokenType.PLUS, TokenType.MINUS, TokenType.MULTIPLY, TokenType.DIVIDE,
            TokenType.EQUAL, TokenType.NOT_EQUAL, TokenType.LESS_EQUAL, 
            TokenType.GREATER_EQUAL, TokenType.LOGICAL_AND, TokenType.LOGICAL_OR,
            TokenType.EOF
        ]
        
        actual_types = [token.type for token in tokens]
        self.assertEqual(actual_types, expected_types)
    
    def test_string_literals(self):
        """测试字符串字面量"""
        source = '"Hello, World!"'
        lexer = Lexer(source)
        tokens = lexer.tokenize()
        
        self.assertEqual(tokens[0].type, TokenType.STRING)
        self.assertEqual(tokens[0].value, "Hello, World!")
    
    def test_comments(self):
        """测试注释处理"""
        source = '''
        int x = 5; // 单行注释
        /* 
         * 多行注释
         */
        int y = 10;
        '''
        lexer = Lexer(source)
        tokens = lexer.tokenize()
        
        # 注释应该被忽略
        token_values = [token.value for token in tokens if token.type != TokenType.EOF]
        expected_values = ['int', 'x', '=', '5', ';', 'int', 'y', '=', '10', ';']
        self.assertEqual(token_values, expected_values)


class TestParser(unittest.TestCase):
    """语法分析器测试"""
    
    def parse_source(self, source):
        """解析源代码"""
        lexer = Lexer(source)
        tokens = lexer.tokenize()
        parser = Parser(tokens)
        return parser.parse()
    
    def test_variable_declaration(self):
        """测试变量声明"""
        source = "int x = 42;"
        ast = self.parse_source(source)
        
        self.assertEqual(len(ast.declarations), 1)
        decl = ast.declarations[0]
        self.assertEqual(decl.type_name, "int")
        self.assertEqual(decl.name, "x")
    
    def test_function_declaration(self):
        """测试函数声明"""
        source = '''
        int add(int a, int b) {
            return a + b;
        }
        '''
        ast = self.parse_source(source)
        
        self.assertEqual(len(ast.declarations), 1)
        func = ast.declarations[0]
        self.assertEqual(func.name, "add")
        self.assertEqual(func.return_type, "int")
        self.assertEqual(len(func.parameters), 2)
    
    def test_if_statement(self):
        """测试if语句"""
        source = '''
        int main() {
            if (x > 0) {
                return 1;
            } else {
                return 0;
            }
        }
        '''
        ast = self.parse_source(source)
        
        func = ast.declarations[0]
        block = func.body
        if_stmt = block.statements[0]
        
        self.assertIsNotNone(if_stmt.condition)
        self.assertIsNotNone(if_stmt.then_stmt)
        self.assertIsNotNone(if_stmt.else_stmt)
    
    def test_while_loop(self):
        """测试while循环"""
        source = '''
        int main() {
            while (i < 10) {
                i = i + 1;
            }
        }
        '''
        ast = self.parse_source(source)
        
        func = ast.declarations[0]
        block = func.body
        while_stmt = block.statements[0]
        
        self.assertIsNotNone(while_stmt.condition)
        self.assertIsNotNone(while_stmt.body)


class TestSemanticAnalyzer(unittest.TestCase):
    """语义分析器测试"""
    
    def analyze_source(self, source):
        """分析源代码"""
        lexer = Lexer(source)
        tokens = lexer.tokenize()
        parser = Parser(tokens)
        ast = parser.parse()
        
        analyzer = SemanticAnalyzer()
        success = analyzer.analyze(ast)
        return success, analyzer
    
    def test_valid_program(self):
        """测试有效程序"""
        source = '''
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
        
        success, analyzer = self.analyze_source(source)
        self.assertTrue(success)
        self.assertEqual(len(analyzer.errors), 0)
    
    def test_undefined_variable(self):
        """测试未定义变量错误"""
        source = '''
        int main() {
            return x;  // x未定义
        }
        '''
        
        success, analyzer = self.analyze_source(source)
        self.assertFalse(success)
        self.assertTrue(len(analyzer.errors) > 0)
    
    def test_type_mismatch(self):
        """测试类型不匹配错误"""
        source = '''
        int main() {
            int x = "hello";  // 类型不匹配
            return 0;
        }
        '''
        
        success, analyzer = self.analyze_source(source)
        self.assertFalse(success)
        self.assertTrue(len(analyzer.errors) > 0)
    
    def test_function_call(self):
        """测试函数调用检查"""
        source = '''
        int add(int a, int b) {
            return a + b;
        }
        
        int main() {
            int result = add(1, 2, 3);  // 参数个数错误
            return 0;
        }
        '''
        
        success, analyzer = self.analyze_source(source)
        self.assertFalse(success)
        self.assertTrue(len(analyzer.errors) > 0)


class TestCodeGeneration(unittest.TestCase):
    """代码生成测试"""
    
    def generate_code(self, source):
        """生成代码"""
        lexer = Lexer(source)
        tokens = lexer.tokenize()
        parser = Parser(tokens)
        ast = parser.parse()
        
        analyzer = SemanticAnalyzer()
        success = analyzer.analyze(ast)
        
        if not success:
            return None, analyzer.errors
        
        generator = CodeGenerator(analyzer)
        instructions = generator.generate(ast)
        return instructions, []
    
    def test_basic_program(self):
        """测试基本程序代码生成"""
        source = '''
        int main() {
            int x = 42;
            return x;
        }
        '''
        
        instructions, errors = self.generate_code(source)
        self.assertIsNotNone(instructions)
        self.assertEqual(len(errors), 0)
        self.assertTrue(len(instructions) > 0)
    
    def test_arithmetic_operations(self):
        """测试算术运算代码生成"""
        source = '''
        int main() {
            int a = 10;
            int b = 20;
            int c = a + b;
            return c;
        }
        '''
        
        instructions, errors = self.generate_code(source)
        self.assertIsNotNone(instructions)
        self.assertEqual(len(errors), 0)
        
        # 检查是否有加法指令
        add_instructions = [instr for instr in instructions if instr.op == '+']
        self.assertTrue(len(add_instructions) > 0)


class TestCompiler(unittest.TestCase):
    """编译器集成测试"""
    
    def test_compile_simple_program(self):
        """测试编译简单程序"""
        source = '''
        int main() {
            int x = 42;
            return x;
        }
        '''
        
        compiler = CCompiler(verbose=False)
        success = compiler.compile_source(source)
        self.assertTrue(success)
        self.assertEqual(len(compiler.errors), 0)
    
    def test_compile_with_errors(self):
        """测试编译有错误的程序"""
        source = '''
        int main() {
            return x;  // 未定义变量
        }
        '''
        
        compiler = CCompiler(verbose=False)
        success = compiler.compile_source(source)
        self.assertFalse(success)
        self.assertTrue(len(compiler.errors) > 0)


def run_performance_test():
    """性能测试"""
    print("\n=== Performance Test ===")
    
    # 生成一个较大的测试程序
    source = '''
    int fibonacci(int n) {
        if (n <= 1) {
            return n;
        }
        return fibonacci(n - 1) + fibonacci(n - 2);
    }
    
    int factorial(int n) {
        if (n <= 1) {
            return 1;
        }
        return n * factorial(n - 1);
    }
    
    int main() {
        int i;
        int sum = 0;
        
        for (i = 0; i < 20; i++) {
            sum = sum + fibonacci(i) + factorial(i);
        }
        
        return sum;
    }
    '''
    
    import time
    
    start_time = time.time()
    
    compiler = CCompiler(verbose=False)
    success = compiler.compile_source(source)
    
    end_time = time.time()
    
    print(f"Compilation {'succeeded' if success else 'failed'}")
    print(f"Time taken: {end_time - start_time:.4f} seconds")
    
    if not success:
        for error in compiler.errors:
            print(f"Error: {error}")


def main():
    """运行所有测试"""
    print("Running C Compiler Tests...")
    
    # 运行单元测试
    unittest.main(argv=[''], exit=False, verbosity=2)
    
    # 运行性能测试
    run_performance_test()


if __name__ == "__main__":
    main()
