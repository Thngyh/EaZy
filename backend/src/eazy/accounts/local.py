"""Explicit demo-only API + independent worker launcher; never creates emulator services."""

import os
import secrets
import threading
import time

import uvicorn

from eazy.accounts.emulator import create_local_api, create_local_worker
from eazy.config import Settings


def main() -> None:
    settings = Settings(_env_file=None)
    if (
        settings.is_staging
        or settings.project_id != "demo-eazy-local"
        or not settings.use_emulators
        or settings.financial_simulation
    ):
        raise RuntimeError(
            "Account preview requires the explicit demo profile and disabled finance"
        )
    os.environ["EAZY_ONBOARDING_LOCAL_CALLER_TOKEN"] = secrets.token_urlsafe(32)
    os.environ["EAZY_ONBOARDING_LOCAL_WORKER_URL"] = "http://127.0.0.1:8102"
    os.environ.setdefault("EAZY_ONBOARDING_REGISTRATION_EPOCH", str(int(time.time())))
    worker = uvicorn.Server(
        uvicorn.Config(
            create_local_worker,
            factory=True,
            host="127.0.0.1",
            port=8102,
            access_log=False,
            log_config=None,
            proxy_headers=False,
        )
    )
    thread = threading.Thread(target=worker.run, daemon=True)
    thread.start()
    try:
        deadline = time.monotonic() + 10
        while not worker.started:
            if not thread.is_alive() or time.monotonic() > deadline:
                raise RuntimeError("Local worker did not start")
            time.sleep(0.02)
        uvicorn.run(
            create_local_api,
            factory=True,
            host="127.0.0.1",
            port=8100,
            access_log=False,
            log_config=None,
            proxy_headers=False,
        )
    finally:
        worker.should_exit = True
        thread.join(timeout=10)


if __name__ == "__main__":
    main()
