"""Opt-in callback pacing for contended Wallet and device-assignment operations.

The repository/SDK retains sole ownership of retry eligibility and the original
five-attempt budget. This function never catches exceptions, starts an outer
retry, or repeats an operation after an uncertain commit. Account onboarding keeps
its independently reviewed, account-only helper unchanged.
"""

from collections.abc import Callable
from functools import wraps
from random import uniform
from time import sleep

from eazy.management.ports import ManagementRepository, R, UnitOfWork


def run_contended(repository: ManagementRepository, operation: Callable[[UnitOfWork], R]) -> R:
    callbacks = 0

    @wraps(operation)
    def attempt(unit: UnitOfWork) -> R:
        nonlocal callbacks
        callbacks += 1
        if callbacks > 1:
            # Before the callback's first read, with no acquired document locks.
            # Four waits: 25–50, 50–100, 100–200, 200–400ms; <=750ms total.
            ceiling = min(0.05 * 2 ** min(callbacks - 2, 3), 0.4)
            sleep(uniform(ceiling / 2, ceiling))
        return operation(unit)

    return repository.run(attempt)
