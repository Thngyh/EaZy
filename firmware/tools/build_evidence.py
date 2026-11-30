"""Report only resolved public package metadata after the real target build.

Never reads local configuration, credentials, network settings or telemetry.
"""

import hashlib
import json
import os
import re
from pathlib import Path


def main() -> None:
    core = Path(os.environ.get("PLATFORMIO_CORE_DIR", str(Path.home() / ".platformio")))
    root = Path(__file__).resolve().parents[1]
    paths = sorted(core.glob("platforms/*/platform.json"))
    paths += sorted(core.glob("packages/*/package.json"))
    paths += sorted((root / ".pio/libdeps/esp32dev").glob("*/library.json"))
    packages = []
    for path in paths:
        raw = path.read_bytes()
        value = json.loads(raw)
        name, version = value.get("name", ""), value.get("version", "")
        if not all(
            isinstance(v, str) and re.fullmatch(r"[A-Za-z0-9_.+ -]{1,100}", v)
            for v in (name, version)
        ):
            raise SystemExit("Unexpected package metadata; no values printed")
        packages.append(
            {
                "name": name,
                "version": version,
                "manifest_sha256": hashlib.sha256(raw).hexdigest(),
            }
        )
    if not packages or not any(
        p["name"] == "espressif32" and p["version"] == "8.0.0" for p in packages
    ):
        raise SystemExit("Pinned platform build metadata missing")
    print(
        "::notice title=ESP32_RESOLVED_TOOLCHAIN::"
        + json.dumps(packages, sort_keys=True)
    )


if __name__ == "__main__":
    main()
