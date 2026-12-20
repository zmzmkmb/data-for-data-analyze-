# `indexes/` — 轻量级数据索引与交叉统计

不需要下载数百 MB 的 `.jsonl.gz` 数据本体，直接在本目录下即可完成**文件导航、精确交叉统计、以及按 `sample_id` 做集合交并差筛选**。

## 文件说明

| 路径 | 用途 |
| :--- | :--- |
| [`CATALOG.md`](./CATALOG.md) | `main` 分支全部分片 + Releases `v1.0-full-views` 归档包的精确大小与下载链接 |
| [`CROSS_STATS.md`](./CROSS_STATS.md) | 五维度交叉统计矩阵（方法×专项标签、方法×轮次、难度分布、复合组合 Top 15） |
| [`sample_ids_summary.json`](./sample_ids_summary.json) | 机读版各标签 ID 计数与高频交叉交集汇总 |
| `by_method_ids/` | 7 个分析方法类别的 `sample_id` 列表（每行一个 ID） |
| `by_special_ids/` | 7 个专项标签的 `sample_id` 列表 |
| `by_data_format_ids/` | 7 种数据源格式的 `sample_id` 列表 |
| `by_ability_ids/` | 全部官方能力标签的 `sample_id` 列表 |
| `by_difficulty_quality_ids/` | 难度、质量、交互轮次的 `sample_id` 列表 |

## 轻量级 ID 交集示例

```bash
# 不下载大文件，直接求「明确要求分类 ∩ 报错自修复」的样本数量
comm -12 <(sort indexes/by_special_ids/prompt_classification.txt) \
         <(sort indexes/by_special_ids/has_debug_recovery.txt) | wc -l
```
