# 完整数据目录与分片清单（CATALOG）

列出本仓库 **`main` 分支**与 **GitHub Releases (`v1.0-full-views`)** 中的全部数据文件、精确体积及获取方式。

## 1. GitHub Releases (`v1.0-full-views`) 归档包

| 文件名 | 精确大小 | 包含内容 | 直接下载链接 |
| :--- | ---: | :--- | :--- |
| `by_ability.tar` | 1129.66 MB | 复用官方 `evaluation.ability` 全部能力子集 | [下载](https://github.com/zmzmkmb/data-for-data-analyze-/releases/download/v1.0-full-views/by_ability.tar) |
| `by_data_format.tar` | 899.53 MB | `csv` / `xlsx` / `sqlite_db` / `json` / `md_txt` / `multi_file` / `unknown` | [下载](https://github.com/zmzmkmb/data-for-data-analyze-/releases/download/v1.0-full-views/by_data_format.tar) |
| `by_difficulty_quality.tar` | 1194.85 MB | `difficulty_*` / `quality_*` / `turns_*` | [下载](https://github.com/zmzmkmb/data-for-data-analyze-/releases/download/v1.0-full-views/by_difficulty_quality.tar) |

```bash
# 示例：下载并解压格式维度归档包
gh release download v1.0-full-views --repo zmzmkmb/data-for-data-analyze- -p by_data_format.tar
tar -xf by_data_format.tar
```

## 1.5 GitHub Releases (`v1.0-raw-data`) 原始数据文件

完整镜像自 `RL/data.zip`（总字节数 `3,245,771,309` / **3.02 GiB**，解压后 **11.18 GB**，含 **40,270 个原始文件**）：
- `data/files/<workspace_id>/` 与 `data/bird/`
- 文件类型：`.xlsx` (7,557)、`.csv` (7,554)、`.json` (7,076)、`.md` (7,076)、`.tex` (7,075)、`.db` (3,871)、`.sqlite` (61)

| 资产 | 大小 | 说明 |
| :--- | ---: | :--- |
| `data.zip.part_01` ~ `data.zip.part_15` | 各 `200.00 MiB` | `RL/data.zip` 分片 |
| `data.zip.part_16` | `95.41 MiB` | `RL/data.zip` 末尾分片 |
| `SHA256SUMS.txt` | `407 B` | 完整包及全部 16 个分片的 SHA-256 校验和 |

```bash
gh release download v1.0-raw-data --repo zmzmkmb/data-for-data-analyze- -D raw_data
cd raw_data && cat data.zip.part_* > data.zip && shasum -a 256 -c SHA256SUMS.txt && unzip data.zip
```

## 2. `main` 分支分片文件清单

### 2.1 `by_method/`（分析与建模方法，全量 7 类） — 合计 **596.2 MB**（19 个分片）

| 文件路径 | 大小 |
| :--- | ---: |
| [`by_method/anomaly_detection.jsonl.gz`](../by_method/anomaly_detection.jsonl.gz) | 27.13 MB |
| [`by_method/classification_part_001.jsonl.gz`](../by_method/classification_part_001.jsonl.gz) | 37.84 MB |
| [`by_method/classification_part_002.jsonl.gz`](../by_method/classification_part_002.jsonl.gz) | 0.25 MB |
| [`by_method/clustering_dimred_part_001.jsonl.gz`](../by_method/clustering_dimred_part_001.jsonl.gz) | 37.81 MB |
| [`by_method/clustering_dimred_part_002.jsonl.gz`](../by_method/clustering_dimred_part_002.jsonl.gz) | 38.04 MB |
| [`by_method/eda_descriptive_part_001.jsonl.gz`](../by_method/eda_descriptive_part_001.jsonl.gz) | 37.87 MB |
| [`by_method/eda_descriptive_part_002.jsonl.gz`](../by_method/eda_descriptive_part_002.jsonl.gz) | 37.36 MB |
| [`by_method/eda_descriptive_part_003.jsonl.gz`](../by_method/eda_descriptive_part_003.jsonl.gz) | 43.76 MB |
| [`by_method/eda_descriptive_part_004.jsonl.gz`](../by_method/eda_descriptive_part_004.jsonl.gz) | 50.70 MB |
| [`by_method/eda_descriptive_part_005.jsonl.gz`](../by_method/eda_descriptive_part_005.jsonl.gz) | 14.17 MB |
| [`by_method/regression_part_001.jsonl.gz`](../by_method/regression_part_001.jsonl.gz) | 38.36 MB |
| [`by_method/regression_part_002.jsonl.gz`](../by_method/regression_part_002.jsonl.gz) | 38.46 MB |
| [`by_method/regression_part_003.jsonl.gz`](../by_method/regression_part_003.jsonl.gz) | 2.92 MB |
| [`by_method/statistical_testing_part_001.jsonl.gz`](../by_method/statistical_testing_part_001.jsonl.gz) | 38.95 MB |
| [`by_method/statistical_testing_part_002.jsonl.gz`](../by_method/statistical_testing_part_002.jsonl.gz) | 36.87 MB |
| [`by_method/statistical_testing_part_003.jsonl.gz`](../by_method/statistical_testing_part_003.jsonl.gz) | 39.27 MB |
| [`by_method/statistical_testing_part_004.jsonl.gz`](../by_method/statistical_testing_part_004.jsonl.gz) | 32.66 MB |
| [`by_method/time_series_part_001.jsonl.gz`](../by_method/time_series_part_001.jsonl.gz) | 37.77 MB |
| [`by_method/time_series_part_002.jsonl.gz`](../by_method/time_series_part_002.jsonl.gz) | 6.00 MB |

### 2.2 `by_special/`（高价值专项评估子集，全量 7 类） — 合计 **811.5 MB**（23 个分片）

| 文件路径 | 大小 |
| :--- | ---: |
| [`by_special/constrained_report_part_001.jsonl.gz`](../by_special/constrained_report_part_001.jsonl.gz) | 40.99 MB |
| [`by_special/constrained_report_part_002.jsonl.gz`](../by_special/constrained_report_part_002.jsonl.gz) | 40.90 MB |
| [`by_special/constrained_report_part_003.jsonl.gz`](../by_special/constrained_report_part_003.jsonl.gz) | 12.38 MB |
| [`by_special/explicit_task_part_001.jsonl.gz`](../by_special/explicit_task_part_001.jsonl.gz) | 39.43 MB |
| [`by_special/explicit_task_part_002.jsonl.gz`](../by_special/explicit_task_part_002.jsonl.gz) | 37.22 MB |
| [`by_special/explicit_task_part_003.jsonl.gz`](../by_special/explicit_task_part_003.jsonl.gz) | 35.57 MB |
| [`by_special/has_debug_recovery_part_001.jsonl.gz`](../by_special/has_debug_recovery_part_001.jsonl.gz) | 38.10 MB |
| [`by_special/has_debug_recovery_part_002.jsonl.gz`](../by_special/has_debug_recovery_part_002.jsonl.gz) | 36.89 MB |
| [`by_special/has_debug_recovery_part_003.jsonl.gz`](../by_special/has_debug_recovery_part_003.jsonl.gz) | 36.85 MB |
| [`by_special/has_debug_recovery_part_004.jsonl.gz`](../by_special/has_debug_recovery_part_004.jsonl.gz) | 54.41 MB |
| [`by_special/has_debug_recovery_part_005.jsonl.gz`](../by_special/has_debug_recovery_part_005.jsonl.gz) | 39.56 MB |
| [`by_special/has_debug_recovery_part_006.jsonl.gz`](../by_special/has_debug_recovery_part_006.jsonl.gz) | 40.89 MB |
| [`by_special/has_debug_recovery_part_007.jsonl.gz`](../by_special/has_debug_recovery_part_007.jsonl.gz) | 21.96 MB |
| [`by_special/has_ground_truth_part_001.jsonl.gz`](../by_special/has_ground_truth_part_001.jsonl.gz) | 41.96 MB |
| [`by_special/has_ground_truth_part_002.jsonl.gz`](../by_special/has_ground_truth_part_002.jsonl.gz) | 48.91 MB |
| [`by_special/has_ground_truth_part_003.jsonl.gz`](../by_special/has_ground_truth_part_003.jsonl.gz) | 8.19 MB |
| [`by_special/open_ended_research_part_001.jsonl.gz`](../by_special/open_ended_research_part_001.jsonl.gz) | 36.89 MB |
| [`by_special/open_ended_research_part_002.jsonl.gz`](../by_special/open_ended_research_part_002.jsonl.gz) | 36.22 MB |
| [`by_special/open_ended_research_part_003.jsonl.gz`](../by_special/open_ended_research_part_003.jsonl.gz) | 36.12 MB |
| [`by_special/open_ended_research_part_004.jsonl.gz`](../by_special/open_ended_research_part_004.jsonl.gz) | 36.05 MB |
| [`by_special/open_ended_research_part_005.jsonl.gz`](../by_special/open_ended_research_part_005.jsonl.gz) | 46.60 MB |
| [`by_special/prompt_classification.jsonl.gz`](../by_special/prompt_classification.jsonl.gz) | 18.29 MB |
| [`by_special/prompt_regression.jsonl.gz`](../by_special/prompt_regression.jsonl.gz) | 27.10 MB |

