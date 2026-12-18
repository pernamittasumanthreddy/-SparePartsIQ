# Runbook: Database Backup & Restore

## SQLite (Local / Single-Node)
```bash
python manage.py dumpdata --natural-foreign --natural-primary -e contenttypes -e auth.Permission > backup.json
```

## PostgreSQL (Docker Compose)
```bash
docker compose exec db pg_dump -U sparepartsiq_user sparepartsiq > sparepartsiq_backup.sql
```

---
*Maintained as part of SparePartsIQ documentation.*
