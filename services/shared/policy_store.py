"""
services/shared/policy_store.py
Shared governance policy & policy history persistence/rollback logic
for governance_service_lambda and settings-service (Module M.1-M.6).
"""

import datetime
from decimal import Decimal
from boto3.dynamodb.conditions import Key

from shared.aws_clients import get_resource, write_audit_event

DEFAULT_POLICIES = {
    "ec2": {
        "service": "ec2",
        "securityRiskThreshold": 80,
        "costRiskThreshold": 75,
        "performanceRiskThreshold": 80,
        "availabilityRiskThreshold": 85,
        "automationRules": [
            {
                "conditions": [{"metric": "CPU_PERCENT", "operator": "LESS_THAN", "value": 5}],
                "conditionLogic": "ALL",
                "action": "SUGGEST_STOP",
                "automationLevel": 2,
            }
        ],
        "workingHoursPolicy": {"timezone": "UTC", "peakStart": "09:00", "peakEnd": "17:00", "weekdaysOnly": True},
    },
    "rds": {
        "service": "rds",
        "securityRiskThreshold": 85,
        "costRiskThreshold": 80,
        "performanceRiskThreshold": 80,
        "availabilityRiskThreshold": 90,
        "automationRules": [],
        "workingHoursPolicy": {"timezone": "UTC", "peakStart": "08:00", "peakEnd": "18:00", "weekdaysOnly": True},
    },
    "s3": {
        "service": "s3",
        "securityRiskThreshold": 95,
        "costRiskThreshold": 70,
        "performanceRiskThreshold": 80,
        "availabilityRiskThreshold": 90,
        "automationRules": [],
        "workingHoursPolicy": {"timezone": "UTC", "peakStart": "09:00", "peakEnd": "17:00", "weekdaysOnly": True},
    },
    "_notifications": {
        "service": "_notifications",
        "preferences": {"digestMode": "IMMEDIATE", "includeLowRisk": False},
    },
}


