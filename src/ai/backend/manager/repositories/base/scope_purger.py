"""Composite spec for race-free scope teardown.

Mirror of :mod:`scope_creator`. A scope-purger spec coordinates the inverse
sequence: drop scope-bound permission rows, drop the scope's association rows,
and finally drop the scope row itself.

Roles are intentionally left alone — role lifecycle is independent of scope
lifecycle, and a role may be reused or reassigned after a scope is gone.

The spec itself owns no table; each returned sub-spec targets exactly one table.
Orchestration lives in :meth:`WriteOps.purge_scope`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from uuid import UUID

from ai.backend.manager.models.base import Base
from ai.backend.manager.models.rbac_models.association_scopes_entities import (
    AssociationScopesEntitiesRow,
)
from ai.backend.manager.models.rbac_models.permission.permission import PermissionRow

from .purger import BatchPurgerSpec


class ScopePurgerSpec[TScopeRow: Base](ABC):
    """Coordinator for purging a scope and the scope-bound RBAC rows it leaves behind.

    Subclass per scope type. Each returned sub-spec targets exactly one table.
    """

    @abstractmethod
    def scope_row_class(self) -> type[TScopeRow]:
        """ORM class of the scope row being purged."""
        raise NotImplementedError

    @abstractmethod
    def scope_pk_value(self) -> UUID | str:
        """Primary-key value of the scope row to delete."""
        raise NotImplementedError

    @abstractmethod
    def permissions_purge_spec(self) -> BatchPurgerSpec[PermissionRow]:
        """Subquery selecting permission rows pinned to this scope."""
        raise NotImplementedError

    @abstractmethod
    def associations_purge_spec(self) -> BatchPurgerSpec[AssociationScopesEntitiesRow]:
        """Single subquery selecting every association row to drop for this scope.

        Multiple conditions (scope referenced as scope, scope referenced as entity, ...)
        should be OR-combined into one ``WHERE`` clause; ``execute_batch_purger`` will
        chunk the resulting set into batches automatically.
        """
        raise NotImplementedError


@dataclass
class ScopePurger[TScopeRow: Base]:
    """Bundles a scope-purger spec for ``WriteOps.purge_scope``."""

    spec: ScopePurgerSpec[TScopeRow]


@dataclass
class ScopePurgerResult[TScopeRow: Base]:
    """Outcome of a scope teardown."""

    scope_row: TScopeRow | None
    deleted_permission_count: int
    deleted_association_count: int
