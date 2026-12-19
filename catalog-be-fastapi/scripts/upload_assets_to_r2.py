#!/usr/bin/env python
"""Upload BizPonsel static assets to Cloudflare R2 (S3-compatible) using an existing manifest.

SAFETY DEFAULTS:
- Dry-run by default (NO upload).
- Real upload requires: --execute --confirm-execute UPLOAD_ASSETS_TO_R2_BIZPONSEL_STAGING
- Does NOT overwrite existing objects by default (use --overwrite to allow).
- Never prints credential/secret/token values.
- Does not touch DB, frontend, or Laravel source assets.

Expected manifest: reports/r2_asset_manifest_dry_run.json (45 files, 2084469 bytes).
Source assets (read-only): ../catalog-be/storage/app/public

Required env vars for --execute:
  S3_ENDPOINT_URL
  S3_ACCESS_KEY_ID
  S3_SECRET_ACCESS_KEY
  S3_BUCKET
Optional env vars:
  S3_REGION (default: auto)
  S3_PUBLIC_BASE_URL (used only for display/verification URL hints)

Usage (dry-run):
  python scripts/upload_assets_to_r2.py

Usage (execute, after explicit approval):
  python scripts/upload_assets_to_r2.py --execute --confirm-execute UPLOAD_ASSETS_TO_R2_BIZPONSEL_STAGING
"""
from __future__ import annotations

import argparse
import hashlib
import json
import mimetypes
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

EXPECTED_TOTAL_FILES = 45
EXPECTED_TOTAL_BYTES = 2_084_469
CONFIRM_TOKEN = "UPLOAD_ASSETS_TO_R2_BIZPONSEL_STAGING"


@dataclass(frozen=True)
class ManifestItem:
    key: str
    source_path: str
    size_bytes: int
    sha256: str
    content_type: str


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def guess_content_type(path: Path, manifest_value: str | None = None) -> str:
    if manifest_value:
        return manifest_value
    ctype, _ = mimetypes.guess_type(path.name)
    if ctype:
        return ctype
    if path.suffix.lower() == ".jpg":
        return "image/jpeg"
    return "application/octet-stream"


