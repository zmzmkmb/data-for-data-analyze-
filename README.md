<div align="center">

# 📊 Data for Data Analyze

**面向数据分析智能体（Data Analysis Agent）的多维度分类轨迹库**

[![Samples](https://img.shields.io/badge/Unique_Samples-41%2C300-2563eb?style=flat-square)](#一数据总览)
[![Dimensions](https://img.shields.io/badge/Dimensions-5_Orthogonal-059669?style=flat-square)](#二五维度分类与核心统计)
[![Source](https://img.shields.io/badge/Source-DeepAnalyze_/_DataScience--Instruct--500K-orange?style=flat-square)](https://huggingface.co/datasets/RUC-DataLab/DataScience-Instruct-500K)
[![Release](https://img.shields.io/badge/Releases-v1.0--full--views_%7C_v1.0--raw--data-7c3aed?style=flat-square)](https://github.com/zmzmkmb/data-for-data-analyze-/releases)
[![Paper](https://img.shields.io/badge/Paper-arXiv%3A2510.16872-b31b1b?style=flat-square)](https://arxiv.org/abs/2510.16872)

[数据索引目录](./indexes/README.md) · [完整分片清单](./indexes/CATALOG.md) · [交叉统计报告](./indexes/CROSS_STATS.md) · [多维视图 Releases](https://github.com/zmzmkmb/data-for-data-analyze-/releases/tag/v1.0-full-views) · [原始数据 Releases](https://github.com/zmzmkmb/data-for-data-analyze-/releases/tag/v1.0-raw-data)

</div>

---

本仓库基于 [DeepAnalyze](https://arxiv.org/abs/2510.16872) 官方开源数据集 [RUC-DataLab/DataScience-Instruct-500K](https://huggingface.co/datasets/RUC-DataLab/DataScience-Instruct-500K)，完整提取其中的 **`interation/` 多轮交互轨迹（26,202 条）** 与 **`RL/` 强化学习任务与标准答案表（15,098 条）**，共计 **41,300 条唯一样本**，按 **5 个正交维度**打多标签并分片归档，方便从不同角度直接取用、评估和训练数据分析智能体。

```mermaid
flowchart LR
    A["DataScience-Instruct-500K"] --> B["interation/ (26,202 条)<br/>多轮代码交互轨迹"]
    A --> C["RL/ (15,098 条)<br/>任务 + ground_truth"]
    B --> D["五维度多标签打标引擎<br/>41,300 唯一样本"]
    C --> D
    D --> E["main 分支<br/>by_method/ + by_special/<br/>metadata/ + indexes/ + scripts/"]
    D --> F["Releases v1.0-full-views<br/>by_data_format.tar<br/>by_ability.tar<br/>by_difficulty_quality.tar"]
    A --> G["Releases v1.0-raw-data<br/>RL/data.zip (16 分片, 3.02 GiB)<br/>40,270 个原始表格/DB/JSON"]
```

> **关于重复存储与唯一计数**：允许同一条样本同时出现在多个维度目录下以方便按需直接取用。需要严格去重计数或做集合交叉筛选时，请使用 [`metadata/index.csv`](./metadata/index.csv) 的 `sample_id`、[`indexes/`](./indexes/README.md) 中的 ID 列表，或运行 [`scripts/filter_by_tags.py`](./scripts/filter_by_tags.py)。

---

## 快速导航：按常见评估场景直接取用

| 研究/评估场景 | 推荐入口 | 样本量 |
| :--- | :--- | ---: |
| **分类建模（明确要求）** | `by_special/prompt_classification.jsonl.gz` | **1,993** |
| **回归建模（明确要求）** | `by_special/prompt_regression.jsonl.gz` | **3,160** |
| **分类 / 回归（含代码命中）** | `by_method/classification*.gz` / `by_method/regression*.gz` | **3,215 / 6,301** |
| **报错自修复能力（Agent 鲁棒性）** | `by_special/has_debug_recovery*.gz` | **20,861** |
| **带标准答案可核验任务（RL 评测）** | `by_special/has_ground_truth*.gz` | **15,066** |
| **开放式数据研究（无固定步骤）** | `by_special/open_ended_research*.gz` | **14,831** |
| **明确分类 ∩ 报错自修复** | `python3 scripts/filter_by_tags.py --special prompt_classification --special has_debug_recovery` | **1,252** |
| **明确回归 ∩ 报错自修复** | `python3 scripts/filter_by_tags.py --special prompt_regression --special has_debug_recovery` | **2,186** |
| **明确分类 / 回归 ∩ 带标准答案** | 见 [`indexes/CROSS_STATS.md`](./indexes/CROSS_STATS.md) | **266 / 77** |

> 💡 **数据特征提示**：`has_debug_recovery` 与 `has_ground_truth` 的交集为 `0`，这是因为 `RL/` 中保存的是干净的参考轨迹，而 `interation/` 真实探索轨迹里包含大量执行报错并自我修正的完整过程。

---

## 一、数据总览

- **唯一样本总数**：`41,300`
- **交互轨迹来源（`interation/`，12 个 JSON 文件）**：**26,202 条**完整 `<Analyze>` → `<Code>` → `<Execute>` → `<Understand>` → `<Answer>` 多轮轨迹（其中 13,526 条自带官方 `evaluation` 的 `difficulty` / `quality` / `ability` 标签）。
- **强化学习任务来源（`RL/`，3 个 Parquet 文件）**：**15,098 条**（`reseach.parquet`: 9,246、`datatask.parquet`: 3,852、`qa.parquet`: 2,000），其中 **15,066 条**自带 `ground_truth` / `reward_spec` 与 `workspace_id`。
- **原始数据文件（[Releases `v1.0-raw-data`](https://github.com/zmzmkmb/data-for-data-analyze-/releases/tag/v1.0-raw-data)）**：已完整镜像原仓库 `RL/data.zip`（**3.02 GiB**，切成 **16 个 ≤200 MiB 分片** + `SHA256SUMS.txt`，解压后 **11.18 GB / 40,270 个文件**）：
  - 目录：`data/files/<workspace_id>/`（按工作区编号存放）与 `data/bird/`（BIRD 数据库）
  - 类型统计：`.xlsx` (7,557) / `.csv` (7,554) / `.json` (7,076) / `.md` (7,076) / `.tex` (7,075) / `.db` (3,871) / `.sqlite` (61)
- **未收录内容**：原仓库根目录两个重复合并大 JSON（`single_ability_finetuning.json`、`multi_ability_agentic_training.json`）。

<details>
<summary><b>展开查看全部 15 个来源文件样本数明细</b></summary>

| 来源文件 | 样本数 |
| :--- | ---: |
| `rl/reseach.parquet` | 9,246 |
| `interation/research_report_generation_4327.json` | 4,327 |
| `interation/data_analysis_3936.json` | 3,936 |
| `rl/datatask.parquet` | 3,852 |
| `interation/data_pipeline_3601.json` | 3,601 |
| `interation/research_other_3505.json` | 3,505 |
| `interation/data_preparation_3311.json` | 3,311 |
| `rl/qa.parquet` | 2,000 |
| `interation/data_cleaning_1616.json` | 1,616 |
| `interation/research_data_insight_1351.json` | 1,351 |
| `interation/research_data_analysis_1339.json` | 1,339 |
| `interation/data_insight_1062.json` | 1,062 |
| `interation/research_xlsx_848.json` | 848 |
| `interation/research_database_818.json` | 818 |
| `interation/research_data_preparation_488.json` | 488 |

</details>

---

## 二、五维度分类与核心统计

> 完整交叉矩阵（方法×专项标签、方法×交互轮次、复合方法组合 Top 15）见 **[`indexes/CROSS_STATS.md`](./indexes/CROSS_STATS.md)**。

### 1. `by_method/` — 细粒度 ML 与分析方法（`main` 分支）
> `LogisticRegression` / `logistic regression` 已显式归入 `classification`，并在匹配 `regression` 前剥离以避免误报。

| 方法类别 | 命中总数（指令+代码） | 仅指令明确要求 |
| :--- | ---: | ---: |
| `eda_descriptive` | 24,271 | — |
| `statistical_testing` | 11,423 | — |
| `regression` | **6,301** | **3,160** |
| `clustering_dimred` | 5,418 | — |
| `classification` | **3,215** | **1,993** |
| `time_series` | 3,024 | — |
| `anomaly_detection` | 2,653 | — |

### 2. `by_special/` — 高价值专项评估子集（`main` 分支）

| 专项标签 | 样本数 | 说明 |
| :--- | ---: | :--- |
| `has_debug_recovery` | **20,861** | `<Execute>` 出现报错且后续轮次成功修复 |
| `explicit_task` | 19,375 | 目标/步骤相对明确的任务 |
| `has_ground_truth` | **15,066** | 来自 `RL/`，带参考答案 `ground_truth` 与 `workspace_id` |
| `open_ended_research` | 14,831 | 开放式数据研究（无固定步骤约束） |
| `constrained_report` | 7,094 | 指定大纲/结构约束的研究报告 |
| `prompt_regression` | **3,160** | 用户指令明确要求回归建模 |
| `prompt_classification` | **1,993** | 用户指令明确要求分类建模 |

### 3–5. 其余三个维度（[Releases `v1.0-full-views`](https://github.com/zmzmkmb/data-for-data-analyze-/releases/tag/v1.0-full-views)）

| 维度归档包 | 大小 | 主要分布 |
| :--- | ---: | :--- |
| `by_data_format.tar` | 899 MB | `multi_file` (33,073)、`csv` (28,685)、`xlsx` (14,491)、`json` (7,514)、`md_txt` (2,736)、`sqlite_db` (2,538)、`unknown` (2,085) |
| `by_ability.tar` | 1.1 GB | `code_generation` (13,525)、`data_preparation` (13,520)、`data_analysis` (13,384)、`reasoning` (13,303)、`instruction_following` (13,220)、`structural_understanding` (12,604)、`data_modeling` (12,259)、`data_insight` (10,839)、`data_visualization` (7,402)、`numerical_calculation` (7,164)、`unlabeled` (27,774) |
| `by_difficulty_quality.tar` | 1.2 GB | 轮次：`short 1–3` (18,972) / `medium 4–7` (13,696) / `long ≥8` (8,632)；难度：`diff_4` (12,327) / `diff_5` (648) / `diff_3` (544)；质量：`qual_5` (12,607) / `qual_4` (898) |

---

## 三、仓库结构

```text
data-for-data-analyze-/
├── README.md                       # 项目首页与总览
├── metadata/
│   ├── index.csv                   # 全部 41,300 条唯一样本的多标签索引总表
│   ├── stats.json                  # 精确计数统计（JSON）
│   └── taxonomy.json               # 分类规则说明
├── indexes/                        # 轻量级索引与统计（无需下载大文件）
│   ├── README.md                   # 索引目录使用说明
│   ├── CATALOG.md                  # main + Releases 全部分片精确清单与下载链接
│   ├── CROSS_STATS.md              # 五维度交叉统计矩阵与热门组合
│   ├── sample_ids_summary.json     # 机读版交叉交集汇总
│   ├── by_method_ids/              # 各方法类别 sample_id 列表 (.txt)
│   ├── by_special_ids/             # 各专项标签 sample_id 列表 (.txt)
│   ├── by_data_format_ids/         # 各数据格式 sample_id 列表 (.txt)
│   ├── by_ability_ids/             # 各官方能力 sample_id 列表 (.txt)
│   └── by_difficulty_quality_ids/  # 难度/质量/轮次 sample_id 列表 (.txt)
├── scripts/
│   └── filter_by_tags.py           # 多维度交叉筛选与自动去重导出脚本
├── by_method/                      # [main 分支] 按分析/建模方法（gzip 分片，603 MB）
├── by_special/                     # [main 分支] 按高价值专项子集（gzip 分片，823 MB）
└── Releases (v1.0-full-views)      # [GitHub Releases] by_data_format / by_ability / by_difficulty_quality
```

---

## 四、使用示例

### 1. 用脚本做多维度交叉筛选与去重导出

```bash
# 导出「明确要求分类 + 出现报错后成功自修复」的唯一轨迹
python3 scripts/filter_by_tags.py \
  --special prompt_classification \
  --special has_debug_recovery \
  --out cls_debug.jsonl

# 仅统计「回归 + 难度 4/5」的样本数量
python3 scripts/filter_by_tags.py \
  --method regression \
  --difficulty difficulty_4 \
  --difficulty difficulty_5
```

### 2. Python 读取单个 `.jsonl.gz` 分片

```python
import gzip, json

with gzip.open("by_special/prompt_classification.jsonl.gz", "rt", encoding="utf-8") as f:
    sample = json.loads(f.readline())

print(sample["sample_id"], sample["tags"]["method"], sample["tags"]["n_code_turns"])
print(sample["instruction"][:300])
```

### 3. 不下载数据本体，仅用 `metadata/index.csv` 做快速分析

```python
import pandas as pd

df = pd.read_csv("metadata/index.csv")
print("总样本数:", len(df))
print("明确要求分类且带标准答案:", len(df[
    df["special"].str.contains("prompt_classification", na=False) & (df["has_ground_truth"] == 1)
]))
```

### 4. 下载 Releases 归档包（其余三个维度 & 原始数据 `RL/data.zip`）

```bash
# 下载其余三个维度视图归档包
gh release download v1.0-full-views --repo zmzmkmb/data-for-data-analyze- -p by_data_format.tar
tar -xf by_data_format.tar

# 下载并合并校验原始数据 RL/data.zip（16 个分片，解压后 11.18 GB / 40,270 个文件）
gh release download v1.0-raw-data --repo zmzmkmb/data-for-data-analyze- -D raw_data
cd raw_data
cat data.zip.part_* > data.zip
shasum -a 256 -c SHA256SUMS.txt   # Linux 可用 sha256sum -c
unzip data.zip
```

---

## 五、单条 JSONL 字段说明

| 字段 | 说明 |
| :--- | :--- |
| `sample_id` | 全局唯一标识（如 `interation:data_pipeline_3601:7000`、`rl:datatask:0`） |
| `source_group` | `interation` 或 `rl` |
| `source_file` | 原始文件名 |
| `instruction` | 用户任务指令与数据文件清单 |
| `trajectory` | 完整多轮 `<Analyze>/<Code>/<Execute>/<Understand>/<Answer>` 轨迹 |
| `evaluation` / `*_tokens` | 官方标注（`difficulty`/`quality`/`ability`）与长度统计（`interation/`） |
| `workspace_id` / `reward_spec` | RL 任务工作区编号与 `ground_truth` 参考答案（`RL/`） |
| `tags` | 五维度全部标签及 `n_code_turns`、`n_exec_errors`、`referenced_files` |

---

## 六、来源与致谢

数据整理自中国人民大学与清华大学团队开源的 **DeepAnalyze / DataScience-Instruct-500K**：
- Paper: *DeepAnalyze: Agentic Large Language Models for Autonomous Data Science* ([arXiv:2510.16872](https://arxiv.org/abs/2510.16872))
- Dataset: [RUC-DataLab/DataScience-Instruct-500K](https://huggingface.co/datasets/RUC-DataLab/DataScience-Instruct-500K)
