"""
services/safety_floor.py
Module N.2 — Hard-Coded Production Safety Floor (Non-Configurable Guardrails).
Strictly prevents automated destructive execution against production,
database, storage, customer-data, or explicitly protected resources.
"""

from typing import Any, Dict, Optional, Tuple

PROTECTED_RESOURCE_TYPES = frozenset(
    {
        "RDS_CLUSTER",
        "RDS_INSTANCE",
        "DYNAMODB_TABLE",
        "S3_BUCKET",
    }
)


def _find_block_reason(resource: Optional[Dict[str, Any]]) -> Optional[str]:
    if not isinstance(resource, dict):
        return "Blocked by Safety Floor: invalid resource metadata"

    tags = resource.get("tags") or {}
    if not isinstance(tags, dict):
        tags = {}

    # Normalize tag lookups across common capitalization conventions
    lowered_tags = {str(k).lower(): str(v).strip().lower() for k, v in tags.items() if v is not None}

    env_val = lowered_tags.get("env") or lowered_tags.get("environment") or ""
    if env_val in ("prod", "production"):
        return f"Blocked by Safety Floor: resource is tagged env={env_val}"

    if lowered_tags.get("protected") == "true":
        return "Blocked by Safety Floor: resource carries protected=true tag"

    res_type = str(resource.get("resourceType", "")).upper().strip()
    if res_type in PROTECTED_RESOURCE_TYPES:
        return f"Blocked by Safety Floor: resourceType {res_type} is strictly protected from auto-execution"

    if resource.get("hasCustomerData") is True:
        return "Blocked by Safety Floor: resource hasCustomerData=True"

    return None


def is_safe_for_level3(resource: Optional[Dict[str, Any]]) -> bool:
    """Return True ONLY when resource passes all hard-coded Level 3 guardrails."""
    return _find_block_reason(resource) is None


def validate_action(resource: Optional[Dict[str, Any]], action: str) -> Tuple[bool, str]:
    """Validate whether an automated/control action is permitted on the given resource."""
    action_clean = str(action or "").upper().strip()
    if not action_clean:
        return False, "Blocked by Safety Floor: action is required"

    reason = _find_block_reason(resource)
    if reason:
        return False, reason

    return True, f"Action {action_clean} permitted by Safety Floor"
