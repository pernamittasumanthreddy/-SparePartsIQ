"""SLA response target helpers for maintenance spare part requests."""
import datetime
from procurement.models import SparePartRequest

URGENCY_SLA_HOURS = {
    SparePartRequest.Urgency.EMERGENCY: 2,
    SparePartRequest.Urgency.URGENT: 8,
    SparePartRequest.Urgency.NORMAL: 24,
}


def get_request_sla_deadline(req: SparePartRequest) -> datetime.datetime:
    """Return target review deadline based on request urgency and creation timestamp."""
    hours = URGENCY_SLA_HOURS.get(req.urgency, 24)
    return req.created_at + datetime.timedelta(hours=hours)
