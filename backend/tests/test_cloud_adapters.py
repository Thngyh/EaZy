"""Cloud contract tests: synthetic SDK/HTTP boundaries, no genuine Staging proof."""

import json
import time
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import Mock

import google.auth
import httpx
import jwt
import pytest
from cloud_support import ACCOUNT, PROJECT, clean_cloud_environment, runtime_double, staging
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from firebase_admin import _auth_client, auth
from google.auth.credentials import AnonymousCredentials
from management_support import QueryTransport
from telemetry_support import Rig

from eazy.cloud import (
    CloudFirestoreRepository,
    CloudIdentityAdapter,
    CloudRtdbProjection,
    CloudRuntime,
)
from eazy.domain import AppError, Principal, Role
from eazy.management.firestore import FirestoreUnitOfWork
from eazy.management.service import ManagementService, membership_key
from eazy.services import AuthenticationService


@pytest.fixture(autouse=True)
def no_cloud_network(monkeypatch):
    clean_cloud_environment(monkeypatch)
    attempts = []

    def forbidden(*args, **kwargs):
        attempts.append(True)
        raise AssertionError("Contract tests must not contact cloud services")

    monkeypatch.setattr("requests.sessions.Session.request", forbidden)
    yield
    assert not attempts


@pytest.fixture
def runtime(monkeypatch):
    value = runtime_double(monkeypatch)
    yield value
    value[0].close()


@pytest.mark.parametrize("failure", ["missing", "anonymous", "wrong-project", "wrong-account"])
def test_runtime_credentials_require_attached_pinned_identity(monkeypatch, failure):
    from google.auth.compute_engine.credentials import Credentials

    credential = Credentials(service_account_email=ACCOUNT)
    monkeypatch.setattr(credential, "refresh", lambda _: None)
    if failure == "missing":

        def missing(**kwargs):
            raise RuntimeError("never-log-credential-failure")

        monkeypatch.setattr(google.auth, "default", missing)
    else:
        if failure == "wrong-account":
            credential = Credentials(
                service_account_email="other@other-project.iam.gserviceaccount.com"
            )
            monkeypatch.setattr(credential, "refresh", lambda _: None)
        monkeypatch.setattr(
            google.auth,
            "default",
            lambda **_: (
                AnonymousCredentials() if failure == "anonymous" else credential,
                "wrong-project" if failure == "wrong-project" else PROJECT,
            ),
        )
    with pytest.raises(AppError) as error:
        CloudRuntime(staging())
    assert error.value.code == "CLOUD_IDENTITY_UNAVAILABLE"
    assert "never-log" not in str(error.value)


def test_runtime_refresh_and_ambient_drift_fail_closed(runtime, monkeypatch):
    cloud, credential, refreshes = runtime
    assert len(refreshes) == 1
    cloud.access_token()
    assert len(refreshes) == 1
    credential.expiry = datetime.now(UTC).replace(tzinfo=None) - timedelta(seconds=1)
    cloud.access_token()
    assert len(refreshes) == 2
    monkeypatch.setenv("FIREBASE_AUTH_EMULATOR_HOST", "127.0.0.1:9099")
    with pytest.raises(AppError) as error:
        cloud.access_token()
    assert error.value.code == "CLOUD_CONFIGURATION_CHANGED"
    assert len(refreshes) == 2


def test_failed_refresh_is_sanitized_and_no_stale_token_is_used(runtime, monkeypatch):
    cloud, credential, _ = runtime
    credential.expiry = datetime.now(UTC).replace(tzinfo=None) - timedelta(seconds=1)

    def fail(_):
        raise RuntimeError("never-log-refresh-failure")

    monkeypatch.setattr(credential, "refresh", fail)
    with pytest.raises(AppError) as error:
        cloud.access_token()
    assert error.value.code == "CLOUD_IDENTITY_UNAVAILABLE"
    assert "never-log" not in str(error.value)


