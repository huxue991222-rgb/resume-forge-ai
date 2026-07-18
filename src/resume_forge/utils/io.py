"""
IO 辅助
=======

文件读写与路径处理的便捷函数。
"""

from __future__ import annotations

from pathlib import Path


def read_text(path: str | Path, encoding: str = "utf-8") -> str:
    """读取文本文件，自动处理编码。"""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"文件不存在: {p}")
    try:
        return p.read_text(encoding=encoding)
    except UnicodeDecodeError:
        return p.read_text(encoding="gbk", errors="ignore")


def ensure_dir(path: str | Path) -> Path:
    """确保目录存在，不存在则创建。"""
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def write_text(path: str | Path, text: str, encoding: str = "utf-8") -> Path:
    """写入文本文件。"""
    p = Path(path)
    ensure_dir(p.parent)
    p.write_text(text, encoding=encoding)
    return p
