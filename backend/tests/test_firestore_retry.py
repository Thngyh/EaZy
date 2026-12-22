"""Proposal regression tests: real SDK retry decorator, synthetic transaction I/O."""

from collections import deque
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from itertools import product
from threading import Event, Lock
from types import SimpleNamespace

import pytest
from backend.tests.management_support import FixtureIdentity
from backend.tests.test_wallets import body, finance  # noqa: F401
from fastapi.testclient import TestClient
from google.api_core.exceptions import Aborted, AlreadyExists, DeadlineExceeded, ServiceUnavailable

from eazy.cloud import CloudFirestoreRepository
from eazy.domain import AppError
from eazy.main import create_app
from eazy.management.firestore import FirestoreManagementRepository
from eazy.wallets.service import WalletService


class Document:
    def __init__(self, client, collection, key):
        self.client, self.collection, self.key = client, collection, key

    def get(self, *, transaction):
        assert not transaction.writes, "Reads must precede queued writes"
        if self.client.read_hook:
            self.client.read_hook(self, transaction)
        value = deepcopy(transaction.snapshot.get((self.collection, self.key)))
        return SimpleNamespace(exists=value is not None, to_dict=lambda: value)


class Collection:
    def __init__(self, client, name):
        self.client, self.name = client, name

    def document(self, key):
        return Document(self.client, self.name, key)

    def order_by(self, *args, **kwargs):
        return self

    def limit(self, *args):
        return self

    def stream(self, *, transaction):
        return iter([self.document("query-record").get(transaction=transaction)])


class Transaction:
    """Only transport/lifecycle is doubled; firestore.transactional stays unmodified."""

    _read_only = False

    def __init__(self, client, max_attempts):
        self.client, self._max_attempts = client, max_attempts
        self._id = None
        self.writes = []

    def _clean_up(self):
        self._id, self.writes = None, []

    def _begin(self, retry_id=None):
        self.client.retry_ids.append(retry_id)
        if self.client.begin_error:
            raise self.client.begin_error
        with self.client.lock:
            self._id = str(len(self.client.retry_ids)).encode()
            self.snapshot = deepcopy(self.client.records)
            self.version = self.client.version

    def create(self, reference, value):
        self.writes.append((True, reference.collection, reference.key, deepcopy(value)))

    def set(self, reference, value):
        self.writes.append((False, reference.collection, reference.key, deepcopy(value)))

    def _commit(self):
        self.client.commits += 1
        if self.client.commit_errors:
            error = self.client.commit_errors.popleft()
            if error:
                raise error
        with self.client.lock:
            if self.version != self.client.version:
                raise Aborted("synthetic concurrent update")
            snapshot = deepcopy(self.client.records)
            for create, collection, key, value in self.writes:
                if create and (collection, key) in snapshot:
                    raise AlreadyExists("synthetic create conflict")
                snapshot[collection, key] = value
            self.client.records = snapshot
            if self.writes:
                self.client.version += 1
            if any(c == "ledgerTransactions" for _, c, _, _ in self.writes):
                self.client.posted.set()
        self._clean_up()

    def _rollback(self):
        self.client.rollbacks += 1
        self._clean_up()
        if self.client.rollback_error:
            raise self.client.rollback_error


class Client:
    def __init__(self, records=None):
        self.records = deepcopy(records or {})
        self.lock, self.posted = Lock(), Event()
        self.version = self.commits = self.rollbacks = 0
        self.budgets, self.retry_ids = [], []
        self.commit_errors = deque()
        self.read_hook = self.begin_error = self.rollback_error = None

    def collection(self, name):
        return Collection(self, name)

    def transaction(self, max_attempts):
        self.budgets.append(max_attempts)
        return Transaction(self, max_attempts)


def repository(monkeypatch, client, cloud=False):
    cls = CloudFirestoreRepository if cloud else FirestoreManagementRepository
    repo = object.__new__(cls)
    repo.client = client
    if cloud:
        repo.runtime = SimpleNamespace(assert_configuration=lambda: None)
    else:
        repo.host = "127.0.0.1:8081"
        monkeypatch.setenv("FIRESTORE_EMULATOR_HOST", repo.host)
    return repo


def unavailable(error):
    assert error.value.code == "DATABASE_UNAVAILABLE"
    assert error.value.status == 503 and error.value.retryable is True
    assert "synthetic" not in str(error.value)


