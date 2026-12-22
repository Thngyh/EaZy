"""Owned loopback Firebase session; no real-project/credential fallback.

Uses the pinned Firebase CLI for Auth/Firestore and the original official RTDB
jar for RTDB. The latter avoids the previously recorded CLI rules-load blocker;
the unchanged deny-all rules are installed and read back through the LOCAL admin
endpoint before the child command runs. No TLS/trust/proxy setting is changed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from typing import Self

PROJECT = "demo-eazy-local"
HOST = "127.0.0.1"
PORTS = {
    "auth": 9099,
    "firestore": 18081,
    "database": 9000,
    "hub": 14400,
    "logging": 14500,
    "websocket": 19150,
}
RESERVED = {22, 8000, 8001, 8080, 8081, 8082, 8083, 8085, 9222, 31460, 50002}
FORBIDDEN = {
    "GOOGLE_APPLICATION_CREDENTIALS",
    "CLOUDSDK_AUTH_CREDENTIAL_FILE_OVERRIDE",
    "CLOUDSDK_AUTH_ACCESS_TOKEN",
    "CLOUDSDK_CONFIG",
    "FIREBASE_TOKEN",
    "FIREBASE_CONFIG",
    "GCLOUD_PROJECT",
    "GOOGLE_CLOUD_PROJECT",
    "EAZY_STAGING_PROJECT_ID",
    "EAZY_RTDB_URL",
    "EAZY_RTDB_PROJECT_ID",
    "EAZY_RUNTIME_SERVICE_ACCOUNT",
}


def child_environment(
    parent: dict[str, str], root: Path, state: Path
) -> dict[str, str]:
    if (root / ".env").exists():
        raise ValueError(
            "Refusing an ambient .env; do not inspect or load its contents"
        )
    env = {
        k: v
        for k, v in parent.items()
        if k not in FORBIDDEN and not k.startswith("EAZY_")
    }
    env.update(
        {
            "EAZY_ENV": "test",
            "EAZY_USE_EMULATORS": "true",
            "FIREBASE_PROJECT_ID": PROJECT,
            "GCLOUD_PROJECT": PROJECT,
            "GOOGLE_CLOUD_PROJECT": PROJECT,
            "FIREBASE_AUTH_EMULATOR_HOST": f"{HOST}:{PORTS['auth']}",
            "FIRESTORE_EMULATOR_HOST": f"{HOST}:{PORTS['firestore']}",
            "FIREBASE_DATABASE_EMULATOR_HOST": f"{HOST}:{PORTS['database']}",
            "EAZY_DEVICE_TELEMETRY_ENABLED": "false",
            "EAZY_FINANCIAL_SIMULATION": "false",
            "PYTHONPATH": str(root / "backend/src") + os.pathsep + str(root),
            "PYTHONDONTWRITEBYTECODE": "1",
            "CI": "true",
            "XDG_CONFIG_HOME": str(state / "empty-config"),
            "CLOUDSDK_CONFIG": str(state / "empty-gcloud"),
            "FIREBASE_EMULATORS_PATH": str(Path.home() / ".cache/firebase/emulators"),
        }
    )
    return env


def validate_target(project: str, host: str, ports: dict[str, int]) -> None:
    if project != PROJECT or host != HOST or set(ports) != set(PORTS):
        raise ValueError(
            "Only this explicit synthetic demo/loopback profile is allowed"
        )
    if len(set(ports.values())) != len(ports) or any(
        type(p) is not int or not 1024 <= p <= 65535 or p in RESERVED
        for p in ports.values()
    ):
        raise ValueError("Invalid, duplicate or platform-reserved port")


def check_available(port: int) -> None:
    with socket.socket() as probe:
        # Windows SO_REUSEADDR can steal a live socket; require exclusive binding
        # there. POSIX reuse accepts TIME_WAIT but not an existing listener.
        if os.name == "nt":
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        else:
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        probe.bind((HOST, port))


def local_request(port: int, path: str, *, data: bytes | None = None) -> bytes:
    if port != PORTS["database"] or not path.startswith(
        "/.settings/rules.json?ns=" + PROJECT
    ):
        raise ValueError("Rules requests may target only this loopback demo database")
    request = urllib.request.Request(
        f"http://{HOST}:{port}{path}",
        data=data,
        headers={"Authorization": "Bearer owner", "Content-Type": "application/json"},
        method="PUT" if data is not None else "GET",
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        if response.status != 200 or response.geturl() != request.full_url:
            raise RuntimeError("Unexpected local rules response/redirect")
        return response.read()


class EmulatorSession:
    def __init__(self, root: Path, state: Path, cli: Path, jar: Path):
        self.root, self.state, self.cli, self.jar = root.resolve(), state, cli, jar
        self.children: list[subprocess.Popen] = []
        self.logs: list = []
        self.env = child_environment(dict(os.environ), self.root, state)

    def start(self, label: str, command: list[str]) -> None:
        log = (self.state / (label + "-private.log")).open("w")
        self.logs.append(log)
        self.children.append(
            subprocess.Popen(
                command,
                cwd=self.state,
                env=self.env,
                stdout=log,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
        )

    def wait(self, port: int) -> None:
        deadline = time.monotonic() + 40
        while time.monotonic() < deadline:
            if any(p.poll() is not None for p in self.children):
                raise RuntimeError(
                    "Owned emulator exited; inspect private startup logs"
                )
            try:
                with socket.create_connection((HOST, port), timeout=0.2):
                    return
            except OSError:
                time.sleep(0.1)
        raise RuntimeError("Owned local emulator readiness timeout")

    def __enter__(self) -> Self:
        if self.state.exists() and any(self.state.iterdir()):
            raise ValueError(
                "Never overwrite recorded emulator evidence; choose a fresh directory"
            )
        self.state.mkdir(parents=True, exist_ok=True, mode=0o700)
        validate_target(PROJECT, HOST, PORTS)
        for port in PORTS.values():
            check_available(port)  # Never stop an existing/system listener.
        if not self.cli.is_file() or not self.jar.is_file():
            raise ValueError("Genuine Firebase CLI/official RTDB jar required")
        version = subprocess.check_output(
            [str(self.cli), "--version"], env=self.env, text=True
        ).strip()
        expected = json.loads((self.root / "package.json").read_text())[
            "devDependencies"
        ]["firebase-tools"]
        if version != expected:
            raise ValueError("Firebase CLI differs from the pinned package version")
        rules = self.root / "firebase"
        config = {
            "firestore": {
                "rules": str(rules / "firestore.rules"),
                "indexes": str(rules / "firestore.indexes.json"),
            },
            "emulators": {
                "auth": {"host": HOST, "port": PORTS["auth"]},
                "firestore": {
                    "host": HOST,
                    "port": PORTS["firestore"],
                    "websocketPort": PORTS["websocket"],
                },
                "hub": {"host": HOST, "port": PORTS["hub"]},
                "logging": {"host": HOST, "port": PORTS["logging"]},
                "ui": {"enabled": False},
                "singleProjectMode": True,
            },
        }
        path = self.state / "firebase-session.json"
        path.write_text(json.dumps(config, indent=2))
        try:
            self.start(
                "auth-firestore",
                [
                    str(self.cli),
                    "emulators:start",
                    "--project",
                    PROJECT,
                    "--config",
                    str(path),
                    "--only",
                    "auth,firestore",
                ],
            )
            self.wait(PORTS["auth"])
            self.wait(PORTS["firestore"])
            self.start(
                "rtdb",
                [
                    "java",
                    "-Duser.language=en",
                    "-jar",
                    str(self.jar),
                    "--host",
                    HOST,
                    "--port",
                    str(PORTS["database"]),
                    "--single_project_mode",
                    "Warning",
                ],
            )
            self.wait(PORTS["database"])
            rule_bytes = (rules / "database.rules.json").read_bytes()
            rule_path = "/.settings/rules.json?ns=" + PROJECT
            local_request(PORTS["database"], rule_path, data=rule_bytes)
            if json.loads(local_request(PORTS["database"], rule_path)) != json.loads(
                rule_bytes
            ):
                raise RuntimeError("RTDB deny-all rules read-back mismatch")
            # SDK-independent Auth endpoint proves the process is an emulator, not a port placeholder.
            with urllib.request.urlopen(
                f"http://{HOST}:{PORTS['auth']}/emulator/v1/projects/{PROJECT}/config",
                timeout=5,
            ) as response:
                if response.status != 200:
                    raise RuntimeError("Auth emulator probe failed")
            manifest = {
                "project": PROJECT,
                "hosts": {k: f"{HOST}:{v}" for k, v in PORTS.items()},
                "firebase_cli": version,
                "rtdb_jar": self.jar.name,
                "rtdb_jar_sha256": hashlib.sha256(self.jar.read_bytes()).hexdigest(),
                "rtdb_rules_sha256": hashlib.sha256(rule_bytes).hexdigest(),
                "rules_verified": True,
                "cloud_credentials_selected": False,
                "owned_pids": [p.pid for p in self.children],
                "root": str(self.root),
                "started": time.time(),
            }
            (self.state / "session-ready.json").write_text(
                json.dumps(manifest, indent=2)
            )
            return self
        except BaseException:
            self.__exit__(None, None, None)
            raise

    def __exit__(self, *unused: object) -> None:
        for child in reversed(self.children):
            if child.poll() is None:
                os.killpg(child.pid, signal.SIGTERM)
                try:
                    child.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    os.killpg(child.pid, signal.SIGKILL)
                    child.wait(timeout=5)
        for log in self.logs:
            log.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", type=Path)
    parser.add_argument("--firebase-cli", type=Path)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    cli = args.firebase_cli or root / "node_modules/.bin/firebase"
    jar = (
        Path.home() / ".cache/firebase/emulators/firebase-database-emulator-v4.11.2.jar"
    )
    state = args.state or Path(tempfile.mkdtemp(prefix="eazy-demo-emulators-"))
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        parser.error("Supply a bounded child command after --")
    with EmulatorSession(root, state, cli, jar) as session:
        return subprocess.run(
            command, cwd=root, env=session.env, check=False
        ).returncode


if __name__ == "__main__":
    sys.exit(main())
