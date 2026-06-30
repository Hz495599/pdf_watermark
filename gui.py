#!/usr/bin/env python3
"""PDF 水印工具 — 桌面 GUI 界面。

基于 tkinter，零额外依赖。直接复用 watermark 核心包。
双击运行或命令行: python gui.py
"""

import sys
import threading
from pathlib import Path

# 确保能导入同目录下的 watermark 包
sys.path.insert(0, str(Path(__file__).resolve().parent))

from watermark.applier import apply_watermark


# ---------- 颜色常量 ----------
BG_COLOR = "#F5F5F5"
FRAME_BG = "#FFFFFF"
ACCENT = "#1A73E8"
TEXT_COLOR = "#202124"
SUB_TEXT = "#5F6368"
SUCCESS_COLOR = "#1E8E3E"
ERROR_COLOR = "#D93025"


def build_gui():
    """构建并返回主窗口。"""
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox

    root = tk.Tk()
    root.title("PDF 水印工具")
    root.geometry("560x680")
    root.resizable(True, True)
    root.configure(bg=BG_COLOR)

    # 设置全局字体
    default_font = ("Microsoft YaHei UI", 10)
    title_font = ("Microsoft YaHei UI", 13, "bold")
    heading_font = ("Microsoft YaHei UI", 10, "bold")
    root.option_add("*Font", default_font)

    # ---------- 样式 ----------
    style = ttk.Style()
    style.theme_use("clam")
    style.configure("TFrame", background=BG_COLOR)
    style.configure("Card.TFrame", background=FRAME_BG)
    style.configure("TLabel", background=BG_COLOR, foreground=TEXT_COLOR)
    style.configure("Card.TLabel", background=FRAME_BG, foreground=TEXT_COLOR)
    style.configure("Heading.TLabel", font=heading_font, background=FRAME_BG, foreground=TEXT_COLOR)
    style.configure("Sub.TLabel", foreground=SUB_TEXT, background=BG_COLOR)
    style.configure("TRadiobutton", background=FRAME_BG, foreground=TEXT_COLOR)
    style.configure("TButton", font=default_font, padding=6)
    style.configure("Process.TButton", font=("Microsoft YaHei UI", 12, "bold"),
                    background=ACCENT, foreground="white")
    style.configure("Horizontal.TScale", background=FRAME_BG)

    # ---------- 变量 ----------
    input_file = tk.StringVar()
    output_file = tk.StringVar()
    watermark_text = tk.StringVar(value="仅供办理业务使用")
    mode_var = tk.StringVar(value="tiled")
    opacity_var = tk.DoubleVar(value=0.15)
    rotation_var = tk.DoubleVar(value=45)
    font_size_var = tk.StringVar(value="")
    spacing_var = tk.DoubleVar(value=2.0)
    color_var = tk.StringVar(value="#888888")
    status_var = tk.StringVar(value="就绪")
    status_color = tk.StringVar(value=SUB_TEXT)

    processing = False

    # ---------- 辅助函数 ----------
    def pick_input():
        path = filedialog.askopenfilename(
            title="选择 PDF 文件",
            filetypes=[("PDF 文件", "*.pdf"), ("所有文件", "*.*")],
        )
        if path:
            input_file.set(path)
            # 自动生成输出路径
            p = Path(path)
            output_file.set(str(p.parent / f"{p.stem}_watermarked.pdf"))

    def pick_output():
        path = filedialog.asksaveasfilename(
            title="保存水印 PDF 到…",
            defaultextension=".pdf",
            filetypes=[("PDF 文件", "*.pdf")],
            initialfile=Path(input_file.get()).stem + "_watermarked.pdf" if input_file.get() else "",
        )
        if path:
            output_file.set(path)

    def update_opacity_label(_=None):
        opacity_label.config(text=f"{opacity_var.get():.2f}")

    def update_rotation_label(_=None):
        rotation_label.config(text=f"{int(rotation_var.get())}°")

    def update_color_preview(*_):
        c = color_var.get().strip()
        try:
            if not c.startswith("#"):
                c = "#" + c
            if len(c) == 7:
                color_preview.configure(bg=c)
        except Exception:
            color_preview.configure(bg="#888888")

    def set_status(text, color=SUB_TEXT):
        status_var.set(text)
        status_color.set(color)

    def do_process():
        nonlocal processing
        if processing:
            return

        # 校验
        in_pdf = input_file.get().strip()
        if not in_pdf:
            messagebox.showwarning("提示", "请先选择 PDF 文件")
            return
        if not Path(in_pdf).exists():
            messagebox.showerror("错误", f"文件不存在:\n{in_pdf}")
            return

        text = watermark_text.get().strip()
        if not text:
            messagebox.showwarning("提示", "请输入水印文字")
            return

        out_pdf = output_file.get().strip()
        if not out_pdf:
            messagebox.showwarning("提示", "请指定输出路径")
            return

        # 解析字号 (空则自动)
        fs = None
        fs_str = font_size_var.get().strip()
        if fs_str:
            try:
                fs = float(fs_str)
                if fs <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showwarning("提示", "字号请输入正数，或留空自动计算")
                return

        processing = True
        btn_process.configure(state="disabled", text="处理中…")
        set_status("正在生成水印…", ACCENT)

        def _run():
            nonlocal processing
            try:
                result = apply_watermark(
                    input_path=in_pdf,
                    output_path=out_pdf,
                    text=text,
                    mode=mode_var.get(),
                    font_path=None,
                    font_size=fs,
                    opacity=opacity_var.get(),
                    rotation=rotation_var.get(),
                    color=color_var.get().strip(),
                    spacing=spacing_var.get(),
                )
                root.after(0, lambda: _done(result))
            except Exception as e:
                root.after(0, lambda: _fail(str(e)))
            finally:
                processing = False

        threading.Thread(target=_run, daemon=True).start()

    def _done(result_path):
        btn_process.configure(state="normal", text="▶ 添加水印")
        set_status(f"✅ 完成 → {result_path}", SUCCESS_COLOR)
        messagebox.showinfo("完成", f"水印已添加，保存至:\n{result_path}")

    def _fail(err_msg):
        btn_process.configure(state="normal", text="▶ 添加水印")
        set_status(f"❌ 失败: {err_msg}", ERROR_COLOR)
        messagebox.showerror("处理失败", err_msg)

    # ========== 布局 ==========
    main = ttk.Frame(root, style="TFrame")
    main.pack(fill="both", expand=True, padx=16, pady=12)

    # --- 标题 ---
    ttk.Label(main, text="PDF 文字水印", font=title_font,
              background=BG_COLOR, foreground=TEXT_COLOR).pack(anchor="w", pady=(0, 10))

    # ---------- 辅助：卡片容器 ----------
    def _make_card(parent, title_text):
        """创建一个白色卡片 Frame，带标题。"""
        card = ttk.Frame(parent, style="Card.TFrame", relief="solid", borderwidth=1)
        ttk.Label(card, text=title_text, style="Heading.TLabel").pack(
            anchor="w", padx=12, pady=(10, 4))
        return card

    # ---------- 卡片1: PDF 文件 ----------
    card_file = _make_card(main, "📄 PDF 文件")
    card_file.pack(fill="x", pady=(0, 8))
    row_file = ttk.Frame(card_file, style="Card.TFrame")
    row_file.pack(fill="x", padx=12, pady=(2, 10))
    ttk.Entry(row_file, textvariable=input_file, font=default_font).pack(
        side="left", fill="x", expand=True)
    ttk.Button(row_file, text="浏览…", command=pick_input).pack(side="left", padx=(6, 0))

    # ---------- 卡片2: 水印文字 ----------
    card_text = _make_card(main, "✏️ 水印文字")
    card_text.pack(fill="x", pady=(0, 8))
    ttk.Entry(card_text, textvariable=watermark_text,
              font=("Microsoft YaHei UI", 11)).pack(fill="x", padx=12, pady=(2, 10))

    # ---------- 卡片3: 水印模式 ----------
    card_mode = _make_card(main, "🎯 水印模式")
    card_mode.pack(fill="x", pady=(0, 8))
    mf = ttk.Frame(card_mode, style="Card.TFrame")
    mf.pack(fill="x", padx=12, pady=(2, 10))
    ttk.Radiobutton(mf, text="平铺  (文字密布页面，防裁剪)",
                    variable=mode_var, value="tiled").pack(anchor="w")
    ttk.Radiobutton(mf, text="居中大号  (页面中央大字)",
                    variable=mode_var, value="centered").pack(anchor="w", pady=(4, 0))

    # ---------- 卡片4: 水印参数 ----------
    card_params = _make_card(main, "⚙️ 水印参数")
    card_params.pack(fill="x", pady=(0, 8))

    # 透明度行
    opacity_row = ttk.Frame(card_params, style="Card.TFrame")
    opacity_row.pack(fill="x", padx=12, pady=(4, 2))
    ttk.Label(opacity_row, text="透明度", style="Card.TLabel", width=8).pack(side="left")
    opacity_label = ttk.Label(opacity_row, text="0.15", style="Card.TLabel", width=5)
    scale_op = ttk.Scale(opacity_row, from_=0.01, to=0.50, variable=opacity_var,
                         orient="horizontal", command=update_opacity_label, length=260)
    scale_op.pack(side="left", padx=(8, 8))
    opacity_label.pack(side="left")
    ttk.Label(opacity_row, text="越小越透明", style="Sub.TLabel",
              background=FRAME_BG).pack(side="left", padx=(8, 0))

    # 旋转角度行
    rot_row = ttk.Frame(card_params, style="Card.TFrame")
    rot_row.pack(fill="x", padx=12, pady=(8, 2))
    ttk.Label(rot_row, text="旋转角度", style="Card.TLabel", width=8).pack(side="left")
    rotation_label = ttk.Label(rot_row, text="45°", style="Card.TLabel", width=5)
    scale_rot = ttk.Scale(rot_row, from_=0, to=90, variable=rotation_var,
                          orient="horizontal", command=update_rotation_label, length=260)
    scale_rot.pack(side="left", padx=(8, 8))
    rotation_label.pack(side="left")

    # 字号行
    fs_row = ttk.Frame(card_params, style="Card.TFrame")
    fs_row.pack(fill="x", padx=12, pady=(8, 2))
    ttk.Label(fs_row, text="字号", style="Card.TLabel", width=8).pack(side="left")
    ttk.Entry(fs_row, textvariable=font_size_var, width=8, font=default_font).pack(
        side="left", padx=(8, 4))
    ttk.Label(fs_row, text="pt  (留空则自动计算)", style="Sub.TLabel",
              background=FRAME_BG).pack(side="left")

    # 间距行 (仅平铺模式)
    def update_spacing_label(_=None):
        labels = {1: "紧凑", 2: "正常", 3: "稀疏"}
        v = int(spacing_var.get())
        spacing_display.config(text=labels.get(v, str(v)))

    spacing_row = ttk.Frame(card_params, style="Card.TFrame")
    spacing_row.pack(fill="x", padx=12, pady=(8, 2))
    ttk.Label(spacing_row, text="密度", style="Card.TLabel", width=8).pack(side="left")
    scale_sp = ttk.Scale(spacing_row, from_=1, to=3, variable=spacing_var,
                         orient="horizontal", command=update_spacing_label, length=260)
    scale_sp.pack(side="left", padx=(8, 8))
    spacing_display = ttk.Label(spacing_row, text="正常", style="Card.TLabel", width=5)
    spacing_display.pack(side="left")
    ttk.Label(spacing_row, text="1紧凑 < 2正常 < 3稀疏", style="Sub.TLabel",
              background=FRAME_BG).pack(side="left", padx=(8, 0))

    # 颜色行
    color_row = ttk.Frame(card_params, style="Card.TFrame")
    color_row.pack(fill="x", padx=12, pady=(8, 10))
    ttk.Label(color_row, text="颜色", style="Card.TLabel", width=8).pack(side="left")
    ttk.Entry(color_row, textvariable=color_var, width=10, font=default_font).pack(
        side="left", padx=(8, 4))
    color_var.trace_add("write", update_color_preview)
    color_preview = tk.Label(color_row, text="   ", bg="#888888", relief="solid",
                             borderwidth=1, width=3)
    color_preview.pack(side="left", padx=(4, 0))
    ttk.Label(color_row, text=' 如 #888888 / #CC0000 / gray', style="Sub.TLabel",
              background=FRAME_BG).pack(side="left")

    # ---------- 卡片5: 输出路径 ----------
    card_out = _make_card(main, "💾 输出路径")
    card_out.pack(fill="x", pady=(0, 8))
    row_out = ttk.Frame(card_out, style="Card.TFrame")
    row_out.pack(fill="x", padx=12, pady=(2, 10))
    ttk.Entry(row_out, textvariable=output_file, font=default_font).pack(
        side="left", fill="x", expand=True)
    ttk.Button(row_out, text="另存…", command=pick_output).pack(side="left", padx=(6, 0))

    # ---------- 处理按钮 ----------
    btn_process = ttk.Button(main, text="▶ 添加水印", style="Process.TButton",
                             command=do_process)
    btn_process.pack(fill="x", pady=(6, 6))

    # ---------- 状态栏 ----------
    status_frame = ttk.Frame(main, style="TFrame")
    status_frame.pack(fill="x")
    status_lbl = tk.Label(status_frame, textvariable=status_var, fg=SUB_TEXT,
                          bg=BG_COLOR, font=default_font, anchor="w", justify="left")
    status_lbl.pack(side="left", fill="x", expand=True)

    def _sync_status_color(*_):
        try:
            status_lbl.configure(fg=status_color.get())
        except Exception:
            pass

    status_color.trace_add("write", _sync_status_color)

    # 键盘快捷键: Ctrl+Enter 触发处理
    root.bind("<Control-Return>", lambda e: do_process())

    # 居中窗口
    root.update_idletasks()
    w, h = root.winfo_width(), root.winfo_height()
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    x, y = (sw - w) // 2, (sh - h) // 2
    root.geometry(f"+{x}+{y}")

    return root


if __name__ == "__main__":
    root = build_gui()
    root.mainloop()
