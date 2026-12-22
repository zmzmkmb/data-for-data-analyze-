# 完整数据目录与分片清单（CATALOG - v2.0 修复版）

## 1. GitHub Releases (`v2.0-full-views`) 归档包

| 文件名 | 精确大小 | 说明 |
| :--- | ---: | :--- |
| `by_data_format.tar` | 1002.29 MiB | 41,300 唯一样本对应维度切片 |
| `by_ability.tar` | 1347.91 MiB | 41,300 唯一样本对应维度切片 |
| `by_difficulty_quality.tar` | 1397.50 MiB | 41,300 唯一样本对应维度切片 |

## 2. GitHub Releases (`v2.0-reasoning`) Stage-1 单能力微调数据集（437,398 条）

| 文件名 | 精确大小 | 说明 |
| :--- | ---: | :--- |
| `reasoning_ds_337k.tar` | 871.06 MiB | 9 个 DS 推理 Parquet（337,400 条） |
| `reasoning_general_100k.tar` | 1022.41 MiB | 5 个通用推理 Parquet（99,998 条） |
| `reasoning_manifest.parquet` | 16.68 MiB | Stage-1 437,398 条轻量级索引与标签表 |

## 3. GitHub Releases (`v1.0-raw-data`) 原始工作区镜像

- `data.zip.part_01` ~ `data.zip.part_16`（总计 `3,245,771,309` 字节 / `3.02 GiB`，40,270 个原始文件）
- `SHA256SUMS.txt`（`1,403 B`）

## 3.5 元数据文件（`metadata/`）

- [`metadata/index.csv`](../metadata/index.csv)（12.50 MiB，41,300 唯一样本总表）
- [`metadata/workspace_index.parquet`](../metadata/workspace_index.parquet)（471.88 KiB，40,270 个工作区文件清单）
- [`metadata/stats.json`](../metadata/stats.json) 与 [`metadata/taxonomy.json`](../metadata/taxonomy.json)

## 4. `main` 分支 `by_method/`（37 个分片，合计 1101.54 MiB）

