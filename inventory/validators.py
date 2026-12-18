"""Validation and normalization helpers for spare part identifiers and bounds."""
import re
from django.core.exceptions import ValidationError


def normalize_part_code(raw: str) -> str:
    """Normalize a Part ID or OEM part number to uppercase collapsed-hyphen format."""
    cleaned = re.sub(r"\s+", "-", raw.strip().upper())
    if not cleaned or not re.fullmatch(r"[A-Z0-9._-]+", cleaned):
        raise ValidationError("Part code may only contain alphanumeric characters, '.', '_', and '-'.")
    return cleaned


def validate_stock_bounds(minimum_stock: int, maximum_stock: int) -> None:
    """Ensure minimum_stock does not exceed maximum_stock when maximum_stock > 0."""
    if minimum_stock < 0 or maximum_stock < 0:
        raise ValidationError("Stock bounds must be non-negative.")
    if maximum_stock > 0 and minimum_stock > maximum_stock:
        raise ValidationError("Minimum stock cannot exceed maximum stock.")
