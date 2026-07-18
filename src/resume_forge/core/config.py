"""
配置管理
========

统一管理 LLM 服务商、生成参数、Agentic 迭代策略等配置。
支持从环境变量 / .env 文件加载，也可通过代码直接构造。
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv


# 各服务商的默认 Base URL（OpenAI 兼容端点）
_DEFAULT_BASE_URLS: dict[str, str] = {
    "openai": "https://api.openai.com/v1",
    "deepseek": "https://api.deepseek.com/v1",
    "qwen": "https://dashscope.aliyuncs.com/compatible-mode/v1",
    "custom": "",
}

_DEFAULT_MODELS: dict[str, str] = {
    "openai": "gpt-4o-mini",
    "deepseek": "deepseek-chat",
    "qwen": "qwen-plus",
    "custom": "gpt-4o-mini",
}


@dataclass
class LLMConfig:
    """LLM 服务商配置。"""

    provider: str = "deepseek"
    api_key: str = ""
    base_url: str = ""
    model: str = "deepseek-chat"
    temperature: float = 0.7
    max_tokens: int = 4096

    def __post_init__(self) -> None:
        # 根据服务商补全默认值
        if not self.base_url and self.provider in _DEFAULT_BASE_URLS:
            self.base_url = _DEFAULT_BASE_URLS[self.provider]
        if not self.model and self.provider in _DEFAULT_MODELS:
            self.model = _DEFAULT_MODELS[self.provider]

    @property
    def is_configured(self) -> bool:
        """是否已配置有效密钥。"""
        return bool(self.api_key)


@dataclass
class AgentConfig:
    """Agentic 多轮优化配置。"""

    max_iterations: int = 3          # 最大自我审视轮数
    target_score: float = 85.0       # 达到此匹配度即提前停止
    generate_variants: int = 2       # 每轮生成的候选版本数（用于择优）


@dataclass
class Settings:
    """全局配置容器。"""

    llm: LLMConfig = field(default_factory=LLMConfig)
    agent: AgentConfig = field(default_factory=AgentConfig)
    output_dir: Path = Path("./output")
    log_level: str = "INFO"

    @property
    def output_dir_str(self) -> str:
        return str(self.output_dir)


def load_settings(env_path: str | Path | None = None) -> Settings:
    """从 .env 文件与环境变量加载配置。

    Parameters
    ----------
    env_path : .env 文件路径，默认为当前目录下的 .env

    Returns
    -------
    Settings
        已填充的配置对象。
    """
    if env_path is None:
        env_path = Path(".env")
    load_dotenv(env_path)

    provider = os.getenv("LLM_PROVIDER", "deepseek").lower()

    llm = LLMConfig(
        provider=provider,
        api_key=os.getenv("LLM_API_KEY", ""),
        base_url=os.getenv("LLM_BASE_URL", "") or _DEFAULT_BASE_URLS.get(provider, ""),
        model=os.getenv("LLM_MODEL", "") or _DEFAULT_MODELS.get(provider, ""),
        temperature=float(os.getenv("LLM_TEMPERATURE", "0.7")),
        max_tokens=int(os.getenv("LLM_MAX_TOKENS", "4096")),
    )

    agent = AgentConfig(
        max_iterations=int(os.getenv("AGENT_MAX_ITERATIONS", "3")),
        target_score=float(os.getenv("AGENT_TARGET_SCORE", "85")),
        generate_variants=int(os.getenv("AGENT_GENERATE_VARIANTS", "2")),
    )

    output_dir = Path(os.getenv("OUTPUT_DIR", "./output"))
    log_level = os.getenv("LOG_LEVEL", "INFO").upper()

    return Settings(llm=llm, agent=agent, output_dir=output_dir, log_level=log_level)
