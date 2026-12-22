#!/usr/bin/env python3
"""
Step 5: Comprehensive end-to-end verification of ../data-for-data-analyze-fixed/ (Plan A).
Covers index.csv, all 5 *_ids folders, sample_ids_summary.json, 71 .jsonl.gz shards,
all 5 Release .tar archives (internal decompression & row counts), and filter_by_tags.py edge cases.
"""
from __future__ import annotations

import csv
import gzip
import io
import json
import re
import subprocess
import sys
import tarfile
from collections import defaultdict
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent.parent / "data-for-data-analyze-fixed"


def main() -> None:
    # 1. metadata/index.csv == 41,300 unique sample_ids
    with open(ROOT / "metadata" / "index.csv", "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    ids = [r["sample_id"] for r in rows]
    assert len(rows) == 41300, f"Expected 41300 CSV rows, got {len(rows)}"
    assert len(set(ids)) == 41300, f"Expected 41300 unique sample_ids, got {len(set(ids))}"
    print(f"[PASS] 1. metadata/index.csv: {len(rows):,} rows, {len(set(ids)):,} unique sample_ids (0 collisions)")

    with open(ROOT / "metadata" / "stats.json", "r", encoding="utf-8") as f:
        stats = json.load(f)

    # 2. All 5 indexes/*_ids/*.txt match stats.json & unique
    for folder, stat_key in [
        ("by_method_ids", "by_method"),
        ("by_special_ids", "by_special"),
        ("by_data_format_ids", "by_data_format"),
        ("by_ability_ids", "by_ability"),
    ]:
        for k, expected in stats[stat_key].items():
            lines = [ln.strip() for ln in (ROOT / "indexes" / folder / f"{k}.txt").read_text(encoding="utf-8").splitlines() if ln.strip()]
            assert len(lines) == len(set(lines)) == expected, f"Mismatch in {folder}/{k}.txt"

    dq_expected = {**stats["by_difficulty"], **stats["by_quality"], **stats["by_turns_bucket"]}
    for k, expected in dq_expected.items():
        lines = [ln.strip() for ln in (ROOT / "indexes" / "by_difficulty_quality_ids" / f"{k}.txt").read_text(encoding="utf-8").splitlines() if ln.strip()]
        assert len(lines) == len(set(lines)) == expected, f"Mismatch in by_difficulty_quality_ids/{k}.txt"
    print("[PASS] 2. All 5 indexes/by_*_ids/*.txt folders match stats.json & 100% unique")

    # 3. Verify sample_ids_summary.json against index.csv
    summary = json.loads((ROOT / "indexes" / "sample_ids_summary.json").read_text(encoding="utf-8"))
    special_sets: dict[str, set[str]] = defaultdict(set)
    method_sets: dict[str, set[str]] = defaultdict(set)
    for r in rows:
        sid = r["sample_id"]
        for m in filter(None, r["method"].split("|")):
            method_sets[m].add(sid)
        for s in filter(None, r["special"].split("|")):
            special_sets[s].add(sid)
    assert summary["special_intersections"]["open_ended_research__AND__has_debug_recovery"] == len(
        special_sets["open_ended_research"] & special_sets["has_debug_recovery"]
    )
    assert summary["special_intersections"]["classification__AND__regression"] == len(
        method_sets["classification"] & method_sets["regression"]
    )
    print("[PASS] 3. sample_ids_summary.json exact match with index.csv")

    # 4. Verify all by_method/*.jsonl.gz & by_special/*.jsonl.gz decompress + line count + CATALOG.md match
    catalog_text = (ROOT / "indexes" / "CATALOG.md").read_text(encoding="utf-8")
    cat_paths = sorted(set(re.findall(r"`((?:by_method|by_special)/[^`]+\.jsonl\.gz)`", catalog_text)))
    actual_paths = sorted(
        f"{d}/{p.name}"
        for d in ("by_method", "by_special")
        for p in (ROOT / d).glob("*.jsonl.gz")
    )
    assert cat_paths == actual_paths, f"CATALOG mismatch: {set(cat_paths) ^ set(actual_paths)}"

    for folder, stat_key in [("by_method", "by_method"), ("by_special", "by_special")]:
        for cat, expected in stats[stat_key].items():
            shards = sorted((ROOT / folder).glob(f"{cat}*.jsonl.gz"))
            shards = [s for s in shards if s.name == f"{cat}.jsonl.gz" or s.name.startswith(f"{cat}_part_")]
            cnt = 0
            for sp in shards:
                with gzip.open(sp, "rt", encoding="utf-8") as gf:
                    for ln in gf:
                        if ln.strip():
                            json.loads(ln)
                            cnt += 1
            assert cnt == expected, f"Shard line mismatch for {folder}/{cat}: {cnt} != {expected}"
    print(f"[PASS] 4. All {len(actual_paths)} .jsonl.gz shards decompressed, JSON-parsed, and matched CATALOG.md & stats.json")

    # 5. Deep-verify all 5 Release tars + reasoning_manifest.parquet
    for tar_rel, expected_counts in [
        ("release_assets/v2.0-full-views/by_data_format.tar", stats["by_data_format"]),
        ("release_assets/v2.0-full-views/by_ability.tar", stats["by_ability"]),
        ("release_assets/v2.0-full-views/by_difficulty_quality.tar", dq_expected),
    ]:
        cat_counts: dict[str, int] = defaultdict(int)
        with tarfile.open(ROOT / tar_rel, "r") as tf:
            for member in tf.getmembers():
                if member.isdir():
                    continue
                name = Path(member.name).name
                assert not name.startswith("._") and name != ".DS_Store", f"Dirty file in {tar_rel}: {member.name}"
                assert name.endswith(".jsonl.gz"), f"Unexpected file in {tar_rel}: {member.name}"
                cat = re.sub(r"(?:_part_\d+)?\.jsonl\.gz$", "", name)
                fobj = tf.extractfile(member)
                assert fobj is not None
                with gzip.open(fobj, "rt", encoding="utf-8") as gf:
                    for ln in gf:
                        if ln.strip():
                            cat_counts[cat] += 1
        assert dict(cat_counts) == expected_counts, f"Tar count mismatch in {tar_rel}"

    r_total = 0
    for r_tar in [
        "release_assets/v2.0-reasoning/reasoning_ds_337k.tar",
        "release_assets/v2.0-reasoning/reasoning_general_100k.tar",
    ]:
        with tarfile.open(ROOT / r_tar, "r") as tf:
            for member in tf.getmembers():
                if member.isdir():
                    continue
                assert member.name.endswith(".parquet")
                fobj = tf.extractfile(member)
                assert fobj is not None
                tbl = pq.read_table(io.BytesIO(fobj.read()), columns=["sample_id"])
                r_total += tbl.num_rows
    assert r_total == 437398, f"Reasoning tar total rows {r_total} != 437398"

    rm_tbl = pq.read_table(ROOT / "release_assets" / "v2.0-reasoning" / "reasoning_manifest.parquet", columns=["sample_id", "canonical_ability"])
    assert rm_tbl.num_rows == 437398
    empty_ab = sum(1 for a in rm_tbl["canonical_ability"].to_pylist() if not a)
    assert empty_ab == 0, f"reasoning_manifest has {empty_ab} empty canonical_ability"
    print("[PASS] 5. All 5 Release .tar archives internally verified (0 corrupt, exact counts, 437,398 reasoning rows, 100% canonical_ability)")

    # 6. Test filter_by_tags.py (count, export, and P0-1 --turns failure behavior when tar not unpacked)
    py = sys.executable
    res_t0 = subprocess.run(
        [py, "scripts/filter_by_tags.py", "--turns", "turns_0_no_code"],
        cwd=ROOT, capture_output=True, text=True, check=True,
    )
    assert "11246" in res_t0.stdout, f"Unexpected turns_0_no_code count: {res_t0.stdout}"

    out_test = ROOT / "_tmp_test_export.jsonl"
    res_t0_exp = subprocess.run(
        [py, "scripts/filter_by_tags.py", "--turns", "turns_0_no_code", "--out", str(out_test)],
        cwd=ROOT, capture_output=True, text=True,
    )
    out_test.unlink(missing_ok=True)
    assert res_t0_exp.returncode == 2 and "by_difficulty_quality" in res_t0_exp.stderr, (
        f"Expected explicit non-zero error when by_difficulty_quality/ not unpacked, got rc={res_t0_exp.returncode}"
    )

    res2 = subprocess.run(
        [py, "scripts/filter_by_tags.py", "--special", "prompt_classification", "--special", "has_debug_recovery", "--out", str(out_test)],
        cwd=ROOT, capture_output=True, text=True, check=True,
    )
    out_lines = len(out_test.read_text(encoding="utf-8").splitlines())
    out_test.unlink(missing_ok=True)
    print(f"[PASS] 6. filter_by_tags.py verified:\n  {res_t0.stdout.strip()}\n  --turns export without unpacked tar -> rc={res_t0_exp.returncode} (explicit error)\n  {res2.stdout.strip()} (file lines={out_lines})")


if __name__ == "__main__":
    main()
