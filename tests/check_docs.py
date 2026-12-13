# -*- coding: utf-8 -*-
"""检查文档里的图片引用和 project_map.json 是否有效（文档自检工具）。"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ["README.md", "assets/brand/BRAND.md", "docs/algorithm.md", "docs/benchmark_notes.md", "docs/AI_CONTEXT.md"]
PATTERN = re.compile(r'(?:src|srcset)="([^"]+)"|!\[[^\]]*\]\(([^)\s]+)\)')


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    broken = []
    checked = 0
    for name in DOCS:
        path = ROOT / name
        if not path.exists():
            broken.append(f"{name}: 文件不存在")
            continue
        text = path.read_text(encoding="utf-8")
        # 代码块里的示例路径不是真实引用，先剥掉再做校验。
        text = re.sub(r"```.*?```", "", text, flags=re.S)
        for match in PATTERN.finditer(text):
            ref = (match.group(1) or match.group(2)).split()[0]
            if ref.startswith(("http://", "https://", "#")):
                continue
            checked += 1
            if not (path.parent / ref).resolve().exists():
                broken.append(f"{name} -> {ref}")
    data = json.loads((ROOT / "project_map.json").read_text(encoding="utf-8"))
    print(f"project_map.json OK: {len(data['files'])} files, {len(data['commands'])} commands")
    print(f"image refs checked: {checked}")
    if broken:
        print("broken refs:")
        for item in broken:
            print("  " + item)
        return 1
    print("all local image references resolve")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
