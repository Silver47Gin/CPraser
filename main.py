"""
C编译器主程序
用Python实现的简单C编译器
"""

import sys
import os
import argparse
from typing import Optional

from lexer import Lexer, LexerError
from parser import Parser, ParseError
from semantic_analyzer import SemanticAnalyzer, SemanticError
from code_generator import CodeGenerator, AssemblyGenerator


class CompilerError(Exception):
    """编译器错误基类"""
    pass


class CCompiler:
    """C编译器主类"""
    
    def __init__(self, verbose: bool = False):
        self.verbose = verbose
        self.errors = []
    
    def compile_file(self, input_file: str, output_file: Optional[str] = None) -> bool:
        """编译C源文件"""
        try:
            # 读取源文件
            with open(input_file, 'r', encoding='utf-8') as f:
                source_code = f.read()
            
            return self.compile_source(source_code, input_file, output_file)
            
        except FileNotFoundError:
            self.error(f"File not found: {input_file}")
            return False
        except Exception as e:
            self.error(f"Error reading file {input_file}: {e}")
            return False
    
    def compile_source(self, source_code: str, filename: str = "<stdin>", 
                      output_file: Optional[str] = None) -> bool:
        """编译C源代码"""
        try:
            # 1. 词法分析
            self.log("Starting lexical analysis...")
            lexer = Lexer(source_code)
            tokens = lexer.tokenize()
            self.log(f"Generated {len(tokens)} tokens")
            
            if self.verbose:
                self.print_tokens(tokens[:50])  # 只打印前50个token
            
            # 2. 语法分析
            self.log("Starting syntax analysis...")
            parser = Parser(tokens)
            ast = parser.parse()
            self.log(f"Generated AST with {len(ast.declarations)} declarations")
            
            # 3. 语义分析
            self.log("Starting semantic analysis...")
            semantic_analyzer = SemanticAnalyzer()
            semantic_success = semantic_analyzer.analyze(ast)
            
            if not semantic_success:
                self.error("Semantic analysis failed:")
                for error in semantic_analyzer.get_errors():
                    self.error(f"  {error}")
                return False
            
            self.log("Semantic analysis passed")
            
            if self.verbose:
                print("\n=== Symbol Table ===")
                semantic_analyzer.symbol_table.print_symbol_table()
            
            # 4. 代码生成
            self.log("Starting code generation...")
            code_generator = CodeGenerator(semantic_analyzer)
            instructions = code_generator.generate(ast)
            self.log(f"Generated {len(instructions)} intermediate instructions")
            
            if self.verbose:
                self.print_intermediate_code(instructions)
            
            # 5. 目标代码生成
            self.log("Generating target code...")
            
            # 生成汇编代码
            asm_generator = AssemblyGenerator(instructions)
            assembly_code = asm_generator.generate_assembly()
            
            # 输出结果
            if output_file:
                # 写入文件
                if output_file.endswith('.s') or output_file.endswith('.asm'):
                    # 汇编文件
                    with open(output_file, 'w', encoding='utf-8') as f:
                        f.write(assembly_code)
                    self.log(f"Assembly code written to {output_file}")
                elif output_file.endswith('.ir') or output_file.endswith('.tac'):
                    # 中间代码文件
                    with open(output_file, 'w', encoding='utf-8') as f:
                        for i, instr in enumerate(instructions):
                            f.write(f"{i:3d}: {instr}\n")
                    self.log(f"Intermediate code written to {output_file}")
                else:
                    # 默认输出汇编代码
                    with open(output_file, 'w', encoding='utf-8') as f:
                        f.write(assembly_code)
                    self.log(f"Assembly code written to {output_file}")
            else:
                # 打印到控制台
                print("\n=== Generated Assembly Code ===")
                print(assembly_code)
            
            self.log("Compilation completed successfully!")
            return True
            
        except LexerError as e:
            self.error(f"Lexical error: {e}")
            return False
        except ParseError as e:
            self.error(f"Syntax error: {e}")
            return False
        except Exception as e:
            self.error(f"Unexpected error: {e}")
            if self.verbose:
                import traceback
                traceback.print_exc()
            return False
    
    def print_tokens(self, tokens):
        """打印token列表"""
        print("\n=== Tokens (first 50) ===")
        for i, token in enumerate(tokens):
            print(f"{i:3d}: {token.type.name:15} '{token.value}' "
                  f"(Line {token.line}, Col {token.column})")
    
    def print_intermediate_code(self, instructions):
        """打印中间代码"""
        print("\n=== Intermediate Code ===")
        for i, instr in enumerate(instructions):
            print(f"{i:3d}: {instr}")
    
    def log(self, message: str):
        """输出日志信息"""
        if self.verbose:
            print(f"[INFO] {message}")
    
    def error(self, message: str):
        """输出错误信息"""
        print(f"[ERROR] {message}", file=sys.stderr)
        self.errors.append(message)


