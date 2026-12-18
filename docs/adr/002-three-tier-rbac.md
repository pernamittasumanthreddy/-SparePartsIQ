# ADR-002: Three-Tier Industrial RBAC Model

## Status
Accepted

## Context
Plant maintenance technicians need fast access to log consumption and submit requests without risking accidental catalog mutations or PO approvals.

## Decision
Extend `AbstractUser` with an explicit `role` field (`ADMIN`, `MANAGER`, `STAFF`) enforced consistently via `role_required`, `RoleRequiredMixin`, and DRF permission classes.

---
*Maintained as part of SparePartsIQ documentation.*
