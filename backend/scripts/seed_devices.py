"""Operator-only local logical identities. Does not provision physical credentials."""

import argparse
from uuid import NAMESPACE_URL, uuid5

from eazy.config import load_settings
from eazy.domain import Principal, Role
from eazy.firebase_identity import FirebaseIdentityAdapter
from eazy.management.firestore import FirestoreManagementRepository
from eazy.management.models import UnitCreate
from eazy.management.service import ManagementService


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--owner-uid", required=True)
    parser.add_argument("--name", required=True)
    args = parser.parse_args()
    config = load_settings()  # Only development/test + loopback + demo project is accepted.
    identity = FirebaseIdentityAdapter(config)
    database = FirestoreManagementRepository(config)
    try:
        if identity.current_role(args.owner_uid) != Role.OWNER:
            raise RuntimeError("Target account must have current Firebase OWNER role.")
        name = UnitCreate(name=args.name).name
        device_id = uuid5(NAMESPACE_URL, "eazy-local:" + args.owner_uid + ":" + name).hex
        result = ManagementService(database).provision_local_device(
            Principal(args.owner_uid, Role.OWNER), name, device_id
        )
        print("Registered local logical device:", result["id"])
        print("No device secret, physical capability, telemetry or control is provisioned.")
    finally:
        database.close()
        identity.close()


if __name__ == "__main__":
    main()
