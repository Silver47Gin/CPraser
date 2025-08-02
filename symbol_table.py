"""
符号表实现
用于管理变量、函数等符号的作用域和类型信息
"""

from typing import Dict, List, Optional, Any
from enum import Enum, auto
from dataclasses import dataclass


class SymbolType(Enum):
    VARIABLE = auto()
    FUNCTION = auto()
    PARAMETER = auto()
    ARRAY = auto()


class DataType(Enum):
    INT = auto()
    FLOAT = auto()
    CHAR = auto()
    VOID = auto()
    POINTER = auto()
    ARRAY = auto()
    
    def __str__(self):
        return self.name.lower()


@dataclass
class Symbol:
    """符号表项"""
    name: str
    symbol_type: SymbolType
    data_type: DataType
    line: int
    column: int
    value: Any = None
    size: Optional[int] = None  # 数组大小
    parameters: Optional[List['Symbol']] = None  # 函数参数
    return_type: Optional[DataType] = None  # 函数返回类型
    is_initialized: bool = False


class Scope:
    """作用域"""
    
    def __init__(self, name: str, parent: Optional['Scope'] = None):
        self.name = name
        self.parent = parent
        self.symbols: Dict[str, Symbol] = {}
        self.children: List['Scope'] = []
    
    def define(self, symbol: Symbol) -> bool:
        """在当前作用域中定义符号"""
        if symbol.name in self.symbols:
            return False  # 符号已存在
        self.symbols[symbol.name] = symbol
        return True
    
    def lookup(self, name: str) -> Optional[Symbol]:
        """在当前作用域中查找符号"""
        return self.symbols.get(name)
    
    def lookup_recursive(self, name: str) -> Optional[Symbol]:
        """递归查找符号（向上查找父作用域）"""
        symbol = self.lookup(name)
        if symbol:
            return symbol
        
        if self.parent:
            return self.parent.lookup_recursive(name)
        
        return None
    
    def get_all_symbols(self) -> Dict[str, Symbol]:
        """获取当前作用域的所有符号"""
        return self.symbols.copy()


class SymbolTable:
    """符号表管理器"""
    
    def __init__(self):
        self.global_scope = Scope("global")
        self.current_scope = self.global_scope
        self.scopes = [self.global_scope]
    
    def enter_scope(self, name: str) -> Scope:
        """进入新的作用域"""
        new_scope = Scope(name, self.current_scope)
        self.current_scope.children.append(new_scope)
        self.current_scope = new_scope
        self.scopes.append(new_scope)
        return new_scope
    
    def exit_scope(self) -> Optional[Scope]:
        """退出当前作用域"""
        if self.current_scope.parent:
            old_scope = self.current_scope
            self.current_scope = self.current_scope.parent
            return old_scope
        return None
    
    def define_symbol(self, name: str, symbol_type: SymbolType, 
                     data_type: DataType, line: int, column: int,
                     **kwargs) -> bool:
        """定义符号"""
        symbol = Symbol(
            name=name,
            symbol_type=symbol_type,
            data_type=data_type,
            line=line,
            column=column,
            **kwargs
        )
        
        return self.current_scope.define(symbol)
    
    def lookup_symbol(self, name: str) -> Optional[Symbol]:
        """查找符号"""
        return self.current_scope.lookup_recursive(name)
    
    def lookup_local(self, name: str) -> Optional[Symbol]:
        """只在当前作用域查找符号"""
        return self.current_scope.lookup(name)
    
    def get_current_scope_name(self) -> str:
        """获取当前作用域名称"""
        return self.current_scope.name
    
    def get_scope_depth(self) -> int:
        """获取当前作用域深度"""
        depth = 0
        scope = self.current_scope
        while scope.parent:
            depth += 1
            scope = scope.parent
        return depth
    
    def print_symbol_table(self):
        """打印整个符号表"""
        print("=== Symbol Table ===")
        self._print_scope(self.global_scope, 0)
    
    def _print_scope(self, scope: Scope, indent: int):
        """递归打印作用域"""
        prefix = "  " * indent
        print(f"{prefix}Scope: {scope.name}")
        
        for name, symbol in scope.symbols.items():
            print(f"{prefix}  {name}: {symbol.symbol_type.name} {symbol.data_type.name} "
                  f"(Line {symbol.line}, Col {symbol.column})")
            
            if symbol.symbol_type == SymbolType.FUNCTION and symbol.parameters:
                params = ", ".join([f"{p.data_type.name} {p.name}" for p in symbol.parameters])
                print(f"{prefix}    Parameters: {params}")
                print(f"{prefix}    Return type: {symbol.return_type.name if symbol.return_type else 'void'}")
            
            if symbol.symbol_type == SymbolType.ARRAY and symbol.size:
                print(f"{prefix}    Size: {symbol.size}")
        
        for child in scope.children:
            self._print_scope(child, indent + 1)


