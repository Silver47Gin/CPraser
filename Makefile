# C编译器 Makefile

# Python解释器
PYTHON = python

# 主程序
MAIN = main.py

# 测试程序
TEST = tests.py

# 示例目录
EXAMPLES_DIR = examples

# 输出目录
OUTPUT_DIR = output

.PHONY: all test clean examples help

# 默认目标
all: help

# 显示帮助信息
help:
	@echo "C编译器 (Python实现)"
	@echo ""
	@echo "可用目标:"
	@echo "  test       - 运行测试套件"
	@echo "  examples   - 编译所有示例程序"
	@echo "  clean      - 清理生成的文件"
	@echo "  help       - 显示此帮助信息"
	@echo ""
	@echo "使用方法:"
	@echo "  $(PYTHON) $(MAIN) <source.c>          - 编译C源文件"
	@echo "  $(PYTHON) $(MAIN) <source.c> -o <out> - 输出到文件"
	@echo "  $(PYTHON) $(MAIN) <source.c> -v       - 详细输出"

# 运行测试
test:
	@echo "运行测试套件..."
	$(PYTHON) $(TEST)

# 编译所有示例
examples: $(OUTPUT_DIR)
	@echo "编译示例程序..."
	@for file in $(EXAMPLES_DIR)/*.c; do \
		echo "编译 $$file..."; \
		$(PYTHON) $(MAIN) "$$file" -o "$(OUTPUT_DIR)/$$(basename $$file .c).s" || true; \
	done

# 创建输出目录
$(OUTPUT_DIR):
	mkdir -p $(OUTPUT_DIR)

# 清理生成的文件
clean:
	@echo "清理生成的文件..."
	rm -rf $(OUTPUT_DIR)
	rm -f *.s *.ir *.asm
	find . -name "*.pyc" -delete
	find . -name "__pycache__" -delete

# 创建示例文件
create-examples:
	$(PYTHON) $(MAIN) --create-examples

# 编译特定示例
factorial:
	$(PYTHON) $(MAIN) $(EXAMPLES_DIR)/factorial.c -v

fibonacci:
	$(PYTHON) $(MAIN) $(EXAMPLES_DIR)/fibonacci.c -v

array:
	$(PYTHON) $(MAIN) $(EXAMPLES_DIR)/array.c -v

hello:
	$(PYTHON) $(MAIN) $(EXAMPLES_DIR)/hello.c -v
