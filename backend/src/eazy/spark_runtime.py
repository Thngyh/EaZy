"""Operator-owned HTTPS Spark staging API and separate loopback claims worker."""

import argparse
import os
from collections.abc import AsyncIterator
from contextlib import ExitStack, asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI

from eazy.accounts.emulator import LocalCaller, LoopbackProxy, loopback_configuration
from eazy.accounts.firebase_reader import FirebaseAccountReader
from eazy.accounts.firebase_writer import FirebaseClaimsAdmin
from eazy.accounts.models import configured_registration_epoch
from eazy.accounts.service import AccountService
from eazy.accounts.worker import create_worker_app
from eazy.accounts.writer import OnboardingService
from eazy.cloud import CloudFirestoreRepository, CloudIdentityAdapter, CloudRuntime
from eazy.config import Settings, private_local_host
from eazy.main import create_app


def spark_configuration() -> Settings:
    settings = Settings(_env_file=None)
    if not settings.spark_local or not settings.simulation_profile:
        raise ValueError("Use the dedicated Spark staging configuration")
    if configured_registration_epoch() <= 0:
        raise ValueError("Configure the registration cutover epoch")
    caller = os.environ.get("EAZY_SPARK_API_SERVICE_ACCOUNT", "")
    writer = os.environ.get("EAZY_SPARK_WRITER_SERVICE_ACCOUNT", "")
    suffix = "@" + settings.project_id + ".iam.gserviceaccount.com"
    if (
        not caller.endswith(suffix)
        or not writer.endswith(suffix)
        or caller == writer
        or settings.runtime_service_account not in {caller, writer}
    ):
        raise ValueError("Use two distinct Staging service accounts")
    return settings


def create_spark_api() -> FastAPI:
    config = spark_configuration()
    if config.runtime_service_account != os.environ["EAZY_SPARK_API_SERVICE_ACCOUNT"]:
        raise ValueError("The public API cannot use the claims writer")
    secret, url = loopback_configuration()
    resources = ExitStack()
    try:
        runtime = CloudRuntime(config)
        resources.callback(runtime.close)
        identity = CloudIdentityAdapter(config, runtime)
        resources.callback(identity.close)
        repository = CloudFirestoreRepository(config, runtime)
        resources.callback(repository.close)
        service = AccountService(
            identity,
            FirebaseAccountReader(identity),
            repository,
            LoopbackProxy(secret, url),
            registration_epoch=configured_registration_epoch(),
        )
        app = create_app(config, account_service=service)
        original = app.router.lifespan_context

        @asynccontextmanager
        async def lifespan(current: FastAPI) -> AsyncIterator[None]:
            with resources:
                async with original(current):
                    yield

        app.router.lifespan_context = lifespan
        return app
    except Exception:
        resources.close()
        raise


def create_spark_worker() -> FastAPI:
    config = spark_configuration()
    if config.runtime_service_account != os.environ["EAZY_SPARK_WRITER_SERVICE_ACCOUNT"]:
        raise ValueError("The local claims worker requires its own identity")
    secret, _ = loopback_configuration()
    resources = ExitStack()
    try:
        runtime = CloudRuntime(config)
        resources.callback(runtime.close)
        identity = CloudIdentityAdapter(config, runtime)
        resources.callback(identity.close)
        repository = CloudFirestoreRepository(config, runtime)
        resources.callback(repository.close)
        service = OnboardingService(
            identity,
            FirebaseClaimsAdmin(identity),
            repository,
            registration_epoch=configured_registration_epoch(),
        )

        @asynccontextmanager
        async def lifespan(app: FastAPI) -> AsyncIterator[None]:
            with resources:
                yield

        return create_worker_app(
            service, LocalCaller(secret), project_id=config.project_id, lifespan=lifespan
        )
    except Exception:
        resources.close()
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("api", "worker"))
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", required=True, type=int)
    parser.add_argument("--cert", type=Path)
    parser.add_argument("--key", type=Path)
    args = parser.parse_args()
    spark_configuration()
    if not 1024 <= args.port <= 65535:
        parser.error("Use an unprivileged local test port")
    if args.mode == "worker":
        if args.host != "127.0.0.1" or args.cert or args.key:
            parser.error("The independent claims worker must bind only to loopback")
        app = create_spark_worker
    else:
        if not private_local_host(args.host) or not (
            args.cert and args.cert.is_file() and args.key and args.key.is_file()
        ):
            parser.error("The API requires a private local IP and an explicit TLS certificate")
        app = create_spark_api
    uvicorn.run(
        app,
        factory=True,
        host=args.host,
        port=args.port,
        ssl_certfile=str(args.cert) if args.cert else None,
        ssl_keyfile=str(args.key) if args.key else None,
        access_log=False,
        log_config=None,
        proxy_headers=False,
    )


if __name__ == "__main__":
    main()
