"""
Module F.1 -- Universal Data Wrapper (Verification Envelope)
Enforces strict provenance, source tagging, and zero silent fallbacks across CloudGuardian AI.
"""

import datetime
from typing import Any, Dict, Optional


def get_iso_timestamp() -> str:
    """Returns the current UTC timestamp in ISO 8601 format."""
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def wrap_verified_data(
    value: Any,
    source: str,
    data_points: int = 1,
    error: Optional[str] = None
) -> Dict[str, Any]:
    """
    Wraps collector data in the standard Module F verification envelope:
    {
      "value": "...",
      "source": "AWS_CLOUDWATCH | AWS_CE | AWS_CONFIG | AWS_CLOUDTRAIL | etc.",
      "verified": true,
      "lastFetched": "ISO8601 timestamp",
      "dataPoints": 288,
      "error": null
    }
    """
    is_verified = (error is None) and (value is not None)
    return {
        "value": value,
        "source": source,
        "verified": is_verified,
        "lastFetched": get_iso_timestamp(),
        "dataPoints": data_points if value is not None else 0,
        "error": error
    }


def wrap_error_data(source: str, error_msg: str) -> Dict[str, Any]:
    """
    Returns an error envelope without any hardcoded fallback or fake number.
    {
      "value": None,
      "source": source,
      "verified": False,
      "lastFetched": "ISO8601 timestamp",
      "dataPoints": 0,
      "error": "Unable to fetch live AWS data — ..."
    }
    """
    return {
        "value": None,
        "source": source,
        "verified": False,
        "lastFetched": get_iso_timestamp(),
        "dataPoints": 0,
        "error": str(error_msg)
    }


def wrap_ai_prediction(
    prediction_val: Any,
    data_points: int,
    min_required: int = 100
) -> Dict[str, Any]:
    """
    Enforces Module F.3 Minimum Datapoint Gate for AI predictions (>= 100 datapoints).
    Below threshold: returns prediction=None with explicit insufficient data reason.
    """
    if data_points < min_required:
        return {
            "value": None,
            "source": "AI_PREDICTION_ENGINE",
            "verified": False,
            "lastFetched": get_iso_timestamp(),
            "dataPoints": data_points,
            "error": f"Insufficient data — need {min_required} datapoints, have {data_points}"
        }

    return {
        "value": prediction_val,
        "source": "AI_PREDICTION_ENGINE",
        "verified": True,
        "lastFetched": get_iso_timestamp(),
        "dataPoints": data_points,
        "error": None
    }


def is_envelope_valid(envelope: Dict[str, Any]) -> bool:
    """
    Validates that a dictionary conforms to the required Module F schema keys.
    """
    required_keys = {"value", "source", "verified", "lastFetched", "dataPoints", "error"}
    if not isinstance(envelope, dict):
        return False
    return required_keys.issubset(envelope.keys())
