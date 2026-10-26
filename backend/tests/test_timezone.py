"""Exercise timezone startup in a fresh process, including runtime-only installs."""

import json
import os
import subprocess
import sys
import textwrap
import unittest


class TimezoneInitializationTests(unittest.TestCase):
    def test_backend_initializes_kuala_lumpur_in_a_fresh_process(self) -> None:
        environment = os.environ.copy()
        if sys.platform == "win32":
            # Prove Windows uses the runtime dependency, even without any OS data.
            # A fresh process also prevents an already cached ZoneInfo hiding the bug.
            environment["PYTHONTZPATH"] = ""
        result = subprocess.run(
            [
                sys.executable,
                "-c",
                textwrap.dedent(
                    """
                    import json
                    import sys
                    from datetime import UTC, datetime
                    from zoneinfo import TZPATH

                    if sys.platform == "win32":
                        assert TZPATH == (), "The regression must not use system timezone data"

                    from eazy.config import Settings
                    from eazy.main import create_app
                    from eazy.telemetry.aggregation import ZONE, bounds

                    settings = Settings(_env_file=None, EAZY_ENV="test")
                    create_app(settings)
                    at = datetime(2026, 10, 31, 16, tzinfo=UTC)
                    start, end, label = bounds(at, "day")
                    print(json.dumps({
                        "zone": ZONE.key,
                        "configured_zone": settings.timezone,
                        "local_time": at.astimezone(ZONE).isoformat(),
                        "day_start": start.isoformat(),
                        "day_end": end.isoformat(),
                        "day_label": label,
                    }))
                    """
                ),
            ],
            env=environment,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            json.loads(result.stdout),
            {
                "zone": "Asia/Kuala_Lumpur",
                "configured_zone": "Asia/Kuala_Lumpur",
                "local_time": "2026-11-01T00:00:00+08:00",
                "day_start": "2026-10-31T16:00:00+00:00",
                "day_end": "2026-11-01T16:00:00+00:00",
                "day_label": "2026-11-01",
            },
        )


if __name__ == "__main__":
    unittest.main()
