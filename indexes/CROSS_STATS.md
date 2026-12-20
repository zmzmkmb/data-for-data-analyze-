# 多维度交叉统计报告（CROSS_STATS）

本报告由 `metadata/index.csv`（共 **41,300** 条唯一样本）自动计算生成，所有交叉数字均按 `sample_id` **唯一去重计数**。

## 1. 分析方法 × 专项评估标签（`by_method × by_special`）

| 方法 \ 专项标签 | `prompt_cls` | `prompt_reg` | `debug_recovery` | `ground_truth` | `explicit_task` | `open_ended` | `constrained` |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `eda_descriptive` | 0 | 0 | 6,759 | 14,364 | 12,561 | 9,050 | 2,660 |
| `statistical_testing` | 881 | 2,171 | 9,613 | 197 | 4,211 | 4,081 | 3,131 |
| `regression` | 325 | 3,160 | 5,356 | 77 | 3,170 | 1,974 | 1,157 |
| `clustering_dimred` | 480 | 1,014 | 4,747 | 97 | 1,917 | 2,108 | 1,393 |
| `classification` | 1,993 | 361 | 2,650 | 266 | 1,627 | 982 | 606 |
| `time_series` | 264 | 665 | 2,677 | 72 | 1,070 | 1,142 | 812 |
| `anomaly_detection` | 328 | 1,049 | 1,949 | 95 | 1,743 | 536 | 374 |

## 2. 分析方法 × 交互轮次复杂度（`by_method × turns_bucket`）

| 方法 \ 轮次 | `short (1–3)` | `medium (4–7)` | `long (≥8)` |
| :--- | ---: | ---: | ---: |
| `eda_descriptive` | 16,734 | 5,662 | 1,875 |
| `statistical_testing` | 1,316 | 5,598 | 4,509 |
| `regression` | 724 | 3,023 | 2,554 |
| `clustering_dimred` | 462 | 2,376 | 2,580 |
| `classification` | 446 | 1,357 | 1,412 |
| `time_series` | 184 | 1,460 | 1,380 |
| `anomaly_detection` | 550 | 1,379 | 724 |

## 3. 高频研究交集组合（唯一去重）

| 组合条件 | 唯一样本数 |
| :--- | ---: |
| `prompt_classification_AND_has_debug_recovery` | **1,252** |
| `prompt_regression_AND_has_debug_recovery` | **2,186** |
| `prompt_classification_AND_has_ground_truth` | **266** |
| `prompt_regression_AND_has_ground_truth` | **77** |
| `classification_AND_regression` | **701** |
| `classification_AND_turns_long_8_plus` | **921** |
| `regression_AND_turns_long_8_plus` | **1,013** |
| `has_debug_recovery_AND_has_ground_truth` | **0** |
| `open_ended_research_AND_has_debug_recovery` | **519** |
| `sqlite_db_AND_has_ground_truth` | **1,698** |

## 4. 分类/回归明确指令 × 官方难度（`prompt_cls / prompt_reg × difficulty`）

| 明确指令类型 | `diff_2` | `diff_3` | `diff_4` | `diff_5` | `unknown (含RL等)` |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `prompt_classification` | 0 | 9 | 1,192 | 148 | 644 |
| `prompt_regression` | 0 | 1 | 2,363 | 403 | 393 |

## 5. Top 15 复合方法组合（同时包含 ≥ 2 种分析方法）

| 方法组合 | 唯一样本数 |
| :--- | ---: |
| `regression + statistical_testing` | 1,826 |
| `clustering_dimred + statistical_testing` | 731 |
| `clustering_dimred + regression + statistical_testing` | 687 |
| `classification + statistical_testing` | 622 |
| `statistical_testing + time_series` | 371 |
| `anomaly_detection + clustering_dimred + regression + statistical_testing` | 358 |
| `regression + statistical_testing + time_series` | 348 |
| `classification + clustering_dimred + statistical_testing` | 300 |
| `clustering_dimred + regression` | 291 |
| `anomaly_detection + regression + statistical_testing` | 290 |
| `clustering_dimred + regression + statistical_testing + time_series` | 246 |
| `classification + clustering_dimred` | 206 |
| `clustering_dimred + statistical_testing + time_series` | 206 |
| `clustering_dimred + time_series` | 198 |
| `anomaly_detection + statistical_testing` | 189 |

## 6. `classification` 与 `regression` 主要来源文件 Top 8

| 来源文件 | `classification` | `regression` |
| :--- | ---: | ---: |
| `interation/data_analysis_3936.json` | 705 | 2,528 |
| `interation/research_other_3505.json` | 523 | 1,073 |
| `interation/data_pipeline_3601.json` | 834 | 559 |
| `interation/research_report_generation_4327.json` | 343 | 636 |
| `interation/research_data_analysis_1339.json` | 135 | 431 |
| `interation/research_data_insight_1351.json` | 141 | 409 |
| `rl/reseach.parquet` | 225 | 73 |
| `interation/research_database_818.json` | 92 | 200 |
