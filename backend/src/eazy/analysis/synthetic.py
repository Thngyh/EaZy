"""Deterministic controlled evaluation data; NEVER a measured household dataset.

Only development tools/tests import this generator. The API never substitutes it
for missing history. Seed and recurrence are part of the evaluation provenance.
"""

import random

SEED = 20261201
SOURCE = "SYNTHETIC_AUTOREGRESSIVE_CONTROLLED_V1"


def daily_values(count: int = 70) -> list[float]:
    if not 42 <= count <= 90:
        raise ValueError("Use 42–90 synthetic days")
    generator = random.Random(SEED)
    values = [8.0, 9.0, 7.5, 10.0, 8.5, 13.0, 14.0]
    for _ in range(7, count):
        values.append(
            round(
                max(
                    0.0,
                    0.6 * values[-1] + 0.3 * values[-7] + 0.75 + generator.uniform(-0.15, 0.15),
                ),
                6,
            )
        )
    return values
