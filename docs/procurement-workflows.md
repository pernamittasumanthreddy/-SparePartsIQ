# Procurement & Maintenance Request Workflows

## Purchase Order Lifecycle
`DRAFT` -> `PENDING` -> `APPROVED` -> `ORDERED` -> `PARTIALLY_RECEIVED` -> `RECEIVED` (or `CANCELLED`).
Receiving a PO atomically increments `SparePart.current_stock`, records `StockMovement(movement_type="PO_RECEIPT")`, and sets `actual_delivery_date` for Supplier SLA tracking.

## Maintenance Spare Part Request Lifecycle
`PENDING` -> `APPROVED` -> `ISSUED` (or `REJECTED`).
Issuing a request deducts `SparePart.current_stock`, logs `StockMovement(movement_type="CONSUMPTION")`, and creates a `ConsumptionRecord`.

---
*Maintained as part of SparePartsIQ documentation.*
