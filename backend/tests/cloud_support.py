"""Synthetic configuration/metadata doubles, never actual Staging resources."""

import os
from datetime import UTC, datetime, timedelta

import google.auth
from google.auth.compute_engine.credentials import Credentials

from eazy.cloud import CloudRuntime
from eazy.config import Settings

PROJECT = "eazy-staging-contract"
ACCOUNT = f"eazy-api@{PROJECT}.iam.gserviceaccount.com"
DATABASE = "https://contract-instance.asia-southeast1.firebasedatabase.app"


def clean_cloud_environment(monkeypatch):
    for name in list(os.environ):
        if name.startswith(("EAZY_", "FIREBASE_", "FIRESTORE_", "DATASTORE_")) or name in {
            "GOOGLE_APPLICATION_CREDENTIALS",
            "CLOUDSDK_AUTH_CREDENTIAL_FILE_OVERRIDE",
        }:
            monkeypatch.delenv(name)


def staging_values(**changes):
    return {
        "EAZY_ENV": "staging",
        "EAZY_USE_EMULATORS": False,
        "FIREBASE_PROJECT_ID": PROJECT,
        "EAZY_STAGING_PROJECT_ID": PROJECT,
        "EAZY_RTDB_PROJECT_ID": PROJECT,
        "EAZY_RTDB_URL": DATABASE,
        "EAZY_RUNTIME_SERVICE_ACCOUNT": ACCOUNT,
        "EAZY_WEB_ORIGINS": "https://staging.example.test",
        **changes,
    }


def staging(**changes):
    return Settings(_env_file=None, **staging_values(**changes))


def runtime_double(monkeypatch):
    credential = Credentials(service_account_email=ACCOUNT)
    refreshes = []

    def refresh(request):
        refreshes.append(request)
        credential.token = "contract-access-" + str(len(refreshes))
        credential.expiry = datetime.now(UTC).replace(tzinfo=None) + timedelta(hours=1)

    monkeypatch.setattr(credential, "refresh", refresh)
    monkeypatch.setattr(google.auth, "default", lambda **_: (credential, PROJECT))
    return CloudRuntime(staging()), credential, refreshes