@pytest.mark.parametrize(
    "adapter", [CloudIdentityAdapter, CloudFirestoreRepository, CloudRtdbProjection]
)
def test_adapter_cannot_mix_a_second_project_with_the_runtime_identity(runtime, adapter):
    other = "other-staging-project"
    settings = staging(
        FIREBASE_PROJECT_ID=other,
        EAZY_STAGING_PROJECT_ID=other,
        EAZY_RTDB_PROJECT_ID=other,
        EAZY_RUNTIME_SERVICE_ACCOUNT=f"eazy-api@{other}.iam.gserviceaccount.com",
    )
    with pytest.raises(AppError) as error:
        adapter(settings, runtime[0])
    assert error.value.code == "CLOUD_CONFIGURATION_CHANGED"


@pytest.fixture(scope="module")
def signing_key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture
def identity(runtime, monkeypatch, signing_key):
    adapter = CloudIdentityAdapter(staging(), runtime[0])
    public_key = (
        signing_key.public_key()
        .public_bytes(
            serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo,
        )
        .decode()
    )
    monkeypatch.setattr(
        "google.oauth2.id_token._fetch_certs",
        lambda *_, **__: {
            "contract-key": public_key,
        },
    )
    user = SimpleNamespace(
        disabled=False, tokens_valid_after_timestamp=0, custom_claims={"eazy_role": "TENANT"}
    )
    monkeypatch.setattr(_auth_client.Client, "get_user", lambda *_, **__: user)
    yield adapter, user
    adapter.close()


def signed_token(key, **changes):
    now = int(time.time())
    claims = {
        "sub": "contract-user",
        "aud": PROJECT,
        "iss": "https://securetoken.google.com/" + PROJECT,
        "iat": now - 10,
        "exp": now + 3600,
        "auth_time": now - 10,
        # Stale role claims must never establish the current role.
        "eazy_role": "OWNER",
        **changes,
    }
    return jwt.encode(claims, key, algorithm="RS256", headers={"kid": "contract-key"})


def test_cloud_auth_uses_real_sdk_crypto_and_current_role(identity, signing_key):
    adapter, user = identity
    token = signed_token(signing_key)
    service = AuthenticationService(adapter, adapter)
    assert service.authenticate(token).role == Role.TENANT
    user.custom_claims = {"eazy_role": "OWNER"}
    assert service.authenticate(token).role == Role.OWNER
    user.custom_claims = {"eazy_role": "BOTH"}
    with pytest.raises(AppError) as error:
        service.authenticate(token)
    assert error.value.status == 403


@pytest.mark.parametrize(
    "case",
    [
        "wrong-project",
        "wrong-issuer",
        "unsigned",
        "malformed",
        "expired",
        "bad-signature",
        "revoked",
        "disabled",
    ],
)
def test_cloud_auth_rejects_invalid_tokens_with_real_sdk_validation(identity, signing_key, case):
    adapter, user = identity
    changes = {}
    if case == "wrong-project":
        changes["aud"] = "other-project"
    elif case == "wrong-issuer":
        changes["iss"] = "https://securetoken.google.com/other-project"
    elif case == "expired":
        changes.update(iat=int(time.time()) - 200, exp=int(time.time()) - 100)
    elif case == "revoked":
        user.tokens_valid_after_timestamp = int(time.time()) * 1000
    elif case == "disabled":
        user.disabled = True
    token = signed_token(signing_key, **changes)
    if case == "unsigned":
        token = jwt.encode({"sub": "contract-user", "aud": PROJECT}, key="", algorithm="none")
    elif case == "malformed":
        token = "contract-malformed-token"
    elif case == "bad-signature":
        token = signed_token(rsa.generate_private_key(public_exponent=65537, key_size=2048))
    with pytest.raises(AppError) as error:
        adapter.verify(token)
    assert error.value.status == 401
    assert token not in str(error.value)


def test_cloud_auth_outage_and_emulator_drift_are_not_authenticated(
    identity, signing_key, monkeypatch
):
    adapter, _ = identity

    def unavailable(*_, **__):
        raise RuntimeError("never-log-auth-outage")

    monkeypatch.setattr(auth, "get_user", unavailable)
    with pytest.raises(AppError) as error:
        adapter.current_role("contract-user")
    assert error.value.status == 503 and "never-log" not in str(error.value)
    monkeypatch.setattr(_auth_client.Client, "get_user", unavailable)
    with pytest.raises(AppError) as error:
        adapter.verify(signed_token(signing_key))
    assert error.value.status == 503 and "never-log" not in str(error.value)
    monkeypatch.setenv("FIREBASE_AUTH_EMULATOR_HOST", "127.0.0.1:9099")
    with pytest.raises(AppError) as error:
        adapter.verify(signed_token(signing_key))
    assert error.value.code == "CLOUD_CONFIGURATION_CHANGED"