def _to_dynamo_safe(obj):
    if isinstance(obj, float):
        return Decimal(str(obj))
    if isinstance(obj, dict):
        return {k: _to_dynamo_safe(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_to_dynamo_safe(v) for v in obj]
    return obj


def _iso_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z")


def _policies_table():
    return get_resource("dynamodb").Table("cg_governance_policies")


def _history_table():
    return get_resource("dynamodb").Table("cg_policy_history")


def list_tenant_policies(tenant_id: str):
    res = _policies_table().query(KeyConditionExpression=Key("tenantId").eq(tenant_id))
    items = res.get("Items", [])
    by_svc = {it.get("service"): it for it in items if it.get("service")}

    # Fill defaults in memory for any service not yet customized
    merged = []
    for svc, default_doc in DEFAULT_POLICIES.items():
        if svc in by_svc:
            merged.append(by_svc[svc])
        else:
            merged.append({"tenantId": tenant_id, **default_doc})
    for svc, item in by_svc.items():
        if svc not in DEFAULT_POLICIES:
            merged.append(item)
    return merged


def save_governance_policy(tenant_id: str, payload: dict, changed_by: str, source_ip: str = "Unknown"):
    service = str(payload.get("service", "")).strip().lower()
    if not service:
        raise ValueError("service is required")

    tbl = _policies_table()
    existing_res = tbl.get_item(Key={"tenantId": tenant_id, "service": service})
    previous_value = existing_res.get("Item") or dict(DEFAULT_POLICIES.get(service, {"service": service}))

    now_iso = _iso_now()
    if service == "_notifications":
        new_doc = {
            "tenantId": tenant_id,
            "service": "_notifications",
            "preferences": payload.get("preferences") or {"digestMode": "IMMEDIATE", "includeLowRisk": False},
            "updatedAt": now_iso,
            "updatedBy": changed_by,
        }
    else:
        default_svc = DEFAULT_POLICIES.get(service, DEFAULT_POLICIES["ec2"])
        new_doc = {
            "tenantId": tenant_id,
            "service": service,
            "securityRiskThreshold": int(payload.get("securityRiskThreshold", default_svc["securityRiskThreshold"])),
            "costRiskThreshold": int(payload.get("costRiskThreshold", default_svc["costRiskThreshold"])),
            "performanceRiskThreshold": int(payload.get("performanceRiskThreshold", default_svc["performanceRiskThreshold"])),
            "availabilityRiskThreshold": int(payload.get("availabilityRiskThreshold", default_svc["availabilityRiskThreshold"])),
            "automationRules": payload.get("automationRules") or [],
            "workingHoursPolicy": payload.get("workingHoursPolicy") or default_svc["workingHoursPolicy"],
            "updatedAt": now_iso,
            "updatedBy": changed_by,
        }

    tbl.put_item(Item=_to_dynamo_safe(new_doc))

    reason = str(payload.get("reason") or f"Updated {service.upper()} governance policy").strip()
    history_item = {
        "tenantId": tenant_id,
        "timestamp": now_iso,
        "timestampService": f"{now_iso}#{service}",
        "service": service,
        "previousValue": previous_value,
        "newValue": new_doc,
        "changedBy": changed_by,
        "reason": reason,
    }
    _history_table().put_item(Item=_to_dynamo_safe(history_item))

    write_audit_event(
        tenant_id=tenant_id,
        user=changed_by,
        event_type="GOVERNANCE_POLICY_UPDATED",
        resource_type="GOVERNANCE_POLICY",
        resource_id=service,
        result="SUCCESS",
        risk="LOW",
        source_ip=source_ip,
        extra={"reason": reason},
    )
    return new_doc, history_item


def get_policy_history(tenant_id: str, service: str = None):
    res = _history_table().query(
        KeyConditionExpression=Key("tenantId").eq(tenant_id),
        ScanIndexForward=False,
        Limit=50,
    )
    items = res.get("Items", [])
    if service:
        svc_clean = service.strip().lower()
        items = [it for it in items if str(it.get("service", "")).lower() == svc_clean]
    for it in items:
        it.setdefault("timestampService", f"{it.get('timestamp', '')}#{it.get('service', 'ec2')}")
    return items


def rollback_governance_policy(tenant_id: str, service: str, target_ts: str, changed_by: str, source_ip: str = "Unknown"):
    svc_clean = str(service or "").strip().lower()
    ts_clean = str(target_ts or "").strip().split("#")[0]
    if not svc_clean or not ts_clean:
        raise ValueError("service and to (timestamp) are required")

    hist_tbl = _history_table()
    hist_res = hist_tbl.get_item(Key={"tenantId": tenant_id, "timestamp": ts_clean})
    hist_item = hist_res.get("Item")
    if not hist_item or str(hist_item.get("service", "")).lower() != svc_clean:
        return None

    # Restore the previous value from before that change (or newValue if baseline)
    target_policy = hist_item.get("previousValue") or hist_item.get("newValue")
    if not isinstance(target_policy, dict):
        return None

    current_res = _policies_table().get_item(Key={"tenantId": tenant_id, "service": svc_clean})
    current_policy = current_res.get("Item") or {}

    now_iso = _iso_now()
    restored = dict(target_policy)
    restored["tenantId"] = tenant_id
    restored["service"] = svc_clean
    restored["updatedAt"] = now_iso
    restored["updatedBy"] = changed_by

    _policies_table().put_item(Item=_to_dynamo_safe(restored))

    rollback_hist = {
        "tenantId": tenant_id,
        "timestamp": now_iso,
        "timestampService": f"{now_iso}#{svc_clean}",
        "service": svc_clean,
        "previousValue": current_policy,
        "newValue": restored,
        "changedBy": changed_by,
        "reason": f"Rollback to snapshot {ts_clean}",
    }
    hist_tbl.put_item(Item=_to_dynamo_safe(rollback_hist))

    write_audit_event(
        tenant_id=tenant_id,
        user=changed_by,
        event_type="GOVERNANCE_POLICY_ROLLBACK",
        resource_type="GOVERNANCE_POLICY",
        resource_id=svc_clean,
        result="SUCCESS",
        risk="MEDIUM",
        source_ip=source_ip,
        extra={"rolledBackTo": ts_clean},
    )
    return restored
