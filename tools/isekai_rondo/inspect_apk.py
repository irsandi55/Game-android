#!/usr/bin/env python3
"""Inspect APK ZIP integrity and Unity data metadata without patching."""
from __future__ import annotations
import argparse, hashlib, json, zipfile
from pathlib import Path

def sha256_fileobj(fileobj) -> str:
    digest = hashlib.sha256()
    while True:
        chunk = fileobj.read(1024 * 1024)
        if not chunk:
            break
        digest.update(chunk)
    return digest.hexdigest()

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apk", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    result = {"apk": args.apk.name, "apk_bytes": args.apk.stat().st_size,
              "apk_sha256": hashlib.sha256(args.apk.read_bytes()).hexdigest(),
              "zip_test": "not_run", "entries": 0, "unity_data": None,
              "runtime_repack_supported": False}
    with zipfile.ZipFile(args.apk) as zf:
        bad = zf.testzip()
        result["zip_test"] = "passed" if bad is None else f"failed:{bad}"
        result["entries"] = len(zf.infolist())
        info = zf.getinfo("assets/bin/Data/data.unity3d")
        with zf.open(info) as stream:
            head = stream.read(32)
        with zf.open(info) as stream:
            data_hash = sha256_fileobj(stream)
        result["unity_data"] = {"path": info.filename, "bytes": info.file_size,
                                "compression": info.compress_type, "header_hex": head.hex(),
                                "sha256": data_hash}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["zip_test"] == "passed" else 2

if __name__ == "__main__":
    raise SystemExit(main())
