"""中文字体查找与注册模块。

在 Windows 系统中自动检测可用的中文字体并注册到 reportlab。
"""

import os
import sys
from pathlib import Path

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# 已注册字体名称 (reportlab 内部使用)
_REGISTERED_FONT_NAME = None

# Windows 中文字体候选列表 (按优先级排序)
_WIN_FONT_CANDIDATES = [
    # (字体文件相对路径, 注册名称, 显示名)
    ("msyh.ttc", "MSYH", "微软雅黑"),
    ("msyhbd.ttc", "MSYH-Bold", "微软雅黑粗体"),
    ("simsun.ttc", "SimSun", "宋体"),
    ("simhei.ttf", "SimHei", "黑体"),
    ("simkai.ttf", "KaiTi", "楷体"),
    ("simfang.ttf", "FangSong", "仿宋"),
]

# macOS/Linux 中文字体候选
_MAC_FONT_CANDIDATES = [
    ("PingFang.ttc", "PingFang", "苹方"),
    ("Hiragino Sans GB.ttc", "Hiragino", "冬青黑体"),
    ("STHeiti Light.ttc", "STHeiti", "华文黑体"),
]

_LINUX_FONT_PATHS = [
    "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
]


def _get_windows_font_dir() -> Path:
    """获取 Windows 字体目录。"""
    windir = os.environ.get("WINDIR", r"C:\Windows")
    return Path(windir) / "Fonts"


def _find_font_path(font_filename: str) -> Path | None:
    """根据文件名在系统字体目录中查找字体完整路径。"""
    if sys.platform == "win32":
        font_dir = _get_windows_font_dir()
        candidate = font_dir / font_filename
        if candidate.exists():
            return candidate
    elif sys.platform == "darwin":
        for base in [
            Path("/System/Library/Fonts"),
            Path("/Library/Fonts"),
            Path.home() / "Library/Fonts",
        ]:
            candidate = base / font_filename
            if candidate.exists():
                return candidate
            # 也尝试 Supplementary 目录 (PingFang 等在此)
            supplementary = base / "Supplementary"
            candidate = supplementary / font_filename
            if candidate.exists():
                return candidate
    return None


def _find_linux_font() -> Path | None:
    """在 Linux 上查找可用中文字体。"""
    for path_str in _LINUX_FONT_PATHS:
        p = Path(path_str)
        if p.exists():
            return p
    return None


def detect_chinese_font() -> str:
    """自动检测系统中可用的中文字体文件路径。

    Returns:
        字体文件的完整路径，如果未找到则返回空字符串。
    """
    # 1. Windows
    if sys.platform == "win32":
        for filename, _, _ in _WIN_FONT_CANDIDATES:
            path = _find_font_path(filename)
            if path:
                return str(path)

    # 2. macOS
    if sys.platform == "darwin":
        for filename, _, _ in _MAC_FONT_CANDIDATES:
            path = _find_font_path(filename)
            if path:
                return str(path)

    # 3. Linux
    if sys.platform.startswith("linux"):
        path = _find_linux_font()
        if path:
            return str(path)

    return ""


def get_registered_font_name() -> str | None:
    """返回已注册到 reportlab 的字体名称，若未注册则返回 None。"""
    global _REGISTERED_FONT_NAME
    return _REGISTERED_FONT_NAME


def register_font(font_path: str | None = None) -> str:
    """注册中文字体到 reportlab，返回注册后的字体名称。

    Args:
        font_path: 字体文件路径。为 None 时自动检测系统字体。

    Returns:
        reportlab 中使用的字体名称。

    Raises:
        FileNotFoundError: 找不到可用的中文字体。
    """
    global _REGISTERED_FONT_NAME

    # 如果已经注册过，直接返回
    if _REGISTERED_FONT_NAME is not None:
        return _REGISTERED_FONT_NAME

    # 确定字体路径
    if font_path is None:
        font_path = detect_chinese_font()

    if not font_path or not Path(font_path).exists():
        raise FileNotFoundError(
            "未找到可用的中文字体。请使用 --font 参数指定字体文件路径。\n"
            "Windows 常见路径: C:\\Windows\\Fonts\\msyh.ttc (微软雅黑)\n"
            "Windows 常见路径: C:\\Windows\\Fonts\\simsun.ttc (宋体)"
        )

    font_path = str(Path(font_path).resolve())
    font_name = "ChineseFont"

    try:
        # TTC 文件需要指定 subfontIndex (通常 0 即可)
        pdfmetrics.registerFont(TTFont(font_name, font_path, subfontIndex=0))
        _REGISTERED_FONT_NAME = font_name
    except Exception:
        # 某些 ttf 文件可能不需要 subfontIndex
        pdfmetrics.registerFont(TTFont(font_name, font_path))
        _REGISTERED_FONT_NAME = font_name

    return _REGISTERED_FONT_NAME
