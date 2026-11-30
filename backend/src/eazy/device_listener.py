"""Run the opt-in device-only HTTPS listener on an isolated test network."""

import argparse
import ssl
from collections.abc import Callable
from ipaddress import IPv4Address
from pathlib import Path

import uvicorn

from eazy.config import Settings, load_settings
from eazy.main import create_app
from eazy.telemetry.device_transport import LOOPBACK, pilot_address


def tls12(_config: uvicorn.Config, default: Callable[[], ssl.SSLContext]) -> ssl.SSLContext:
    context = default()
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    return context


def server_config(
    settings: Settings,
    host: IPv4Address,
    port: int,
    peers: frozenset[IPv4Address],
    cert: Path,
    key: Path,
) -> uvicorn.Config:
    pilot_address(str(host))
    if host == LOOPBACK and peers != {LOOPBACK}:
        raise ValueError("Loopback listener requires the loopback peer")
    if not 1024 <= port <= 65535:
        raise ValueError("Choose a dedicated port from 1024 through 65535")
    return uvicorn.Config(
        create_app(settings, device_peers=peers),
        host=str(host),
        port=port,
        ssl_certfile=cert,
        ssl_keyfile=key,
        ssl_context_factory=tls12,
        proxy_headers=False,
        access_log=False,
        server_header=False,
        ws="none",
        limit_concurrency=32,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bind", required=True, type=pilot_address)
    parser.add_argument("--port", default=8443, type=int)
    parser.add_argument("--peer", required=True, type=pilot_address, action="append")
    parser.add_argument("--cert", required=True, type=Path)
    parser.add_argument("--key", required=True, type=Path)
    args = parser.parse_args()
    try:
        config = server_config(
            load_settings(), args.bind, args.port, frozenset(args.peer), args.cert, args.key
        )
    except ValueError as error:
        parser.error(str(error))
    uvicorn.Server(config).run()


if __name__ == "__main__":
    main()
