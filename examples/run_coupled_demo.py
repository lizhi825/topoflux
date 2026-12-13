# -*- coding: utf-8 -*-
"""LZH-TOS 快速演示：结构 + 散热联合优化。"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager

# 使用已安装的中文字体；没有时回退到英文轴标签。
for _font in ("Microsoft YaHei", "SimHei", "Noto Sans CJK SC"):
    if any(_font.lower() in f.name.lower() for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.sans-serif"] = [_font]
        plt.rcParams["axes.unicode_minus"] = False
        break
else:
    plt.rcParams["font.sans-serif"] = ["DejaVu Sans"]

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lzh_tos import CoupledOptimizer, TopologyProblem


def _utf8_console() -> None:
    """Windows 精简控制台默认 cp1252，中文输出会抛 UnicodeEncodeError。"""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def main() -> None:
    _utf8_console()
    ap = argparse.ArgumentParser(description="智构热拓扑联合优化演示")
    ap.add_argument("--nx", type=int, default=32)
    ap.add_argument("--ny", type=int, default=18)
    ap.add_argument("--iterations", type=int, default=25)
    ap.add_argument("--volume", type=float, default=0.35)
    ap.add_argument("--out", type=Path, default=ROOT / "results" / "demo")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    problem = TopologyProblem.cantilever_hot(args.nx, args.ny, multi_load=True)
    solver = CoupledOptimizer(
        problem,
        volume_fraction=args.volume,
        filter_radius=2.0,
        structural_weight=0.55,
        thermal_weight=0.45,
        iterations=args.iterations,
        tolerance=1.0e-3,
    )
    result = solver.run()
    np.save(args.out / "density.npy", result.density.astype(np.float32))
    np.save(args.out / "temperature.npy", result.temperature.astype(np.float32))
    with (args.out / "history.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=result.history[0].keys())
        writer.writeheader()
        writer.writerows(result.history)
    (args.out / "metrics.json").write_text(json.dumps(result.metrics, ensure_ascii=False, indent=2), encoding="utf-8")

    fig, ax = plt.subplots(1, 2, figsize=(12, 4.5), constrained_layout=True)
    fig.patch.set_facecolor("#0E1116")
    for _ax in ax:
        _ax.set_facecolor("#0E1116")
        _ax.tick_params(colors="#F5F7FA")
        for _spine in _ax.spines.values():
            _spine.set_color("#38404D")
    fig.suptitle("TopoFlux  |  LZH-TOS · Structural + Thermal Topology", color="#F5F7FA", fontsize=14, fontweight="bold")
    ax[0].imshow(result.density.T, origin="lower", cmap="gray_r", vmin=0, vmax=1, interpolation="nearest")
    ax[0].set_title("LZH-TOS 密度场", color="#F5F7FA")
    ax[0].set_xlabel("x 单元", color="#F5F7FA")
    ax[0].set_ylabel("y 单元", color="#F5F7FA")
    im = ax[1].imshow(result.temperature.T, origin="lower", cmap="inferno", interpolation="nearest")
    ax[1].set_title("温度场 / 相对温升", color="#F5F7FA")
    ax[1].set_xlabel("x 节点", color="#F5F7FA")
    ax[1].set_ylabel("y 节点", color="#F5F7FA")
    cbar = fig.colorbar(im, ax=ax[1], shrink=0.82)
    cbar.ax.yaxis.set_tick_params(color="#F5F7FA")
    plt.setp(cbar.ax.get_yticklabels(), color="#F5F7FA")
    brand_path = ROOT / "assets" / "topoflux-logo" / "topoflux-logo.png"
    if brand_path.exists():
        try:
            from PIL import Image
            logo = Image.open(brand_path).convert("RGBA")
            logo.thumbnail((250, 70))
            inset = fig.add_axes([0.805, 0.91, 0.17, 0.075], anchor="NE", zorder=10)
            inset.imshow(logo)
            inset.axis("off")
        except Exception:
            pass
    fig.savefig(args.out / "overview.png", dpi=180, facecolor=fig.get_facecolor())
    print(json.dumps(result.metrics, ensure_ascii=False, indent=2))
    print(f"结果目录：{args.out}")


if __name__ == "__main__":
    main()
