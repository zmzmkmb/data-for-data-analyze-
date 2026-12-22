#!/usr/bin/env python3
"""
Step 4 (Plan A): Export the fixed repository in the exact layout of
zmzmkmb/data-for-data-analyze- at ../data-for-data-analyze-fixed/
- 41,300 core multi-turn/RL samples in by_method/, by_special/, metadata/, indexes/, and v2.0-full-views/*.tar
- 437,398 Stage 1 reasoning samples packaged into release_assets/v2.0-reasoning/
"""
from __future__ import annotations

import ast
import csv
import gzip
import json
import re
import shutil
import tarfile
import time
from collections import Counter, defaultdict
from pathlib import Path

import duckdb
import pyarrow.parquet as pq

V2_ROOT = Path(__file__).resolve().parent.parent
OUT_ROOT = V2_ROOT.parent / "data-for-data-analyze-fixed"

MAX_RAW_SHARD_BYTES = 120 * 1024 * 1024  # ~120MB raw JSONL -> ~30-40MB .jsonl.gz


def write_sharded_jsonl_gz(
    out_dir: Path,
    category: str,
    indices: list[int],
    json_lines: list[str],
) -> list[tuple[str, int]]:
    """Write indices to <category>.jsonl.gz or <category>_part_001.jsonl.gz..."""
    out_dir.mkdir(parents=True, exist_ok=True)
    if not indices:
        return []

    shards: list[list[int]] = []
    cur: list[int] = []
    cur_bytes = 0
    for i in indices:
        b = len(json_lines[i].encode("utf-8")) + 1
        if cur and cur_bytes + b > MAX_RAW_SHARD_BYTES:
            shards.append(cur)
            cur = [i]
            cur_bytes = b
        else:
            cur.append(i)
            cur_bytes += b
    if cur:
        shards.append(cur)

    written: list[tuple[str, int]] = []
    if len(shards) == 1:
        fname = f"{category}.jsonl.gz"
        fpath = out_dir / fname
        with gzip.open(fpath, "wt", encoding="utf-8", compresslevel=3) as f:
            for i in shards[0]:
                f.write(json_lines[i] + "\n")
        written.append((fname, fpath.stat().st_size))
    else:
        for idx, shard in enumerate(shards, start=1):
            fname = f"{category}_part_{idx:03d}.jsonl.gz"
            fpath = out_dir / fname
            with gzip.open(fpath, "wt", encoding="utf-8", compresslevel=3) as f:
                for i in shard:
                    f.write(json_lines[i] + "\n")
            written.append((fname, fpath.stat().st_size))
    return written


def build_tar(src_dir: Path, tar_path: Path) -> int:
    tar_path.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(tar_path, "w") as tar:
        tar.add(src_dir, arcname=src_dir.name)
    return tar_path.stat().st_size


