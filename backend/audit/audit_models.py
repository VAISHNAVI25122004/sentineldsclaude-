from enum import Enum
from datetime import datetime
from typing import Dict, List, Optional
from pydantic import BaseModel, Field
from uuid import uuid4

class AuditEventType(str, Enum):
    CSV_SCAN = "CSV_SCAN"
    CSV_PROCESS = "CSV_PROCESS"
    PROMPT_SCAN = "PROMPT_SCAN"
    PROMPT_PROCESS = "PROMPT_PROCESS"
    POLICY_CHANGE = "POLICY_CHANGE"
    SYSTEM_START = "SYSTEM_START"
    HIGH_RISK_BLOCKED = "HIGH_RISK_BLOCKED"

class AuditEntry(BaseModel):
    event_id: str = Field(default_factory=lambda: str(uuid4()))
    event_type: AuditEventType
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    session_id: str

    # What was processed — NEVER store actual PII values
    input_type: str            # "csv" or "text"
    input_identifier: str      # filename or sha256 hash of prompt

    # What was found
    entities_detected: Dict[str, int] = Field(default_factory=dict) # {"EMAIL": 5, "PHONE": 3} counts only
    risk_score: float = 0.0
    risk_level: str = "LOW"    # HIGH / MEDIUM / LOW

    # What was done
    action_taken: str          # "processed" / "blocked" / "warned" / "scanned"
    cells_modified: int = 0    # 0 for text processing
    policy_applied: str = "default" # policy name used

    # Performance
    processing_time_ms: float = 0.0

    # Outcome
    success: bool = True
    error_message: str = ""    # Empty string if success

class AuditSummary(BaseModel):
    total_events: int
    total_entities_detected: Dict[str, int]
    total_cells_modified: int
    events_by_type: Dict[str, int]
    risk_distribution: Dict[str, int]    # {"HIGH": 3, "MEDIUM": 5, "LOW": 2}
    average_processing_time_ms: float
    date_range: Dict[str, datetime]      # {"start": datetime, "end": datetime}

class AuditQueryFilters(BaseModel):
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    event_type: Optional[AuditEventType] = None
    risk_level: Optional[str] = None
    success_only: bool = False
    limit: int = 100
