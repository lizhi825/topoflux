# -*- coding: utf-8 -*-
"""从二维密度结果导出闭合厚片 STL；相邻实心单元共用表面顶点。"""
import argparse
from pathlib import Path
import sys
import numpy as np
import trimesh


def _utf8_console() -> None:
    """避免 Windows cp1252 控制台在输出中文时崩溃。"""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def voxel_surface(solid, pitch, thickness):
    """将平面单元挤出为单层体素并显式提取外表面，生成共边闭合网格。"""
    nx, ny = solid.shape
    z0, z1 = -thickness / 2.0, thickness / 2.0
    # 四边形顶点绕序保证法向朝外。
    directions = [
        (-1, 0, 0, [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)]),
        (1, 0, 0, [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)]),
        (0, -1, 0, [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)]),
        (0, 1, 0, [(0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)]),
        (0, 0, -1, [(0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)]),
        (0, 0, 1, [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]),
    ]
    vertices, faces, lookup = [], [], {}

    def vertex(x, y, z):
        point = (round(x * pitch, 9), round(y * pitch, 9), round(z0 if z == 0 else z1, 9))
        idx = lookup.get(point)
        if idx is None:
            idx = len(vertices); lookup[point] = idx; vertices.append(point)
        return idx

    for i, j in np.argwhere(solid):
        for dx, dy, dz, corners in directions:
            if dz == 0:
                ni, nj = i + dx, j + dy
                if 0 <= ni < nx and 0 <= nj < ny and solid[ni, nj]:
                    continue
            quad = [vertex(i + x, j + y, z) for x, y, z in corners]
            faces.extend(((quad[0], quad[1], quad[2]), (quad[0], quad[2], quad[3])))
    return trimesh.Trimesh(vertices=np.asarray(vertices), faces=np.asarray(faces), process=True)


def main():
    _utf8_console()
    ap = argparse.ArgumentParser(description="LZH-TOS density-to-STL exporter")
    ap.add_argument("density", type=Path, nargs="?", default=Path("results/demo/density.npy"))
    ap.add_argument("--threshold", type=float, default=.5)
    ap.add_argument("--pitch", type=float, default=1.0, help="每单元边长")
    ap.add_argument("--thickness", type=float, default=2.0, help="厚片厚度")
    ap.add_argument("--out", type=Path, default=Path("results/demo/lzh_tos_design.stl"))
    args = ap.parse_args()
    rho = np.load(args.density)
    if rho.ndim != 2 or args.pitch <= 0 or args.thickness <= 0:
        raise ValueError("输入应为二维密度场，pitch 和 thickness 均须为正数")
    solid = rho >= args.threshold
    if not solid.any():
        raise ValueError("当前阈值下没有实体单元")
    mesh = voxel_surface(solid, args.pitch, args.thickness)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    mesh.export(args.out)
    print(f"STL: {args.out} | watertight={mesh.is_watertight} | 实体单元: {int(solid.sum())} | 体积: {float(solid.sum()*args.pitch**2*args.thickness):.4g}")
    print("该文件是栅格薄片预览；工程制造前应按实际外形、孔位及工艺细化并复核。")


if __name__ == "__main__":
    main()
