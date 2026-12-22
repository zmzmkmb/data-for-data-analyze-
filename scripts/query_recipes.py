#!/usr/bin/env python3
"""
Step 4: DuckDB-powered query & export recipes over canonical Parquet + manifest.parquet.
Examples:
  .venv/bin/python scripts/query_recipes.py --stage stage2a_coldstart --code-method classification --debug-recovery
  .venv/bin/python scripts/query_recipes.py --stage stage2b_rl --valid-reward-only --no-prompt-dup --out rl_clean.jsonl
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = str(ROOT / "metadata" / "manifest.parquet")
CANON_GLOB = str(ROOT / "data" / "canonical" / "**" / "*.parquet")


def main() -> None:
    parser = argparse.ArgumentParser(description="Query & export DataScience-Instruct-500K canonical dataset.")
    parser.add_argument("--stage", action="append", default=[], help="stage1_single | stage2a_coldstart | stage2b_rl")
    parser.add_argument("--source-group", action="append", default=[], help="e.g. reasoning_ds, interaction_task, rl_datatask")
    parser.add_argument("--task-style", action="append", default=[], help="passive_qa | single_turn_code | explicit_agent_task | constrained_report | open_ended_research")
    parser.add_argument("--turns-bucket", action="append", default=[], help="turns_0_no_code | turns_1_3 | turns_4_7 | turns_8_plus")
    parser.add_argument("--code-method", action="append", default=[], help="AST-verified code method (AND)")
    parser.add_argument("--prompt-hint", action="append", default=[], help="Stripped instruction method hint (AND)")
    parser.add_argument("--debug-recovery", action="store_true", help="Require has_debug_recovery = true")
    parser.add_argument("--exclude-unresolved-error", action="store_true", help="Exclude has_unresolved_error = true")
    parser.add_argument("--valid-protocol-only", action="store_true", help="Require tag_protocol_valid = true")
    parser.add_argument("--valid-reward-only", action="store_true", help="Require has_valid_reward_target = true")
    parser.add_argument("--no-prompt-dup", action="store_true", help="Exclude is_prompt_dup = true")
    parser.add_argument("--out", default="", help="Optional output path (.jsonl or .parquet)")
    parser.add_argument("--limit", type=int, default=0, help="Max rows to export (0 = unlimited)")
    args = parser.parse_args()

    clauses = ["1=1"]
    if args.stage:
        vals = ", ".join(f"'{x}'" for x in args.stage)
        clauses.append(f"m.curriculum_stage IN ({vals})")
    if args.source_group:
        vals = ", ".join(f"'{x}'" for x in args.source_group)
        clauses.append(f"m.source_group IN ({vals})")
    if args.task_style:
        vals = ", ".join(f"'{x}'" for x in args.task_style)
        clauses.append(f"m.task_style IN ({vals})")
    if args.turns_bucket:
        vals = ", ".join(f"'{x}'" for x in args.turns_bucket)
        clauses.append(f"m.interaction_turns_bucket IN ({vals})")
    for cm in args.code_method:
        clauses.append(f"list_contains(m.code_methods, '{cm}')")
    for ph in args.prompt_hint:
        clauses.append(f"list_contains(m.prompt_method_hints, '{ph}')")
    if args.debug_recovery:
        clauses.append("m.has_debug_recovery = true")
    if args.exclude_unresolved_error:
        clauses.append("m.has_unresolved_error = false")
    if args.valid_protocol_only:
        clauses.append("m.tag_protocol_valid = true")
    if args.valid_reward_only:
        clauses.append("m.has_valid_reward_target = true")
    if args.no_prompt_dup:
        clauses.append("m.is_prompt_dup = false")

    where_sql = " AND ".join(clauses)
    if not Path(MANIFEST_PATH).exists():
        print(
            f"Error: {MANIFEST_PATH} not found. In the lightweight GitHub repo layout, please use scripts/filter_by_tags.py (or run 01_fetch_hf.py + 02_build_canonical.py first).",
            file=sys.stderr,
        )
        raise SystemExit(2)
    con = duckdb.connect()

    cnt = con.execute(f"SELECT COUNT(*) FROM read_parquet('{MANIFEST_PATH}') m WHERE {where_sql}").fetchone()[0]
    print(f"Matched unique samples: {cnt:,}")

    if not args.out:
        return

    limit_sql = f"LIMIT {args.limit}" if args.limit > 0 else ""
    out_path = Path(args.out)
    query = f"""
        SELECT d.*
        FROM read_parquet('{CANON_GLOB}') d
        JOIN read_parquet('{MANIFEST_PATH}') m USING (sample_id)
        WHERE {where_sql}
        {limit_sql}
    """
    if out_path.suffix == ".parquet":
        con.execute(f"COPY ({query}) TO '{out_path}' (FORMAT PARQUET, COMPRESSION ZSTD)")
    else:
        rel = con.execute(query)
        cols = [desc[0] for desc in rel.description]
        with open(out_path, "w", encoding="utf-8") as f:
            while True:
                batch = rel.fetchmany(2000)
                if not batch:
                    break
                for row in batch:
                    f.write(json.dumps(dict(zip(cols, row)), ensure_ascii=False, default=str) + "\n")
    print(f"Exported to: {out_path}")


if __name__ == "__main__":
    main()
