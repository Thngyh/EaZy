"""Test-only mutation of a known synthetic local Auth identity, never cloud."""

import hashlib
import json
import os
import sys

os.environ["FIREBASE_AUTH_EMULATOR_HOST"] = "127.0.0.1:9099"
os.environ["FIRESTORE_EMULATOR_HOST"] = "127.0.0.1:18081"
os.environ["FIREBASE_DATABASE_EMULATOR_HOST"] = "127.0.0.1:9000"
from eazy.config import Settings
from eazy.firebase_identity import FirebaseIdentityAdapter
from eazy.management.firestore import FirestoreManagementRepository
from firebase_admin import auth

config = Settings(
    _env_file=None,
    EAZY_ENV="test",
    FIREBASE_PROJECT_ID="demo-eazy-local",
    EAZY_FINANCIAL_SIMULATION=False,
)
identity = FirebaseIdentityAdapter(config)
database = FirestoreManagementRepository(config)
try:
    uid = sys.argv[1]
    action = sys.argv[2]
    assert action in {"disable", "enable", "revoke"}
    user = auth.get_user(uid, app=identity.app)
    assert user.email and user.email.endswith("@eazy.test")
    if action == "revoke":
        auth.revoke_refresh_tokens(uid, app=identity.app)
    else:
        auth.update_user(uid, disabled=action == "disable", app=identity.app)
    print(
        json.dumps(
            {
                "action": action,
                "uid_sha256": hashlib.sha256(uid.encode()).hexdigest(),
                "project": "demo-eazy-local",
            }
        )
    )
finally:
    database.close()
    identity.close()
