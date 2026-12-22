"""Bounded transactional evaluation of accepted evidence in the current binding.

No side effects outside Firestore, no totals, posting, inference or relay control.
Evaluation is explicit (UI/operator POST), not a background delivery guarantee.
"""

from collections.abc import Callable
from datetime import UTC, datetime
from decimal import Decimal

from eazy.alerts.models import ConfigureRules
from eazy.domain import AppError, Principal
from eazy.management.contention import run_contended
from eazy.management.ports import ManagementRepository, Record, UnitOfWork
from eazy.management.service import ManagementService, digest
from eazy.telemetry.sources import PZEM_PILOT, binding_origin, binding_source, epoch_collection
from eazy.telemetry.validation import FRESH_SECONDS

SAMPLE_LIMIT = 128


class AlertService:
    def __init__(
        self, repository: ManagementRepository, clock: Callable[[], datetime] | None = None
    ) -> None:
        self.repository = repository
        self.clock = clock or (lambda: datetime.now(UTC))
        self.management = ManagementService(repository)

    def rules(self, actor: Principal, point_id: str) -> Record:
        def read(tx: UnitOfWork) -> Record:
            self.management.authorized(tx, actor, "monitoring_point", point_id)
            config = tx.get("alertRules", point_id)
            return config or {
                "monitoring_point_id": point_id,
                "version": 0,
                "rules": [],
                "updated_at": None,
            }

        return self.repository.run(read)

    def configure(self, actor: Principal, point_id: str, body: ConfigureRules) -> Record:
        self.management.owner(actor)
        now = self.clock().astimezone(UTC).isoformat()

        def write(tx: UnitOfWork) -> Record:
            self.management.authorized(tx, actor, "monitoring_point", point_id)
            previous = tx.get("alertRules", point_id)
            version = previous["version"] if previous else 0
            if version != body.expected_version:
                raise AppError("STALE_VERSION", "Refresh the point rules before editing.", 409)
            value = {
                "id": point_id,
                "monitoring_point_id": point_id,
                "version": version + 1,
                "rules": [rule.model_dump(mode="json") for rule in body.rules],
                "updated_at": now,
                "updated_by": actor.uid,
            }
            revision_id = digest(f"alert-rules:{point_id}:{version + 1}")
            tx.create("alertRuleVersions", revision_id, {**value, "id": revision_id})
            tx.put("alertRules", point_id, value)
            return value

        return self.repository.run(write)

    def history(self, actor: Principal, point_id: str, limit: int, cursor: str | None) -> Record:
        if not 1 <= limit <= 50:
            raise AppError("INVALID_LIMIT", "Use at most 50 events per page.", 422)

        def read(tx: UnitOfWork) -> Record:
            self.management.authorized(tx, actor, "monitoring_point", point_id)
            rows = tx.find(
                "alertEvents", {"monitoring_point_id": point_id}, limit=limit + 1, after=cursor
            )
            return {
                "items": rows[:limit],
                "next_cursor": rows[limit - 1]["id"] if len(rows) > limit else None,
            }

        return self.repository.run(read)

    def evaluate(self, actor: Principal, point_id: str) -> Record:
        now = self.clock().astimezone(UTC)

        def evaluate(tx: UnitOfWork) -> Record:
            point = self.management.authorized(tx, actor, "monitoring_point", point_id)
            config = tx.get("alertRules", point_id)
            result: Record = {
                "monitoring_point_id": point_id,
                "created": [],
                "evidence_status": "NO_RULES",
                "evaluated_at": now.isoformat(),
                "samples_examined": 0,
            }
            binding_id = point["active_binding_id"]
            if not config or not config["rules"]:
                return result
            result["evidence_status"] = "NO_ACTIVE_BINDING"
            if not binding_id:
                return result
            binding = self.management.required(tx, "deviceBindings", binding_id)
            source = binding_source(binding)
            epoch = tx.get(epoch_collection(source), binding["energy_epoch"])
            stream = tx.get("deviceTelemetryStreams", binding_id) if source == PZEM_PILOT else None
            samples: list[Record] = []
            next_id = epoch["last_checkpoint_id"] if epoch else None
            while next_id and len(samples) < SAMPLE_LIMIT:
                checkpoint = self.management.required(tx, "energyCheckpoints", next_id)
                row = self.management.required(tx, "acceptedReadings", next_id)
                if (
                    row["binding_id"] != binding_id
                    or row["monitoring_point_id"] != point_id
                    or row["quality"] != "ACCEPTED"
                ):
                    raise AppError("INVALID_EVIDENCE", "Accepted evidence is inconsistent.", 503)
                samples.append(row)
                next_id = checkpoint["previous_checkpoint_id"]
            result["samples_examined"] = len(samples)
            latest = samples[0] if samples else None
            observed_at = datetime.fromisoformat(
                latest["measured_at"] if latest else binding["valid_from"]
            )
            age = max(0, int((now - observed_at).total_seconds()))
            good = bool(
                latest
                and not (epoch and epoch["blocked"])
                and age <= FRESH_SECONDS
                and "STALE" not in latest["flags"]
                and (not stream or stream["latest_event"]["quality"] == "ACCEPTED")
            )
            result["evidence_status"] = (
                "ACCEPTED_PARTIAL"
                if good
                else "QUARANTINED"
                if epoch and epoch["blocked"]
                else "MISSING_OR_STALE"
            )
            for rule in config["rules"]:
                if not rule["enabled"]:
                    continue
                kind, threshold = rule["kind"], Decimal(rule["threshold"])
                value: Decimal | None = None
                if kind == "STALE_REPORTING":
                    if age >= threshold:
                        value = Decimal(age)
                elif good and latest:
                    power = Decimal(latest["power_w"])
                    if kind == "HIGH_POWER" and power >= threshold:
                        value = power
                    elif kind == "POWER_INCREASE" and len(samples) >= 2:
                        previous = samples[1]
                        gap = (
                            observed_at - datetime.fromisoformat(previous["measured_at"])
                        ).total_seconds()
                        increase = power - Decimal(previous["power_w"])
                        if (
                            0 < gap <= FRESH_SECONDS
                            and latest["sequence"] == previous["sequence"] + 1
                            and not {"GAP", "STALE"}.intersection(latest["flags"])
                            and increase >= threshold
                        ):
                            value = increase
                    elif kind == "SUSTAINED_HIGH" and power >= threshold:
                        newer = latest
                        for row in samples:
                            at = datetime.fromisoformat(row["measured_at"])
                            gap = (
                                datetime.fromisoformat(newer["measured_at"]) - at
                            ).total_seconds()
                            if (
                                Decimal(row["power_w"]) < threshold
                                or "STALE" in row["flags"]
                                or gap > FRESH_SECONDS
                                or (
                                    row is not latest
                                    and (
                                        newer["sequence"] != row["sequence"] + 1
                                        or "GAP" in newer["flags"]
                                    )
                                )
                            ):
                                break
                            if (observed_at - at).total_seconds() >= rule["duration_seconds"]:
                                value = power
                                break
                            newer = row
                if value is None:
                    continue
                connectivity = kind == "STALE_REPORTING"
                event_at = now if connectivity else observed_at
                if event_at < datetime.fromisoformat(config["updated_at"]):
                    continue  # New policies never relabel old observations.
                state_id = digest(f"{point_id}:{binding_id}:{config['version']}:{kind}")
                state = tx.get("alertEvaluationState", state_id)
                anchor = latest["id"] if latest else binding_id
                event_id = digest(state_id + ":" + anchor)
                if tx.get("alertEvents", event_id):
                    continue  # One detection per observation (one stale episode per anchor).
                if (
                    state
                    and (event_at - datetime.fromisoformat(state["event_at"])).total_seconds()
                    < rule["cooldown_seconds"]
                ):
                    continue
                event = {
                    "id": event_id,
                    "monitoring_point_id": point_id,
                    "binding_id": binding_id,
                    "rule": kind,
                    "rule_version": config["version"],
                    "duration_seconds": rule["duration_seconds"],
                    "cooldown_seconds": rule["cooldown_seconds"],
                    "event_at": event_at.isoformat(),
                    "detected_at": now.isoformat(),
                    "observed_value": format(value, "f"),
                    "threshold": rule["threshold"],
                    "unit": "seconds" if connectivity else "W",
                    "status": "DETECTED",
                    "category": "CONNECTIVITY" if connectivity else "CONSUMPTION",
                    "reading_id": latest["id"] if latest else None,
                    "provenance": source,
                    "data_origin": binding_origin(binding),
                    "quality": "MISSING_OR_STALE" if connectivity else "ACCEPTED",
                    "historical_detection_only": True,
                }
                tx.create("alertEvents", event_id, event)
                tx.put(
                    "alertEvaluationState",
                    state_id,
                    {
                        "id": state_id,
                        "monitoring_point_id": point_id,
                        "event_at": event_at.isoformat(),
                    },
                )
                result["created"].append(event)
            if next_id:
                result["evidence_status"] += "_WINDOW_BOUNDED"
            return result

        return run_contended(self.repository, evaluate)