def main() -> None:
    t0 = time.time()
    if OUT_ROOT.exists():
        shutil.rmtree(OUT_ROOT)
    for d in ["by_method", "by_special", "metadata", "indexes", "scripts", "release_assets/v2.0-full-views", "release_assets/v2.0-reasoning"]:
        (OUT_ROOT / d).mkdir(parents=True, exist_ok=True)

    con = duckdb.connect()
    print("Loading 41,300 core records (stage2a_coldstart + stage2b_rl)...")
    rel = con.execute(f"""
        SELECT
            c.*,
            m.task_style,
            m.interaction_turns_bucket,
            m.code_methods,
            m.code_syntax_valid,
            m.prompt_method_hints,
            m.n_code_turns,
            m.n_exec_errors,
            m.has_debug_recovery,
            m.has_unresolved_error,
            m.data_formats,
            m.is_prompt_dup
        FROM read_parquet('{V2_ROOT}/data/canonical/stage2*/**/*.parquet', union_by_name=true) c
        JOIN read_parquet('{V2_ROOT}/metadata/manifest.parquet') m USING (sample_id)
        ORDER BY c.sample_id
    """)
    cols = [d[0] for d in rel.description]
    rows = [dict(zip(cols, r)) for r in rel.fetchall()]
    print(f"Loaded {len(rows):,} core rows.")
    assert len(rows) == 41300, f"Expected 41300 rows, got {len(rows)}"

    json_lines: list[str] = []
    csv_rows: list[dict] = []

    by_method_idx: dict[str, list[int]] = defaultdict(list)
    by_special_idx: dict[str, list[int]] = defaultdict(list)
    by_fmt_idx: dict[str, list[int]] = defaultdict(list)
    by_ability_idx: dict[str, list[int]] = defaultdict(list)
    by_dq_idx: dict[str, list[int]] = defaultdict(list)

    by_source_file_cnt: Counter = Counter()

    for idx, r in enumerate(rows):
        sid = r["sample_id"]
        src_path = r["raw_source_path"]
        src_group = "interation" if src_path.startswith("interation/") else "rl"
        src_file = Path(src_path).name
        by_source_file_cnt[src_path] += 1

        msgs = r["messages"] or []
        instruction = msgs[0]["content"] if msgs else ""
        trajectory = r["trajectory_text"] or ""

        ev = r["upstream_eval"] or {}
        has_ev = any(ev.get(k) is not None for k in ("ability", "difficulty", "quality"))
        eval_obj = ev if has_ev else None

        raw_ab = ev.get("ability")
        if raw_ab:
            parsed_ab = None
            if raw_ab.strip().startswith("["):
                try:
                    parsed_ab = ast.literal_eval(raw_ab)
                except Exception:
                    parsed_ab = None
            if isinstance(parsed_ab, (list, tuple)):
                ab_items = [str(a) for a in parsed_ab]
            else:
                ab_items = raw_ab.split(",")
            abilities = sorted({
                re.sub(r"[^a-z0-9]+", "_", a.strip().lower()).strip("_")
                for a in ab_items
                if a.strip()
            }) or ["unlabeled"]
        else:
            abilities = ["unlabeled"]

        diff_val = ev.get("difficulty")
        diff_tag = f"difficulty_{diff_val}" if diff_val is not None else "difficulty_unknown"
        qual_val = ev.get("quality")
        qual_tag = f"quality_{qual_val}" if qual_val is not None else "quality_unknown"
        t_bucket = r["interaction_turns_bucket"]

        decl_files = r["declared_files"] or []
        fmts = list(r["data_formats"] or [])
        if len(decl_files) > 1 and "multi_file" not in fmts:
            fmts.append("multi_file")
        if not fmts:
            fmts = ["unknown"]
        fmts = sorted(set(fmts))

        methods = sorted(set(r["code_methods"] or []))
        hints = sorted(set(r["prompt_method_hints"] or []))

        specials: list[str] = []
        ts = r["task_style"]
        if ts == "explicit_agent_task":
            specials.append("explicit_task")
        elif ts == "open_ended_research":
            specials.append("open_ended_research")
        elif ts == "constrained_report":
            specials.append("constrained_report")
        if r["has_debug_recovery"]:
            specials.append("has_debug_recovery")
        rspec = json.loads(r["reward_spec_json"]) if r["reward_spec_json"] else None
        gt = (rspec.get("ground_truth") or "").strip() if isinstance(rspec, dict) else ""
        has_gt = bool(gt)
        if has_gt:
            specials.append("has_ground_truth")
        if "classification" in hints:
            specials.append("prompt_classification")
        if "regression" in hints:
            specials.append("prompt_regression")
        specials = sorted(set(specials))

        rec_out = {
            "sample_id": sid,
            "source_group": src_group,
            "source_file": src_file,
            "raw_id": r["raw_id"],
            "seed_dataset_id": r["seed_dataset_id"],
            "instruction": instruction,
            "trajectory": trajectory,
            "action_spans": r["action_spans"],
            "evaluation": eval_obj,
            "input_tokens": r["input_tokens"],
            "output_tokens": r["output_tokens"],
            "total_tokens": r["total_tokens"],
            "workspace_id": r["workspace_id"],
            "workspace_root": r["workspace_root"],
            "workspace_rel_path": r["workspace_rel_path"],
            "workspace_link_status": r["workspace_link_status"],
            "reward_spec": rspec,
            "has_valid_reward_target": r["has_valid_reward_target"],
            "has_unresolved_error": r["has_unresolved_error"],
            "is_prompt_dup": r["is_prompt_dup"],
            "external_knowledge": r["external_knowledge"],
            "tags": {
                "method": methods,
                "method_in_prompt": hints,
                "ability": abilities,
                "data_format": fmts,
                "difficulty": diff_tag,
                "quality": qual_tag,
                "turns_bucket": t_bucket,
                "special": specials,
                "n_code_turns": r["n_code_turns"],
                "n_exec_errors": r["n_exec_errors"],
                "referenced_files": [d["name"] for d in decl_files],
            },
        }
        json_lines.append(json.dumps(rec_out, ensure_ascii=False))

        for m in methods:
            by_method_idx[m].append(idx)
        for s in specials:
            by_special_idx[s].append(idx)
        for f_tag in fmts:
            by_fmt_idx[f_tag].append(idx)
        for a_tag in abilities:
            by_ability_idx[a_tag].append(idx)
        by_dq_idx[diff_tag].append(idx)
        by_dq_idx[qual_tag].append(idx)
        by_dq_idx[t_bucket].append(idx)

        csv_rows.append({
            "sample_id": sid,
            "source_group": src_group,
            "source_file": src_file,
            "raw_id": r["raw_id"] or "",
            "seed_dataset_id": r["seed_dataset_id"] or "",
            "total_tokens": r["total_tokens"] if r["total_tokens"] is not None else "",
            "n_code_turns": r["n_code_turns"],
            "n_exec_errors": r["n_exec_errors"],
            "difficulty": diff_tag,
            "quality": qual_tag,
            "turns_bucket": t_bucket,
            "method": "|".join(methods),
            "method_in_prompt": "|".join(hints),
            "ability": "|".join(abilities),
            "data_format": "|".join(fmts),
            "special": "|".join(specials),
            "workspace_id": r["workspace_id"] or "",
            "workspace_root": r["workspace_root"] or "",
            "workspace_rel_path": r["workspace_rel_path"] or "",
            "workspace_link_status": r["workspace_link_status"],
            "has_ground_truth": 1 if has_gt else 0,
            "has_verifiable_gt": 1 if (r["reward_type"] == "verifiable_exact" and has_gt) else 0,
            "has_valid_reward_target": 1 if r["has_valid_reward_target"] else 0,
            "has_unresolved_error": 1 if r["has_unresolved_error"] else 0,
            "is_prompt_dup": 1 if r["is_prompt_dup"] else 0,
        })

    # 1. Write by_method/ & by_special/ shards
    method_shards: list[tuple[str, int]] = []
    for cat in sorted(by_method_idx):
        method_shards.extend(write_sharded_jsonl_gz(OUT_ROOT / "by_method", cat, by_method_idx[cat], json_lines))
    special_shards: list[tuple[str, int]] = []
    for cat in sorted(by_special_idx):
        special_shards.extend(write_sharded_jsonl_gz(OUT_ROOT / "by_special", cat, by_special_idx[cat], json_lines))
    print(f"Wrote {len(method_shards)} by_method shards and {len(special_shards)} by_special shards.")

    # 2. Write 3 Release tars in release_assets/v2.0-full-views/
    tmp_views = OUT_ROOT / "_tmp_views"
    tar_info: list[tuple[str, int]] = []
    for folder_name, idx_map in [
        ("by_data_format", by_fmt_idx),
        ("by_ability", by_ability_idx),
        ("by_difficulty_quality", by_dq_idx),
    ]:
        sub_dir = tmp_views / folder_name
        for cat in sorted(idx_map):
            write_sharded_jsonl_gz(sub_dir, cat, idx_map[cat], json_lines)
        t_sz = build_tar(sub_dir, OUT_ROOT / "release_assets" / "v2.0-full-views" / f"{folder_name}.tar")
        tar_info.append((f"{folder_name}.tar", t_sz))
        shutil.rmtree(sub_dir)
    shutil.rmtree(tmp_views, ignore_errors=True)
    print(f"Built 3 v2.0-full-views tars: {tar_info}")

    # 3. Package Stage 1 reasoning/ (437,398 rows) into release_assets/v2.0-reasoning/
    r_dir = OUT_ROOT / "release_assets" / "v2.0-reasoning"
    r_ds_tar = build_tar(V2_ROOT / "data" / "canonical" / "stage1_single" / "reasoning_ds", r_dir / "reasoning_ds_337k.tar")
    r_gen_tar = build_tar(V2_ROOT / "data" / "canonical" / "stage1_single" / "reasoning_general", r_dir / "reasoning_general_100k.tar")
    con.execute(f"""
        COPY (
            SELECT * FROM read_parquet('{V2_ROOT}/metadata/manifest.parquet')
            WHERE curriculum_stage = 'stage1_single'
        ) TO '{r_dir}/reasoning_manifest.parquet' (FORMAT PARQUET, COMPRESSION ZSTD)
    """)
    print(f"Built v2.0-reasoning tars: ds={r_ds_tar/1024/1024:.2f} MiB, gen={r_gen_tar/1024/1024:.2f} MiB")

    # 4. Write metadata/
    csv_path = OUT_ROOT / "metadata" / "index.csv"
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
        writer.writeheader()
        writer.writerows(csv_rows)

    shutil.copy2(V2_ROOT / "metadata" / "workspace_index.parquet", OUT_ROOT / "metadata" / "workspace_index.parquet")

    stats = {
        "total_samples": len(rows),
        "unique_sample_ids": len({r["sample_id"] for r in rows}),
        "by_source_file": {k: v for k, v in sorted(by_source_file_cnt.items())},
        "has_verifiable_gt": sum(r["has_verifiable_gt"] for r in csv_rows),
        "by_method": {k: len(v) for k, v in sorted(by_method_idx.items(), key=lambda x: -len(x[1]))},
        "by_method_in_prompt": {
            "regression": len(by_special_idx.get("prompt_regression", [])),
            "classification": len(by_special_idx.get("prompt_classification", [])),
        },
        "by_ability": {k: len(v) for k, v in sorted(by_ability_idx.items(), key=lambda x: -len(x[1]))},
        "by_data_format": {k: len(v) for k, v in sorted(by_fmt_idx.items(), key=lambda x: -len(x[1]))},
        "by_difficulty": {k: len(v) for k, v in sorted(by_dq_idx.items()) if k.startswith("difficulty_")},
        "by_quality": {k: len(v) for k, v in sorted(by_dq_idx.items()) if k.startswith("quality_")},
        "by_turns_bucket": {k: len(v) for k, v in sorted(by_dq_idx.items()) if k.startswith("turns_")},
        "by_special": {k: len(v) for k, v in sorted(by_special_idx.items(), key=lambda x: -len(x[1]))},
        "reasoning_release_samples": 437398,
    }
    with open(OUT_ROOT / "metadata" / "stats.json", "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)

    shutil.copy2(V2_ROOT / "metadata" / "taxonomy.json", OUT_ROOT / "metadata" / "taxonomy.json")

    # 5. Write indexes/by_*_ids/*.txt + CROSS_STATS.md + sample_ids_summary.json + CATALOG.md
    for sub, idx_map in [
        ("by_method_ids", by_method_idx),
        ("by_special_ids", by_special_idx),
        ("by_data_format_ids", by_fmt_idx),
        ("by_ability_ids", by_ability_idx),
        ("by_difficulty_quality_ids", by_dq_idx),
    ]:
        p = OUT_ROOT / "indexes" / sub
        p.mkdir(parents=True, exist_ok=True)
        for cat, idxs in idx_map.items():
            with open(p / f"{cat}.txt", "w", encoding="utf-8") as f:
                for i in idxs:
                    f.write(rows[i]["sample_id"] + "\n")

    # Exact cross stats using unique sample_id sets (now 100% collision-free)
    special_sets = {k: set(v) for k, v in by_special_idx.items()}
    method_sets = {k: set(v) for k, v in by_method_idx.items()}
    dq_sets = {k: set(v) for k, v in by_dq_idx.items()}

    cross_summary = {
        "method_x_special": {
            m: {s: len(method_sets[m] & special_sets[s]) for s in sorted(special_sets)}
            for m in sorted(method_sets)
        },
        "method_x_turns": {
            m: {t: len(method_sets[m] & dq_sets[t]) for t in ["turns_0_no_code", "turns_1_3", "turns_4_7", "turns_8_plus"] if t in dq_sets}
            for m in sorted(method_sets)
        },
        "special_intersections": {
            "open_ended_research__AND__has_debug_recovery": len(special_sets.get("open_ended_research", set()) & special_sets.get("has_debug_recovery", set())),
            "prompt_classification__AND__has_debug_recovery": len(special_sets.get("prompt_classification", set()) & special_sets.get("has_debug_recovery", set())),
            "prompt_regression__AND__has_debug_recovery": len(special_sets.get("prompt_regression", set()) & special_sets.get("has_debug_recovery", set())),
            "classification__AND__regression": len(method_sets.get("classification", set()) & method_sets.get("regression", set())),
        },
    }
    with open(OUT_ROOT / "indexes" / "sample_ids_summary.json", "w", encoding="utf-8") as f:
        json.dump(cross_summary, f, ensure_ascii=False, indent=2)

    # CROSS_STATS.md
    cs_lines = [
        "# 五维度交叉统计报告（CROSS_STATS - v2.0 精确去重版）\n",
        f"- **总唯一样本数**：`{len(rows):,}`（`unique_sample_ids = {stats['unique_sample_ids']:,}`，**0 ID 碰撞**）\n",
        "## 1. 分析方法（AST 解析） × 专项标签\n",
        "| 方法 | 总数 | `explicit_task` | `open_ended_research` | `constrained_report` | `has_debug_recovery` | `has_ground_truth` |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for m in sorted(method_sets):
        row_vals = [len(method_sets[m] & special_sets.get(s, set())) for s in ["explicit_task", "open_ended_research", "constrained_report", "has_debug_recovery", "has_ground_truth"]]
        cs_lines.append(f"| `{m}` | {len(method_sets[m]):,} | " + " | ".join(f"{v:,}" for v in row_vals) + " |")

    cs_lines.extend([
        "\n## 2. 分析方法 × 交互轮次桶（含独立 `turns_0_no_code`）\n",
        "| 方法 | `turns_0_no_code` | `turns_1_3` | `turns_4_7` | `turns_8_plus` |",
        "| :--- | ---: | ---: | ---: | ---: |",
    ])
    for m in sorted(method_sets):
        vals = [len(method_sets[m] & dq_sets.get(t, set())) for t in ["turns_0_no_code", "turns_1_3", "turns_4_7", "turns_8_plus"]]
        cs_lines.append(f"| `{m}` | " + " | ".join(f"{v:,}" for v in vals) + " |")
    (OUT_ROOT / "indexes" / "CROSS_STATS.md").write_text("\n".join(cs_lines) + "\n", encoding="utf-8")

    # CATALOG.md
    m_total_mib = sum(sz for _, sz in method_shards) / (1024 ** 2)
    s_total_mib = sum(sz for _, sz in special_shards) / (1024 ** 2)
    cat_lines = [
        "# 完整数据目录与分片清单（CATALOG - v2.0 修复版）\n",
        "## 1. GitHub Releases (`v2.0-full-views`) 归档包\n",
        "| 文件名 | 精确大小 | 说明 |",
        "| :--- | ---: | :--- |",
    ]
    for fname, sz in tar_info:
        cat_lines.append(f"| `{fname}` | {sz / (1024**2):.2f} MiB | 41,300 唯一样本对应维度切片 |")
    cat_lines.extend([
        "\n## 2. GitHub Releases (`v2.0-reasoning`) Stage-1 单能力微调数据集（437,398 条）\n",
        "| 文件名 | 精确大小 | 说明 |",
        "| :--- | ---: | :--- |",
        f"| `reasoning_ds_337k.tar` | {r_ds_tar / (1024**2):.2f} MiB | 9 个 DS 推理 Parquet（337,400 条） |",
        f"| `reasoning_general_100k.tar` | {r_gen_tar / (1024**2):.2f} MiB | 5 个通用推理 Parquet（99,998 条） |",
        f"| `reasoning_manifest.parquet` | {(r_dir / 'reasoning_manifest.parquet').stat().st_size / (1024**2):.2f} MiB | Stage-1 437,398 条轻量级索引与标签表 |",
        "\n## 3. GitHub Releases (`v1.0-raw-data`) 原始工作区镜像\n",
        "- `data.zip.part_01` ~ `data.zip.part_16`（总计 `3,245,771,309` 字节 / `3.02 GiB`，40,270 个原始文件）",
        "- `SHA256SUMS.txt`（`1,403 B`）\n",
        "## 3.5 元数据文件（`metadata/`）\n",
        f"- [`metadata/index.csv`](../metadata/index.csv)（{csv_path.stat().st_size / (1024**2):.2f} MiB，41,300 唯一样本总表）",
        f"- [`metadata/workspace_index.parquet`](../metadata/workspace_index.parquet)（{(OUT_ROOT / 'metadata' / 'workspace_index.parquet').stat().st_size / 1024:.2f} KiB，40,270 个工作区文件清单）",
        "- [`metadata/stats.json`](../metadata/stats.json) 与 [`metadata/taxonomy.json`](../metadata/taxonomy.json)\n",
        f"## 4. `main` 分支 `by_method/`（{len(method_shards)} 个分片，合计 {m_total_mib:.2f} MiB）\n",
        "| 文件路径 | 大小 |",
        "| :--- | ---: |",
    ])
    for fname, sz in method_shards:
        cat_lines.append(f"| [`by_method/{fname}`](../by_method/{fname}) | {sz / (1024**2):.2f} MiB |")
    cat_lines.extend([
        f"\n## 5. `main` 分支 `by_special/`（{len(special_shards)} 个分片，合计 {s_total_mib:.2f} MiB）\n",
        "| 文件路径 | 大小 |",
        "| :--- | ---: |",
    ])
    for fname, sz in special_shards:
        cat_lines.append(f"| [`by_special/{fname}`](../by_special/{fname}) | {sz / (1024**2):.2f} MiB |")
    (OUT_ROOT / "indexes" / "CATALOG.md").write_text("\n".join(cat_lines) + "\n", encoding="utf-8")

    (OUT_ROOT / "indexes" / "README.md").write_text(
        "# 轻量级索引目录（v2.0 修复版）\n\n"
        "- 本目录下所有 `*_ids/*.txt` 均与 `metadata/index.csv`（41,300 唯一样本，0 ID 碰撞）及 `metadata/stats.json` 严格一致。\n"
        "- 建议使用 `python3 scripts/filter_by_tags.py` 做快速计数（直查 `index.csv`）或导出去重 JSONL。\n",
        encoding="utf-8",
    )

    # 6. Copy ETL scripts & write fixed filter_by_tags.py
    for s in ["01_fetch_hf.py", "02_build_canonical.py", "03_qa_gates.py", "04_export_github_layout.py", "05_verify_github_layout.py", "query_recipes.py"]:
        shutil.copy2(V2_ROOT / "scripts" / s, OUT_ROOT / "scripts" / s)

    filter_py = '''#!/usr/bin/env python3
"""
按多个维度标签组合筛选唯一样本（v2.0 修复版）：
- 统计模式直接读取 metadata/index.csv（毫秒级、零碰撞）
- 导出模式支持全部 5 维度起始路由（含 --turns / --difficulty / --quality），缺失目录时明确报错退出
"""
import argparse
import csv
import glob
import gzip
import json
import os
import sys


def resolve_shards(folder: str, prefix: str | None = None) -> list[str]:
    if not os.path.isdir(folder):
        print(
            f"Error: 目录不存在: {folder}。若筛选 ability / data_format / difficulty / quality / turns，"
            "请先从 Release v2.0-full-views 下载并解压对应 .tar 包到仓库根目录。",
            file=sys.stderr,
        )
        sys.exit(2)
    if prefix is None:
        paths = sorted(glob.glob(os.path.join(folder, "turns_*.jsonl.gz")))
    else:
        exact = os.path.join(folder, f"{prefix}.jsonl.gz")
        parts = sorted(glob.glob(os.path.join(folder, f"{prefix}_part_*.jsonl.gz")))
        paths = ([exact] if os.path.exists(exact) else []) + parts
    if not paths:
        print(f"Error: 未找到匹配分片 ({folder}, prefix={prefix})。", file=sys.stderr)
        sys.exit(2)
    return paths


def iter_gz_jsonl(paths: list[str]):
    for path in paths:
        with gzip.open(path, "rt", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    yield json.loads(line)


def match_csv_row(row: dict, args) -> bool:
    methods = set(filter(None, row["method"].split("|")))
    abilities = set(filter(None, row["ability"].split("|")))
    fmts = set(filter(None, row["data_format"].split("|")))
    specials = set(filter(None, row["special"].split("|")))
    if any(m not in methods for m in args.method):
        return False
    if any(a not in abilities for a in args.ability):
        return False
    if any(d not in fmts for d in args.data_format):
        return False
    if args.difficulty and row["difficulty"] not in args.difficulty:
        return False
    if args.quality and row["quality"] not in args.quality:
        return False
    if args.turns and row["turns_bucket"] not in args.turns:
        return False
    if any(s not in specials for s in args.special):
        return False
    return True


def main():
    parser = argparse.ArgumentParser(description="Filter multi-dimensional data science trajectories (v2.0).")
    parser.add_argument("--root", default=".", help="Repository root directory")
    parser.add_argument("--method", action="append", default=[])
    parser.add_argument("--ability", action="append", default=[])
    parser.add_argument("--data-format", action="append", default=[])
    parser.add_argument("--difficulty", action="append", default=[])
    parser.add_argument("--quality", action="append", default=[])
    parser.add_argument("--turns", action="append", default=[])
    parser.add_argument("--special", action="append", default=[])
    parser.add_argument("--out", default="", help="Output JSONL path (if omitted, fast-counts via metadata/index.csv)")
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()

    if not args.out:
        csv_path = os.path.join(args.root, "metadata", "index.csv")
        matched = 0
        with open(csv_path, "r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if match_csv_row(row, args):
                    matched += 1
        print(f"Matched unique samples: {matched}")
        return

    if args.special:
        paths = resolve_shards(os.path.join(args.root, "by_special"), args.special[0])
    elif args.method:
        paths = resolve_shards(os.path.join(args.root, "by_method"), args.method[0])
    elif args.ability:
        paths = resolve_shards(os.path.join(args.root, "by_ability"), args.ability[0])
    elif args.data_format:
        paths = resolve_shards(os.path.join(args.root, "by_data_format"), args.data_format[0])
    elif args.turns:
        paths = resolve_shards(os.path.join(args.root, "by_difficulty_quality"), args.turns[0])
    elif args.difficulty:
        paths = resolve_shards(os.path.join(args.root, "by_difficulty_quality"), args.difficulty[0])
    elif args.quality:
        paths = resolve_shards(os.path.join(args.root, "by_difficulty_quality"), args.quality[0])
    else:
        paths = resolve_shards(os.path.join(args.root, "by_difficulty_quality"), None)

    seen = set()
    matched = 0
    with open(args.out, "w", encoding="utf-8") as out_fp:
        for rec in iter_gz_jsonl(paths):
            sid = rec["sample_id"]
            if sid in seen:
                continue
            tags = rec.get("tags", {})
            if any(m not in tags.get("method", []) for m in args.method):
                continue
            if any(a not in tags.get("ability", []) for a in args.ability):
                continue
            if any(d not in tags.get("data_format", []) for d in args.data_format):
                continue
            if args.difficulty and tags.get("difficulty") not in args.difficulty:
                continue
            if args.quality and tags.get("quality") not in args.quality:
                continue
            if args.turns and tags.get("turns_bucket") not in args.turns:
                continue
            if any(s not in tags.get("special", []) for s in args.special):
                continue
            seen.add(sid)
            matched += 1
            out_fp.write(json.dumps(rec, ensure_ascii=False) + "\\n")
            if args.limit and matched >= args.limit:
                break

    print(f"Matched unique samples: {matched}")
    print(f"Exported to: {args.out}")


if __name__ == "__main__":
    main()
'''
    (OUT_ROOT / "scripts" / "filter_by_tags.py").write_text(filter_py, encoding="utf-8")
    (OUT_ROOT / ".gitignore").write_text("__pycache__/\n*.pyc\n.DS_Store\nrelease_assets/\n", encoding="utf-8")

    # 7. Write README.md
    readme = f"""# Data for Data Analyze (v2.0 修复版)

面向数据分析智能体（Data Analysis Agent）的多维度分类轨迹库，基于 [RUC-DataLab/DataScience-Instruct-500K](https://huggingface.co/datasets/RUC-DataLab/DataScience-Instruct-500K) 完整重建与校验。

## v2.0 核心修复（对比 v1.0）

1. **彻底解决 `sample_id` 碰撞**：41,300 条核心样本 `unique_sample_ids = {stats['unique_sample_ids']:,}`（100% 唯一，0 碰撞），原 `research_*.json` ID 保留为 `raw_id` / `seed_dataset_id`，修复 `filter_by_tags.py` 误丢 84.6% 样本及 `CROSS_STATS.md` 统计失真。
2. **AST/Import 精确打标**：`by_method/` 基于 `<Code>` 块 Python AST 解析（`LogisticRegression` 归 `classification`），取消 `eda_descriptive` 兜底垃圾桶；`prompt_classification` / `prompt_regression` 先剥离 `# Data` 文件清单，彻底消除 `Classification.csv`、`Standard Industrial Classification` 等误报。
3. **独立 `turns_0_no_code` 桶 & 监督信号区分**：11,246 条无代码 RL 样本（`reseach.parquet` + `qa.parquet`）不再混入 `turns_1_3`；`metadata/index.csv` 新增 `has_verifiable_gt`（5,836 条可验证标答），与包含开放研究数据表上下文的 `has_ground_truth`（15,066 条）明确区分。
4. **工作区显式路由**：新增 `workspace_root`（`data/files` / `data/bird`）、`workspace_rel_path`、`workspace_link_status` 与 `metadata/workspace_index.parquet`（40,270 个原始文件）；其中 `RL/datatask`（3,852）与 `RL/reseach`（9,246）100% 精确关联至 `RL/data.zip`，`interation/` 为离线轨迹（`unlinked_offline_only`）。
5. **补齐 Stage-1 `reasoning/`（437,398 条）**：独立打包于 `release_assets/v2.0-reasoning/`（`reasoning_ds_337k.tar` + `reasoning_general_100k.tar` + `reasoning_manifest.parquet`）。
6. **完整可复现 ETL**：开源全部构建与质检脚本（`scripts/01_fetch_hf.py` ~ `05_verify_github_layout.py`、`query_recipes.py`）。

## 数据总览

- **核心多轮/RL 主视图**：**41,300 条**（`interation/` 26,202 + `RL/` 15,098）
  - `by_method/`（{len(method_shards)} 分片，{m_total_mib:.2f} MiB）
  - `by_special/`（{len(special_shards)} 分片，{s_total_mib:.2f} MiB）
  - `release_assets/v2.0-full-views/`：`by_data_format.tar`、`by_ability.tar`、`by_difficulty_quality.tar`
- **Stage-1 单能力推理（独立分区）**：**437,398 条**（`reasoning_ds_337k.tar` 337,400 + `reasoning_general_100k.tar` 99,998）
- **详细分片清单与交叉统计**：见 [`indexes/CATALOG.md`](./indexes/CATALOG.md) 与 [`indexes/CROSS_STATS.md`](./indexes/CROSS_STATS.md)。
"""
    (OUT_ROOT / "README.md").write_text(readme, encoding="utf-8")
    print(f"Exported fixed repo to {OUT_ROOT} in {time.time() - t0:.2f}s.")


if __name__ == "__main__":
    main()
