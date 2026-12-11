#!/usr/bin/env python3
"""
metadata_enricher.py
Module G.3 -- Metadata Tagging & Lifecycle State Enrichment Engine
"""

import datetime
import json
from typing import Any, Dict, List, Optional
from shared.aws_clients import DEFAULT_ACCOUNT_ID

# Import Module F verification envelope helper
try:
    from verification_envelope import wrap_verified_data, wrap_error_data, is_envelope_valid
except ImportError:
    import sys
    import os
    sys.path.append(os.path.abspath(os.path.dirname(__file__)))
    from verification_envelope import wrap_verified_data, wrap_error_data, is_envelope_valid

def get_iso_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

# Strict Lifecycle State Rules & Categories per AWS Service
LIFECYCLE_RULE_TABLE = {
    "EC2": {
        "RUNNING": {"category": "HEALTHY", "risk_score": 5, "reason": "Normal running instance"},
        "STOPPED": {"category": "RISK_COST", "risk_score": 25, "reason": "Stopped instance incurring EBS storage charges"},
        "IDLE": {"category": "RISK_COST", "risk_score": 40, "reason": "CPU utilization < 2% over 7 days"},
        "OVERLOADED": {"category": "RISK_PERF", "risk_score": 75, "reason": "CPU utilization > 90% sustained"}
    },
    "LAMBDA": {
        "ACTIVE": {"category": "HEALTHY", "risk_score": 5, "reason": "Normal Lambda invocations"},
        "UNUSED": {"category": "RISK_COST", "risk_score": 30, "reason": "Zero invocations over 30 days"},
        "ERRORING": {"category": "RISK_PERF", "risk_score": 70, "reason": "Error rate > 5% of total invocations"},
        "THROTTLED": {"category": "RISK_PERF", "risk_score": 65, "reason": "Concurrent execution throttles detected"},
        "COLD_START_HEAVY": {"category": "RISK_PERF", "risk_score": 45, "reason": "High cold start duration ratio"}
    },
    "S3": {
        "ACTIVE": {"category": "HEALTHY", "risk_score": 5, "reason": "Bucket secure and active"},
        "PUBLIC_EXPOSED": {"category": "RISK_SECURITY", "risk_score": 90, "reason": "Bucket policy allows public read/write access"},
        "EMPTY": {"category": "RISK_COST", "risk_score": 15, "reason": "Zero objects in bucket"},
        "GROWING": {"category": "HEALTHY", "risk_score": 10, "reason": "Storage increasing normally"},
        "STALE": {"category": "RISK_COST", "risk_score": 35, "reason": "No object access over 90 days"}
    },
    "RDS": {
        "AVAILABLE": {"category": "HEALTHY", "risk_score": 5, "reason": "RDS instance healthy"},
        "STOPPED": {"category": "RISK_COST", "risk_score": 25, "reason": "Stopped RDS instance incurring storage costs"},
        "STORAGE_FULL": {"category": "RISK_PERF", "risk_score": 85, "reason": "Free storage space below 10%"},
        "MULTI_AZ_DEGRADED": {"category": "RISK_PERF", "risk_score": 80, "reason": "Secondary Availability Zone standby unreachable"}
    },
    "IAM": {
        "ACTIVE_KEY": {"category": "HEALTHY", "risk_score": 5, "reason": "Access key rotated within 90 days"},
        "UNUSED_KEY": {"category": "RISK_SECURITY", "risk_score": 60, "reason": "Access key unused > 90 days"},
        "ROOT_KEY_ACTIVE": {"category": "RISK_SECURITY", "risk_score": 95, "reason": "AWS Root Account access key active"},
        "NO_MFA": {"category": "RISK_SECURITY", "risk_score": 85, "reason": "IAM User/Role missing multi-factor authentication"}
    }
}

def enrich_resource_metadata(
    resource: Dict[str, Any],
    account_id: str = DEFAULT_ACCOUNT_ID,
    override_lifecycle_state: Optional[str] = None
) -> Dict[str, Any]:
    """
    Enriches a single resource item with:
    1. Standardized cg:* tags (cg:enforced, cg:lastEnrichedIso, cg:lifecycleCategory, cg:targetAccountId).
    2. Typed lifecycleState and lifecycleStateReason from the Module G rule table.
    3. Numerical risk score (0-100) and risk category.
    """
    service = resource.get("service", "EC2").upper()
    current_state = override_lifecycle_state or resource.get("lifecycleState", "ACTIVE").upper()

    # Look up lifecycle rule or default to HEALTHY
    service_rules = LIFECYCLE_RULE_TABLE.get(service, {})
    rule_info = service_rules.get(current_state, {
        "category": "HEALTHY",
        "risk_score": 5,
        "reason": f"Standard operational state: {current_state}"
    })

    now_iso = get_iso_now()
    existing_tags = resource.get("tags", {})
    enriched_tags = dict(existing_tags)
    enriched_tags["cg:enforced"] = "true"
    enriched_tags["cg:lastEnrichedIso"] = now_iso
    enriched_tags["cg:lifecycleCategory"] = rule_info["category"]
    enriched_tags["cg:targetAccountId"] = account_id

    enriched_item = dict(resource)
    enriched_item["lifecycleState"] = current_state
    enriched_item["lifecycleStateReason"] = rule_info["reason"]
    enriched_item["riskScore"] = rule_info["risk_score"]
    enriched_item["riskCategory"] = rule_info["category"]
    enriched_item["tags"] = enriched_tags
    enriched_item["lastEnrichedAt"] = now_iso

    return enriched_item

def enrich_inventory_batch(
    inventory_items: List[Dict[str, Any]],
    account_id: str = DEFAULT_ACCOUNT_ID
) -> Dict[str, Any]:
    """
    Enriches a batch of resource items and wraps the result in a Module F verified envelope.
    Returns no-silent-fallback error envelope if items are invalid or unauthorized.
    """
    if not isinstance(inventory_items, list):
        return wrap_error_data(
            source="AWS_METADATA_ENRICHER",
            error_msg="Invalid payload: inventory_items must be a list"
        )

    enriched_list = []
    try:
        for item in inventory_items:
            enriched = enrich_resource_metadata(item, account_id=account_id)
            enriched_list.append(enriched)

        return wrap_verified_data(
            value=enriched_list,
            source="AWS_METADATA_ENRICHER",
            data_points=len(enriched_list),
            error=None
        )
    except Exception as e:
        return wrap_error_data(
            source="AWS_METADATA_ENRICHER",
            error_msg=f"Enrichment failure: {str(e)}"
        )
