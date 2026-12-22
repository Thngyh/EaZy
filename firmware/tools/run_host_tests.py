"""Compile genuine portable C++ logic and validate its emitted wire schema.

Use the existing backend interpreter for the actual Pydantic contract check.
No ESP32 SDK, network, physical ports, credentials or emulators are accessed.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sanitize", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    with tempfile.TemporaryDirectory(prefix="eazy-firmware-host-") as scratch:
        binary = str(Path(scratch) / "firmware-tests")
        command = [
            "g++",
            "-std=c++17",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-Wpedantic",
            "-I" + str(root / "firmware/include"),
            str(root / "firmware/src/telemetry.cpp"),
            str(root / "firmware/src/queue.cpp"),
            str(root / "firmware/tests/host.cpp"),
            "-lcrypto",
            "-o",
            binary,
        ]
        if args.sanitize:
            command[1:1] = [
                "-fsanitize=address,undefined",
                "-fno-omit-frame-pointer",
                "-g",
            ]
        print("COMMAND", json.dumps(command), flush=True)
        subprocess.run(command, check=True)
        result = subprocess.run([binary], check=False, capture_output=True, text=True)
        print(result.stdout, end="")
        if result.stderr:
            print(result.stderr, file=sys.stderr, end="")
        result.check_returncode()
        count = re.search(
            r"^RESULT (\d+) passed, 0 failed$", result.stdout, re.MULTILINE
        )
        assert count is not None
        raw = subprocess.check_output([binary, "--fixture"], text=True)
        sys.path.insert(0, str(root / "backend/src"))
        from eazy.telemetry.device_models import DeviceBatch

        batch = DeviceBatch.model_validate_json(raw)
        assert len(batch.events) == 60
        assert len(raw.encode()) < 64 * 1024
        assert batch.events[0].measured_at is None
        assert all(
            b.sequence == a.sequence + 1 for a, b in zip(batch.events, batch.events[1:])
        )
        assert batch.events[4].measurements.cumulative_kwh.as_tuple().exponent == -3
        assert "data_origin" not in raw and "billing_eligible" not in raw
        print("PASS actual backend DeviceBatch accepts 60 mixed-status C++ events")
        if os.environ.get("GITHUB_ACTIONS") == "true":
            head = subprocess.check_output(
                ["git", "rev-parse", "HEAD"], text=True
            ).strip()
            print(
                "::notice title=FIRMWARE_HOST_TESTS::"
                + json.dumps(
                    {
                        "head": head,
                        "passed": int(count[1]),
                        "contract_events": 60,
                        "physical_validation": False,
                        "sanitizers": args.sanitize,
                    }
                )
            )
        print("HARDWARE VALIDATION PENDING; ESP32 compilation not implied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
