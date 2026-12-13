# TopoFlux 品牌资产

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../topoflux-logo/topoflux-logo-dark.svg">
    <img src="../topoflux-logo/topoflux-logo.svg" alt="TopoFlux" width="420">
  </picture>
</p>

## 命名

| 项目 | 写法 |
|---|---|
| 主品牌 | TopoFlux |
| 求解器 | LZH-TOS |
| 组合标识 | **TopoFlux \| LZH-TOS** |
| 中文描述 | 智构热拓扑联合优化 |
| 界面窗口标题 | `TopoFlux \| LZH-TOS 智构热拓扑` |

## 品牌色

| 名称 | HEX | 用途 |
|---|---|---|
| 深墨黑 | `#0E1116` | 深色画布、图表背景 |
| 电光蓝 | `#2F6FDE` | 结构与求解器强调 |
| 流光紫 | `#8B5FD6` | 联合目标、交互高亮 |
| 热焰橙 | `#FF6A3D` | 温度、热点、警示 |
| 云白 | `#F5F7FA` | 深色底文字 |

主渐变按 蓝 → 紫 → 橙（`#2F6FDE` → `#8B5FD6` → `#FF6A3D`）走；热场图沿用高对比 inferno 色带以保证数值可读性，密度场图使用品牌渐变。

## Logo 变体

| 变体 | 文件 | 预览 |
|---|---|---|
| 主版 SVG | `topoflux-logo.svg` | <img src="../topoflux-logo/topoflux-logo.svg" width="260"> |
| 主版 PNG | `topoflux-logo.png` | <img src="../topoflux-logo/topoflux-logo.png" width="260"> |
| 深色版 SVG | `topoflux-logo-dark.svg` | <img src="../topoflux-logo/topoflux-logo-dark.svg" width="260"> |
| 深色版 PNG | `topoflux-logo-dark.png` | <img src="../topoflux-logo/topoflux-logo-dark.png" width="260"> |
| 应用图标 SVG | `topoflux-icon.svg` | <img src="../topoflux-logo/topoflux-icon.svg" width="96"> |
| 应用图标 PNG（512 / 1024） | `topoflux-icon-512.png`、`topoflux-icon-1024.png` | <img src="../topoflux-logo/topoflux-icon-512.png" width="96"> |
| 图块 SVG | `topoflux-tile.svg` | <img src="../topoflux-logo/topoflux-tile.svg" width="96"> |
| 图块 PNG 512 | `topoflux-tile-512.png` | <img src="../topoflux-logo/topoflux-tile-512.png" width="96"> |
| 图形标记 | `mark.svg` | <img src="../topoflux-logo/mark.svg" width="96"> |

## 使用规则

- 深色界面（GUI、深色图表、深色 README 主题）使用 `topoflux-logo-dark.*`；浅色背景使用 `topoflux-logo.*`。
- 应用窗口图标、任务栏、角落水印使用 `topoflux-tile-512.png` 或 `topoflux-icon-512.png`。
- 只做等比缩放，不拉伸、不旋转、不改渐变方向、不给 Logo 加描边或阴影。
- Logo 周围留白不少于图形高度的 0.5 倍。
- 导出图表时，水印 Logo 宽度不超过画布宽度的 12%。
- Markdown 中深/浅色自适应写法：

```html
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/topoflux-logo/topoflux-logo-dark.svg">
  <img src="assets/topoflux-logo/topoflux-logo.svg" alt="TopoFlux" width="420">
</picture>
```

## 在项目中的落点

| 位置 | 使用方式 |
|---|---|
| `README.md` | 顶部自适应 Logo、图标条、效果预览图 |
| `lzh_tos/gui.py` | 窗口图标 + 侧栏 Logo + 图表水印 |
| `examples/run_coupled_demo.py` | 深色品牌图表 + 右上角 Logo 水印 |
| `examples/make_figures.py` | 品牌渐变密度图、品牌色曲线 |
| `docs/images/` | 文档插图源文件 |

原始资产来自用户提供的 `TopoFlux-logo.zip`，全部文件保留在 `assets/topoflux-logo/`。
