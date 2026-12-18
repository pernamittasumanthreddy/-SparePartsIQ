# ADR-003: Dual SQLite / PostgreSQL Configuration

## Status
Accepted

## Context
Developers and CI runners benefit from zero-config SQLite, while production deployments require concurrent transactional writes in PostgreSQL.

## Decision
Switch database backends via the `DB_ENGINE` environment variable (`sqlite` default, `postgres` for Docker/production).

---
*Maintained as part of SparePartsIQ documentation.*