def load_manifest(path: Path) -> tuple[dict[str, Any], list[ManifestItem]]:
    if not path.exists():
        raise ValueError(f"Manifest tidak ditemukan: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    raw_items = data.get("items")
    if not isinstance(raw_items, list) or not raw_items:
        raise ValueError("Manifest tidak valid: field 'items' kosong/tidak sesuai.")

    items: list[ManifestItem] = []
    seen: set[str] = set()
    for i, raw in enumerate(raw_items):
        if not isinstance(raw, dict):
            raise ValueError(f"Manifest item #{i} tidak valid.")
        key = str(raw.get("key") or "").strip().replace("\\", "/")
        source_path = str(raw.get("source_path") or "").strip()
        if not key or not source_path:
            raise ValueError(f"Manifest item #{i} wajib memiliki key dan source_path.")
        if key in seen:
            raise ValueError(f"Manifest memiliki key duplikat: {key}")
        seen.add(key)
        size_bytes = int(raw.get("size_bytes") or 0)
        sha256 = str(raw.get("sha256") or "").strip().lower()
        content_type = str(raw.get("content_type") or "").strip()
        if size_bytes <= 0 or len(sha256) != 64:
            raise ValueError(f"Manifest item #{i} ({key}) size/sha256 tidak valid.")
        items.append(ManifestItem(key=key, source_path=source_path, size_bytes=size_bytes, sha256=sha256, content_type=content_type))

    items.sort(key=lambda x: x.key)
    return data, items


def validate_manifest_items(items: list[ManifestItem], *, strict: bool) -> list[str]:
    issues: list[str] = []
    total_bytes = sum(i.size_bytes for i in items)
    if len(items) != EXPECTED_TOTAL_FILES:
        issues.append(f"Jumlah file manifest != {EXPECTED_TOTAL_FILES} (actual={len(items)})")
    if total_bytes != EXPECTED_TOTAL_BYTES:
        issues.append(f"Total bytes manifest != {EXPECTED_TOTAL_BYTES} (actual={total_bytes})")
    if issues and strict:
        raise ValueError("; ".join(issues))
    return issues


def verify_local_items(items: list[ManifestItem], source_root: Path | None) -> list[str]:
    issues: list[str] = []
    for item in items:
        src = Path(item.source_path)
        if source_root is not None:
            # prefer source_root + key for portability; fallback to manifest source_path
            candidate = source_root / Path(item.key)
            if candidate.exists():
                src = candidate
        if not src.exists() or not src.is_file():
            issues.append(f"File sumber tidak ditemukan untuk key={item.key}")
            continue
        actual_size = src.stat().st_size
        if actual_size != item.size_bytes:
            issues.append(f"Ukuran file berubah untuk key={item.key} (manifest={item.size_bytes}, actual={actual_size})")
            continue
        actual_sha = sha256_file(src)
        if actual_sha.lower() != item.sha256.lower():
            issues.append(f"SHA256 file berubah untuk key={item.key}")
    return issues


def env(name: str) -> str | None:
    val = os.getenv(name)
    if val is None:
        return None
    val = val.strip()
    return val or None


def get_required_env_for_execute() -> dict[str, str]:
    required = ["S3_ENDPOINT_URL", "S3_ACCESS_KEY_ID", "S3_SECRET_ACCESS_KEY", "S3_BUCKET"]
    missing = [k for k in required if not env(k)]
    if missing:
        raise ValueError(
            "Env R2 belum lengkap untuk mode execute. Set env: " + ", ".join(missing)
        )
    return {
        "S3_ENDPOINT_URL": env("S3_ENDPOINT_URL") or "",
        "S3_ACCESS_KEY_ID": env("S3_ACCESS_KEY_ID") or "",
        "S3_SECRET_ACCESS_KEY": env("S3_SECRET_ACCESS_KEY") or "",
        "S3_BUCKET": env("S3_BUCKET") or "",
        "S3_REGION": env("S3_REGION") or "auto",
        "S3_PUBLIC_BASE_URL": (env("S3_PUBLIC_BASE_URL") or "").rstrip("/"),
    }


def safe_env_presence_summary() -> str:
    names = [
        "S3_ENDPOINT_URL",
        "S3_ACCESS_KEY_ID",
        "S3_SECRET_ACCESS_KEY",
        "S3_BUCKET",
        "S3_REGION",
        "S3_PUBLIC_BASE_URL",
    ]
    parts = []
    for n in names:
        parts.append(f"{n}={'set' if env(n) else 'missing'}")
    return ",".join(parts)


def make_s3_client(cfg: dict[str, str]):
    try:
        import boto3  # type: ignore
    except Exception as e:
        raise RuntimeError("boto3 diperlukan untuk upload R2. Pastikan dependency terpasang.") from e
    return boto3.client(
        "s3",
        endpoint_url=cfg["S3_ENDPOINT_URL"],
        aws_access_key_id=cfg["S3_ACCESS_KEY_ID"],
        aws_secret_access_key=cfg["S3_SECRET_ACCESS_KEY"],
        region_name=cfg["S3_REGION"] or "auto",
    )


def object_exists(client, bucket: str, key: str) -> bool:
    try:
        client.head_object(Bucket=bucket, Key=key)
        return True
    except Exception as e:
        # botocore ClientError shape: response["Error"]["Code"] in {"404","NoSuchKey","NotFound"}
        resp = getattr(e, "response", None)
        if isinstance(resp, dict):
            code = str(((resp.get("Error") or {}).get("Code")) or "")
            status = int(((resp.get("ResponseMetadata") or {}).get("HTTPStatusCode")) or 0)
            if code in {"404", "NoSuchKey", "NotFound"} or status == 404:
                return False
        # some S3-compatible providers raise differently
        msg = str(e)
        if "404" in msg or "Not Found" in msg or "NoSuchKey" in msg:
            return False
        raise


def head_size(client, bucket: str, key: str) -> int | None:
    resp = client.head_object(Bucket=bucket, Key=key)
    size = resp.get("ContentLength")
    return int(size) if size is not None else None


def get_sha256(client, bucket: str, key: str) -> str:
    resp = client.get_object(Bucket=bucket, Key=key)
    body = resp["Body"]
    h = hashlib.sha256()
    try:
        for chunk in iter(lambda: body.read(1024 * 1024), b""):
            h.update(chunk)
    finally:
        body.close()
    return h.hexdigest()


def resolve_source_path(item: ManifestItem, source_root: Path | None) -> Path:
    if source_root is not None:
        candidate = source_root / Path(item.key)
        if candidate.exists():
            return candidate
    return Path(item.source_path)


def build_plan(items: list[ManifestItem], *, source_root: Path | None) -> list[dict[str, Any]]:
    plan = []
    for item in items:
        src = resolve_source_path(item, source_root)
        plan.append({
            "key": item.key,
            "source_path": str(src),
            "size_bytes": item.size_bytes,
            "sha256": item.sha256,
            "content_type": guess_content_type(src, item.content_type),
        })
    return plan


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Upload BizPonsel assets to R2 from manifest (dry-run by default)")
    p.add_argument("--manifest", default="reports/r2_asset_manifest_dry_run.json", help="Path manifest JSON")
    p.add_argument("--source-root", default="../catalog-be/storage/app/public", help="Source root (read-only) for key resolution")
    p.add_argument("--execute", action="store_true", help="Actually upload (requires --confirm-execute)")
    p.add_argument("--confirm-execute", default="", help=f"Must be: {CONFIRM_TOKEN}")
    p.add_argument("--overwrite", action="store_true", help="Allow overwriting existing objects (default: disabled)")
    p.add_argument("--strict", action="store_true", default=True, help="Fail if manifest totals mismatch expected inventory (default true)")
    p.add_argument("--no-strict", dest="strict", action="store_false", help="Disable strict manifest total check")
    p.add_argument("--limit", type=int, default=0, help="Optional limit number of items (for controlled testing only)")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    manifest_path = Path(args.manifest)
    if not manifest_path.is_absolute():
        manifest_path = (Path.cwd() / manifest_path).resolve()
    source_root = Path(args.source_root)
    if not source_root.is_absolute():
        source_root = (Path.cwd() / source_root).resolve()

    try:
        _, items = load_manifest(manifest_path)
        manifest_issues = validate_manifest_items(items, strict=args.strict)
        local_issues = verify_local_items(items, source_root)
    except Exception as e:
        print(f"[r2-upload] ERROR: {e}")
        return 2

    if local_issues:
        print("[r2-upload] ERROR: Verifikasi file lokal gagal.")
        for issue in local_issues[:20]:
            print(f"  - {issue}")
        if len(local_issues) > 20:
            print(f"  - ... {len(local_issues) - 20} issue lainnya")
        return 2

    plan = build_plan(items, source_root=source_root)
    if args.limit and args.limit > 0:
        plan = plan[: args.limit]

    print("[r2-upload] MODE:", "EXECUTE" if args.execute else "DRY-RUN")
    print(f"[r2-upload] manifest={manifest_path}")
    print(f"[r2-upload] source_root={source_root}")
    print(f"[r2-upload] total_items={len(plan)} total_bytes={sum(i['size_bytes'] for i in plan)} overwrite={args.overwrite}")
    print(f"[r2-upload] manifest_inventory_check={'OK' if not manifest_issues else 'WARNING'}")
    for issue in manifest_issues:
        print(f"[r2-upload] WARNING: {issue}")

    # Show planned actions (safe; no credentials)
    for item in plan:
        print(f"[r2-upload] PLAN key={item['key']} size={item['size_bytes']} sha256={item['sha256']} content_type={item['content_type']} action={'upload-or-check' if args.execute else 'would-upload'}")

    if not args.execute:
        print("[r2-upload] DRY RUN ONLY - no upload performed.")
        print("[r2-upload] To execute (after approval): set R2 env vars then run with --execute --confirm-execute " + CONFIRM_TOKEN)
        return 0

    if args.confirm_execute != CONFIRM_TOKEN:
        print("[r2-upload] ERROR: --execute membutuhkan --confirm-execute token yang benar.")
        return 2

    try:
        cfg = get_required_env_for_execute()
    except Exception as e:
        print(f"[r2-upload] ERROR: {e}")
        return 2

    # Never print credential values. Print only safe presence summary.
    print(f"[r2-upload] env_check={safe_env_presence_summary()}")

    client = make_s3_client(cfg)
    bucket = cfg["S3_BUCKET"]
    public_base = cfg["S3_PUBLIC_BASE_URL"]

    uploaded = 0
    skipped = 0
    overwritten = 0
    failed = 0

    for item in plan:
        key = item["key"]
        src = resolve_source_path(ManifestItem(**item), source_root)
        try:
            exists = object_exists(client, bucket, key)
            if exists and not args.overwrite:
                # verify existing object size/hash when possible
                remote_size = head_size(client, bucket, key)
                remote_sha = get_sha256(client, bucket, key)
                size_ok = remote_size == item["size_bytes"]
                sha_ok = remote_sha.lower() == item["sha256"].lower()
                if size_ok and sha_ok:
                    print(f"[r2-upload] SKIP existing (verified) key={key}")
                    skipped += 1
                    continue
                print(f"[r2-upload] ERROR existing object mismatch key={key} size_ok={size_ok} sha_ok={sha_ok}")
                failed += 1
                continue

            content_type = guess_content_type(src, item["content_type"])
            with src.open("rb") as f:
                client.put_object(Bucket=bucket, Key=key, Body=f.read(), ContentType=content_type)

            remote_size = head_size(client, bucket, key)
            remote_sha = get_sha256(client, bucket, key)
            size_ok = remote_size == item["size_bytes"]
            sha_ok = remote_sha.lower() == item["sha256"].lower()
            if not (size_ok and sha_ok):
                print(f"[r2-upload] ERROR verify failed after upload key={key} size_ok={size_ok} sha_ok={sha_ok}")
                failed += 1
                continue

            action = "OVERWRITE" if exists else "UPLOAD"
            if exists:
                overwritten += 1
            else:
                uploaded += 1
            public_hint = f" public_url={public_base}/{key}" if public_base else ""
            print(f"[r2-upload] {action} OK key={key} size={remote_size} sha256=verified{public_hint}")
        except Exception as e:
            # Do not leak secrets; boto3 exceptions generally do not include secrets, but keep message minimal.
            msg = str(e)
            if len(msg) > 300:
                msg = msg[:300] + "..."
            print(f"[r2-upload] ERROR key={key} message={msg}")
            failed += 1

    print(f"[r2-upload] SUMMARY uploaded={uploaded} overwritten={overwritten} skipped={skipped} failed={failed} total={len(plan)}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
