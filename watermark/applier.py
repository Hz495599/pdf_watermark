"""水印叠加模块。

将生成的水印 overlay PDF 叠加到目标 PDF 的每一页上。
"""

import logging
from pathlib import Path

from pypdf import PdfReader, PdfWriter

from .fonts import register_font
from .generator import generate_watermark_overlay

logger = logging.getLogger(__name__)


def apply_watermark(
    input_path: str,
    output_path: str,
    text: str,
    mode: str = "tiled",
    font_path: str | None = None,
    font_size: float | None = None,
    opacity: float = 0.15,
    rotation: float = 45.0,
    color: str = "#888888",
    spacing: float = 2.0,
) -> str:
    """给 PDF 文件的每一页添加文字水印。

    Args:
        input_path: 输入 PDF 文件路径
        output_path: 输出 PDF 文件路径
        text: 水印文字内容
        mode: 水印模式 — 'tiled' (平铺) 或 'centered' (居中大号)
        font_path: 字体文件路径，为 None 时自动检测系统字体
        font_size: 水印字号 (pt)，为 None 时根据页面自动计算
        opacity: 透明度 0.0~1.0
        rotation: 文字旋转角度 (度)，通常 30°~60°
        color: 水印颜色，如 '#888888'
        spacing: 平铺间距系数 (1=紧凑, 2=正常, 3=稀疏)

    Returns:
        输出文件的绝对路径

    Raises:
        FileNotFoundError: 输入文件不存在
        ValueError: 参数无效
    """
    input_path = str(Path(input_path).resolve())

    if not Path(input_path).exists():
        raise FileNotFoundError(f"输入文件不存在: {input_path}")

    if not text.strip():
        raise ValueError("水印文字不能为空")

    # 注册字体
    font_name = register_font(font_path)

    # 读取原 PDF
    reader = PdfReader(input_path)
    writer = PdfWriter()

    total_pages = len(reader.pages)

    logger.info(f"处理文件: {input_path}")
    logger.info(f"  页数: {total_pages}")
    logger.info(f"  水印模式: {mode}")
    logger.info(f"  水印文字: {text}")
    logger.info(f"  透明度: {opacity}")
    logger.info(f"  旋转角度: {rotation}°")

    for i, page in enumerate(reader.pages):
        # 获取页面尺寸
        mediabox = page.mediabox
        page_width = float(mediabox.width)
        page_height = float(mediabox.height)

        # 生成水印 overlay
        overlay_buffer = generate_watermark_overlay(
            page_width=page_width,
            page_height=page_height,
            text=text,
            mode=mode,
            font_name=font_name,
            font_size=font_size,
            opacity=opacity,
            rotation=rotation,
            color_str=color,
            spacing=spacing,
        )

        # 读取 overlay PDF 并叠加
        overlay_reader = PdfReader(overlay_buffer)
        overlay_page = overlay_reader.pages[0]

        # 将水印 overlay 合并到当前页 (over=True 确保水印在上层)
        page.merge_page(overlay_page, over=True)
        writer.add_page(page)

        logger.debug(f"  第 {i + 1}/{total_pages} 页处理完成")

    # 写入输出文件
    output_path = str(Path(output_path).resolve())
    with open(output_path, "wb") as f:
        writer.write(f)

    logger.info(f"水印添加完成: {output_path}")
    return output_path


def apply_watermark_batch(
    input_dir: str,
    output_dir: str,
    text: str,
    mode: str = "tiled",
    font_path: str | None = None,
    font_size: float | None = None,
    opacity: float = 0.15,
    rotation: float = 45.0,
    color: str = "#888888",
    spacing: float = 2.0,
) -> list[str]:
    """批量处理目录下的所有 PDF 文件。

    Args:
        input_dir: 输入目录路径
        output_dir: 输出目录路径
        text: 水印文字
        mode: 水印模式
        font_path: 字体路径
        font_size: 字号
        opacity: 透明度
        rotation: 旋转角度
        color: 颜色

    Returns:
        所有输出文件路径列表
    """
    input_dir = Path(input_dir)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    pdf_files = sorted(input_dir.glob("*.pdf")) + sorted(input_dir.glob("*.PDF"))

    if not pdf_files:
        logger.warning(f"目录中没有找到 PDF 文件: {input_dir}")
        return []

    results = []
    for pdf_file in pdf_files:
        output_path = output_dir / f"{pdf_file.stem}_watermarked.pdf"
        try:
            result = apply_watermark(
                input_path=str(pdf_file),
                output_path=str(output_path),
                text=text,
                mode=mode,
                font_path=font_path,
                font_size=font_size,
                opacity=opacity,
                rotation=rotation,
                color=color,
                spacing=spacing,
            )
            results.append(result)
        except Exception as e:
            logger.error(f"处理 {pdf_file} 时出错: {e}")

    logger.info(f"批量处理完成: {len(results)}/{len(pdf_files)} 个文件成功")
    return results
