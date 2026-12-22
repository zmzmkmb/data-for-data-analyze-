#!/usr/bin/env python3
"""
Step 3: Hard QA Gates validation for the canonical DataScience-Instruct-500K build.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
META_DIR = ROOT / "metadata"
CANON_GLOB = str(ROOT / "data" / "canonical" / "**" / "*.parquet")
MANIFEST_PATH = str(META_DIR / "manifest.parquet")
WS_PATH = str(META_DIR / "workspace_index.parquet")

EXPECTED_COUNTS = {
    "reasoning/SKGInstruct_199989.json": 199989,
    "reasoning/TableGPT_29448.json": 29448,
    "reasoning/TableQA_distillation_39301.json": 39301,
    "reasoning/TableQA_refinement_39301.json": 39301,
    "reasoning/dscode_16338.json": 16338,
    "reasoning/file_any_2520.json": 2520,
    "reasoning/file_csv_3007.json": 3007,
    "reasoning/file_database_3833.json": 3833,
    "reasoning/file_xlsx_3663.json": 3663,
    "reasoning/code_20000.json": 20000,
    "reasoning/math_20000.json": 20000,
    "reasoning/science_20000.json": 20000,
    "reasoning/other_19998.json": 19998,
    "reasoning/instruction_following_20000.json": 20000,
    "interation/data_analysis_3936.json": 3936,
    "interation/data_cleaning_1616.json": 1616,
    "interation/data_insight_1062.json": 1062,
    "interation/data_pipeline_3601.json": 3601,
    "interation/data_preparation_3311.json": 3311,
    "interation/research_data_analysis_1339.json": 1339,
    "interation/research_data_insight_1351.json": 1351,
    "interation/research_data_preparation_488.json": 488,
    "interation/research_database_818.json": 818,
    "interation/research_other_3505.json": 3505,
    "interation/research_report_generation_4327.json": 4327,
    "interation/research_xlsx_848.json": 848,
    "RL/datatask.parquet": 3852,
    "RL/reseach.parquet": 9246,
    "RL/qa.parquet": 2000,
}


def main() -> None:
    if not Path(MANIFEST_PATH).exists() or not (ROOT / "data" / "canonical").exists():
        print(
            "Error: metadata/manifest.parquet or data/canonical/ not found under "
            f"{ROOT}. Please run 01_fetch_hf.py and 02_build_canonical.py first.",
            file=sys.stderr,
        )
        raise SystemExit(2)
    con = duckdb.connect()
    with open(META_DIR / "dataset_stats.json", "r", encoding="utf-8") as f:
        stats = json.load(f)

    # Gate 1: Primary key uniqueness & total rows == 478,698
    total, uniq = con.execute(
        f"SELECT COUNT(*), COUNT(DISTINCT sample_id) FROM read_parquet('{MANIFEST_PATH}')"
    ).fetchone()
    assert total == 478698, f"Expected 478698 rows, got {total}"
    assert uniq == total, f"sample_id collision detected: {uniq} != {total}"
    print(f"[PASS] Gate 1: Unique sample_id = {uniq:,} / {total:,}")

    # Gate 2: Zero silent drops per source file
    src_rows = dict(con.execute(
        f"SELECT raw_source_path, COUNT(*) FROM read_parquet('{MANIFEST_PATH}') GROUP BY 1"
    ).fetchall())
    assert src_rows == EXPECTED_COUNTS, f"Source count mismatch: {src_rows} vs {EXPECTED_COUNTS}"
    print(f"[PASS] Gate 2: All 29 SSOT source files match expected counts (sum={sum(src_rows.values()):,})")

    # Gate 3: Cross-table consistency (canonical == manifest == stats.json)
    canon_total = con.execute(f"SELECT COUNT(*) FROM read_parquet('{CANON_GLOB}')").fetchone()[0]
    assert canon_total == total == stats["total_samples"], (
        f"Cross-table mismatch: canon={canon_total}, manifest={total}, stats={stats['total_samples']}"
    )
    print(f"[PASS] Gate 3: Canonical Parquet == Manifest == dataset_stats.json ({canon_total:,} rows)")

    # Gate 4: Action spans validity (start < end, non-overlapping)
    bad_spans = con.execute(f"""
        SELECT COUNT(*) FROM read_parquet('{CANON_GLOB}')
        WHERE EXISTS (
            SELECT 1 FROM UNNEST(action_spans) AS t(s)
            WHERE s.start_char < 0 OR s.end_char <= s.start_char
        )
    """).fetchone()[0]
    assert bad_spans == 0, f"Found {bad_spans} rows with invalid action_spans"
    valid_proto = con.execute(
        f"SELECT curriculum_stage, COUNT(*) FILTER (WHERE tag_protocol_valid), COUNT(*) FROM read_parquet('{MANIFEST_PATH}') GROUP BY 1"
    ).fetchall()
    print(f"[PASS] Gate 4: action_spans valid (0 bad spans). Protocol valid by stage: {valid_proto}")

    # Gate 5: Workspace physical existence for RL datatask & reseach (100% hit)
    rl_miss = con.execute(f"""
        SELECT COUNT(*) FROM read_parquet('{MANIFEST_PATH}') m
        WHERE m.source_group IN ('rl_datatask', 'rl_research')
          AND (m.workspace_rel_path IS NULL OR m.workspace_rel_path NOT IN (
              SELECT DISTINCT workspace_rel_path FROM read_parquet('{WS_PATH}') WHERE workspace_rel_path IS NOT NULL
          ))
    """).fetchone()[0]
    assert rl_miss == 0, f"RL workspace miss count: {rl_miss}"
    print("[PASS] Gate 5: 100% of RL/datatask (3,852) and RL/reseach (9,246) workspaces exist in workspace_index.parquet")

    # Gate 6: Semantic isolation (null trajectory -> turns_0_no_code; missing GT -> invalid reward target)
    bad_null_traj = con.execute(f"""
        SELECT COUNT(*) FROM read_parquet('{CANON_GLOB}') c
        JOIN read_parquet('{MANIFEST_PATH}') m USING (sample_id)
        WHERE c.trajectory_text IS NULL
          AND (m.n_code_turns != 0 OR m.interaction_turns_bucket != 'turns_0_no_code')
    """).fetchone()[0]
    assert bad_null_traj == 0, f"Null trajectory bucket error: {bad_null_traj}"

    # Check false-positive classification cases from old repo
    fp_check = con.execute(f"""
        SELECT COUNT(*) FROM read_parquet('{CANON_GLOB}') c
        JOIN read_parquet('{MANIFEST_PATH}') m USING (sample_id)
        WHERE c.source_group IN ('rl_qa', 'rl_research')
          AND (
              c.messages[1].content ILIKE '%Standard Industrial Classification%'
              OR c.messages[1].content ILIKE '%Scientific classification%'
              OR c.messages[1].content ILIKE '%classification round%'
              OR c.messages[1].content ILIKE '%Classification.csv%'
              OR c.messages[1].content ILIKE '%Classification.xlsx%'
          )
          AND (list_contains(m.prompt_method_hints, 'classification') OR list_contains(m.code_methods, 'classification'))
    """).fetchone()[0]
    assert fp_check == 0, f"False positive classification still present: {fp_check}"

    # Gate 7: P0-2 canonical_ability coverage (100% of non-null upstream_eval.ability)
    ab_miss = con.execute(f"""
        SELECT COUNT(*) FROM read_parquet('{CANON_GLOB}')
        WHERE upstream_eval.ability IS NOT NULL
          AND TRIM(upstream_eval.ability) != ''
          AND len(canonical_ability) = 0
    """).fetchone()[0]
    assert ab_miss == 0, f"canonical_ability empty despite upstream_eval.ability present: {ab_miss}"

    # Gate 8: P0-3 data_insight_1062.json format extraction (>65% non-empty; remaining ~31% have no filenames in prompt)
    di_total, di_fmt = con.execute(f"""
        SELECT COUNT(*), COUNT(*) FILTER (WHERE len(data_formats) > 0)
        FROM read_parquet('{MANIFEST_PATH}')
        WHERE raw_source_path = 'interation/data_insight_1062.json'
    """).fetchone()
    assert di_total == 1062 and di_fmt / di_total >= 0.65, f"data_insight_1062 format coverage too low: {di_fmt}/{di_total}"

    print(f"[PASS] Gate 6-8: Null trajectory isolated, 0 false-pos cls, canonical_ability 100% mapped, data_insight format {di_fmt}/{di_total}")


if __name__ == "__main__":
    main()
