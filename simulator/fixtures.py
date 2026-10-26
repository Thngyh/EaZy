"""Emit deterministic synthetic JSONL without contacting a database."""

import argparse
import json
from datetime import datetime

from simulator.scenarios import SCENARIOS, fixtures


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", choices=SCENARIOS, default="boundaries")
    parser.add_argument("--start", default="2026-10-31T15:59:55+00:00")
    parser.add_argument("--interval-seconds", type=int, default=10)
    parser.add_argument("--count", type=int, default=4)
    parser.add_argument("--device-id", default="1" * 32)
    parser.add_argument("--point-id", default="2" * 32)
    parser.add_argument("--binding-id", default="3" * 32)
    args = parser.parse_args()
    start = datetime.fromisoformat(args.start)
    if start.tzinfo is None:
        parser.error("--start must have an explicit timezone")
    for row in fixtures(
        args.scenario,
        device_id=args.device_id,
        point_id=args.point_id,
        binding_id=args.binding_id,
        start=start,
        interval_seconds=args.interval_seconds,
        count=args.count,
        replacement_device_id="4" * 32,
        replacement_binding_id="5" * 32,
    ):
        print(json.dumps(row))


if __name__ == "__main__":
    main()
