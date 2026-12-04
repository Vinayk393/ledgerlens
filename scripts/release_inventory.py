"""Inventory the concrete local release. Never upload, create a repo, or deploy."""

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"


def item(path):
    raw = path.read_bytes()
    return {
        "path": str(path.relative_to(ROOT)),
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
    }


def main():
    names = (
        subprocess.check_output(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
            cwd=ROOT,
        )
        .decode()
        .split("\0")
    )
    source = [
        item(ROOT / p)
        for p in sorted(set(names) - {""})
        if (ROOT / p).is_file() and not p.startswith("outputs/release-")
    ]
    static = [
        item(p) for p in sorted((ROOT / "frontend/out").rglob("*")) if p.is_file()
    ]
    if not static:
        raise ValueError("Build the static frontend before release inventory")
    forbidden = ["data/", "work/", ".env", "frontend/node_modules/", "backend/.venv/"]
    if any(
        any(
            p["path"] == f or p["path"].startswith(f if f.endswith("/") else f + "/")
            for f in forbidden
        )
        for p in source
    ):
        raise ValueError("A forbidden local runtime path entered the release inventory")
    manifest = {
        "publication_status": "unpublished",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "proposed_github": "sk101-art/ledgerlens (not created; visibility requires owner approval)",
        "proposed_vercel": "ledgerlens project under owner-selected existing account (not created or deployed)",
        "source_files": source,
        "static_files": static,
        "source_bytes": sum(p["bytes"] for p in source),
        "static_bytes": sum(p["bytes"] for p in static),
    }
    OUT.mkdir(exist_ok=True)
    (OUT / "release-manifest.json").write_text(
        json.dumps(manifest, indent=2, allow_nan=False) + "\n"
    )
    print(
        json.dumps(
            {
                k: v
                for k, v in manifest.items()
                if k not in ["source_files", "static_files"]
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
