"""Emit small exact-head execution evidence through normal Actions annotations.

This supplements full logs/JUnit artifacts; it does not replace them. Never reads
credentials, application configuration, private logs or account data.
"""

import argparse
import hashlib
import json
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=["junit", "artifact"])
    parser.add_argument("path", type=Path)
    parser.add_argument("label")
    args = parser.parse_args()
    if not args.label.replace("_", "").isalnum():
        parser.error("Use a simple non-sensitive evidence label")
    raw = args.path.read_bytes()
    if not raw:
        raise SystemExit("Missing execution evidence")
    evidence: dict[str, object] = {
        "checkout_head": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip(),
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
    }
    if args.kind == "junit":
        root = ET.fromstring(raw)
        suites = [root] if root.tag == "testsuite" else list(root.findall("testsuite"))
        counts = {
            key: sum(int(s.attrib.get(key, "0")) for s in suites)
            for key in ["tests", "failures", "errors", "skipped"]
        }
        if (
            not counts["tests"]
            or counts["errors"]
            or counts["failures"]
            or counts["skipped"]
        ):
            raise SystemExit("JUnit does not record a successful executed suite")
        evidence.update(counts)
    print(f"::notice title={args.label}::{json.dumps(evidence, sort_keys=True)}")


if __name__ == "__main__":
    main()
