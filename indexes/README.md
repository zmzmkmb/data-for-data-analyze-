# 轻量级索引目录（v2.0 修复版）

- 本目录下所有 `*_ids/*.txt` 均与 `metadata/index.csv`（41,300 唯一样本，0 ID 碰撞）及 `metadata/stats.json` 严格一致。
- 建议使用 `python3 scripts/filter_by_tags.py` 做快速计数（直查 `index.csv`）或导出去重 JSONL。
