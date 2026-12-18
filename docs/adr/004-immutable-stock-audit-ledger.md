# ADR-004: Immutable StockMovement and AuditLog Ledger

## Status
Accepted

## Context
Inventory discrepancies during plant audits require full traceability of every stock change and administrative action.

## Decision
Record every stock receipt, issuance, consumption, and adjustment in `StockMovement` with `balance_after` inside `transaction.atomic()` blocks alongside `AuditLog`.

---
*Maintained as part of SparePartsIQ documentation.*
