"""Source selection keeps pilot observations out of the Stage 5A input collections."""

from typing import Literal

from eazy.management.ports import Record

Source = Literal["LOCAL_SIMULATOR", "PZEM_PILOT"]
DataOrigin = Literal["SIMULATED", "SYNTHETIC_TEST", "UNVERIFIED_DEVICE", "MIXED_UNVERIFIED"]
LOCAL_SIMULATOR: Literal["LOCAL_SIMULATOR"] = "LOCAL_SIMULATOR"
PZEM_PILOT: Literal["PZEM_PILOT"] = "PZEM_PILOT"


def binding_source(binding: Record | None) -> Source:
    return (
        PZEM_PILOT if binding and binding.get("telemetry_source") == PZEM_PILOT else LOCAL_SIMULATOR
    )


def binding_origin(binding: Record | None) -> DataOrigin:
    if binding_source(binding) == LOCAL_SIMULATOR:
        return "SIMULATED"
    # Only the trusted emulator operator can label a fresh pilot binding synthetic.
    # Successful transport alone never establishes physical measurement acceptance.
    return (
        "SYNTHETIC_TEST"
        if binding and binding.get("telemetry_origin") == "SYNTHETIC_TEST"
        else "UNVERIFIED_DEVICE"
    )


def epoch_collection(source: Source) -> str:
    return "pilotEnergyEpochs" if source == PZEM_PILOT else "energyEpochs"


def aggregate_collection(source: Source) -> str:
    return "pilotUsageAggregates" if source == PZEM_PILOT else "usageAggregates"
