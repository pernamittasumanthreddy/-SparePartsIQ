# Role-Based Access Control (RBAC) Matrix

SparePartsIQ enforces three industrial roles defined in `accounts.models.User.Role`:

| Capability | System Admin (`ADMIN`) | Inventory Manager (`MANAGER`) | Maintenance Staff (`STAFF`) |
| --- | :---: | :---: | :---: |
| View Dashboard & Analytics | Yes | Yes | Yes |
| View Spare Parts Catalog | Yes | Yes | Yes |
| Create / Edit / Delete Spare Parts | Yes | Yes | No |
| Log Maintenance Consumption | Yes | Yes | Yes |
| Import Consumption CSV / Excel | Yes | Yes | No |
| Run ML Demand Forecasts | Yes | Yes | No |
| Create / Approve / Receive POs | Yes | Yes | No |
| Submit Maintenance Part Requests | Yes | Yes | Yes |
| Approve / Issue / Reject Requests | Yes | Yes | No |
| Manage Users & System Settings | Yes | No | No |

---
*Maintained as part of SparePartsIQ documentation.*