| 文件路径 | 大小 |
| :--- | ---: |
| [`by_method/anomaly_detection.jsonl.gz`](../by_method/anomaly_detection.jsonl.gz) | 23.72 MiB |
| [`by_method/classification_part_001.jsonl.gz`](../by_method/classification_part_001.jsonl.gz) | 32.33 MiB |
| [`by_method/classification_part_002.jsonl.gz`](../by_method/classification_part_002.jsonl.gz) | 4.20 MiB |
| [`by_method/clustering_dimred_part_001.jsonl.gz`](../by_method/clustering_dimred_part_001.jsonl.gz) | 30.79 MiB |
| [`by_method/clustering_dimred_part_002.jsonl.gz`](../by_method/clustering_dimred_part_002.jsonl.gz) | 33.95 MiB |
| [`by_method/clustering_dimred_part_003.jsonl.gz`](../by_method/clustering_dimred_part_003.jsonl.gz) | 7.17 MiB |
| [`by_method/eda_stats_part_001.jsonl.gz`](../by_method/eda_stats_part_001.jsonl.gz) | 31.44 MiB |
| [`by_method/eda_stats_part_002.jsonl.gz`](../by_method/eda_stats_part_002.jsonl.gz) | 31.56 MiB |
| [`by_method/eda_stats_part_003.jsonl.gz`](../by_method/eda_stats_part_003.jsonl.gz) | 29.86 MiB |
| [`by_method/eda_stats_part_004.jsonl.gz`](../by_method/eda_stats_part_004.jsonl.gz) | 33.65 MiB |
| [`by_method/eda_stats_part_005.jsonl.gz`](../by_method/eda_stats_part_005.jsonl.gz) | 33.35 MiB |
| [`by_method/eda_stats_part_006.jsonl.gz`](../by_method/eda_stats_part_006.jsonl.gz) | 34.59 MiB |
| [`by_method/eda_stats_part_007.jsonl.gz`](../by_method/eda_stats_part_007.jsonl.gz) | 34.29 MiB |
| [`by_method/eda_stats_part_008.jsonl.gz`](../by_method/eda_stats_part_008.jsonl.gz) | 33.87 MiB |
| [`by_method/eda_stats_part_009.jsonl.gz`](../by_method/eda_stats_part_009.jsonl.gz) | 32.86 MiB |
| [`by_method/eda_stats_part_010.jsonl.gz`](../by_method/eda_stats_part_010.jsonl.gz) | 31.78 MiB |
| [`by_method/eda_stats_part_011.jsonl.gz`](../by_method/eda_stats_part_011.jsonl.gz) | 23.80 MiB |
| [`by_method/regression_part_001.jsonl.gz`](../by_method/regression_part_001.jsonl.gz) | 31.11 MiB |
| [`by_method/regression_part_002.jsonl.gz`](../by_method/regression_part_002.jsonl.gz) | 33.55 MiB |
| [`by_method/regression_part_003.jsonl.gz`](../by_method/regression_part_003.jsonl.gz) | 15.04 MiB |
| [`by_method/sql_db.jsonl.gz`](../by_method/sql_db.jsonl.gz) | 22.06 MiB |
| [`by_method/statistical_testing_part_001.jsonl.gz`](../by_method/statistical_testing_part_001.jsonl.gz) | 31.72 MiB |
| [`by_method/statistical_testing_part_002.jsonl.gz`](../by_method/statistical_testing_part_002.jsonl.gz) | 32.21 MiB |
| [`by_method/statistical_testing_part_003.jsonl.gz`](../by_method/statistical_testing_part_003.jsonl.gz) | 33.29 MiB |
| [`by_method/statistical_testing_part_004.jsonl.gz`](../by_method/statistical_testing_part_004.jsonl.gz) | 34.44 MiB |
| [`by_method/statistical_testing_part_005.jsonl.gz`](../by_method/statistical_testing_part_005.jsonl.gz) | 32.55 MiB |
| [`by_method/time_series.jsonl.gz`](../by_method/time_series.jsonl.gz) | 28.98 MiB |
| [`by_method/visualization_part_001.jsonl.gz`](../by_method/visualization_part_001.jsonl.gz) | 31.44 MiB |
| [`by_method/visualization_part_002.jsonl.gz`](../by_method/visualization_part_002.jsonl.gz) | 31.59 MiB |
| [`by_method/visualization_part_003.jsonl.gz`](../by_method/visualization_part_003.jsonl.gz) | 28.90 MiB |
| [`by_method/visualization_part_004.jsonl.gz`](../by_method/visualization_part_004.jsonl.gz) | 33.67 MiB |
| [`by_method/visualization_part_005.jsonl.gz`](../by_method/visualization_part_005.jsonl.gz) | 33.32 MiB |
| [`by_method/visualization_part_006.jsonl.gz`](../by_method/visualization_part_006.jsonl.gz) | 34.56 MiB |
| [`by_method/visualization_part_007.jsonl.gz`](../by_method/visualization_part_007.jsonl.gz) | 34.24 MiB |
| [`by_method/visualization_part_008.jsonl.gz`](../by_method/visualization_part_008.jsonl.gz) | 33.95 MiB |
| [`by_method/visualization_part_009.jsonl.gz`](../by_method/visualization_part_009.jsonl.gz) | 32.71 MiB |
| [`by_method/visualization_part_010.jsonl.gz`](../by_method/visualization_part_010.jsonl.gz) | 28.97 MiB |

## 5. `main` 分支 `by_special/`（34 个分片，合计 935.29 MiB）

