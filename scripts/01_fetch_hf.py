#!/usr/bin/env python3
"""
Step 1: Fetch the 29 Single-Source-of-Truth (SSOT) files from
RUC-DataLab/DataScience-Instruct-500K and remotely parse RL/data.zip's
Central Directory via HTTP Range requests into metadata/workspace_index.parquet.
"""
from __future__ import annotations

import os
import struct
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
from huggingface_hub import hf_hub_download

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "raw_hf"
META_DIR = ROOT / "metadata"

REPO_ID = "RUC-DataLab/DataScience-Instruct-500K"

SSOT_FILES = [
    # Stage 1 - DS (9 files)
    "reasoning/SKGInstruct_199989.json",
    "reasoning/TableGPT_29448.json",
    "reasoning/TableQA_distillation_39301.json",
    "reasoning/TableQA_refinement_39301.json",
    "reasoning/dscode_16338.json",
    "reasoning/file_any_2520.json",
    "reasoning/file_csv_3007.json",
    "reasoning/file_database_3833.json",
    "reasoning/file_xlsx_3663.json",
    # Stage 1 - General (5 files)
    "reasoning/code_20000.json",
    "reasoning/math_20000.json",
    "reasoning/science_20000.json",
    "reasoning/other_19998.json",
    "reasoning/instruction_following_20000.json",
    # Stage 2a - Interaction (12 files)
    "interation/data_analysis_3936.json",
    "interation/data_cleaning_1616.json",
    "interation/data_insight_1062.json",
    "interation/data_pipeline_3601.json",
    "interation/data_preparation_3311.json",
    "interation/research_data_analysis_1339.json",
    "interation/research_data_insight_1351.json",
    "interation/research_data_preparation_488.json",
    "interation/research_database_818.json",
    "interation/research_other_3505.json",
    "interation/research_report_generation_4327.json",
    "interation/research_xlsx_848.json",
    # Stage 2b - RL (3 Parquet files)
    "RL/datatask.parquet",
    "RL/reseach.parquet",
    "RL/qa.parquet",
]

DATA_ZIP_URL = f"https://huggingface.co/datasets/{REPO_ID}/resolve/main/RL/data.zip"


def download_one(rel_path: str) -> tuple[str, int]:
    """Download a single file from HuggingFace with retries."""
    target = RAW_DIR / rel_path
    if target.exists() and target.stat().st_size > 0:
        return rel_path, target.stat().st_size
    last_err: Exception | None = None
    for attempt in range(1, 4):
        try:
            out_path = hf_hub_download(
                repo_id=REPO_ID,
                filename=rel_path,
                repo_type="dataset",
                local_dir=str(RAW_DIR),
            )
            return rel_path, os.path.getsize(out_path)
        except Exception as e:
            last_err = e
            time.sleep(2 * attempt)
    raise RuntimeError(f"Failed to download {rel_path}: {last_err}")


