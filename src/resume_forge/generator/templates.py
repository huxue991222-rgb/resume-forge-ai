"""
简历模板与样式
==============

定义生成 Word 简历时使用的视觉样式：
- 配色方案（专业、克制、高端）
- 字体与字号
- 间距与对齐
- 板块标题样式

配色灵感来自高端商务简历：深蓝主色 + 灰色辅助 + 黑色正文。
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ColorScheme:
    """简历配色方案。"""

    primary: str = "1F3A5F"      # 深蓝（主色：姓名、标题）
    secondary: str = "4A6FA5"    # 中蓝（副标题、分割线）
    accent: str = "C9A227"       # 暗金（点缀：要点符号）
    dark: str = "2C2C2C"         # 近黑（正文）
    gray: str = "666666"         # 灰（日期、地点等次要信息）
    light_gray: str = "D9D9D9"   # 浅灰（分割线）


@dataclass(frozen=True)
class Typography:
    """字体排版。"""

    # 中英文字体（Word 中需保证系统存在）
    heading_font: str = "Calibri"
    body_font: str = "Calibri"
    # 中文字体
    cn_heading_font: str = "微软雅黑"
    cn_body_font: str = "微软雅黑"

    name_size: int = 22          # 姓名字号
    section_size: int = 13       # 板块标题
    title_size: int = 11         # 经历标题（公司+职位）
    body_size: int = 10          # 正文
    small_size: int = 9          # 次要信息


@dataclass(frozen=True)
class Layout:
    """页面布局。"""

    margin_top: float = 1.5      # cm
    margin_bottom: float = 1.5
    margin_left: float = 2.0
    margin_right: float = 2.0
    line_spacing: float = 1.15
    space_after_bullet: int = 4  # pt


# 预设主题
PROFESSIONAL = (ColorScheme(), Typography(), Layout())
ELEGANT = (
    ColorScheme(primary="2D2D2D", secondary="595959", accent="8B7355"),
    Typography(),
    Layout(),
)
MODERN = (
    ColorScheme(primary="0F4C5C", secondary="5F8B95", accent="E36414"),
    Typography(),
    Layout(),
)

THEMES = {
    "professional": PROFESSIONAL,
    "elegant": ELEGANT,
    "modern": MODERN,
}


def get_theme(name: str = "professional") -> tuple[ColorScheme, Typography, Layout]:
    """按名称获取主题。"""
    return THEMES.get(name, PROFESSIONAL)
