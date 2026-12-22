#!/usr/bin/env python3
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
            out_fp.write(json.dumps(rec, ensure_ascii=False) + "\n")
            if args.limit and matched >= args.limit:
                break

    print(f"Matched unique samples: {matched}")
    print(f"Exported to: {args.out}")


if __name__ == "__main__":
    main()
