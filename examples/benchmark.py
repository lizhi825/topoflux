# -*- coding: utf-8 -*-
"""等网格、等迭代数下，验证结构/散热/联合目标的取舍。"""
from __future__ import annotations

import csv
import json
from pathlib import Path
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lzh_tos import CoupledOptimizer, TopologyProblem


def _utf8_console() -> None:
    """避免 Windows cp1252 控制台在输出中文时崩溃。"""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def _run(problem, ws, wt, iterations, volume, radius):
    return CoupledOptimizer(
        problem,
        volume_fraction=volume,
        filter_radius=radius,
        structural_weight=ws,
        thermal_weight=wt,
        iterations=iterations,
        tolerance=0.0,
    ).run()


def main():
    _utf8_console()
    out = ROOT / "results" / "benchmark"
    out.mkdir(parents=True, exist_ok=True)
    problem = TopologyProblem.cantilever_hot(nx=24, ny=14, multi_load=True)
    settings = {"nx": problem.nx, "ny": problem.ny, "volume_fraction": 0.35, "filter_radius": 2.0, "iterations": 18}
    cases = [("structure_only", 1.0, 0.0), ("thermal_only", 0.0, 1.0), ("joint_55_45", 0.55, 0.45)]
    results = []
    for name, ws, wt in cases:
        start = time.perf_counter()
        result = _run(problem, ws, wt, settings["iterations"], settings["volume_fraction"], settings["filter_radius"])
        entry = {
            "case": name,
            "structural_weight": ws,
            "thermal_weight": wt,
            "iterations": result.metrics["iterations"],
            "volume_fraction": result.metrics["volume_fraction"],
            "compliance": result.metrics["compliance"],
            "thermal_objective": result.metrics["thermal_objective"],
            "temperature_max": result.metrics["temperature_max"],
            "gray_fraction": result.metrics["gray_fraction"],
            "elapsed_s": time.perf_counter() - start,
        }
        results.append(entry)
        np.save(out / f"{name}_density.npy", result.density.astype(np.float32))
        with (out / f"{name}_history.csv").open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=result.history[0].keys())
            writer.writeheader()
            writer.writerows(result.history)
        print(json.dumps(entry, ensure_ascii=False))
    (out / "summary.json").write_text(json.dumps({"settings": settings, "runs": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    with (out / "summary.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)

    # 对照连续初始设计与结构/联合优化解，使用同一 0.5 阈值二值化。
    initial_rho = np.full((problem.nx, problem.ny), settings["volume_fraction"], dtype=float)
    initial_rho[problem.solid_mask] = 1.0
    initial_probe = CoupledOptimizer(problem, volume_fraction=0.35, filter_radius=2.0, iterations=1)
    c0, _, _ = initial_probe._structural(initial_rho, 3.0)
    j0, _, t0 = initial_probe._thermal(initial_rho, 3.0)
    # 固定阈值 0.5 二值化后再求解，检查最终结构与热场指标，不沿用优化中的连续密度状态。
    validation = [{"case": "initial_uniform", "threshold": 0.5,
                   "binary_volume_fraction": float(initial_rho[problem.design_mask].mean()),
                   "binary_compliance": float(c0), "binary_thermal_objective": float(j0),
                   "binary_temperature_max": float(t0.max())}]
    for entry in results:
        rho = np.load(out / f"{entry['case']}_density.npy").astype(float)
        rho[problem.design_mask] = (rho[problem.design_mask] >= 0.5).astype(float)
        rho[problem.solid_mask] = 1.0
        rho[problem.void_mask] = 0.0
        probe = CoupledOptimizer(problem, volume_fraction=0.35, filter_radius=2.0, iterations=1)
        c, _, _ = probe._structural(rho, 3.0)
        j, _, t = probe._thermal(rho, 3.0)
        validation.append({"case": entry["case"], "threshold": 0.5,
                           "binary_volume_fraction": float(rho[problem.design_mask].mean()),
                           "binary_compliance": float(c), "binary_thermal_objective": float(j),
                           "binary_temperature_max": float(t.max()),
                           "compliance_change_vs_initial_pct": float(100 * (c / c0 - 1)),
                           "thermal_change_vs_initial_pct": float(100 * (j / j0 - 1))})
    (out / "binary_validation.json").write_text(json.dumps(validation, ensure_ascii=False, indent=2), encoding="utf-8")
    print("二值化复算：")
    print(json.dumps(validation, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
