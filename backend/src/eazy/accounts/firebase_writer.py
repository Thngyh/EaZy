"""Single-attempt Firebase claims transport; ONLY the privileged worker imports this.

The pinned Admin SDK transparently retries writes after read/connection errors.
For a replace-all claims API that can hide an uncertain older write, allowing a
later unrelated claims update to be clobbered. Use the same Firebase endpoint
with explicit zero transport retries; retain the UID lock on any uncertainty.
"""

import json
from typing import Any

import requests
from requests.adapters import HTTPAdapter

from eazy.accounts.firebase_reader import FirebaseAccountReader
from eazy.accounts.models import STAGING_PROJECT
from eazy.cloud import CloudIdentityAdapter
from eazy.domain import AppError
from eazy.firebase_identity import FirebaseIdentityAdapter


class FirebaseClaimsAdmin(FirebaseAccountReader):
    last_write_outcome = "not_started"

    def set_claims(self, uid: str, claims: dict[str, Any]) -> None:
        self.identity._assert_configuration()
        try:
            if isinstance(self.identity, CloudIdentityAdapter):
                runtime = self.identity.runtime
                if runtime.settings.project_id != STAGING_PROJECT:
                    raise ValueError("Wrong project")
                base = "https://identitytoolkit.googleapis.com/v1/projects/" + STAGING_PROJECT
                authorization = runtime.access_token()
            elif isinstance(self.identity, FirebaseIdentityAdapter):
                if self.identity.app.project_id != "demo-eazy-local":
                    raise ValueError("Wrong emulator project")
                base = (
                    "http://"
                    + self.identity.auth_host
                    + "/identitytoolkit.googleapis.com/v1/projects/demo-eazy-local"
                )
                # Canonical Auth emulator administrator marker, never used against cloud.
                authorization = "owner"
            else:
                raise ValueError("Unsupported identity adapter")
            encoded = json.dumps(claims, separators=(",", ":"), ensure_ascii=True)
            if not uid or len(uid) > 128 or len(encoded.encode("utf-8")) > 1000:
                raise ValueError("Invalid claims envelope")
            self.last_write_outcome = "sending"
            with requests.Session() as session:
                session.mount("https://", HTTPAdapter(max_retries=0))
                session.mount("http://", HTTPAdapter(max_retries=0))
                response = session.post(
                    base + "/accounts:update",
                    headers={"Authorization": "Bearer " + authorization},
                    json={"localId": uid, "customAttributes": encoded},
                    timeout=(2, 5),
                    allow_redirects=False,
                )
            self.last_write_outcome = "http_" + str(response.status_code)
            if response.status_code != 200 or response.json().get("localId") != uid:
                raise ValueError("Unconfirmed provider result")
            self.last_write_outcome = "acknowledged"
        except Exception:
            # Do not print raw request/response/SDK text, or unlock an uncertain UID.
            raise AppError("CLAIM_OUTCOME_UNKNOWN", "Claims require reconciliation.", 503) from None
