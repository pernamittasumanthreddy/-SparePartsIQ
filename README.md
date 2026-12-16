# SparePartsIQ — Intelligent Spare Parts Demand Forecasting & Inventory Optimization System

**SparePartsIQ** is a production-style industrial MRO inventory management and Machine Learning demand forecasting platform built with Python, Django, Django REST Framework, Scikit-learn, XGBoost, Pandas, NumPy, Bootstrap 5, and Chart.js.

All forecasting and inventory optimization models run **100% locally** using Python—with zero dependency on paid or external AI APIs.

---

## Core Modules

1. **Industrial Dashboard**: 10 real-time KPIs (total parts, valuation, available stock, low/out-of-stock alerts, 30-day predicted demand, pending POs, supplier on-time delivery %, inventory turnover, and ML forecast accuracy) + 6 interactive Chart.js visualizations.
2. **Spare Parts Catalog**: Complete CRUD with delete safeguards, search by Part ID / OEM number / machine, filtering by category, stock status, and criticality, plus complete stock movement audit history.
3. **Historical Consumption Management**: Manual work-order logging, CSV & Excel (`.xlsx`) upload with schema validation, duplicate detection, missing-value strategies, consumption trend chart, and downloadable sample CSV template.
4. **Local ML Demand Forecasting Engine**:
   - **Moving Average** (Adaptive Weighted Moving Average + trend)
   - **Exponential Smoothing** (Holt-Winters / Damped Trend Exponential Smoothing)
   - **Random Forest Regressor** (cyclical seasonal + lag + rolling features, persisted with `joblib`)
   - **XGBoost Regressor** (gradient-boosted trees with recursive multi-step forecasting, persisted with `joblib`)
   - **Seasonal Forecasting Baseline** (month-of-year seasonal decomposition + momentum)
   - Walk-forward holdout validation computing **MAE, RMSE, MAPE, R², and Forecast Accuracy %**, plus side-by-side 5-model benchmarking and `BEST_AUTO` selection.
5. **Inventory Optimization & Procurement**:
   - **Safety Stock** ($Z \cdot \sigma_d \cdot \sqrt{L}$), **Reorder Point (ROP)**, **Economic Order Quantity (EOQ)**, **Days of Supply**, **Shortage Risk**, **Fast/Slow-Moving** & **ABC Pareto** classification.
   - Purchase Order lifecycle (`PENDING -> APPROVED -> ORDERED -> RECEIVED` with automatic warehouse stock replenishment and supplier delivery SLA tracking).
   - Maintenance Spare Part Request workflow (`PENDING -> APPROVED -> ISSUED` with automatic stock deduction and consumption logging).
6. **Role-Based Access Control (RBAC)**:
   - **Admin**: Full access including User Management, Warehouses, Suppliers, Categories, and System Settings.
   - **Inventory Manager**: Inventory CRUD, CSV/Excel imports, ML forecasting, optimization, Purchase Orders, and request approvals.
   - **Maintenance Staff**: View catalog/availability, submit spare-part requests, view request status, and log consumption.

---

## Quick Start (Local Development)

```bash
pip install -r requirements.txt
python manage.py makemigrations accounts inventory forecasting procurement
python manage.py migrate
python manage.py seed_data
python manage.py runserver
```

Open `http://127.0.0.1:8000` and sign in with any demo role:
- **Admin**: `admin` / `Admin@123`
- **Inventory Manager**: `manager` / `Manager@123`
- **Maintenance Staff**: `staff` / `Staff@123`

## Running with Docker (PostgreSQL + Redis + Celery)

```bash
docker-compose up --build
```

## Running Automated Tests (Pytest)

```bash
pytest
```
