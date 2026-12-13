# -*- coding: utf-8 -*-
"""生成文档用图表：基准密度对比图与目标收敛曲线。

输入为 `examples/benchmark.py` 的输出；先运行基准再运行本脚本。
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib import font_manager
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

INK, BLUE, VIOLET, ORANGE, WHITE = "#0E1116", "#2F6FDE", "#8B5FD6", "#FF6A3D", "#F5F7FA"
CASE_STYLE = {
    "structure_only": ("纯结构优化", BLUE),
    "thermal_only": ("纯散热优化", ORANGE),
    "joint_55_45": ("联合优化 55/45", VIOLET),
}
DENSITY_CMAP = LinearSegmentedColormap.from_list("topoflux", [INK, BLUE, VIOLET, ORANGE])


def _utf8_console() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def _cjk_available() -> bool:
    for name in ("Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "Source Han Sans SC"):
        if any(name.lower() in f.name.lower() for f in font_manager.fontManager.ttflist):
            plt.rcParams["font.sans-serif"] = [name]
            plt.rcParams["axes.unicode_minus"] = False
            return True
    plt.rcParams["font.sans-serif"] = ["DejaVu Sans"]
    return False


def _style(ax):
    ax.set_facecolor(INK)
    ax.tick_params(colors=WHITE, labelsize=9)
    for spine in ax.spines.values():
        spine.set_color("#38404D")
    ax.grid(color="#2A303B", linewidth=0.6, alpha=0.9)


def _read_history(path: Path):
    with path.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    return {k: np.array([float(r[k]) for r in rows]) for k in rows[0]}


def benchmark_cases(out_dir: Path, bench: Path, cjk: bool) -> Path:
    summary = json.loads((bench / "summary.json").read_text(encoding="utf-8"))
    runs = summary["runs"]
    fig, axes = plt.subplots(1, len(runs), figsize=(13.2, 4.4), constrained_layout=True, facecolor=INK)
    for ax, run in zip(np.atleast_1d(axes), runs):
        name = run["case"]
        label, color = CASE_STYLE.get(name, (name, BLUE))
        rho = np.load(bench / f"{name}_density.npy").astype(float)
        ax.imshow(rho.T, origin="lower", cmap=DENSITY_CMAP, vmin=0, vmax=1, interpolation="nearest")
        title = label if cjk else name.replace("_", " ")
        ax.set_title(title, color=WHITE, fontsize=12, fontweight="bold")
        ax.set_xlabel("x cell" if not cjk else "x 单元", color=WHITE, fontsize=9)
        ax.set_ylabel("y cell" if not cjk else "y 单元", color=WHITE, fontsize=9)
        ax.set_xticks([]); ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_color(color); spine.set_linewidth(1.6)
        note = f"C={run['compliance']:.4g}\nQ={run['thermal_objective']:.4g}\nVf={run['volume_fraction']:.3f}"
        ax.text(0.03, 0.97, note, transform=ax.transAxes, va="top", ha="left", color=WHITE,
                fontsize=8.5, family="DejaVu Sans",
                bbox=dict(boxstyle="round,pad=0.35", facecolor="#0B0E13", edgecolor=color, alpha=0.85))
    fig.suptitle("TopoFlux | LZH-TOS  ·  density fields at equal volume fraction",
                 color=WHITE, fontsize=14, fontweight="bold")
    path = out_dir / "benchmark_cases.png"
    fig.savefig(path, dpi=170, facecolor=INK)
    plt.close(fig)
    return path


def convergence(out_dir: Path, bench: Path, cjk: bool) -> Path:
    fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.4), constrained_layout=True, facecolor=INK)
    for key in ("structure_only", "thermal_only", "joint_55_45"):
        path = bench / f"{key}_history.csv"
        if not path.exists():
            continue
        hist = _read_history(path)
        label, color = CASE_STYLE[key]
        if not cjk:
            label = key.replace("_", " ")
        it = hist["iteration"]
        axes[0].plot(it, hist["compliance"], color=color, linewidth=1.9, label=label)
        axes[1].plot(it, hist["thermal_objective"], color=color, linewidth=1.9, label=label)
    for ax, title, ylabel in zip(
        axes,
        ("compliance / relative units" if not cjk else "结构柔度（相对单位）",
         "thermal objective / relative units" if not cjk else "热目标（相对单位）"),
        ("C", "Q"),
    ):
        _style(ax)
        ax.set_yscale("log")
        ax.set_title(title, color=WHITE, fontsize=12, fontweight="bold")
        ax.set_xlabel("iteration" if not cjk else "迭代步", color=WHITE)
        ax.set_ylabel(ylabel, color=WHITE)
        leg = ax.legend(facecolor="#11151C", edgecolor="#38404D", labelcolor=WHITE, fontsize=9)
        leg.get_frame().set_alpha(0.9)
    fig.suptitle("TopoFlux | LZH-TOS  ·  convergence history",
                 color=WHITE, fontsize=14, fontweight="bold")
    path = out_dir / "convergence.png"
    fig.savefig(path, dpi=170, facecolor=INK)
    plt.close(fig)
    return path


def main() -> None:
    _utf8_console()
    cjk = _cjk_available()
    bench = ROOT / "results" / "benchmark"
    if not (bench / "summary.json").exists():
        raise SystemExit("先运行 python examples/benchmark.py 生成基准数据")
    out_dir = ROOT / "docs" / "images"
    out_dir.mkdir(parents=True, exist_ok=True)
    for path in (benchmark_cases(out_dir, bench, cjk), convergence(out_dir, bench, cjk)):
        print(f"figure: {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