| 文件路径 | 大小 |
| :--- | ---: |
| [`by_special/constrained_report.jsonl.gz`](../by_special/constrained_report.jsonl.gz) | 22.52 MiB |
| [`by_special/explicit_task_part_001.jsonl.gz`](../by_special/explicit_task_part_001.jsonl.gz) | 34.04 MiB |
| [`by_special/explicit_task_part_002.jsonl.gz`](../by_special/explicit_task_part_002.jsonl.gz) | 32.12 MiB |
| [`by_special/explicit_task_part_003.jsonl.gz`](../by_special/explicit_task_part_003.jsonl.gz) | 32.04 MiB |
| [`by_special/explicit_task_part_004.jsonl.gz`](../by_special/explicit_task_part_004.jsonl.gz) | 25.94 MiB |
| [`by_special/explicit_task_part_005.jsonl.gz`](../by_special/explicit_task_part_005.jsonl.gz) | 3.78 MiB |
| [`by_special/has_debug_recovery_part_001.jsonl.gz`](../by_special/has_debug_recovery_part_001.jsonl.gz) | 31.43 MiB |
| [`by_special/has_debug_recovery_part_002.jsonl.gz`](../by_special/has_debug_recovery_part_002.jsonl.gz) | 31.55 MiB |
| [`by_special/has_debug_recovery_part_003.jsonl.gz`](../by_special/has_debug_recovery_part_003.jsonl.gz) | 28.95 MiB |
| [`by_special/has_debug_recovery_part_004.jsonl.gz`](../by_special/has_debug_recovery_part_004.jsonl.gz) | 33.62 MiB |
| [`by_special/has_debug_recovery_part_005.jsonl.gz`](../by_special/has_debug_recovery_part_005.jsonl.gz) | 33.24 MiB |
| [`by_special/has_debug_recovery_part_006.jsonl.gz`](../by_special/has_debug_recovery_part_006.jsonl.gz) | 34.58 MiB |
| [`by_special/has_debug_recovery_part_007.jsonl.gz`](../by_special/has_debug_recovery_part_007.jsonl.gz) | 34.22 MiB |
| [`by_special/has_debug_recovery_part_008.jsonl.gz`](../by_special/has_debug_recovery_part_008.jsonl.gz) | 33.63 MiB |
| [`by_special/has_debug_recovery_part_009.jsonl.gz`](../by_special/has_debug_recovery_part_009.jsonl.gz) | 31.41 MiB |
| [`by_special/has_debug_recovery_part_010.jsonl.gz`](../by_special/has_debug_recovery_part_010.jsonl.gz) | 27.01 MiB |
| [`by_special/has_ground_truth_part_001.jsonl.gz`](../by_special/has_ground_truth_part_001.jsonl.gz) | 20.50 MiB |
| [`by_special/has_ground_truth_part_002.jsonl.gz`](../by_special/has_ground_truth_part_002.jsonl.gz) | 25.97 MiB |
| [`by_special/has_ground_truth_part_003.jsonl.gz`](../by_special/has_ground_truth_part_003.jsonl.gz) | 27.71 MiB |
| [`by_special/has_ground_truth_part_004.jsonl.gz`](../by_special/has_ground_truth_part_004.jsonl.gz) | 24.25 MiB |
| [`by_special/has_ground_truth_part_005.jsonl.gz`](../by_special/has_ground_truth_part_005.jsonl.gz) | 11.02 MiB |
| [`by_special/open_ended_research_part_001.jsonl.gz`](../by_special/open_ended_research_part_001.jsonl.gz) | 31.44 MiB |
| [`by_special/open_ended_research_part_002.jsonl.gz`](../by_special/open_ended_research_part_002.jsonl.gz) | 31.56 MiB |
| [`by_special/open_ended_research_part_003.jsonl.gz`](../by_special/open_ended_research_part_003.jsonl.gz) | 28.87 MiB |
| [`by_special/open_ended_research_part_004.jsonl.gz`](../by_special/open_ended_research_part_004.jsonl.gz) | 33.50 MiB |
| [`by_special/open_ended_research_part_005.jsonl.gz`](../by_special/open_ended_research_part_005.jsonl.gz) | 33.45 MiB |
| [`by_special/open_ended_research_part_006.jsonl.gz`](../by_special/open_ended_research_part_006.jsonl.gz) | 34.61 MiB |
| [`by_special/open_ended_research_part_007.jsonl.gz`](../by_special/open_ended_research_part_007.jsonl.gz) | 32.65 MiB |
| [`by_special/open_ended_research_part_008.jsonl.gz`](../by_special/open_ended_research_part_008.jsonl.gz) | 26.31 MiB |
| [`by_special/open_ended_research_part_009.jsonl.gz`](../by_special/open_ended_research_part_009.jsonl.gz) | 27.35 MiB |
| [`by_special/open_ended_research_part_010.jsonl.gz`](../by_special/open_ended_research_part_010.jsonl.gz) | 24.61 MiB |
| [`by_special/open_ended_research_part_011.jsonl.gz`](../by_special/open_ended_research_part_011.jsonl.gz) | 2.32 MiB |
| [`by_special/prompt_classification.jsonl.gz`](../by_special/prompt_classification.jsonl.gz) | 16.08 MiB |
| [`by_special/prompt_regression.jsonl.gz`](../by_special/prompt_regression.jsonl.gz) | 33.01 MiB |
