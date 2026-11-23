"""Cloud Run entrypoint; Local development continues to use eazy.main directly."""

import os
import re
import sys

import uvicorn
from fastapi import FastAPI

from eazy.config import Settings, load_settings
from eazy.main import create_app


def server_port(value: str | None) -> int:
    port = "8080" if value is None else value
    if not re.fullmatch(r"[0-9]{1,5}", port) or not 1 <= int(port) <= 65535:
        raise ValueError("PORT must be an integer between 1 and 65535")
    return int(port)


def staging_settings() -> Settings:
    # Reject a missing profile before even consulting a checkout's Local dotenv.
    if os.environ.get("EAZY_ENV") != "staging":
        raise RuntimeError("The Staging runtime requires EAZY_ENV=staging")
    return load_settings()


def create_staging_app() -> FastAPI:
    return create_app(staging_settings())


def main() -> None:
    try:
        staging_settings()
        port = server_port(os.environ.get("PORT"))
    except (RuntimeError, ValueError):
        # Never print supplied values or Pydantic's potentially sensitive input.
        print("Staging startup configuration is invalid.", file=sys.stderr)
        raise SystemExit(2) from None
    uvicorn.run(
        create_staging_app,
        factory=True,
        host="0.0.0.0",
        port=port,
        access_log=False,
        log_config=None,
        proxy_headers=False,
    )


if __name__ == "__main__":
    main()
