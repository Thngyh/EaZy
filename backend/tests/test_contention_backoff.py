"""Deterministic injected conflicts; not natural emulator-contention evidence."""

from itertools import product

import pytest
from backend.tests.test_firestore_retry import Client, repository
from google.api_core.exceptions import Aborted, ServiceUnavailable

from eazy.domain import AppError
from eazy.management.contention import run_contended


@pytest.mark.parametrize("phases", list(product("rc", repeat=4)))
def test_backoff_precedes_first_read_with_one_original_five_attempt_budget(monkeypatch, phases):
    client, pauses, units, bounds = Client(), [], [], []

    def choose(low, high):
        bounds.append((low, high))
        return high

    monkeypatch.setattr("eazy.management.contention.uniform", choose)
    monkeypatch.setattr("eazy.management.contention.sleep", pauses.append)

    def operate(unit):
        index = len(units)
        assert len(pauses) == index  # No read/write has run for this callback yet.
        assert not unit.pending and not unit.creates
        units.append(unit)
        if index < 4 and phases[index] == "r":
            raise Aborted("Injected read abort")
        client.commit_errors.append(Aborted("Injected commit conflict") if index < 4 else None)
        unit.create("evidence", "once", {"value": 7})
        return "posted"

    assert run_contended(repository(monkeypatch, client), operate) == "posted"
    assert len(units) == 5 and len({id(u) for u in units}) == 5
    assert pauses == [0.05, 0.1, 0.2, 0.4] and sum(pauses) == 0.75
    assert bounds == [(0.025, 0.05), (0.05, 0.1), (0.1, 0.2), (0.2, 0.4)]
    assert client.records == {("evidence", "once"): {"value": 7}}
    assert all(1 <= budget <= 5 for budget in client.budgets)


@pytest.mark.parametrize("phase", ["begin", "rollback", "uncertain-commit", "domain"])
def test_backoff_adds_no_retry_after_unclassified_or_uncertain_failure(monkeypatch, phase):
    client, calls, pauses = Client(), [], []
    monkeypatch.setattr("eazy.management.contention.sleep", pauses.append)
    if phase == "begin":
        client.begin_error = Aborted("Injected begin failure")
    if phase == "rollback":
        client.rollback_error = Aborted("Injected rollback failure")
    if phase == "uncertain-commit":
        client.commit_errors.append(ServiceUnavailable("Uncertain commit"))
    original = AppError("ACCESS_REVOKED", "Denied.", 403)

    def operate(unit):
        calls.append(unit)
        if phase == "rollback":
            raise Aborted("Injected read abort")
        if phase == "domain":
            raise original
        unit.create("evidence", "never", {})

    with pytest.raises(AppError) as failed:
        run_contended(repository(monkeypatch, client), operate)
    assert not pauses and len(calls) <= 1 and client.budgets == [5]
    assert not client.records
    if phase == "domain":
        assert failed.value is original
    else:
        assert failed.value.code == "DATABASE_UNAVAILABLE" and failed.value.status == 503


def test_fifth_abort_is_still_visible_as_retryable_503_without_sixth_attempt(monkeypatch):
    client, calls, pauses = Client(), [], []
    monkeypatch.setattr("eazy.management.contention.sleep", pauses.append)

    def operate(unit):
        calls.append(unit)
        raise Aborted("Injected exhaustion")

    with pytest.raises(AppError) as failed:
        run_contended(repository(monkeypatch, client), operate)
    assert failed.value.status == 503 and failed.value.retryable is True
    assert len(calls) == 5 and len(pauses) == 4 and not client.records
    assert client.budgets == [5, 4, 3, 2, 1]
