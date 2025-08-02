# C编译器 (Python实现)

这是一个用Python实现的简单C编译器，包含以下主要组件：

## 项目结构

- `lexer.py` - 词法分析器，将C源代码转换为token流
- `parser.py` - 语法分析器，将token流转换为抽象语法树(AST)
- `semantic_analyzer.py` - 语义分析器，进行类型检查和作用域分析
- `code_generator.py` - 代码生成器，将AST转换为目标代码
- `main.py` - 主程序入口
- `ast_nodes.py` - AST节点定义
- `symbol_table.py` - 符号表实现
- `examples/` - 示例C程序
- `tests/` - 测试用例

## 支持的C语言特性

- 基本数据类型：int, float, char
- 变量声明和赋值
- 算术运算：+, -, *, /, %
- 比较运算：==, !=, <, >, <=, >=
- 逻辑运算：&&, ||, !
- 控制流：if-else, while, for
- 函数定义和调用
- 数组支持
- 指针基础操作

## 使用方法

```bash
python main.py example.c
```

## 编译过程

1. **词法分析** - 将源代码分解为tokens
2. **语法分析** - 构建抽象语法树
3. **语义分析** - 类型检查和作用域验证
4. **代码生成** - 生成目标代码（汇编或中间代码）

## 开发状态

这是一个教育性质的编译器实现，主要用于学习编译原理。
