"""水印内容生成模块。

使用 reportlab 生成带透明度的水印 overlay PDF 页，
支持平铺 (tiled) 和居中大号 (centered) 两种模式。
"""

from io import BytesIO

from reportlab.lib.colors import Color, toColor
from reportlab.pdfgen import canvas


def _parse_color(color_str: str) -> Color:
    """解析颜色字符串为 reportlab Color 对象。

    支持格式：'#888888', '#888', 'gray', 'red', 'rgb(128,128,128)' 等。

    Args:
        color_str: 颜色字符串

    Returns:
        reportlab Color 对象
    """
    try:
        return toColor(color_str)
    except ValueError:
        # 解析失败，默认灰色
        return Color(0.53, 0.53, 0.53)


def _estimate_text_width(text: str, font_size: float) -> float:
    """估算文字宽度，使用 Unicode East Asian Width 属性精准判断。

    宽字符 (W/F/A) 约占 1em，窄字符 (H/Na/N) 约占 0.55em。
    """
    import unicodedata

    width = 0
    for ch in text:
        ea = unicodedata.east_asian_width(ch)
        if ea in ("W", "F", "A"):  # Wide / Fullwidth / Ambiguous
            width += font_size
        else:
            width += font_size * 0.55
    return width


def generate_watermark_overlay(
    page_width: float,
    page_height: float,
    text: str,
    mode: str = "tiled",
    font_name: str = "ChineseFont",
    font_size: float | None = None,
    opacity: float = 0.15,
    rotation: float = 45.0,
    color_str: str = "#888888",
    spacing: float = 2.0,
) -> BytesIO:
    """生成单页水印 overlay PDF，返回内存中的 PDF 数据。

    Args:
        page_width: 目标页面宽度 (pt)
        page_height: 目标页面高度 (pt)
        text: 水印文字内容
        mode: 水印模式 — 'tiled' (平铺) 或 'centered' (居中)
        font_name: 已注册的 reportlab 字体名称
        font_size: 字号 (pt)，为 None 时自动计算
        opacity: 透明度，0.0(完全透明) ~ 1.0(完全不透明)
        rotation: 文字旋转角度 (度)
        color_str: 颜色字符串，如 '#888888'
        spacing: 平铺间距系数 (1=紧凑, 2=正常, 3=稀疏)

    Returns:
        包含单页水印 PDF 的 BytesIO 对象
    """
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=(page_width, page_height))
    c.setPageSize((page_width, page_height))

    # 设置文字颜色 (含透明度)
    base_color = _parse_color(color_str)
    fill_color = Color(base_color.red, base_color.green, base_color.blue, alpha=opacity)
    c.setFillColor(fill_color)
    c.setStrokeColor(fill_color)

    if mode == "tiled":
        _draw_tiled(c, text, font_name, font_size, opacity, rotation, page_width, page_height, spacing)
    elif mode == "centered":
        _draw_centered(c, text, font_name, font_size, opacity, rotation, page_width, page_height)
    else:
        raise ValueError(f"不支持的水印模式: '{mode}'，可选 'tiled' 或 'centered'")

    c.save()
    buffer.seek(0)
    return buffer


def _draw_tiled(
    c: canvas.Canvas,
    text: str,
    font_name: str,
    font_size: float | None,
    opacity: float,
    rotation: float,
    page_width: float,
    page_height: float,
    spacing: float = 2.0,
) -> None:
    """在 Canvas 上绘制平铺水印。

    文字按网格排列，相邻行交错偏移，整体以指定角度旋转。
    spacing 控制间距: 1=紧凑, 2=正常, 3=稀疏。
    """
    import math

    # 自动计算字号：页面宽度的 1/40 ~ 1/30，但至少 12pt
    if font_size is None:
        font_size = max(12, min(page_width / 35, page_height / 35))

    c.setFont(font_name, font_size)

    text_width = _estimate_text_width(text, font_size)

    # 网格间距×spacing 系数: 横向=文字宽+额外间距, 纵向=字号×行距
    gap_x = text_width + font_size * 2.5 * spacing
    gap_y = font_size * 4.0 * spacing

    # 补偿旋转：覆盖区域需向外扩展
    diag = math.sqrt(page_width ** 2 + page_height ** 2)
    extend = diag * 0.5

    start_x = -extend
    start_y = -extend
    end_x = page_width + extend
    end_y = page_height + extend

    # 绘制文字
    row = 0
    y = start_y
    while y < end_y:
        # 偶数行偏移半个间距，形成交错效果
        offset_x = (gap_x / 2) if row % 2 == 1 else 0
        x = start_x + offset_x
        while x < end_x:
            c.saveState()
            # 平移到绘制位置
            c.translate(x, y)
            c.rotate(rotation)
            c.drawString(0, 0, text)
            c.restoreState()
            x += gap_x
        y += gap_y
        row += 1


def _draw_centered(
    c: canvas.Canvas,
    text: str,
    font_name: str,
    font_size: float | None,
    opacity: float,
    rotation: float,
    page_width: float,
    page_height: float,
) -> None:
    """在 Canvas 上绘制居中大号水印。

    文字位于页面正中央，以指定角度旋转。
    字号受旋转后文字包围盒约束，确保完整可见。
    """
    import math

    text_len = len(text)
    short_side = min(page_width, page_height)

    if font_size is None:
        # 计算旋转后包围盒: (text_len * fs) 为水平, fs 为垂直
        # 旋转 θ 后，投影到水平和垂直方向:
        #   h_extent = text_len * fs * |cos θ| + fs * |sin θ|
        #   v_extent = text_len * fs * |sin θ| + fs * |cos θ|
        # 两个方向都不超过页面尺寸，取交集得到最大字号
        rad = math.radians(rotation)
        cos_r = abs(math.cos(rad))
        sin_r = abs(math.sin(rad))

        # 解: fs ≤ page_width  / (text_len * cos_r + sin_r)
        #     fs ≤ page_height / (text_len * sin_r + cos_r)
        max_by_width = page_width / (text_len * cos_r + sin_r)
        max_by_height = page_height / (text_len * sin_r + cos_r)

        font_size = min(max_by_width, max_by_height)
        # 上限: 短边的 1/3，避免单个字占满半页
        font_size = min(font_size, short_side / 3)

    c.setFont(font_name, font_size)

    text_width = _estimate_text_width(text, font_size)

    center_x = page_width / 2
    center_y = page_height / 2

    c.saveState()
    c.translate(center_x, center_y)
    c.rotate(rotation)
    # 文字从旋转后的原点开始，居中偏移
    c.drawString(-text_width / 2, -font_size / 2, text)
    c.restoreState()