class ContractClient:
    """Minimal atomic SDK boundary double; production transaction code runs above it."""

    def __init__(self):
        self.records = {}
        self.events = []
        self.fail_commit = False

    def collection(self, collection):
        return QueryTransport(self, collection, lambda key: self.reference(collection, key))

    def reference(self, collection, key):
        def get(transaction):
            self.events.append("read")
            value = deepcopy(self.records.get((collection, key)))
            return SimpleNamespace(exists=value is not None, to_dict=lambda: value)

        return SimpleNamespace(collection=collection, key=key, get=get)

    def transaction(self, max_attempts):
        assert max_attempts == 5
        writes = []

        def queue(reference, value, create):
            self.events.append("queue")
            writes.append((reference, deepcopy(value), create))

        return SimpleNamespace(
            writes=writes,
            create=lambda ref, val: queue(ref, val, True),
            set=lambda ref, val: queue(ref, val, False),
        )

    def transactional(self, callback):
        def execute(transaction):
            result = callback(transaction)
            snapshot = deepcopy(self.records)
            for ref, value, create in transaction.writes:
                key = ref.collection, ref.key
                if self.fail_commit or (create and key in snapshot):
                    raise RuntimeError("contract commit failure")
                snapshot[key] = value
            self.records = snapshot
            return result

        return execute


def test_cloud_firestore_reuses_buffering_preconditions_and_rolls_back(runtime, monkeypatch):
    client = ContractClient()
    constructor = Mock(return_value=client)
    monkeypatch.setattr("eazy.cloud.firestore.Client", constructor)
    monkeypatch.setattr("eazy.cloud.firestore.transactional", client.transactional)
    repo = CloudFirestoreRepository(staging(), runtime[0])
    assert constructor.call_args.kwargs == {"project": PROJECT, "credentials": runtime[1]}

    def write(tx):
        assert isinstance(tx, FirestoreUnitOfWork)
        tx.put("monitoringPoints", "point", {"id": "point"})
        tx.get("properties", "property")  # This read must precede every SDK write.
        tx.create("ledgerTransactions", "evidence", {"id": "evidence"})

    repo.run(write)
    assert client.events == ["read", "queue", "queue"]
    saved = deepcopy(client.records)
    with pytest.raises(AppError) as error:
        repo.run(write)  # An existing create-only document cannot be overwritten.
    assert error.value.code == "DATABASE_UNAVAILABLE" and client.records == saved
    with pytest.raises(AppError) as error:
        repo.run(lambda tx: tx.put("ledgerTransactions", "evidence", {}))
    assert error.value.code == "IMMUTABLE_RECORD"
    client.fail_commit = True
    with pytest.raises(AppError):
        repo.run(lambda tx: tx.put("monitoringPoints", "other", {"id": "other"}))
    assert client.records == saved

    owner = Principal("owner", Role.OWNER)
    tenant = Principal("tenant", Role.TENANT)
    client.records.update(
        {
            ("properties", "property"): {"id": "property", "owner_uid": owner.uid},
            ("monitoringPoints", "point"): {
                "id": "point",
                "property_id": "property",
                "owner_uid": owner.uid,
            },
            ("tenancyAccess", membership_key("property", tenant.uid)): {
                "active_tenancy_id": "lease"
            },
            ("tenancies", "lease"): {
                "id": "lease",
                "status": "ACTIVE",
                "tenant_uid": tenant.uid,
                "property_id": "property",
                "owner_uid": owner.uid,
                "monitoring_point_ids": ["point"],
            },
        }
    )
    service = ManagementService(repo)
    client.fail_commit = False
    assert service.read(tenant, "monitoring_point", "point")["id"] == "point"
    client.records["tenancies", "lease"]["status"] = "ENDED"
    with pytest.raises(AppError) as error:
        service.read(tenant, "monitoring_point", "point")
    assert error.value.status == 404

    # Exercise actual domain idempotency over the cloud repository/UnitOfWork,
    # with only the SDK transport/commit boundary doubled.
    guard = membership_key("property", "applicant")
    client.records["tenancyAccess", guard] = {
        "active_tenancy_id": None,
        "pending_request_id": "request",
    }
    client.records["joinRequests", "request"] = {
        "id": "request",
        "owner_uid": owner.uid,
        "tenant_uid": "applicant",
        "property_id": "property",
        "status": "PENDING",
        "version": 1,
    }
    first = service.decide_join(owner, "request", True, [], ["point"])
    replay = service.decide_join(owner, "request", True, [], ["point"])
    assert first == replay
    assert (
        len(
            [
                row
                for (collection, _), row in client.records.items()
                if collection == "tenancies" and row["tenant_uid"] == "applicant"
            ]
        )
        == 1
    )


