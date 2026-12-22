"""Issue/rotate or revoke a pilot credential as a trusted local emulator operator."""

import argparse
import sys

from pydantic import TypeAdapter, ValidationError

from eazy.config import load_settings
from eazy.domain import AppError, Principal, Role
from eazy.firebase_identity import FirebaseIdentityAdapter
from eazy.management.firestore import FirestoreManagementRepository
from eazy.management.models import EntityId
from eazy.management.service import ManagementService
from eazy.telemetry.device_credentials import issue, revoke


def entity_id(value: str) -> str:
    try:
        return TypeAdapter(EntityId).validate_python(value)
    except ValidationError:
        raise argparse.ArgumentTypeError("Expected a device, binding or epoch ID") from None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--owner-uid", required=True)
    parser.add_argument("--device-id", required=True, type=entity_id)
    subcommands = parser.add_subparsers(dest="command", required=True)
    provision = subcommands.add_parser(
        "issue", help="Issue or rotate the active binding credential"
    )
    provision.add_argument("--binding-id", required=True, type=entity_id)
    provision.add_argument("--energy-epoch", required=True, type=entity_id)
    provision.add_argument(
        "--synthetic", action="store_true", help="Reserve this fresh binding for synthetic testing"
    )
    subcommands.add_parser("revoke", help="Revoke the current credential, even after unbinding")
    args = parser.parse_args()
    settings = load_settings()
    if args.command == "issue" and (
        not settings.device_telemetry_enabled or not sys.stdout.isatty()
    ):
        parser.error("Issuance requires pilot opt-in and a private interactive terminal")
    identity = FirebaseIdentityAdapter(settings)
    repository = FirestoreManagementRepository(settings)
    try:
        if identity.current_role(args.owner_uid) != Role.OWNER:
            parser.error("Target account must have the current emulator Owner role")
        management = ManagementService(repository)
        owner = Principal(args.owner_uid, Role.OWNER)
        if args.command == "issue":
            token = issue(
                management,
                owner,
                args.device_id,
                args.binding_id,
                args.energy_epoch,
                synthetic=args.synthetic,
            )
            print(token.get_secret_value(), flush=True)
        else:
            print(
                "Revoked." if revoke(management, owner, args.device_id) else "No active credential."
            )
    except AppError as error:
        parser.exit(1, f"{error.code} {error.message}\n")
    finally:
        repository.close()
        identity.close()


if __name__ == "__main__":
    main()
