#!/usr/bin/env python3
"""PDF 文字水印添加工具 — 命令行入口。

给 PDF 文件添加半透明文字水印，支持平铺和居中大号两种模式。

使用示例:
    # 平铺水印 (默认)
    python watermark.py 身份证.pdf --text "仅供办理银行业务使用"

    # 居中大号水印
    python watermark.py 身份证.pdf --text "仅供存档" --mode centered --opacity 0.1

    # 自定义参数
    python watermark.py doc.pdf --text "机密" --mode tiled --opacity 0.12 --rotation 30 --color "#ff0000"

    # 批量处理目录
    python watermark.py ./pdfs --text "内部资料" --output-dir ./output

    # 指定字体文件
    python watermark.py doc.pdf --text "水印" --font C:/Windows/Fonts/simhei.ttf
"""

import argparse
import logging
import sys
from pathlib import Path

# 将项目根目录加入 sys.path，确保能直接运行
sys.path.insert(0, str(Path(__file__).resolve().parent))

from watermark.applier import apply_watermark, apply_watermark_batch


def setup_logging(verbose: bool = False) -> None:
    """配置日志输出。"""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(message)s",
    )


def main():
    parser = argparse.ArgumentParser(
        description="给 PDF 文件添加半透明文字水印",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s 身份证.pdf --text "仅供办理银行业务使用"
  %(prog)s 身份证.pdf --text "仅供存档" --mode centered --opacity 0.1
  %(prog)s doc.pdf --text "机密" --mode tiled --opacity 0.12 --rotation 30
  %(prog)s ./pdfs --text "内部资料" --output-dir ./output
        """,
    )

    parser.add_argument(
        "input",
        help="输入 PDF 文件路径或包含 PDF 文件的目录",
    )

    parser.add_argument(
        "--text", "-t",
        required=True,
        help="水印文字内容 (必填)",
    )

    parser.add_argument(
        "--mode", "-m",
        choices=["tiled", "centered"],
        default="tiled",
        help="水印模式: tiled=平铺 (默认), centered=居中大号",
    )

    parser.add_argument(
        "--opacity", "-o",
        type=float,
        default=0.15,
        help="水印透明度 0.0~1.0 (默认: 0.15，越接近0越透明)",
    )

    parser.add_argument(
        "--rotation", "-r",
        type=float,
        default=45.0,
        help="文字旋转角度 (默认: 45度)",
    )

    parser.add_argument(
        "--font-size", "-s",
        type=float,
        default=None,
        help="水印字号 (pt)，不指定则根据页面自动计算",
    )

    parser.add_argument(
        "--spacing",
        type=float,
        default=2.0,
        help="平铺间距系数: 1=紧凑, 2=正常(默认), 3=稀疏 (仅平铺模式)",
    )

    parser.add_argument(
        "--color", "-c",
        default="#888888",
        help="水印颜色，支持十六进制 (默认: #888888 灰色)",
    )

    parser.add_argument(
        "--font", "-f",
        default=None,
        help="字体文件路径，不指定则自动检测系统中文字体",
    )

    parser.add_argument(
        "--output-dir",
        default=None,
        help="输出目录 (批量处理时使用，默认在输入目录下创建 output 子目录)",
    )

    parser.add_argument(
        "--output", "-O",
        default=None,
        help="输出文件路径 (单文件处理时使用，默认在原文件名后加 _watermarked)",
    )

    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="显示详细日志",
    )

    args = parser.parse_args()
    setup_logging(args.verbose)

    input_path = Path(args.input)

    # 判断是文件还是目录
    if input_path.is_dir():
        # 批量处理
        print(f"批量处理目录: {input_path}")
        output_dir = args.output_dir or str(input_path / "output")
        results = apply_watermark_batch(
            input_dir=str(input_path),
            output_dir=output_dir,
            text=args.text,
            mode=args.mode,
            font_path=args.font,
            font_size=args.font_size,
            opacity=args.opacity,
            rotation=args.rotation,
            color=args.color,
            spacing=args.spacing,
        )
        if results:
            print(f"\n[OK] 成功处理 {len(results)} 个文件，输出目录: {output_dir}")
            for r in results:
                print(f"  -> {r}")
        else:
            print("[WARN] 未找到可处理的 PDF 文件")
            sys.exit(1)
    else:
        # 单文件处理
        if not input_path.exists():
            print(f"[ERROR] 文件不存在: {input_path}")
            sys.exit(1)

        # 确定输出路径
        if args.output:
            output_path = args.output
        else:
            output_path = str(input_path.parent / f"{input_path.stem}_watermarked{input_path.suffix}")

        try:
            result = apply_watermark(
                input_path=str(input_path),
                output_path=output_path,
                text=args.text,
                mode=args.mode,
                font_path=args.font,
                font_size=args.font_size,
                opacity=args.opacity,
                rotation=args.rotation,
                color=args.color,
                spacing=args.spacing,
            )
            print(f"[OK] 水印添加完成: {result}")
        except FileNotFoundError as e:
            print(f"[ERROR] {e}")
            sys.exit(1)
        except ValueError as e:
            print(f"[ERROR] 参数错误: {e}")
            sys.exit(1)
        except Exception as e:
            print(f"[ERROR] 处理失败: {e}")
            if args.verbose:
                raise
            sys.exit(1)


if __name__ == "__main__":
    main()
