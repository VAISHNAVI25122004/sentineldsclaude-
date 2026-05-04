import logging
import os
import json
import requests
from datetime import datetime

# Configure standard python logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("sentinel-ds")

AXIOM_URL = os.getenv("AXIOM_URL", "https://api.axiom.co/v1/datasets/sentinel-logs/ingest")
AXIOM_TOKEN = os.getenv("AXIOM_TOKEN")

def log_audit_event(event_type: str, actor: str, trace_id: str, payload_size_bytes: int, risk_score: float, action_taken: str):
    """
    Fire-and-forget remote logging. 
    In production, use Axiom for lightning-fast, zero-maintenance log aggregation.
    """
    log_data = {
        "_time": datetime.utcnow().isoformat() + "Z",
        "event_type": event_type,
        "actor": actor,
        "trace_id": trace_id,
        "payload_size": payload_size_bytes,
        "risk_score": risk_score,
        "action": action_taken,
        "service": "sentinel-firewall"
    }
    
    # 1. Output locally for Docker/Render standard logs
    logger.info(json.dumps(log_data))

    # 2. Push to Axiom observability if token exists
    if AXIOM_TOKEN:
        try:
            headers = {
                "Authorization": f"Bearer {AXIOM_TOKEN}",
                "Content-Type": "application/json"
            }
            # Add timeout to prevent blocking the ML execution thread
            requests.post(AXIOM_URL, json=[log_data], headers=headers, timeout=1.0)
        except Exception as e:
            logger.error(f"Failed to push telemetry to Axiom: {str(e)}")

# Example usage inside pipeline:
# log_audit_event("PII_REDACTION", "API_USER", data.lineage_id, len(json_payload), data.risk_score, "HASH_APPLIED")
