"""Validate exported Dart Preview responses against unchanged backend schemas.

EAZY_PREVIEW_CONTRACT_EXPORT=/tmp/preview-contracts.json flutter test test/preview_test.dart
PYTHONPATH=backend/src <backend-python> scripts/validate_preview_contracts.py /tmp/preview-contracts.json
No emulator, credential, network, app startup or database is used.
"""

import json
import sys
from pathlib import Path

from eazy.alerts.models import AlertView, EvaluationView, RulesView
from eazy.api import IdentityResponse
from eazy.management.models import (
    BindingView,
    DeviceView,
    InviteCreated,
    InviteView,
    JoinView,
    Page,
    PointView,
    PropertyView,
    TenancyView,
    UnitView,
)
from eazy.pricing.models import PreviewView, PricingView
from eazy.telemetry.models import LiveView, UsageView

MODELS = {
    m.__name__: m
    for m in (
        IdentityResponse,
        PropertyView,
        UnitView,
        PointView,
        DeviceView,
        BindingView,
        InviteView,
        InviteCreated,
        JoinView,
        TenancyView,
        LiveView,
        UsageView,
        PricingView,
        PreviewView,
        RulesView,
        AlertView,
        EvaluationView,
    )
}


def main(path: Path) -> None:
    rows = json.loads(path.read_text())
    assert len(rows) >= 50, (
        "Expected actual response execution across scenarios and mutations"
    )
    counts: dict[str, int] = {}
    for row in rows:
        name = row["model"]
        model = Page[MODELS[name[5:-1]]] if name.startswith("Page[") else MODELS[name]
        model.model_validate(row["response"], extra="forbid")
        counts[name] = counts.get(name, 0) + 1
    print(
        json.dumps(
            {"result": "PASS", "responses": len(rows), "models": counts}, indent=2
        )
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
