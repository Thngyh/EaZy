"""Account-intent contention backoff; no shared Wallet repository behavior changes."""

from collections.abc import Callable
from functools import wraps
from random import uniform
from time import sleep

from eazy.management.ports import ManagementRepository, R, UnitOfWork


def reserve_account_intent(
    repository: ManagementRepository, operation: Callable[[UnitOfWork], R]
) -> R:
    callbacks = 0

    @wraps(operation)
    def attempt(unit: UnitOfWork) -> R:
        nonlocal callbacks
        callbacks += 1
        if callbacks > 1:
            # The repository/SDK still owns the unchanged five-attempt budget.
            # Pause only on a callback replay, before its first document read:
            # no UID/document lock has been acquired by this callback yet.
            # Bounds:25–50,50–100,100–200,200–400ms; <=750ms total at five attempts.
            ceiling = min(0.05 * 2 ** min(callbacks - 2, 3), 0.4)
            sleep(uniform(ceiling / 2, ceiling))
        return operation(unit)

    return repository.run(attempt)
