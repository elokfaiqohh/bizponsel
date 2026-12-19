#!/usr/bin/env python
"""Prepare Cloudflare R2 asset migration manifest (read-only source, dry-run by default).

This script NEVER uploads files and NEVER reads .env/credentials.
It inventories local Laravel storage assets and produces a deterministic manifest
for a later, explicitly-approved upload step.

Usage:
  python scripts/prepare_r2_asset_manifest.py
  python scripts/prepare_r2_asset_manifest.py --source ../catalog-be/storage/app/public --out reports/r2_asset_manifest.json

Exit code:
  0 success (manifest written / dry-run completed)
  2 validation/input error
"""
from __future__ import annotations

import argparse
import hashlib
import json
import mimetypes
from dataclasses import dataclass
from pathlib import Path
from typing import Any

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".bmp", ".avif"}
EXPECTED_TOTAL_FILES = 45
EXPECTED_TOTAL_BYTES = 2_084_469


@dataclass(frozen=True)
class ManifestItem:
    key: str
    source_path: str
    size_bytes: int
    sha256: str
    content_type: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "source_path": self.source_path,
            "size_bytes": self.size_bytes,
            "sha256": self.sha256,
            "content_type": self.content_type,
        }


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def guess_content_type(path: Path) -> str:
    ctype, _ = mimetypes.guess_type(path.name)
    if ctype:
        return ctype
    if path.suffix.lower() == ".jpg":
        return "image/jpeg"
    return "application/octet-stream"


def collect_manifest(source_root: Path) -> list[ManifestItem]:
    if not source_root.exists() or not source_root.is_dir():
        raise ValueError(f"Source folder tidak ditemukan atau bukan direktori: {source_root}")

    items: list[ManifestItem] = []
    for path in sorted(source_root.rglob("*")):
        if not path.is_file():
            continue
        if path.name == ".gitignore":
            continue
        if path.suffix.lower() not in IMAGE_EXTS:
            continue
        rel = path.relative_to(source_root).as_posix()
        items.append(
            ManifestItem(
                key=rel,
                source_path=str(path),
                size_bytes=path.stat().st_size,
                sha256=sha256_file(path),
                content_type=guess_content_type(path),
            )
        )

    # Deterministic order by key
    items.sort(key=lambda x: x.key)
    keys = [i.key for i in items]
    dupes = sorted({k for k in keys if keys.count(k) > 1})
    if dupes:
        raise ValueError(f"Manifest mengandung key duplikat: {dupes[:10]}")
    return items


def summarize(items: list[ManifestItem]) -> dict[str, Any]:
    by_top_folder: dict[str, dict[str, int]] = {}
    for item in items:
        top = item.key.split("/", 1)[0] if "/" in item.key else "(root)"
        slot = by_top_folder.setdefault(top, {"count": 0, "bytes": 0})
        slot["count"] += 1
        slot["bytes"] += item.size_bytes
    return {
        "total_files": len(items),
        "total_bytes": sum(i.size_bytes for i in items),
        "by_top_folder": dict(sorted(by_top_folder.items())),
    }


def validate_expected(summary: dict[str, Any], *, strict: bool) -> list[str]:
    issues: list[str] = []
    if summary["total_files"] != EXPECTED_TOTAL_FILES:
        issues.append(
            f"Jumlah file tidak sesuai inventarisasi: expected={EXPECTED_TOTAL_FILES} actual={summary['total_files']}"
        )
    if summary["total_bytes"] != EXPECTED_TOTAL_BYTES:
        issues.append(
            f"Total bytes tidak sesuai inventarisasi: expected={EXPECTED_TOTAL_BYTES} actual={summary['total_bytes']}"
        )
    if issues and strict:
        raise ValueError("; ".join(issues))
    return issues


def build_report(source_root: Path, items: list[ManifestItem], *, strict: bool) -> dict[str, Any]:
    summary = summarize(items)
    issues = validate_expected(summary, strict=strict)
    return {
        "mode": "dry-run",
        "source_root": str(source_root),
        "target": {
            "provider": "r2",
            "bucket": "<from-env-at-upload-time>",
            "public_base_url": "<from-env-at-upload-time>",
            "key_strategy": "preserve-relative-path-from-source-root",
        },
        "expected": {
            "total_files": EXPECTED_TOTAL_FILES,
            "total_bytes": EXPECTED_TOTAL_BYTES,
        },
        "summary": summary,
        "issues": issues,
        "items": [i.as_dict() for i in items],
        "planned_actions": [
            {
                "action": "upload_object",
                "key": i.key,
                "size_bytes": i.size_bytes,
                "content_type": i.content_type,
            }
            for i in items
        ],
        "notes": [
            "Dry-run only. No file uploaded.",
            "No DB changes. No .env/credential reads.",
            "Actual upload step must use explicit confirmation and object storage credentials from environment/secret manager.",
        ],
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build R2 asset manifest (dry-run/read-only)")
    parser.add_argument(
        "--source",
        default="../catalog-be/storage/app/public",
        help="Source folder (default: ../catalog-be/storage/app/public relative to catalog-be-fastapi)",
    )
    parser.add_argument(
        "--out",
        default="reports/r2_asset_manifest_dry_run.json",
        help="Output manifest JSON path (relative to CWD unless absolute)",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Fail when total files/bytes differ from known inventory (45 / 2084469)",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    source_root = Path(args.source).resolve()
    out_path = Path(args.out)
    if not out_path.is_absolute():
        out_path = (Path.cwd() / out_path).resolve()

    try:
        items = collect_manifest(source_root)
        report = build_report(source_root, items, strict=args.strict)
    except ValueError as e:
        print(f"[manifest] ERROR: {e}")
        return 2

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    summary = report["summary"]
    print("[manifest] DRY RUN ONLY - no upload performed")
    print(f"[manifest] source={source_root}")
    print(f"[manifest] output={out_path}")
    print(f"[manifest] total_files={summary['total_files']} total_bytes={summary['total_bytes']}")
    for folder, meta in summary["by_top_folder"].items():
        print(f"[manifest] folder={folder} count={meta['count']} bytes={meta['bytes']}")
    if report["issues"]:
        for issue in report["issues"]:
            print(f"[manifest] WARNING: {issue}")
    else:
        print("[manifest] inventory check: OK (matches 45 files / 2084469 bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
