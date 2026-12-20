# Data for Data Analyze (DeepAnalyze / DataScience-Instruct-500K)

本仓库整理自 [DeepAnalyze](https://arxiv.org/abs/2510.16872) 官方开源数据集 [RUC-DataLab/DataScience-Instruct-500K](https://huggingface.co/datasets/RUC-DataLab/DataScience-Instruct-500K)，提取其中全部 **41,300 条唯一样本**（含 `interation/` 完整多轮数据分析轨迹 **26,202 条** + `RL/` 任务与标准答案表 **15,098 条**），按 **5 个正交维度**进行多标签分类与 gzip 分片整理。

> ⚠️ **说明**：允许同一条样本同时出现在多个维度目录下以方便直接取用。进行唯一计数或交叉筛选时，请使用 `metadata/index.csv` 中的 `sample_id` 或运行 `scripts/filter_by_tags.py`。

---

## 一、数据集总览

- **唯一样本总数**：`41,300`
- **来源构成**：
  - `interation/`（12 个 JSON 文件）：**26,202 条**完整多轮交互轨迹（`<Analyze>` → `<Code>` → `<Execute>` → `<Understand>` → `<Answer>`），其中部分样本自带官方 `evaluation`（`difficulty` / `quality` / `ability`）标签。
  - `RL/`（3 个 Parquet 文件）：**15,098 条**强化学习任务（`reseach.parquet`: 9,246、`datatask.parquet`: 3,852、`qa.parquet`: 2,000），其中 **15,066 条**自带 `ground_truth` / `reward_spec` 与 `workspace_id`。
  - *注：未包含 3.10 GB 的 `RL/data.zip` 原始外部数据文件及两个重复合并大 JSON。*

### 来源文件明细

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

---

## 二、五维度分类统计（允许重复 / 多标签）

### 1. `by_method/` — 细粒度 ML 与分析方法
> 注：`LogisticRegression` / `logistic regression` 已显式归入 `classification`，并在匹配 `regression` 前剥离，避免误报。

| 方法类别 | 命中总数（指令+代码） | 仅指令明确要求（`method_in_prompt`） |
| :--- | ---: | ---: |
| `eda_descriptive` | 24,271 | — |
| `statistical_testing` | 11,423 | — |
| `regression` | **6,301** | **3,160** |
| `clustering_dimred` | 5,418 | — |
| `classification` | **3,215** | **1,993** |
| `time_series` | 3,024 | — |
| `anomaly_detection` | 2,653 | — |

### 2. `by_special/` — 高价值专项评估子集

| 专项标签 | 样本数 | 说明 |
| :--- | ---: | :--- |
| `has_debug_recovery` | **20,861** | `<Execute>` 出现 Python 报错且后续轮次成功修复 |
| `explicit_task` | 19,375 | 任务目标/步骤相对明确 |
| `has_ground_truth` | **15,066** | 来自 `RL/`，带参考答案 `ground_truth` 与 `workspace_id` |
| `open_ended_research` | 14,831 | 开放式数据研究（无固定步骤约束） |
| `constrained_report` | 7,094 | 指定大纲/结构约束的研究报告 |
| `prompt_regression` | **3,160** | 用户指令明确要求回归建模 |
| `prompt_classification` | **1,993** | 用户指令明确要求分类建模 |

### 3. `by_ability/` — 官方能力标签（复用 `evaluation.ability`）

| 能力标签 | 样本数 |
| :--- | ---: |
| `code_generation` | 13,525 |
| `data_preparation` | 13,520 |
| `data_analysis` | 13,384 |
| `reasoning` | 13,303 |
| `instruction_following` | 13,220 |
| `structural_understanding` | 12,604 |
| `data_modeling` | 12,259 |
| `data_insight` | 10,839 |
| `data_visualization` | 7,402 |
| `numerical_calculation` | 7,164 |
| `unlabeled`（RL 及未标注样本） | 27,774 |

### 4. `by_data_format/` — 输入数据源格式

| 格式标签 | 样本数 |
| :--- | ---: |
| `multi_file` | 33,073 |
| `csv` | 28,685 |
| `xlsx` | 14,491 |
| `json` | 7,514 |
| `md_txt` | 2,736 |
| `sqlite_db` | 2,538 |
| `unknown` | 2,085 |

### 5. `by_difficulty_quality/` — 难度、质量与交互轮次

- **交互轮次（`<Code>` 块数量）**：`turns_short_1_3`: 18,972 ｜ `turns_medium_4_7`: 13,696 ｜ `turns_long_8_plus`: 8,632
- **官方难度**：`difficulty_4`: 12,327 ｜ `difficulty_5`: 648 ｜ `difficulty_3`: 544 ｜ `difficulty_2`: 7 ｜ `difficulty_unknown`: 27,774
- **官方质量**：`quality_5`: 12,607 ｜ `quality_4`: 898 ｜ `quality_3`: 21 ｜ `quality_unknown`: 27,774

---

## 三、目录结构与使用方式

```text
data-for-data-analyze-/
├── README.md                  # 本说明文档
├── metadata/
│   ├── index.csv              # 全部 41,300 条唯一样本的多标签索引总表
│   ├── stats.json             # 精确计数统计
│   └── taxonomy.json          # 分类规则说明
├── scripts/
│   └── filter_by_tags.py      # 多维度交叉筛选 & 去重导出脚本
├── by_method/                 # [main 分支] 按分析/建模方法（gzip 压缩分片，603 MB）
├── by_special/                # [main 分支] 按高价值专项子集（823 MB）
└── Releases (v1.0-full-views) # [GitHub Releases] 其余三个完整维度归档包（不占 Git 历史体积）
    ├── by_data_format.tar     # (~899 MB) csv / xlsx / sqlite_db / json / md_txt / multi_file / unknown
    ├── by_ability.tar         # (~1.1 GB) 复用官方 evaluation.ability 标签
    └── by_difficulty_quality.tar # (~1.2 GB) difficulty / quality / turns_bucket
```

> **下载其余三个维度归档包**：前往 [Releases `v1.0-full-views`](https://github.com/zmzmkmb/data-for-data-analyze-/releases/tag/v1.0-full-views) 下载对应 `.tar` 文件后执行 `tar -xf <name>.tar` 解压即可。

### 快速筛选示例

```bash
# 导出「明确要求分类 + 出现报错后成功自修复」的唯一轨迹
python3 scripts/filter_by_tags.py \
  --special prompt_classification \
  --special has_debug_recovery \
  --out cls_debug.jsonl

# 统计「回归 + 难度4/5」的样本数量
python3 scripts/filter_by_tags.py \
  --method regression \
  --difficulty difficulty_4 \
  --difficulty difficulty_5
```

### 单条 JSONL 记录字段

- `sample_id`: 唯一标识（如 `interation:data_pipeline_3601:7000`、`rl:datatask:0`）
- `source_group`: `interation` 或 `rl`
- `source_file`: 原始文件名
- `instruction`: 用户任务指令与数据文件说明
- `trajectory`: 完整多轮 `<Analyze>/<Code>/<Execute>/<Understand>/<Answer>` 轨迹
- `evaluation` / `input_tokens` / `output_tokens` / `total_tokens`: 官方标注与长度统计（`interation/`）
- `workspace_id` / `external_knowledge` / `reward_spec`: RL 任务元数据与标准答案（`RL/`）
- `tags`: 全部 5 维度标签与统计（`method`、`method_in_prompt`、`ability`、`data_format`、`difficulty`、`quality`、`turns_bucket`、`special`、`n_code_turns`、`n_exec_errors`、`referenced_files`）
