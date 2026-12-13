# LZH-TOS AI 开发上下文

> 目标读者：Codex、Claude Code、Copilot、IDE Agent、RAG/本地模型和新的项目维护者。与本项目根目录 `AGENTS.md` 配合使用。

## 一句话定义

TopoFlux | LZH-TOS（智构热拓扑）是 Python 3.10+ 二维有限元拓扑优化演示/筛选工具：同一材料密度场同时参与平面应力与导热分析，并用体积约束下的加权目标进行设计更新。主品牌 Logo 和色板定义在 `assets/brand/BRAND.md`。

## 快速读取顺序

0. `assets/brand/BRAND.md`：品牌、配色与 Logo 变体；界面/图表改动时遵守。
1. `AGENTS.md`：合作规则和数值不变量。
2. `README.md`：依赖、命令、用户接口。
3. `project_map.json`：机器可解析的目录、组件、输入输出和检查项。
4. `lzh_tos/core.py`：模型、网格、元素矩阵、滤波投影和优化器。
5. `docs/algorithm.md`、`docs/benchmark_notes.md`：方程思路和当前实测边界。
6. `tests/test_sensitivities.py`：灵敏度的有限差分基准。

## 架构与调用流

```text
TopologyProblem
   ├─ 结构边界/多载荷/设计掩码
   └─ 热源/冷端/对流代理/材料插值
            ↓
CoupledOptimizer.__init__
   ├─ _Grid: 节点、单元、DOF 映射及 COO 稀疏下标
   ├─ _element_matrices: 平面应力 KE + 导热 KT
   └─ _DensityFilter: 设计变量滤波矩阵 H
            ↓ 每次迭代
rho = SIMP ← Heaviside(H @ x) ← OC + 拉格朗日体积乘子
   ├─ _structural: K(rho) u = F，柔度和解析灵敏度
   ├─ _thermal: Kt(rho) T = Q，对流暴露代理及解析灵敏度
   └─ 归一化加权目标 + 投影体积约束更新
            ↓
OptimizationResult: density, temperature, displacement, history, metrics
```

### 关键类和函数

| 符号 | 说明 |
|---|---|
| `TopologyProblem` | 网格、掩码、载荷、热源与边界条件的数据对象。 |
| `TopologyProblem.cantilever_hot()` | 可直接运行的多载荷、双热源悬臂演示工况。 |
| `_Grid` | 固定网格拓扑、节点映射和稀疏 COO 索引。 |
| `_element_matrices(nu)` | 返回四节点平面应力刚度矩阵 `KE(8x8)` 和热传导矩阵 `KT(4x4)`。 |
| `_DensityFilter` | 只在可设计单元间构造归一化邻域密度滤波器。 |
| `_project(y,beta,eta)` | Heaviside 投影与 `d rho / d y`。 |
| `_neighbor_exposure(rho)` | 用空邻居比例表示可散热的侧表面。 |
| `CoupledOptimizer._structural()` | 稀疏结构有限元、多右端力工况、柔度灵敏度。 |
| `CoupledOptimizer._thermal()` | 稀疏热传导、自然散热代理、热灵敏度。 |
| `CoupledOptimizer.run()` | 惩罚/投影延续、目标加权、体积乘子二分、收敛历史。 |
| `OptimizationResult` | 两场解、设计变量、迭代指标。 |

## 数学约定

- 结构插值：`E_e = Emin + rho_e**p * (1-Emin)`，示例用单位实体刚度。
- 热插值：`k_e = kmin + rho_e**p * (1-kmin)`。
- 结构目标：`C = sum_case(F_case^T @ u_case)`。
- 热目标：`Q = f_T^T @ T`，它是热源加权温升指标。
- 归一化联合目标：`J = ws*C/C0 + wt*Q/Q0`。
- `ws`、`wt` 按其和归一化；用户可以只优化其中一个目标。
- 体积控制：仅设计区的平均投影密度；实体/空区不计入设计体积分母。
- 外边界热暴露也按空气相邻面计入。修改热灵敏度时需同时考察材料导热与散热汇两部分。

## 数据与输出

- `density`: float 数组 `(nx, ny)`；理想实体 `1`、理想空域 `0`，中间值为连续密度。
- `temperature`: float 数组 `(nx+1, ny+1)`，冷边界值固定为 0。
- `displacement`: float 数组 `(2*(nx+1)*(ny+1), n_load_cases)`。
- `history`: 字典列表，包含柔度、热目标、联合目标、体积分数、灰度率、最高温度、密度变化、惩罚和投影参数。
- CLI 默认输出 `results/demo/`；benchmark 输出 `results/benchmark/`。
- STL 工具把达到阈值的单元挤出成指定厚度的闭合栅格薄片；不负责 CAD 孔位恢复、平滑、倒角或真正的最小特征尺度。

## 开发与回归

```powershell
python tests/run_checks.py
python tests/check_docs.py
python examples/run_coupled_demo.py --nx 16 --ny 10 --iterations 8 --out results/smoke
python examples/benchmark.py
python examples/make_figures.py
python examples/export_mesh.py results/benchmark/joint_55_45_density.npy --out results/benchmark/joint_preview.stl
```

`tests/run_checks.py` 用标准库 `unittest`，不要求 pytest。当前覆盖：结构和热灵敏度中心有限差分、投影体积、固定实体/空域、有限/有界解和小网格多场计算。`tests/check_docs.py` 校验 `project_map.json` 可解析且文档内所有本地图片引用存在——新增插图必须让它保持通过。

## AI 编辑注意事项

- 修改 `_thermal` 或 `_structural` 后，运行 `python tests/run_checks.py`。
- 修改目标加权、过滤、投影、OC 乘子或续延策略后，同时重新运行 `python examples/benchmark.py`；同步更新基准文档。
- 设计密度、物理密度和阈值二值网格属于三个不同状态，讨论或输出指标时标明采用哪个状态。
- `metrics` 值使用无量纲相对模型；没有实际几何/物性/边界标定时，回答中不要附会为真实工程单位。
- 稀疏直接求解目前针对小型二维问题。高分辨率扩展建议采用预条件 Krylov 和多重网格，并保持相同有限差分回归。
- 任何新导出格式应保留核心数值求解与 GUI 解耦。

## 项目身份、授权和内容边界

- 新贡献统一使用 LZH-TOS 名称、包接口与作者/维护者约定。
- 不将外部源码、原始项目品牌和署名直接复制进此代码库；确需依赖第三方时加入依赖与准确的许可通知。
- 参考源码的解析、算法笔记和工程经验记录在 `docs/source_review.md`，它是分析文档，不是可执行源文件。