def http_range(url: str, start: int, end: int) -> tuple[bytes, int]:
    """Fetch byte range [start, end] inclusive and return (data, total_size)."""
    req = urllib.request.Request(
        url,
        headers={"Range": f"bytes={start}-{end}", "User-Agent": "ds-instruct-etl/1.0"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = resp.read()
        cr = resp.headers.get("Content-Range", "")
        total = int(cr.split("/")[-1]) if "/" in cr else len(data)
        return data, total


def http_head_size(url: str) -> int:
    """Get remote file size via HEAD (following redirects)."""
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "ds-instruct-etl/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        cl = resp.headers.get("Content-Length")
        if cl:
            return int(cl)
    # Fallback 1-byte range
    _, total = http_range(url, 0, 0)
    return total


def parse_remote_zip_index(url: str) -> list[dict]:
    """Parse ZIP Central Directory remotely using HTTP Range requests (supports ZIP64)."""
    total_size = http_head_size(url)
    tail_len = min(65536 + 22, total_size)
    tail, _ = http_range(url, total_size - tail_len, total_size - 1)

    eocd_pos = tail.rfind(b"PK\x05\x06")
    if eocd_pos == -1:
        raise RuntimeError("ZIP EOCD signature not found in tail bytes")

    (
        _disk,
        _cd_disk,
        _entries_disk,
        total_entries,
        cd_size,
        cd_offset,
        _comment_len,
    ) = struct.unpack_from("<HHHHIIH", tail, eocd_pos + 4)

    # Check ZIP64
    if total_entries == 0xFFFF or cd_size == 0xFFFFFFFF or cd_offset == 0xFFFFFFFF:
        loc_pos = tail.rfind(b"PK\x06\x07", 0, eocd_pos)
        if loc_pos == -1:
            raise RuntimeError("ZIP64 EOCD Locator not found")
        zip64_eocd_offset = struct.unpack_from("<Q", tail, loc_pos + 8)[0]
        rel_pos = zip64_eocd_offset - (total_size - tail_len)
        if 0 <= rel_pos and rel_pos + 56 <= len(tail):
            z64 = tail[rel_pos : rel_pos + 56]
        else:
            z64, _ = http_range(url, zip64_eocd_offset, zip64_eocd_offset + 55)
        if z64[:4] != b"PK\x06\x06":
            raise RuntimeError("Invalid ZIP64 EOCD signature")
        total_entries = struct.unpack_from("<Q", z64, 32)[0]
        cd_size = struct.unpack_from("<Q", z64, 40)[0]
        cd_offset = struct.unpack_from("<Q", z64, 48)[0]

    print(f"Remote RL/data.zip: total_size={total_size:,} B, entries={total_entries:,}, cd_size={cd_size:,} B")
    cd_bytes, _ = http_range(url, cd_offset, cd_offset + cd_size - 1)

    rows = []
    pos = 0
    while pos < len(cd_bytes):
        if cd_bytes[pos : pos + 4] != b"PK\x01\x02":
            raise RuntimeError(f"Unexpected CD signature at {pos}")
        (
            _ver_made,
            _ver_need,
            flags,
            _method,
            _mtime,
            _mdate,
            _crc32,
            comp_size,
            uncomp_size,
            fname_len,
            extra_len,
            comment_len,
            _disk_start,
            _int_attr,
            _ext_attr,
            _local_hdr_off,
        ) = struct.unpack_from("<HHHHHHIIIHHHHHII", cd_bytes, pos + 4)

        name_start = pos + 46
        raw_name = cd_bytes[name_start : name_start + fname_len]
        name = raw_name.decode("utf-8" if (flags & 0x800) else "cp437", errors="replace")

        extra = cd_bytes[name_start + fname_len : name_start + fname_len + extra_len]
        if uncomp_size == 0xFFFFFFFF or comp_size == 0xFFFFFFFF:
            ep = 0
            while ep + 4 <= len(extra):
                eid, elen = struct.unpack_from("<HH", extra, ep)
                if eid == 0x0001:
                    vals = []
                    vp = ep + 4
                    if uncomp_size == 0xFFFFFFFF and vp + 8 <= ep + 4 + elen:
                        uncomp_size = struct.unpack_from("<Q", extra, vp)[0]
                        vp += 8
                    if comp_size == 0xFFFFFFFF and vp + 8 <= ep + 4 + elen:
                        comp_size = struct.unpack_from("<Q", extra, vp)[0]
                    break
                ep += 4 + elen

        pos = name_start + fname_len + extra_len + comment_len

        if name.endswith("/"):
            continue

        parts = name.split("/")
        workspace_root = None
        workspace_id = None
        workspace_rel_path = None
        if len(parts) >= 4 and parts[0] == "data" and parts[1] in ("files", "bird"):
            workspace_root = f"{parts[0]}/{parts[1]}"
            workspace_id = parts[2]
            workspace_rel_path = f"{workspace_root}/{workspace_id}"

        filename = parts[-1]
        ext = Path(filename).suffix.lower().lstrip(".")
        rows.append(
            {
                "file_path": name,
                "workspace_root": workspace_root,
                "workspace_id": workspace_id,
                "workspace_rel_path": workspace_rel_path,
                "filename": filename,
                "ext": ext,
                "uncompressed_size": int(uncomp_size),
            }
        )
    return rows


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    META_DIR.mkdir(parents=True, exist_ok=True)

    ws_parquet = META_DIR / "workspace_index.parquet"
    if not ws_parquet.exists():
        print("Parsing remote RL/data.zip Central Directory...")
        ws_rows = parse_remote_zip_index(DATA_ZIP_URL)
        table = pa.Table.from_pylist(ws_rows)
        pq.write_table(table, ws_parquet, compression="zstd")
        print(f"Saved {len(ws_rows):,} workspace file records to {ws_parquet}")
    else:
        print(f"workspace_index.parquet already exists ({ws_parquet.stat().st_size:,} B), skipping.")

    print(f"Downloading {len(SSOT_FILES)} SSOT files from {REPO_ID}...")
    done_count = 0
    total_bytes = 0
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {pool.submit(download_one, p): p for p in SSOT_FILES}
        for fut in as_completed(futures):
            rel_path, sz = fut.result()
            done_count += 1
            total_bytes += sz
            print(f"  [{done_count:02d}/{len(SSOT_FILES)}] {rel_path} ({sz / 1024 / 1024:.2f} MiB)")

    print(f"All {done_count} SSOT files ready. Total size: {total_bytes / 1024 / 1024 / 1024:.2f} GiB")


if __name__ == "__main__":
    main()
