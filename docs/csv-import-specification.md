# Consumption Import Schema (`.csv` / `.xlsx`)

Handled by `inventory.services.import_consumption_file`:

- **Required Columns**: `consumption_date`, `quantity_consumed`, and at least one of `part_id` or `part_number`.
- **Optional Columns**: `machine_id`, `department`, `maintenance_type`, `notes`.
- **Duplicate Key**: `(spare_part_id, consumption_date, quantity_consumed, machine_id, maintenance_type)`.
- **Missing Value Strategies**:
  - `default`: Imputes `GENERAL-ASSET`, `Maintenance`, and `PREVENTIVE` when optional fields are blank.
  - `strict`: Rejects rows missing `machine_id`, `department`, or `maintenance_type`.

---
*Maintained as part of SparePartsIQ documentation.*
