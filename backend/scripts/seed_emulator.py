"""Explicit local Auth fixtures only; no business data or production provisioning."""

import json
import os
import secrets

from firebase_admin import auth

from eazy.config import ROOT, load_settings
from eazy.firebase_identity import FirebaseIdentityAdapter


def main() -> None:
    config = load_settings()
    adapter = FirebaseIdentityAdapter(config)
    fixtures = []
    try:
        for suffix, role in (
            ("owner", "OWNER"),
            ("tenant", "TENANT"),
            ("verifier", "OWNER"),
            ("unassigned", None),
        ):
            uid = "local-" + suffix
            email = suffix + "@eazy.test"
            password = secrets.token_urlsafe(24)
            try:
                auth.get_user(uid, app=adapter.app)
                auth.update_user(
                    uid, email=email, password=password, disabled=False, app=adapter.app
                )
            except auth.UserNotFoundError:
                auth.create_user(uid=uid, email=email, password=password, app=adapter.app)
            auth.set_custom_user_claims(uid, {"eazy_role": role} if role else {}, app=adapter.app)
            fixtures.append({"uid": uid, "email": email, "password": password, "role": role})
        output = ROOT / ".local-data" / "auth-identities.json"
        output.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        descriptor = os.open(output, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        os.chmod(output, 0o600)
        with os.fdopen(descriptor, "w") as stream:
            json.dump(fixtures, stream, indent=2)
        print("Local test identities written to ignored .local-data/auth-identities.json")
        print(
            "Passwords are generated locally; rerunning resets them. No credentials were printed."
        )
    finally:
        adapter.close()


if __name__ == "__main__":
    main()
