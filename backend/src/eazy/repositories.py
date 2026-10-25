"""No business collections are provisioned at Stage 1."""

from eazy.domain import Principal, Resource


class DenyAllScopeRepository:
    """Stage 2 must replace this with current ownership/tenancy lookups."""

    def has_current_access(self, principal: Principal, resource: Resource) -> bool:
        return False
