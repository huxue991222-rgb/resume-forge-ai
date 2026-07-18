# ============================================================
# ResumeForge AI — Makefile 便捷命令
# ============================================================

.PHONY: install dev test lint format clean run-example help

PYTHON ?= python

help:
	@echo "ResumeForge AI — 可用命令:"
	@echo "  make install      安装依赖（生产环境）"
	@echo "  make dev          安装开发依赖"
	@echo "  make run-example  运行示例"
	@echo "  make test         运行测试"
	@echo "  make lint         代码检查"
	@echo "  make format       格式化代码"
	@echo "  make clean        清理构建产物"

install:
	$(PYTHON) -m pip install -r requirements.txt
	$(PYTHON) -m pip install -e .

dev:
	$(PYTHON) -m pip install -r requirements.txt
	$(PYTHON) -m pip install -e ".[dev]"

run-example:
	$(PYTHON) examples/basic_usage.py

test:
	$(PYTHON) -m pytest -v

lint:
	$(PYTHON) -m ruff check src tests

format:
	$(PYTHON) -m ruff format src tests
	$(PYTHON) -m ruff check --fix src tests

clean:
	rm -rf build dist *.egg-info
	rm -rf src/*.egg-info
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type d -name .pytest_cache -exec rm -rf {} +
	find . -type d -name .mypy_cache -exec rm -rf {} +
	find . -type d -name .ruff_cache -exec rm -rf {} +
