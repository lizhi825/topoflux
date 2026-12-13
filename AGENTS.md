# LZH-TOS 协作说明

适用于任何 AI 编程工具、自动化代理及人类贡献者。

## 项目身份与目标

- 主品牌：**TopoFlux**；求解器名称：**LZH-TOS**；界面和图表组合写法：**TopoFlux | LZH-TOS**。
- 品牌规范和用户提供的 Logo 位于 `assets/brand/BRAND.md`、`assets/topoflux-logo/`。
- 本项目为独立维护的开源代码库；新增源码使用 LZH-TOS API 标识，产品界面与视觉稿遵循 TopoFlux 品牌。
- 目标：结构与散热共享设计密度场，构造可复现、可验证的拓扑优化工作流。
- 默认回复语言和新增文档语言：简体中文；代码 API 和数据字段保持稳定、优先英文。

## 首次阅读

开始新任务前依次检查：

1. `README.md`：安装、入口、运行方式。
2. `docs/AI_CONTEXT.md`：架构、关键不变量、扩展约定。
3. `project_map.json`：文件、命令、输出和数据模型的机器可读地图。
4. 修改优化算法时阅读 `docs/algorithm.md` 和 `docs/benchmark_notes.md`。

## 运行环境与命令

- Python 3.10+。
- 依赖：NumPy、SciPy、Matplotlib、trimesh；Tkinter 用于桌面界面。
- 快速算例：`python examples/run_coupled_demo.py --nx 16 --ny 10 --iterations 8 --out results/smoke`。
- 数值检查：`python tests/run_checks.py`。
- 比较基准：`python examples/benchmark.py`。
- 图形界面：`python run_gui.py`。
- STL 导出：`python examples/export_mesh.py results/demo/density.npy --out results/demo/design.stl`。

算法改动应至少运行 `python tests/run_checks.py`；目标函数、灵敏度、滤波/投影、OC 体积或单元装配改动时，同时运行 `python examples/benchmark.py`。

## 结构与关键不变量

- `lzh_tos/core.py` 是数值核心；`lzh_tos/gui.py` 是界面。
- 单元密度以 C-order 扁平索引映射至二维数组 `(nx, ny)`；数组第一轴是 X，第二轴是 Y。
- 设计区、实体区、空区互斥。实体区密度恒为 1，空区密度恒为 0；只有设计区参加密度优化和目标体积分数。
- 力学自由度按节点交错排列 `[ux0, uy0, ux1, uy1, ...]`；每个四节点单元自由度矩阵为 8 项。
- 热学节点按 `node = x*(ny+1)+y` 编号。
- `loads` 形状为 `(2*(nx+1)*(ny+1), n_load_cases)`；热源形状为 `(nx, ny)`。
- 冷端节点在热方程里固定为零相对温升。
- 结构柔度、热响应是相对单位示例模型指标；不要将演示值解释成真实材料的 MPa、W 或 K。
- 结构/热灵敏度必须是完整链式导数；改动后用中心有限差分验证。
- 体积分数约束作用在滤波后的 Heaviside 投影密度上。更新后平均设计区密度应满足设定值，容差建议小于 `2e-6`。
- 二值化/网格导出结果需要重新评估体积和物理场，连续密度目标不能替代二值结构指标。

## 修改与输出约定

- 不把生成产物、缓存、用户数据或日志写进核心包目录；优化结果写在 `results/`。
- `results/` 中的大型逐轮中间文件不默认纳入源码发布；已跟踪的基准记录除外。
- 新增算法需更新 `docs/AI_CONTEXT.md`、相关 API 文档和 `project_map.json`。
- 影响复现数据时重新生成 `results/benchmark/` 并更新 `docs/benchmark_notes.md`。
- 保留项目 LZH-TOS 品牌与现有结构；禁止提交带外部仓库标识/署名的复制源码。
- 第三方材料的许可要逐项核实并遵循；核心新增实现保持可追溯的独立作者标识。
