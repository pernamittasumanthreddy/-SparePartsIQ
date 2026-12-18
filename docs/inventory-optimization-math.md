# Inventory Optimization Formulas

Implemented in `forecasting/engine.py`:

- **Safety Stock**: `SS = Z * sigma_daily * sqrt(L)` where `Z` comes from `SystemSettings.default_service_level_z` and `L` is `SparePart.average_lead_time`. Critical parts enforce a minimum floor.
- **Reorder Point (ROP)**: `ROP = (D_daily * L) + SS`.
- **Economic Order Quantity (EOQ)**: `EOQ = sqrt((2 * D_annual * S) / H)` using `ordering_cost_per_po` (`S`) and `unit_price * annual_holding_cost_rate` (`H`).
- **Days of Supply**: `current_stock / predicted_daily_demand` (capped at `999.0` for zero demand).
- **ABC Pareto**: Cumulative annual consumption value sorted descending: `A <= 80%`, `B <= 95%`, `C > 95%`.

---
*Maintained as part of SparePartsIQ documentation.*
