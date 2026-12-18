# Database Schema Overview

- **accounts**: `User`, `SystemSettings` (singleton `pk=1`), `AuditLog`.
- **inventory**: `Warehouse`, `Category`, `Supplier`, `SparePart`, `StockMovement`, `ConsumptionRecord`.
- **forecasting**: `ForecastRun`, `PartForecast`.
- **procurement**: `PurchaseOrder`, `PurchaseOrderItem`, `SparePartRequest`.

---
*Maintained as part of SparePartsIQ documentation.*
