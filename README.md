# TopoFlux | LZH-TOS — 智构热拓扑联合优化

**TopoFlux | LZH-TOS** 是面向结构散热构件的 Python 拓扑优化工具。TopoFlux 为品牌标识，LZH-TOS 为求解器名称；结构和温度方程共享一个密度场，在同一体积分数下联合改进承载柔度和热响应。

> 品牌规范：[BRAND.md](assets/brand/BRAND.md) · 官方 Logo 文件位于 `assets/topoflux-logo/`。
>
> AI 项目入口：先读根目录 [AGENTS.md](AGENTS.md) 与 [`docs/AI_CONTEXT.md`](docs/AI_CONTEXT.md)。工具可读取 [`project_map.json`](project_map.json) 获取机器可读的代码地图、命令和数据约定。

> v0.1.0 · Python 3.10+ · MIT · 个人开发标识：LZH-TOS

![TopoFlux 密度场与温度场](docs/images/overview.png)

## 快速开始

使用 Python 3.10+ 环境，依赖为 NumPy、SciPy、Matplotlib（Tkinter 为标准库；部分精简 Python 环境需单独安装 Tk）。已预装这些依赖时可直接启动：

```powershell
python -m pip install numpy scipy matplotlib
```

运行命令行演示：

```powershell
python examples\run_coupled_demo.py --nx 32 --ny 18 --iterations 25
```

打开桌面界面：

```powershell
python run_gui.py
```

输出位于 `results/demo/`：

- `density.npy`：材料密度场，0 为空、1 为实体。
- `temperature.npy`：相对温升节点场。
- `history.csv`：每轮柔度、热目标、体积分数、灰度率、最高温度、惩罚参数和密度变化。
- `metrics.json`：最终指标。
- `overview.png`：密度场和温度场图。

导出带厚度的网格 STL 预览（默认按密度阈值 0.5）：

```powershell
python examples\export_mesh.py results\demo\density.npy --threshold 0.5 --pitch 1.0 --thickness 2.0
```

Windows 双击快速启动：`start_lzh_tos.bat`。首次启动会检测 NumPy/SciPy/Matplotlib 并提示安装缺少的 Python 依赖。

## 可运行快速演示

```powershell
python examples\run_coupled_demo.py --nx 16 --ny 10 --iterations 8 --out results\smoke
python tests\run_checks.py
```

等预算对照（结构目标、热目标、联合目标；含阈值 0.5 的实体密度复算）：

```powershell
python examples\benchmark.py
```

## Python API

```python
from lzh_tos import CoupledOptimizer, TopologyProblem

problem = TopologyProblem.cantilever_hot(nx=48, ny=28, multi_load=True)
solver = CoupledOptimizer(
    problem,
    volume_fraction=0.35,
    filter_radius=2.0,
    structural_weight=0.55,
    thermal_weight=0.45,
    iterations=80,
)
result = solver.run()
print(result.metrics)
```

## 方法概览

结构刚度与热导率均采用 SIMP 密度幂律插值；四节点有限元分别求平面应力位移和二维导热温度。设计变量经过加权密度滤波和连续 Heaviside 投影。结构柔度和热源加权温度按各自初始值归一化，再按用户权重组合。OC 乘子二分直接控制投影后的实际体积分数。

热边界使用可优化暴露度代理：单元周围的空域增多时，对流散热项增大。该代理适用于早期拓扑筛选，最终尺寸与热性能须用实际单位、材料参数、接触热阻及 CFD/实验复核。

## 给其他 AI 工具的项目上下文

仓库根目录包含 `AGENTS.md`（AI 修改约定）、`docs/AI_CONTEXT.md`（架构与数值不变量）和 `project_map.json`（JSON 格式组件/接口/命令/输出地图）。新的 AI 编程会话建议先读取这三份文件，再修改核心代码。

## 项目结构

```text
assets/topoflux-logo/       TopoFlux 官方 Logo、图标和 SVG
assets/brand/BRAND.md       品牌配色和 Logo 使用规范
AGENTS.md                   AI 编码代理的项目指引
project_map.json            项目机器可读地图

- `lzh_tos/core.py`：有限元与耦合优化核心
- `lzh_tos/gui.py`：桌面参数与结果可视化
- `examples/run_coupled_demo.py`：命令行演示与结果导出
- `examples/benchmark.py`：等预算目标对照
- `examples/export_mesh.py`：阈值密度场到闭合 STL 网格
- `start_lzh_tos.bat`：Windows 快速启动
- `tests/`：数值与有限差分核验
- `docs/algorithm.md`：算法结构与设计说明
- `docs/source_review.md`：用户资料的算法分析记录
- `docs/benchmark_notes.md`：对照设置与复现数据
```

## 许可与来源

本仓库是独立编写的 LZH-TOS 实现，不将参考项目的源码、项目名、作者、原始标识或代码注释纳入本发布目录。新增代码使用 MIT License，见 `LICENSE`。参考项目的原始许可证及各自义务应以其原仓库文件为准；本仓库不包含第三方代码副本。
