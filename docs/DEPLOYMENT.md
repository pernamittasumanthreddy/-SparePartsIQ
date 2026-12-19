# SparePartsIQ Deployment & REST API Reference

## 1. Docker Compose Deployment (PostgreSQL + Redis + Celery)

Copy `.env.example` to `.env`, set a strong `SECRET_KEY` and database credentials, and start the full stack:

```bash
cp .env.example .env
docker-compose up --build -d
```

Services started:
- `web`: Gunicorn serving Django on port `8000` (runs `migrate` and `seed_data` on startup)
- `db`: PostgreSQL 16 with persistent volume `postgres_data`
- `redis`: Redis 7 message broker & result backend
- `celery`: Background ML forecasting worker

---

## 2. REST API v1 Endpoints

All `/api/v1/` endpoints require authentication (Session or JWT).

| Endpoint | Methods | Role Access | Description |
| --- | --- | --- | --- |
| `/api/v1/parts/` | `GET`, `POST`, `PATCH`, `DELETE` | Read: All, Write: Manager/Admin | Spare parts catalog CRUD & search |
| `/api/v1/consumption/` | `GET`, `POST` | All authenticated | Historical consumption records |
| `/api/v1/forecasts/` | `GET` | All authenticated | Active ML forecasts & optimization metrics |
| `/api/v1/forecasts/run/` | `POST` | Manager/Admin | Trigger local ML batch forecast run |
| `/api/v1/forecasts/compare/<part_pk>/` | `GET` | All authenticated | Side-by-side 5-algorithm benchmark |
| `/api/v1/purchase-orders/` | `GET`, `POST`, `PATCH` | Manager/Admin | Purchase order management |
| `/api/v1/requests/` | `GET`, `POST` | All (Staff scoped to own) | Maintenance spare part requests |
| `/api/v1/dashboard-summary/` | `GET` | All authenticated | Real-time KPI summary JSON |

### Example: Trigger Batch ML Forecast

```bash
curl -X POST http://127.0.0.1:8000/api/v1/forecasts/run/ \
  -H "Content-Type: application/json" \
  -d '{"algorithm": "BEST_AUTO", "horizon_days": 30}'
```
