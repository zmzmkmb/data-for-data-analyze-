#!/usr/bin/env python3
"""
按多个维度标签组合筛选唯一样本（自动去重），支持直接导出 JSONL。
示例：
  python3 scripts/filter_by_tags.py --method classification --special has_debug_recovery --out cls_debug.jsonl
  python3 scripts/filter_by_tags.py --special prompt_regression --difficulty difficulty_4
"""
import argparse
import gzip
import glob
import json
import os
import sys


def iter_gz_jsonl(pattern: str):
    for path in sorted(glob.glob(pattern)):
        with gzip.open(path, "rt", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    yield json.loads(line)


def main():
    parser = argparse.ArgumentParser(description="Filter multi-dimensional data science trajectories.")
    parser.add_argument("--root", default=".", help="Repository root directory")
    parser.add_argument("--method", action="append", default=[], help="Required method tag(s)")
    parser.add_argument("--ability", action="append", default=[], help="Required ability tag(s)")
    parser.add_argument("--data-format", action="append", default=[], help="Required data_format tag(s)")
    parser.add_argument("--difficulty", action="append", default=[], help="Allowed difficulty tag(s) (OR)")
    parser.add_argument("--quality", action="append", default=[], help="Allowed quality tag(s) (OR)")
    parser.add_argument("--turns", action="append", default=[], help="Allowed turns_bucket tag(s) (OR)")
    parser.add_argument("--special", action="append", default=[], help="Required special tag(s)")
    parser.add_argument("--out", default="", help="Output JSONL path (optional; only prints count if omitted)")
    parser.add_argument("--limit", type=int, default=0, help="Max records to export (0 = unlimited)")
    args = parser.parse_args()

    # 选一个最窄的起始目录减少扫描量
    if args.special:
        start_glob = os.path.join(args.root, "by_special", f"{args.special[0]}*.jsonl.gz")
    elif args.method:
        start_glob = os.path.join(args.root, "by_method", f"{args.method[0]}*.jsonl.gz")
    elif args.ability:
        start_glob = os.path.join(args.root, "by_ability", f"{args.ability[0]}*.jsonl.gz")
    elif args.data_format:
        start_glob = os.path.join(args.root, "by_data_format", f"{args.data_format[0]}*.jsonl.gz")
    else:
        start_glob = os.path.join(args.root, "by_method", "*.jsonl.gz")

    seen = set()
    matched = 0
    out_fp = open(args.out, "w", encoding="utf-8") if args.out else None

    try:
        for rec in iter_gz_jsonl(start_glob):
            sid = rec.get("sample_id")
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
            if out_fp:
                out_fp.write(json.dumps(rec, ensure_ascii=False) + "\n")
            if args.limit and matched >= args.limit:
                break
    finally:
        if out_fp:
            out_fp.close()

    print(f"Matched unique samples: {matched}")
    if args.out:
        print(f"Exported to: {args.out}")


if __name__ == "__main__":
    main()
