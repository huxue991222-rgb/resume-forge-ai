"""
日志配置
========

统一的 logging 配置，支持 Rich 美化输出。
"""

from __future__ import annotations

import logging

from rich.logging import RichHandler


def setup_logger(level: str = "INFO") -> logging.Logger:
    """配置并返回根 logger。"""
    handler = RichHandler(
        rich_tracebacks=True,
        show_path=False,
        markup=True,
    )
    logging.basicConfig(
        level=level.upper(),
        format="%(message)s",
        datefmt="[%X]",
        handlers=[handler],
    )
    # 降低第三方库噪声
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("openai").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    return logging.getLogger("resume_forge")