class TypeChecker:
    """类型检查器"""
    
    @staticmethod
    def are_compatible(type1: DataType, type2: DataType) -> bool:
        """检查两个类型是否兼容"""
        # 完全相同
        if type1 == type2:
            return True
        
        # 数值类型之间的兼容性
        numeric_types = {DataType.INT, DataType.FLOAT, DataType.CHAR}
        if type1 in numeric_types and type2 in numeric_types:
            return True
        
        return False
    
    @staticmethod
    def can_cast(from_type: DataType, to_type: DataType) -> bool:
        """检查是否可以进行类型转换"""
        # 数值类型之间可以转换
        numeric_types = {DataType.INT, DataType.FLOAT, DataType.CHAR}
        if from_type in numeric_types and to_type in numeric_types:
            return True
        
        # 指针类型转换
        if from_type == DataType.POINTER or to_type == DataType.POINTER:
            return True
        
        return from_type == to_type
    
    @staticmethod
    def get_result_type(type1: DataType, type2: DataType, operator: str) -> DataType:
        """获取运算结果类型"""
        # 浮点数优先级最高
        if type1 == DataType.FLOAT or type2 == DataType.FLOAT:
            return DataType.FLOAT
        
        # 整数运算
        if type1 == DataType.INT or type2 == DataType.INT:
            return DataType.INT
        
        # 字符运算
        if type1 == DataType.CHAR and type2 == DataType.CHAR:
            # 字符算术运算结果为整数
            if operator in ['+', '-', '*', '/', '%']:
                return DataType.INT
            return DataType.CHAR
        
        return type1


def string_to_data_type(type_str: str) -> DataType:
    """将字符串转换为DataType"""
    type_map = {
        'int': DataType.INT,
        'float': DataType.FLOAT,
        'char': DataType.CHAR,
        'void': DataType.VOID,
    }
    return type_map.get(type_str, DataType.INT)


def main():
    """测试符号表"""
    symbol_table = SymbolTable()
    
    # 定义全局变量
    symbol_table.define_symbol("global_var", SymbolType.VARIABLE, DataType.INT, 1, 1)
    
    # 进入函数作用域
    symbol_table.enter_scope("main")
    
    # 定义函数参数
    symbol_table.define_symbol("argc", SymbolType.PARAMETER, DataType.INT, 2, 1)
    symbol_table.define_symbol("argv", SymbolType.PARAMETER, DataType.POINTER, 2, 15)
    
    # 定义局部变量
    symbol_table.define_symbol("local_var", SymbolType.VARIABLE, DataType.FLOAT, 3, 5)
    symbol_table.define_symbol("arr", SymbolType.ARRAY, DataType.INT, 4, 5, size=10)
    
    # 进入块作用域
    symbol_table.enter_scope("block")
    symbol_table.define_symbol("block_var", SymbolType.VARIABLE, DataType.CHAR, 5, 10)
    
    # 查找符号
    print("Looking up 'global_var':", symbol_table.lookup_symbol("global_var"))
    print("Looking up 'local_var':", symbol_table.lookup_symbol("local_var"))
    print("Looking up 'block_var':", symbol_table.lookup_symbol("block_var"))
    
    # 退出作用域
    symbol_table.exit_scope()
    symbol_table.exit_scope()
    
    # 打印符号表
    symbol_table.print_symbol_table()


if __name__ == "__main__":
    main()
