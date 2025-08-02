# C编译器使用指南

这是一个用Python实现的简单C编译器，支持C语言的基本特性。

## 快速开始

### 1. 编译简单程序

```bash
python main.py examples/factorial.c
```

这将编译阶乘程序并在控制台显示生成的汇编代码。

### 2. 保存汇编代码到文件

```bash
python main.py examples/factorial.c -o factorial.s
```

### 3. 保存中间代码

```bash
python main.py examples/factorial.c -o factorial.ir
```

### 4. 详细输出模式

```bash
python main.py examples/factorial.c -v
```

这将显示编译过程的详细信息，包括：
- Token列表
- 符号表
- 中间代码
- 汇编代码

## 支持的C语言特性

### 数据类型
- `int` - 整数类型
- `float` - 浮点数类型  
- `char` - 字符类型
- `void` - 空类型（用于函数返回值）

### 变量声明
```c
int x = 42;
float y = 3.14;
char c = 'a';
```

### 数组声明
```c
int arr[5] = {1, 2, 3, 4, 5};
int numbers[10];  // 未初始化数组
```

### 函数定义
```c
int add(int a, int b) {
    return a + b;
}

void print_hello() {
    // 函数体
}
```

### 控制流语句

#### if-else语句
```c
if (x > 0) {
    // 正数
} else {
    // 非正数
}
```

#### while循环
```c
while (i < 10) {
    i = i + 1;
}
```

#### for循环
```c
for (i = 0; i < 10; i = i + 1) {
    // 循环体
}
```

### 运算符

#### 算术运算符
- `+` 加法
- `-` 减法  
- `*` 乘法
- `/` 除法
- `%` 取模

#### 比较运算符
- `==` 等于
- `!=` 不等于
- `<` 小于
- `>` 大于
- `<=` 小于等于
- `>=` 大于等于

#### 逻辑运算符
- `&&` 逻辑与
- `||` 逻辑或
- `!` 逻辑非

#### 赋值运算符
- `=` 基本赋值

### 注释
```c
// 单行注释

/*
 * 多行注释
 */
```

## 示例程序

### 1. Hello World
```c
int main() {
    int x = 42;
    return 0;
}
```

### 2. 递归阶乘
```c
int factorial(int n) {
    if (n <= 1) {
        return 1;
    }
    return n * factorial(n - 1);
}

int main() {
    int result = factorial(5);
    return result;
}
```

### 3. 数组操作
```c
int main() {
    int arr[5] = {1, 2, 3, 4, 5};
    int sum = 0;
    int i;
    
    for (i = 0; i < 5; i = i + 1) {
        sum = sum + arr[i];
    }
    
    return sum;
}
```

## 编译过程

编译器分为以下几个阶段：

1. **词法分析** - 将源代码分解为token
2. **语法分析** - 构建抽象语法树(AST)
3. **语义分析** - 类型检查和作用域验证
4. **代码生成** - 生成中间代码和目标代码

## 限制和注意事项

### 当前不支持的特性
- `++` 和 `--` 运算符（请使用 `i = i + 1`）
- 指针操作
- 结构体和联合体
- 预处理器指令（`#include`, `#define`等）
- 字符串操作函数
- 动态内存分配

### 语法要求
- 每个语句必须以分号结尾
- 函数必须有显式的返回类型
- 变量必须先声明后使用
- 必须有main函数作为程序入口

## 错误处理

编译器会报告以下类型的错误：

### 词法错误
- 未知字符
- 未终止的字符串字面量

### 语法错误
- 缺少分号、括号等
- 无效的表达式
- 语法结构错误

### 语义错误
- 未定义的变量或函数
- 类型不匹配
- 函数参数个数错误
- 作用域违规

## 输出格式

### 中间代码（三地址码）
```
0: LABEL FUNC_main
1: DECLARE main_x int
2: main_x = 42
3: RET main_x
```

### 汇编代码
```assembly
.data
.text
.global main
FUNC_main:
    mov R0, #42
    bx lr
```

## 扩展和定制

编译器采用模块化设计，各组件相对独立：

- `lexer.py` - 词法分析器
- `parser.py` - 语法分析器  
- `semantic_analyzer.py` - 语义分析器
- `code_generator.py` - 代码生成器
- `symbol_table.py` - 符号表管理
- `ast_nodes.py` - AST节点定义

您可以根据需要扩展这些模块来支持更多C语言特性。

## 故障排除

### 常见问题

1. **"Unexpected token" 错误**
   - 检查语法是否正确
   - 确保所有括号和分号匹配

2. **"Undefined identifier" 错误**
   - 确保变量在使用前已声明
   - 检查变量名拼写

3. **"Type mismatch" 错误**
   - 检查赋值时的类型兼容性
   - 确保函数参数类型正确

4. **"No main function found" 错误**
   - 确保程序中有main函数定义

### 调试技巧

使用 `-v` 选项查看详细的编译过程：
```bash
python main.py your_program.c -v
```

这将显示：
- 生成的tokens
- 符号表内容
- 中间代码
- 最终的汇编代码

## 联系和贡献

这是一个教育性质的编译器实现，主要用于学习编译原理。欢迎提出改进建议和贡献代码！
