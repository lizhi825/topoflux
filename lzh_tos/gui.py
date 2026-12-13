# -*- coding: utf-8 -*-
"""LZH-TOS 桌面图形演示界面（Tkinter）。"""
from __future__ import annotations
import csv
import json
from pathlib import Path
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import numpy as np
from .core import CoupledOptimizer, TopologyProblem


class LzhTosApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("TopoFlux | LZH-TOS 智构热拓扑")
        self.geometry("1100x760")
        self.minsize(880, 600)
        self.result = None
        self.problem = None
        self.brand_dir = Path(__file__).resolve().parents[1] / "assets" / "topoflux-logo"
        self._brand_image = None
        self._icon_image = None
        self._apply_window_icon()
        self._build()

    def _apply_window_icon(self):
        for name in ("topoflux-tile-512.png", "topoflux-icon-512.png"):
            path = self.brand_dir / name
            if not path.exists():
                continue
            try:
                self._icon_image = tk.PhotoImage(file=str(path))
                self.iconphoto(True, self._icon_image)
                return
            except tk.TclError:
                continue

    def _build(self):
        self.columnconfigure(1, weight=1); self.rowconfigure(0, weight=1)
        panel = ttk.Frame(self, padding=14); panel.grid(row=0, column=0, sticky="ns")
        view = ttk.Frame(self, padding=12); view.grid(row=0, column=1, sticky="nsew")
        view.columnconfigure(0, weight=1); view.rowconfigure(1, weight=1)
        brand_dir = self.brand_dir
        logo_path = brand_dir / "topoflux-logo.png"
        if logo_path.exists():
            try:
                self._brand_image = tk.PhotoImage(file=str(logo_path))
                ttk.Label(panel, image=self._brand_image).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 4))
            except tk.TclError:
                ttk.Label(panel, text="TopoFlux", font=("Segoe UI", 22, "bold")).grid(row=0, column=0, columnspan=2, sticky="w")
        else:
            ttk.Label(panel, text="TopoFlux", font=("Segoe UI", 22, "bold")).grid(row=0, column=0, columnspan=2, sticky="w")
        ttk.Label(panel, text="LZH-TOS · 智构热拓扑联合优化").grid(row=1, column=0, columnspan=2, sticky="w", pady=(2, 16))
        defaults = {"nx":"48", "ny":"28", "iterations":"60", "volume":"0.35", "filter":"2.0", "structure":"0.55", "thermal":"0.45"}
        self.vars = {k: tk.StringVar(value=v) for k, v in defaults.items()}
        labels = [("X 单元数", "nx"), ("Y 单元数", "ny"), ("迭代步数", "iterations"), ("目标体积分数", "volume"), ("滤波半径", "filter"), ("结构权重", "structure"), ("散热权重", "thermal")]
        for row, (label, key) in enumerate(labels, 2):
            ttk.Label(panel, text=label).grid(row=row, column=0, sticky="w", pady=4)
            ttk.Entry(panel, textvariable=self.vars[key], width=16).grid(row=row, column=1, sticky="ew", padx=(10, 0), pady=4)
        self.run_btn = ttk.Button(panel, text="开始联合优化", command=self._start)
        self.run_btn.grid(row=9, column=0, columnspan=2, sticky="ew", pady=(16, 5))
        self.save_btn = ttk.Button(panel, text="导出结果…", command=self._save, state="disabled")
        self.save_btn.grid(row=10, column=0, columnspan=2, sticky="ew")
        self.progress = ttk.Progressbar(panel, mode="indeterminate", length=230)
        self.progress.grid(row=11, column=0, columnspan=2, sticky="ew", pady=12)
        self.status = tk.StringVar(value="填写参数后开始计算。")
        ttk.Label(panel, textvariable=self.status, wraplength=240).grid(row=12, column=0, columnspan=2, sticky="w")
        self.metric_text = tk.StringVar(value="结构柔度：—\n热目标：—\n体积分数：—\n耗时：—")
        ttk.Label(panel, textvariable=self.metric_text, justify="left", wraplength=240).grid(row=13, column=0, columnspan=2, sticky="w", pady=18)
        self.fig = Figure(figsize=(8, 5), dpi=100, constrained_layout=True, facecolor="#0E1116")
        self.ax1, self.ax2 = self.fig.subplots(1, 2)
        self.fig.suptitle("TopoFlux  |  LZH-TOS", color="#F5F7FA", fontsize=14, fontweight="bold")
        self.ax1.set_title("TopoFlux density"); self.ax2.set_title("TopoFlux temperature")
        self.canvas = FigureCanvasTkAgg(self.fig, master=view)
        self.canvas.get_tk_widget().grid(row=1, column=0, sticky="nsew")
        self.log = tk.Text(view, height=8, wrap="word"); self.log.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        ttk.Label(view, text="TopoFlux · TOPOLOGY + THERMAL", foreground="#8B5FD6").grid(row=0, column=0, sticky="e")
        self.log.insert("end", "共享密度场：结构柔度和散热目标同步优化。\n"); self.log.configure(state="disabled")

    def _start(self):
        try:
            a = {k: float(v.get()) for k, v in self.vars.items()}
            if int(a["nx"]) < 6 or int(a["ny"]) < 6 or int(a["iterations"]) < 1:
                raise ValueError("网格边长至少为 6，迭代数必须为正。")
            if not 0 < a["volume"] < 1 or a["filter"] < .5:
                raise ValueError("体积分数须为 0~1，滤波半径至少 0.5。")
            if a["structure"] < 0 or a["thermal"] < 0 or a["structure"] + a["thermal"] == 0:
                raise ValueError("目标权重必须非负且至少一个大于 0。")
        except Exception as exc:
            messagebox.showerror("参数检查", str(exc)); return
        self.run_btn.configure(state="disabled"); self.save_btn.configure(state="disabled")
        self.progress.start(12); self.status.set("正在组装有限元并迭代优化…")
        threading.Thread(target=self._work, args=(a,), daemon=True).start()

    def _work(self, a):
        try:
            p = TopologyProblem.cantilever_hot(int(a["nx"]), int(a["ny"]), multi_load=True)
            r = CoupledOptimizer(p, volume_fraction=a["volume"], filter_radius=a["filter"], structural_weight=a["structure"], thermal_weight=a["thermal"], iterations=int(a["iterations"])).run()
            self.after(0, lambda: self._done(p, r))
        except Exception as exc:
            self.after(0, lambda: self._failed(str(exc)))

    def _failed(self, text):
        self.progress.stop(); self.run_btn.configure(state="normal"); self.status.set("计算结束：" + text)
        messagebox.showerror("计算错误", text)

    def _done(self, p, r):
        self.progress.stop(); self.run_btn.configure(state="normal"); self.save_btn.configure(state="normal")
        self.problem, self.result = p, r
        self.ax1.clear(); self.ax2.clear()
        self.ax1.imshow(r.density.T, origin="lower", cmap="gray_r", vmin=0, vmax=1, interpolation="nearest")
        self.ax1.set_title("密度场 | 1=实体", color="#F5F7FA"); self.ax1.set_xlabel("X 单元", color="#F5F7FA"); self.ax1.set_ylabel("Y 单元", color="#F5F7FA")
        im = self.ax2.imshow(r.temperature.T, origin="lower", cmap="inferno", interpolation="nearest")
        self.ax2.set_title("温度场 | 相对温升", color="#F5F7FA"); self.ax2.set_xlabel("X 节点", color="#F5F7FA"); self.ax2.set_ylabel("Y 节点", color="#F5F7FA")
        for axis in (self.ax1, self.ax2):
            axis.set_facecolor("#0E1116"); axis.tick_params(colors="#F5F7FA")
            for spine in axis.spines.values(): spine.set_color("#38404D")
        bar = self.fig.colorbar(im, ax=self.ax2, shrink=.78)
        bar.ax.yaxis.set_tick_params(color="#F5F7FA")
        for label in bar.ax.get_yticklabels(): label.set_color("#F5F7FA")
        brand = Path(__file__).resolve().parents[1] / "assets" / "topoflux-logo" / "topoflux-logo-dark.png"
        if brand.exists():
            try:
                from PIL import Image, ImageTk
                image = Image.open(brand).convert("RGBA")
                image.thumbnail((190, 54))
                self._result_logo = ImageTk.PhotoImage(image)
                self._logo_artist = self.fig.figimage(self._result_logo, xo=735, yo=485, zorder=12)
            except Exception:
                pass
        self.canvas.draw_idle()
        m = r.metrics
        self.metric_text.set(f"结构柔度：{m['compliance']:.5g}\n热目标：{m['thermal_objective']:.5g}\n体积分数：{m['volume_fraction']:.4f}\n最高温度：{m['temperature_max']:.5g}\n耗时：{m['elapsed_s']:.3f} s")
        self.status.set(f"完成：{int(m['iterations'])} 轮，{int(m['design_cells'])} 个设计单元。")
        self.log.configure(state="normal"); self.log.insert("end", json.dumps(m, ensure_ascii=False) + "\n"); self.log.see("end"); self.log.configure(state="disabled")

    def _save(self):
        if self.result is None: return
        folder = filedialog.askdirectory(title="选择结果文件夹")
        if not folder: return
        out = Path(folder) / "TopoFlux-LZH-TOS-result"; out.mkdir(parents=True, exist_ok=True)
        r = self.result
        np.save(out / "density.npy", r.density.astype(np.float32)); np.save(out / "temperature.npy", r.temperature.astype(np.float32))
        (out / "metrics.json").write_text(json.dumps(r.metrics, ensure_ascii=False, indent=2), encoding="utf-8")
        with (out / "history.csv").open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=r.history[0].keys()); w.writeheader(); w.writerows(r.history)
        self.fig.savefig(out / "overview.png", dpi=180)
        messagebox.showinfo("结果已导出", str(out))


def main():
    LzhTosApp().mainloop()

if __name__ == "__main__":
    main()
