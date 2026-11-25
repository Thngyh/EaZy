"""Sanitized server-side state for a known synthetic demo UID, never cloud."""

import hashlib
import json
import os
import sys

os.environ["FIREBASE_AUTH_EMULATOR_HOST"] = "127.0.0.1:9099"
os.environ["FIRESTORE_EMULATOR_HOST"] = "127.0.0.1:18081"
os.environ["FIREBASE_DATABASE_EMULATOR_HOST"] = "127.0.0.1:9000"
from eazy.accounts.service import account_key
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
    user = auth.get_user(sys.argv[1], app=identity.app)
    result = {
        "uid_sha256": hashlib.sha256(user.uid.encode()).hexdigest(),
        "auth": {
            "verified": user.email_verified,
            "disabled": user.disabled,
            "claims": user.custom_claims or {},
        },
        "firestore": {
            name: database.client.collection(name)
            .document(account_key(user.uid))
            .get()
            .to_dict()
            for name in [
                "accountProfiles",
                "accountRegistrationDrafts",
                "accountOnboarding",
                "accountClaimLocks",
                "accountEligibility",
            ]
        },
    }
    print(json.dumps(result))
finally:
    database.close()
    identity.close()