@pytest.mark.parametrize("cloud", [False, True], ids=["local", "cloud-double"])
@pytest.mark.parametrize("query", [False, True], ids=["document", "query-stream"])
def test_callback_read_abort_replays_with_fresh_unit(monkeypatch, cloud, query):
    client = Client({("records", "query-record"): {"value": 7}})
    units = []

    def read(document, transaction):
        if len(units) == 1:
            raise Aborted("synthetic callback read abort")

    client.read_hook = read

    def operation(unit):
        units.append(unit)
        assert not unit.pending and not unit.creates
        unit.create("evidence", "only-once", {"attempt": len(units)})
        rows = unit.find("records", {}) if query else [unit.get("records", "query-record")]
        return rows[0]["value"]

    assert repository(monkeypatch, client, cloud).run(operation) == 7
    assert len(units) == 2 and units[0] is not units[1]
    assert client.budgets == [5, 4]
    assert client.commits == 1 and client.rollbacks == 1
    assert client.records["evidence", "only-once"] == {"attempt": 2}


# Every four-failure mixture must leave exactly one final attempt, never 5 x 5.
@pytest.mark.parametrize("phases", list(product("rc", repeat=4)))
def test_read_and_commit_aborts_share_five_attempt_budget(monkeypatch, phases):
    client, units = Client(), []

    def operation(unit):
        units.append(unit)
        index = len(units) - 1
        if index < 4 and phases[index] == "r":
            raise Aborted("synthetic callback abort")
        client.commit_errors.append(Aborted("synthetic commit abort") if index < 4 else None)
        unit.create("evidence", "one", {"ok": True})
        return "posted"

    assert repository(monkeypatch, client).run(operation) == "posted"
    assert len(units) == 5
    assert len({id(unit) for unit in units}) == 5
    assert client.records == {("evidence", "one"): {"ok": True}}
    assert client.budgets[0] == 5 and sum(b > 5 for b in client.budgets) == 0


@pytest.mark.parametrize("phases", ["rrrrr", "ccccc", "crcrc", "rcrcr"])
def test_exhausted_aborts_still_return_retryable_503(monkeypatch, phases):
    client, units = Client(), []

    def operation(unit):
        units.append(unit)
        if phases[len(units) - 1] == "r":
            raise Aborted("synthetic callback abort")
        client.commit_errors.append(Aborted("synthetic commit abort"))
        unit.create("evidence", "never", {})

    with pytest.raises(AppError) as error:
        repository(monkeypatch, client).run(operation)
    unavailable(error)
    assert len(units) == 5 and not client.records
    assert client.rollbacks >= 1


@pytest.mark.parametrize(
    "phase", ["begin", "rollback", "read-unavailable", "commit-timeout", "commit-unavailable"]
)
def test_unclassified_or_uncertain_failures_are_not_replayed(monkeypatch, phase):
    client, calls = Client(), []
    if phase == "begin":
        client.begin_error = Aborted("synthetic begin abort")
    elif phase == "rollback":
        client.rollback_error = Aborted("synthetic different rollback abort")
    elif phase != "read-unavailable":
        cls = DeadlineExceeded if phase == "commit-timeout" else ServiceUnavailable
        client.commit_errors.append(cls("synthetic uncertain commit"))

    def operation(unit):
        calls.append(unit)
        if phase == "rollback":
            raise Aborted("synthetic original callback abort")
        if phase == "read-unavailable":
            raise ServiceUnavailable("synthetic non-Aborted read failure")
        unit.create("evidence", "never", {})

    with pytest.raises(AppError) as error:
        repository(monkeypatch, client).run(operation)
    unavailable(error)
    assert client.budgets == [5] and len(calls) <= 1 and not client.records


@pytest.mark.parametrize("status", [403, 404, 409, 422])
def test_domain_errors_remain_unchanged(monkeypatch, status):
    client = Client()
    original = AppError("EXPECTED_DOMAIN_ERROR", "Denied.", status)

    def operation(unit):
        raise original

    with pytest.raises(AppError) as error:
        repository(monkeypatch, client).run(operation)
    assert error.value is original and client.budgets == [5] and not client.records


@pytest.mark.parametrize("cloud", [False, True], ids=["local", "cloud-double"])
def test_configuration_is_rechecked_before_callback_abort_replay(monkeypatch, cloud):
    client, calls = Client(), []
    repo = repository(monkeypatch, client, cloud)

    def deny():
        raise AppError("CONFIGURATION_CHANGED", "Configuration changed.", 503)

    def operation(unit):
        calls.append(unit)
        if cloud:
            repo.runtime.assert_configuration = deny
        else:
            monkeypatch.setenv("FIRESTORE_EMULATOR_HOST", "127.0.0.1:1")
        raise Aborted("synthetic callback abort")

    with pytest.raises(AppError) as error:
        repo.run(operation)
    assert error.value.code == (
        "CONFIGURATION_CHANGED" if cloud else "EMULATOR_CONFIGURATION_CHANGED"
    )
    assert len(calls) == 1 and client.budgets == [5]


