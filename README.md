# Data for Data Analyze (v2.0 修复版)

面向数据分析智能体（Data Analysis Agent）的多维度分类轨迹库，基于 [RUC-DataLab/DataScience-Instruct-500K](https://huggingface.co/datasets/RUC-DataLab/DataScience-Instruct-500K) 完整重建与校验。

## v2.0 核心修复（对比 v1.0）

1. **彻底解决 `sample_id` 碰撞**：41,300 条核心样本 `unique_sample_ids = 41,300`（100% 唯一，0 碰撞），原 `research_*.json` ID 保留为 `raw_id` / `seed_dataset_id`，修复 `filter_by_tags.py` 误丢 84.6% 样本及 `CROSS_STATS.md` 统计失真。
2. **AST/Import 精确打标**：`by_method/` 基于 `<Code>` 块 Python AST 解析（`LogisticRegression` 归 `classification`），取消 `eda_descriptive` 兜底垃圾桶；`prompt_classification` / `prompt_regression` 先剥离 `# Data` 文件清单，彻底消除 `Classification.csv`、`Standard Industrial Classification` 等误报。
3. **独立 `turns_0_no_code` 桶 & 监督信号区分**：11,246 条无代码 RL 样本（`reseach.parquet` + `qa.parquet`）不再混入 `turns_1_3`；`metadata/index.csv` 新增 `has_verifiable_gt`（5,836 条可验证标答），与包含开放研究数据表上下文的 `has_ground_truth`（15,066 条）明确区分。
4. **工作区显式路由**：新增 `workspace_root`（`data/files` / `data/bird`）、`workspace_rel_path`、`workspace_link_status` 与 `metadata/workspace_index.parquet`（40,270 个原始文件）；其中 `RL/datatask`（3,852）与 `RL/reseach`（9,246）100% 精确关联至 `RL/data.zip`，`interation/` 为离线轨迹（`unlinked_offline_only`）。
5. **补齐 Stage-1 `reasoning/`（437,398 条）**：独立打包于 `release_assets/v2.0-reasoning/`（`reasoning_ds_337k.tar` + `reasoning_general_100k.tar` + `reasoning_manifest.parquet`）。
6. **完整可复现 ETL**：开源全部构建与质检脚本（`scripts/01_fetch_hf.py` ~ `05_verify_github_layout.py`、`query_recipes.py`）。

## 数据总览

- **核心多轮/RL 主视图**：**41,300 条**（`interation/` 26,202 + `RL/` 15,098）
  - `by_method/`（37 分片，1101.54 MiB）
  - `by_special/`（34 分片，935.29 MiB）
  - `release_assets/v2.0-full-views/`：`by_data_format.tar`、`by_ability.tar`、`by_difficulty_quality.tar`
- **Stage-1 单能力推理（独立分区）**：**437,398 条**（`reasoning_ds_337k.tar` 337,400 + `reasoning_general_100k.tar` 99,998）
- **详细分片清单与交叉统计**：见 [`indexes/CATALOG.md`](./indexes/CATALOG.md) 与 [`indexes/CROSS_STATS.md`](./indexes/CROSS_STATS.md)。
