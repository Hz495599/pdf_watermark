# PDF 文字水印工具

给 PDF 文件添加半透明文字水印的命令行工具，支持**平铺**和**居中大号**两种模式。

## 环境要求

- Python 3.10+
- Windows / macOS / Linux

## 安装

```bash
# 1. 克隆或下载项目
cd pdfAddWaterMark

# 2. 安装依赖
pip install -r requirements.txt
```

## 快速开始

```bash
# 平铺水印 (默认模式) — 身份证保护
python watermark.py 身份证扫描件_彩色.pdf --text "仅供办理银行业务使用"

# 居中大号水印
python watermark.py 身份证扫描件_彩色.pdf --text "仅供存档" --mode centered --opacity 0.08
```

## 命令行参数

| 参数 | 简写 | 说明 | 默认值 |
|------|------|------|--------|
| `input` | — | PDF 文件路径或目录 | (必填) |
| `--text` | `-t` | 水印文字 | (必填) |
| `--mode` | `-m` | 水印模式: `tiled`(平铺) / `centered`(居中) | `tiled` |
| `--opacity` | `-o` | 透明度 0.0~1.0 | `0.15` |
| `--rotation` | `-r` | 旋转角度 (度) | `45` |
| `--font-size` | `-s` | 字号 (pt)，不指定则自动计算 | 自动 |
| `--color` | `-c` | 水印颜色 (如 `#888888`) | `#888888` |
| `--font` | `-f` | 字体文件路径 | 自动检测 |
| `--output` | `-O` | 输出文件路径 | `原文件名_watermarked.pdf` |
| `--output-dir` | — | 批量输出目录 | `input/output/` |
| `--verbose` | `-v` | 显示详细日志 | 关闭 |

## 使用示例

```bash
# 1. 基本平铺水印
python watermark.py document.pdf --text "内部资料"

# 2. 居中大号水印 (适合证件扫描件)
python watermark.py 身份证扫描件_彩色.pdf --text "仅供存档" --mode centered --opacity 0.08

# 3. 自定义颜色和透明度
python watermark.py doc.pdf --text "机密文件" --mode tiled --opacity 0.1 --color "#CC0000"

# 4. 指定字体文件
python watermark.py doc.pdf --text "水印" --font C:/Windows/Fonts/simhei.ttf

# 5. 批量处理目录下所有 PDF
python watermark.py ./pdf_files --text "内部资料" --output-dir ./watermarked

# 6. 自定义旋转角度 (30° 更平缓)
python watermark.py doc.pdf --text "COPY" --rotation 30
```

## 水印模式对比

| 特性 | `tiled` (平铺) | `centered` (居中) |
|------|---------------|-------------------|
| 适用场景 | 多文字内容 PDF、报告 | 证件扫描件、单页文档 |
| 视觉效果 | 文字密布页面 | 单个大字居中 |
| 对抗裁剪 | ⭐⭐⭐ 强 | ⭐ 弱 |
| 文字可读性 | ⭐ 低干扰 | ⭐⭐⭐ 可能遮挡 |

## 项目结构

```
pdfAddWaterMark/
├── watermark.py              # CLI 入口
├── watermark/                # 核心包
│   ├── __init__.py
│   ├── generator.py          # 水印内容生成 (reportlab)
│   ├── applier.py            # 水印叠加到 PDF (pypdf)
│   └── fonts.py              # 中文字体检测与注册
├── requirements.txt
└── README.md
```

## 常见问题

**Q: 水印文字不显示或显示为方框?**
A: 字体不支持中文。使用 `--font` 指定中文字体，如：
```bash
python watermark.py doc.pdf --text "水印" --font C:/Windows/Fonts/msyh.ttc
```

**Q: 字号自动计算太小/太大?**
A: 使用 `--font-size` 手动指定，如 `--font-size 24`

**Q: 如何让水印更明显/更淡?**
A: 调整 `--opacity`：越大越明显 (默认 0.15)，如 `--opacity 0.3`
