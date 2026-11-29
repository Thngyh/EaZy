"""Harden a dedicated main_preview.dart build for static direct upload. No network.

Run only after the Preview release build; never against a normal app output.
Keeps the normal web shell unchanged. Records every delivered file and checksum.
"""

import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path


def package(output: Path, archive: Path | None = None) -> dict:
    root = Path(__file__).resolve().parents[1]
    output = output.resolve()
    if output.name != "preview" or not (output / "main.dart.js").is_file():
        raise ValueError("Expected a compiled, dedicated build/preview directory")
    compiled = (output / "main.dart.js").read_text()
    if "DEMO MODE" not in compiled or "Public synthetic walkthrough" not in compiled:
        raise ValueError("Output is not the dedicated Preview application")
    if any(project in compiled for project in ("eazy-1d9af", "eazy-staging-4aca4")):
        raise ValueError("Real project configuration must not enter the artifact")
    if re.search(r"AIza[0-9A-Za-z_-]{35}|-----BEGIN .*PRIVATE KEY-----", compiled):
        raise ValueError("Credential-shaped value in compiled output")
    shutil.copyfile(
        root / "apps/flutter/preview_assets/index.html", output / "index.html"
    )
    bootstrap = output / "flutter_bootstrap.js"
    text = bootstrap.read_text()
    # Preserve the SDK-generated loader/build configuration, remove SW registration.
    text, count = re.subn(
        r"_flutter\.loader\.load\(\{\s*serviceWorkerSettings:.*?\n\}\);\s*$",
        "_flutter.loader.load({config: {canvasKitBaseUrl: 'canvaskit/'}});\n",
        text,
        flags=re.DOTALL,
    )
    if count != 1 and not text.endswith(
        "_flutter.loader.load({config: {canvasKitBaseUrl: 'canvaskit/'}});\n"
    ):
        raise ValueError("Unexpected Flutter bootstrap; review instead of guessing")
    bootstrap.write_text(text)
    for name in ("firebase_auth_bootstrap.js", "flutter_service_worker.js"):
        (output / name).unlink(missing_ok=True)
    (output / "_headers").write_text(
        "/*\n"
        "  Content-Security-Policy: default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; "
        "style-src 'self' 'unsafe-inline'; font-src 'self'; img-src 'self' data: blob:; "
        "connect-src 'self'; worker-src 'self' blob:; object-src 'none'; base-uri 'self'; "
        "form-action 'none'; frame-ancestors 'none'\n"
        "  X-Content-Type-Options: nosniff\n"
        "  Referrer-Policy: no-referrer\n"
        "  Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=(), usb=()\n"
        "  Cache-Control: no-cache\n"
    )
    manifest = {
        str(p.relative_to(output)): {
            "bytes": p.stat().st_size,
            "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
        }
        for p in sorted(output.rglob("*"))
        if p.is_file() and p.name != "artifact-manifest.json"
    }
    if any(v["bytes"] >= 25 * 1024 * 1024 for v in manifest.values()):
        raise ValueError("A file exceeds Cloudflare Pages' 25 MiB per-file limit")
    if len(manifest) >= 1000:
        raise ValueError(
            "Artifact exceeds the conservative dashboard direct-upload file budget"
        )
    (output / "artifact-manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n"
    )
    if archive:
        archive.parent.mkdir(parents=True, exist_ok=True)
        shutil.make_archive(str(archive.with_suffix("")), "zip", output)
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--archive", type=Path)
    args = parser.parse_args()
    result = package(args.output, args.archive)
    print(
        json.dumps(
            {"files": len(result), "bytes": sum(v["bytes"] for v in result.values())}
        )
    )
