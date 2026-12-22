# 五维度交叉统计报告（CROSS_STATS - v2.0 精确去重版）

- **总唯一样本数**：`41,300`（`unique_sample_ids = 41,300`，**0 ID 碰撞**）

## 1. 分析方法（AST 解析） × 专项标签

| 方法 | 总数 | `explicit_task` | `open_ended_research` | `constrained_report` | `has_debug_recovery` | `has_ground_truth` |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `anomaly_detection` | 1,574 | 723 | 791 | 60 | 1,279 | 3 |
| `classification` | 2,260 | 1,162 | 1,028 | 70 | 2,086 | 0 |
| `clustering_dimred` | 4,068 | 1,258 | 2,634 | 176 | 3,708 | 0 |
| `eda_stats` | 26,091 | 13,570 | 11,254 | 1,267 | 20,072 | 1,240 |
| `regression` | 5,072 | 2,384 | 2,495 | 193 | 4,493 | 0 |
| `sql_db` | 1,917 | 1,097 | 819 | 1 | 801 | 1,080 |
| `statistical_testing` | 10,494 | 3,847 | 5,972 | 675 | 8,998 | 2 |
| `time_series` | 1,476 | 223 | 1,173 | 80 | 1,408 | 0 |
| `visualization` | 21,729 | 9,176 | 11,299 | 1,254 | 18,153 | 427 |

## 2. 分析方法 × 交互轮次桶（含独立 `turns_0_no_code`）

| 方法 | `turns_0_no_code` | `turns_1_3` | `turns_4_7` | `turns_8_plus` |
| :--- | ---: | ---: | ---: | ---: |
| `anomaly_detection` | 0 | 233 | 706 | 635 |
| `classification` | 0 | 71 | 950 | 1,239 |
| `clustering_dimred` | 0 | 212 | 1,693 | 2,163 |
| `eda_stats` | 0 | 4,786 | 12,830 | 8,475 |
| `regression` | 0 | 471 | 2,320 | 2,281 |
| `sql_db` | 0 | 1,003 | 446 | 468 |
| `statistical_testing` | 0 | 1,018 | 5,260 | 4,216 |
| `time_series` | 0 | 21 | 594 | 861 |
| `visualization` | 0 | 2,321 | 11,200 | 8,208 |
