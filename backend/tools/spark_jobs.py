"""Bounded operator-run Spark staging jobs: demo money, synthetic billing and FCM."""

import argparse
import json
import os
import time
from pathlib import Path

import requests
from v2_demo_worker import tick

from eazy.cloud import CloudFirestoreRepository, CloudIdentityAdapter, CloudRuntime
from eazy.config import Settings
from eazy.domain import Principal, Role
from eazy.notifications.push import PushWorker, fcm_sender
from eazy.wallets.demo_verifier import drain_demo_payments
from eazy.wallets.service import WalletService


def verifier_token(credentials: dict[str, str]) -> str:
    try:
        result = requests.post(
            "https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword",
            params={"key": credentials["api_key"]},
            json={
                "email": credentials["email"],
                "password": credentials["password"],
                "returnSecureToken": True,
            },
            timeout=15,
            allow_redirects=False,
        )
        if result.status_code != 200:
            raise ValueError("Verifier sign-in failed")
        token = result.json()["idToken"]
        if not isinstance(token, str) or not token:
            raise ValueError("Missing verifier identity")
        return token
    except Exception:
        raise RuntimeError("The independent staging verifier could not sign in") from None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--credentials", type=Path, required=True)
    parser.add_argument("--minutes", type=int, default=120)
    args = parser.parse_args()
    if not 1 <= args.minutes <= 480:
        parser.error("Run Spark jobs in a bounded operator session")
    settings = Settings(_env_file=None)
    if (
        not settings.spark_local
        or not settings.simulation_profile
        or settings.runtime_service_account != os.environ.get("EAZY_SPARK_JOBS_SERVICE_ACCOUNT")
        or not settings.financial_simulation
        or not settings.test_verifier_uids
    ):
        raise SystemExit("Explicit Spark jobs identity and simulated finance are required")
    credentials = json.loads(args.credentials.read_text(encoding="utf-8-sig"))
    runtime = CloudRuntime(settings)
    identity = CloudIdentityAdapter(settings, runtime)
    repository = CloudFirestoreRepository(settings, runtime)
    try:
        wallets = WalletService(repository, settings)
        pushes = PushWorker(repository, identity.current_role, fcm_sender(identity.app))
        started = time.monotonic()
        next_cycle = started
        next_signin = started
        token = ""
        while time.monotonic() - started < args.minutes * 60:
            now = time.monotonic()
            if now >= next_signin:
                token = verifier_token(credentials)
                next_signin = now + 1800
            verified = identity.verify(token)
            role = identity.current_role(verified.uid)
            if role not in {Role.OWNER, Role.TENANT}:
                raise RuntimeError("The independent verifier has no current role")
            verifier = Principal(verified.uid, role)
            wallets.admin(verifier)
            if now >= next_cycle:
                print(
                    json.dumps(
                        {
                            "simulated": True,
                            "outcomes": tick(repository, settings, identity.current_role, verifier),
                        }
                    ),
                    flush=True,
                )
                next_cycle = now + 120
            else:
                drain_demo_payments(wallets, verifier, identity.current_role)
            delivery_count = pushes.drain(5)
            if delivery_count:
                print(json.dumps({"fcm_accepted": delivery_count}), flush=True)
            time.sleep(15)
    finally:
        repository.close()
        identity.close()
        runtime.close()


if __name__ == "__main__":
    main()
