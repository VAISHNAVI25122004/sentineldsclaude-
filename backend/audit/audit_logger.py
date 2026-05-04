from uuid import uuid4
import hashlib
from datetime import datetime
from typing import Any, Dict
from backend.audit.audit_models import AuditEntry, AuditEventType
from backend.audit.audit_storage import AuditStorage

class AuditLogger:
    def __init__(self, storage: AuditStorage):
        self.storage = storage
        self._session_id = str(uuid4())

    def log_csv_scan(self, filename: str, scan_report: Any) -> str:
        entry = self._make_entry(
            event_type=AuditEventType.CSV_SCAN,
            input_type="csv",
            input_identifier=filename.split('/')[-1].split('\\')[-1],
            entities_detected=getattr(scan_report, 'entities_found', {}),
            risk_score=getattr(scan_report, 'risk_score', getattr(scan_report, 'overall_risk', 0.0)),
            risk_level=getattr(scan_report, 'risk_level', "LOW"),
            action_taken="scanned",
            processing_time_ms=getattr(scan_report, 'processing_time_seconds', 0.0) * 1000
        )
        self.storage.insert(entry)
        return entry.event_id

    def log_csv_process(self, filename: str, processing_report: Any) -> str:
        entry = self._make_entry(
            event_type=AuditEventType.CSV_PROCESS,
            input_type="csv",
            input_identifier=filename.split('/')[-1].split('\\')[-1],
            cells_modified=getattr(processing_report, 'cells_modified', 0),
            entities_detected=getattr(processing_report, 'entities_found', {}),
            risk_score=getattr(processing_report, 'risk_score', 0.0),
            risk_level=getattr(processing_report, 'risk_level', "LOW"),
            action_taken="processed",
            processing_time_ms=getattr(processing_report, 'processing_time_seconds', 0.0) * 1000
        )
        self.storage.insert(entry)
        return entry.event_id

    def log_prompt_scan(self, prompt: str, detection_result: Any) -> str:
        entry = self._make_entry(
            event_type=AuditEventType.PROMPT_SCAN,
            input_type="text",
            input_identifier=self._hash_value(prompt),
            entities_detected={ent.entity_type.name: 1 for ent in getattr(detection_result, 'entities', [])},
            risk_score=getattr(detection_result, 'risk_score', 0.0),
            risk_level=getattr(detection_result, 'risk_level', "LOW"),
            action_taken="scanned"
        )
        self.storage.insert(entry)
        return entry.event_id

    def log_high_risk_block(self, reason: str, risk_score: float) -> str:
        entry = self._make_entry(
            event_type=AuditEventType.HIGH_RISK_BLOCKED,
            input_type="unknown",
            input_identifier="blocked",
            action_taken="blocked",
            risk_score=risk_score,
            risk_level="HIGH",
            error_message=reason
        )
        self.storage.insert(entry)
        return entry.event_id

    def log_system_start(self, policy_name: str) -> str:
        entry = self._make_entry(
            event_type=AuditEventType.SYSTEM_START,
            input_type="system",
            input_identifier="system",
            action_taken="started",
            policy_applied=policy_name
        )
        self.storage.insert(entry)
        return entry.event_id

    def _make_entry(self, **kwargs) -> AuditEntry:
        defaults = {
            "event_id": str(uuid4()),
            "timestamp": datetime.utcnow(),
            "session_id": self._session_id,
            "success": True,
            "error_message": "",
            "cells_modified": 0,
            "policy_applied": "default"
        }
        defaults.update(kwargs)
        return AuditEntry(**defaults)

    def _hash_value(self, value: str) -> str:
        return hashlib.sha256(value.encode()).hexdigest()[:16]