def create_sample_files():
    """创建示例C程序文件"""
    examples_dir = "examples"
    
    if not os.path.exists(examples_dir):
        os.makedirs(examples_dir)
    
    # 示例1：Hello World
    hello_world = '''#include <stdio.h>

int main() {
    int x = 42;
    printf("Hello, World! x = %d\\n", x);
    return 0;
}
'''
    
    # 示例2：阶乘函数
    factorial = '''int factorial(int n) {
    if (n <= 1) {
        return 1;
    }
    return n * factorial(n - 1);
}

int main() {
    int n = 5;
    int result = factorial(n);
    return result;
}
'''
    
    # 示例3：斐波那契数列
    fibonacci = '''int fibonacci(int n) {
    if (n <= 1) {
        return n;
    }
    return fibonacci(n - 1) + fibonacci(n - 2);
}

int main() {
    int i;
    for (i = 0; i < 10; i++) {
        int fib = fibonacci(i);
    }
    return 0;
}
'''
    
    # 示例4：数组操作
    array_example = '''int main() {
    int arr[5] = {1, 2, 3, 4, 5};
    int sum = 0;
    int i;
    
    for (i = 0; i < 5; i++) {
        sum = sum + arr[i];
    }
    
    return sum;
}
'''
    
    examples = [
        ("hello.c", hello_world),
        ("factorial.c", factorial),
        ("fibonacci.c", fibonacci),
        ("array.c", array_example)
    ]
    
    for filename, code in examples:
        filepath = os.path.join(examples_dir, filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(code)
        print(f"Created example file: {filepath}")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='C Compiler implemented in Python',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  python main.py hello.c                 # Compile and show assembly
  python main.py hello.c -o hello.s     # Output assembly to file
  python main.py hello.c -o hello.ir    # Output intermediate code
  python main.py hello.c -v             # Verbose output
  python main.py --create-examples      # Create example C files
        '''
    )
    
    parser.add_argument('input_file', nargs='?', help='Input C source file')
    parser.add_argument('-o', '--output', help='Output file')
    parser.add_argument('-v', '--verbose', action='store_true', 
                       help='Enable verbose output')
    parser.add_argument('--create-examples', action='store_true',
                       help='Create example C files')
    parser.add_argument('--version', action='version', 
                       version='C Compiler v1.0 (Python Implementation)')
    
    args = parser.parse_args()
    
    # 创建示例文件
    if args.create_examples:
        create_sample_files()
        return 0
    
    # 检查输入文件
    if not args.input_file:
        parser.print_help()
        return 1
    
    # 创建编译器实例
    compiler = CCompiler(verbose=args.verbose)
    
    # 编译文件
    success = compiler.compile_file(args.input_file, args.output)
    
    if success:
        print(f"\nCompilation successful!")
        if not args.output:
            print("(Use -o option to save assembly code to file)")
        return 0
    else:
        print(f"\nCompilation failed with {len(compiler.errors)} error(s)")
        return 1


if __name__ == "__main__":
    sys.exit(main())