def test_current_access_is_reread_after_abort(monkeypatch):
    client = Client({("access", "tenant"): {"active": True}})
    calls = []

    def operation(unit):
        calls.append(unit)
        active = unit.get("access", "tenant")["active"]
        if len(calls) == 1:
            client.records["access", "tenant"] = {"active": False}
            raise Aborted("synthetic concurrent revocation")
        if not active:
            raise AppError("ACCESS_REVOKED", "Access revoked.", 403)
        unit.create("ledgerTransactions", "forbidden", {})

    with pytest.raises(AppError) as error:
        repository(monkeypatch, client).run(operation)
    assert error.value.status == 403 and len(calls) == 2
    assert ("ledgerTransactions", "forbidden") not in client.records


def test_concurrent_identical_wallet_approval_read_abort_returns_two_200s(
    monkeypatch,
    finance,  # noqa: F811
):
    service, memory, _, _, tenant, admin, _, _ = finance
    personal = service.personal(tenant)
    op = service.topup(tenant, body(personal))
    client = Client(memory.records)
    repo = repository(monkeypatch, client)
    arrivals, loser_entered = [], Event()

    def read(document, transaction):
        if document.collection != "financialDecisions":
            return
        with client.lock:
            index = len(arrivals)
            arrivals.append(index)
        if index == 0:
            assert loser_entered.wait(10), "Concurrent request did not reach decision read"
        elif index == 1:
            loser_entered.set()
            assert client.posted.wait(10), "Winner did not commit"
            raise Aborted("synthetic captured financialDecisions read abort")

    client.read_hook = read
    identity = FixtureIdentity()
    app = create_app(
        service.settings, verifier=identity, identities=identity, management_repository=repo
    )
    path = f"/api/v1/admin/topup-requests/{op['id']}/approve"
    decision = {"idempotency_key": "same_decision_0001"}
    with TestClient(app) as http:
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(
                pool.map(
                    lambda _: http.post(
                        path, headers={"Authorization": "Bearer " + admin.uid}, json=decision
                    ),
                    range(2),
                )
            )
        assert [r.status_code for r in results] == [200, 200]
        assert results[0].json()["transaction_id"] == results[1].json()["transaction_id"]
        before = deepcopy(client.records)
        replay = http.post(path, headers={"Authorization": "Bearer " + admin.uid}, json=decision)
        assert replay.status_code == 200
        assert replay.json()["transaction_id"] == results[0].json()["transaction_id"]
        assert before == client.records
    ledgers = [v for (c, _), v in client.records.items() if c == "ledgerTransactions"]
    histories = [v for (c, _), v in client.records.items() if c == "walletTransactions"]
    decisions = [v for (c, _), v in client.records.items() if c == "financialDecisions"]
    assert len(ledgers) == len(histories) == len(decisions) == 1
    assert sum(e["delta_sen"] for e in ledgers[0]["entries"]) == 0
    assert client.records["wallets", personal["id"]]["available_sen"] == 10000


@pytest.mark.parametrize("revocation", ["tenancy", "wallet-inactive"])
def test_wallet_approval_revalidates_access_after_read_abort(
    monkeypatch,
    finance,  # noqa: F811
    revocation,
):
    service, memory, _, _, tenant, admin, home, lease = finance
    op = service.topup(tenant, body(home))
    client = Client(memory.records)
    reads, roles = [], []

    def read(document, transaction):
        if document.collection != "financialDecisions":
            return
        reads.append(True)
        if len(reads) == 1:
            if revocation == "tenancy":
                client.records["tenancies", lease["id"]]["status"] = "ENDED"
            else:
                client.records["wallets", home["id"]]["status"] = "inactive"
            raise Aborted("synthetic concurrent access revocation")

    def resolve_role(uid):
        roles.append(uid)
        return tenant.role

    client.read_hook = read
    result = WalletService(repository(monkeypatch, client), service.settings).decide(
        admin, op["id"], True, {"idempotency_key": "decision_revoke_0001"}, resolve_role
    )
    assert result["status"] == "failed" and result["failure_code"] == "ACCESS_REVOKED"
    assert len(reads) == 2 and roles == [tenant.uid]
    assert client.records["wallets", home["id"]]["available_sen"] == 0
    assert not any(c in {"ledgerTransactions", "walletTransactions"} for c, _ in client.records)
    assert sum(c == "financialDecisions" for c, _ in client.records) == 1
