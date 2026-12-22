"""Collector unit contracts, separate from genuine emulator contention evidence."""

import json

import pytest
from backend.tools.concurrency_evidence import OPERATION, TAG, Observer, digest, result


class Unit:
    def __init__(self):
        pass

    def get(self, collection, key):
        raise LookupError("do-not-export-private-document-key")

    def find(self, collection, filters):
        return []

    def flush(self):
        pass


class Repository:
    def run(self, operation):
        return operation(Unit())


def test_observer_preserves_exceptions_groups_callbacks_and_restores_methods():
    original_get, original_run = Unit.get, Repository.run
    observer = Observer(Unit, Repository)
    token = TAG.set("caller-1")
    try:
        with pytest.raises(LookupError) as error:
            Repository().run(lambda unit: unit.get("fixtures", "private-key"))
        assert str(error.value) == "do-not-export-private-document-key"
        assert OPERATION.get() == "outside"
        summary = observer.summary()
        assert summary["operation_callback_counts"] == {"operation-1": 1}
        assert summary["request_callback_counts"] == {"caller-1": 1}
        assert summary["phase_outcomes"]["read:LookupError"] == 1
        assert summary["fault_injection"] is False
        assert "private-key" not in json.dumps(summary)
        assert "do-not-export" not in json.dumps(summary)
        assert summary["events"][-1]["collection"] == "fixtures"
    finally:
        TAG.reset(token)
        observer.close()
    assert Unit.get is original_get and Repository.run is original_run


def test_setup_is_excluded_and_digests_are_stable():
    observer = Observer(Unit, Repository)
    try:
        assert Repository().run(lambda unit: unit.find("fixtures", {})) == []
        assert observer.summary()["events"] == []
    finally:
        observer.close()
    assert digest({"a": 1, "b": 2}) == digest({"b": 2, "a": 1})


def test_response_export_omits_tokens_and_raw_transaction_ids():
    class Response:
        status_code = 200

        def json(self):
            return {
                "transaction_id": "private-reference",
                "idToken": "never-export",
                "status": "posted",
            }

    exported = result(Response())
    assert exported["transaction_digest"] == digest("private-reference")
    assert "private-reference" not in json.dumps(exported)
    assert "never-export" not in json.dumps(exported)


@pytest.mark.parametrize(
    "bad", ["real-project", "cloud-credentials", "public-host", "different-port"]
)
def test_cli_rejects_mismatched_owned_session_before_fixture_or_output(tmp_path, bad):
    import os
    import subprocess
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    manifest = {
        "project": "demo-eazy-local",
        "cloud_credentials_selected": False,
        "hosts": {"auth": "127.0.0.1:9099"},
    }
    if bad == "real-project":
        manifest["project"] = "forbidden-real-project"
    elif bad == "cloud-credentials":
        manifest["cloud_credentials_selected"] = True
    elif bad == "public-host":
        manifest["hosts"]["auth"] = "example.test:9099"
    else:
        manifest["hosts"]["auth"] = "127.0.0.1:11099"
    path = tmp_path / "session.json"
    path.write_text(json.dumps(manifest))
    output = tmp_path / "must-not-be-created.json"
    env = {
        **os.environ,
        "FIREBASE_PROJECT_ID": "demo-eazy-local",
        "FIREBASE_AUTH_EMULATOR_HOST": "127.0.0.1:9099",
    }
    result = subprocess.run(
        [
            sys.executable,
            str(root / "backend/tools/concurrency_evidence.py"),
            "--source-root",
            str(root),
            "--revision",
            "guard-only",
            "--scenario",
            "wallet",
            "--trials",
            "1",
            "--session-manifest",
            str(path),
            "--output",
            str(output),
        ],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert result.returncode == 2
    assert not output.exists()
    assert "Traceback" not in result.stderr