@pytest.fixture
def projection(runtime, monkeypatch):
    state = {"current": None, "conflict": True, "fail": False, "requests": []}

    def handle(request):
        state["requests"].append(request)
        assert request.url.host == "contract-instance.asia-southeast1.firebasedatabase.app"
        assert not request.url.query and request.headers["authorization"].startswith("Bearer ")
        if state["fail"]:
            return httpx.Response(503)
        if state.get("transport_failure"):
            raise httpx.ReadTimeout("Contract timeout", request=request)
        if request.method == "GET":
            return httpx.Response(
                200, content=json.dumps(state["current"]).encode(), headers={"ETag": '"version"'}
            )
        assert request.headers["if-match"] == '"version"'
        if state["conflict"]:
            if state["conflict"] != "always":
                state["conflict"] = False
            return httpx.Response(412)
        state["current"] = json.loads(request.content)
        return httpx.Response(200, json=state["current"])

    original_client = httpx.Client
    transport = httpx.MockTransport(handle)
    monkeypatch.setattr(
        "eazy.telemetry.rtdb.httpx.Client",
        lambda **kwargs: original_client(transport=transport, **kwargs),
    )

    def get(url, **kwargs):
        with original_client(transport=transport) as client:
            return client.get(url, **kwargs)

    monkeypatch.setattr("eazy.telemetry.rtdb.httpx.get", get)
    return CloudRtdbProjection(staging(), runtime[0]), state


def test_cloud_rtdb_cas_conflicts_stale_writers_and_refresh(projection, runtime):
    adapter, state = projection
    row = {"sequence": 3, "monitoring_point_id": "point", "binding_id": "binding"}
    adapter.advance(row)
    assert [req.method for req in state["requests"]] == ["GET", "PUT", "GET", "PUT"]
    adapter.advance({**row, "sequence": 1})
    assert state["current"]["sequence"] == 3
    assert adapter.read("point", "binding") == row
    runtime[1].expiry = datetime.now(UTC).replace(tzinfo=None) - timedelta(seconds=1)
    adapter.read("point", "binding")
    assert len(runtime[2]) == 2
    state["fail"] = True
    with pytest.raises(AppError) as error:
        adapter.read("point", "binding")
    assert error.value.code == "PROJECTION_UNAVAILABLE"


def test_cloud_projection_recovery_replay_retains_usage(projection):
    from management_support import MemoryRepository

    adapter, state = projection
    rig = Rig(MemoryRepository(), adapter)
    state["fail"] = True
    row = rig.row()
    assert rig.accept(row)["projection_status"] == "PENDING"
    assert len(rig.records("energyCheckpoints")) == 1
    state["fail"] = False
    rig.telemetry.recover()
    assert adapter.read(rig.point["id"], rig.point["active_binding_id"])["sequence"] == 0
    assert rig.accept(row)["quality"] == "DUPLICATE"
    assert len(rig.records("energyCheckpoints")) == 1


def test_projection_contention_is_bounded_and_transport_failure_is_sanitized(projection):
    adapter, state = projection
    row = {"sequence": 3, "monitoring_point_id": "point", "binding_id": "binding"}
    state["conflict"] = "always"
    with pytest.raises(AppError) as error:
        adapter.advance(row)
    assert error.value.code == "PROJECTION_UNAVAILABLE"
    assert len(state["requests"]) == 10 and state["current"] is None
    state["transport_failure"] = True
    with pytest.raises(AppError) as error:
        adapter.read("point", "binding")
    assert error.value.code == "PROJECTION_UNAVAILABLE" and "Contract timeout" not in str(
        error.value
    )
