import pytest
import os
import json
from datetime import datetime
from backend.audit.audit_models import AuditEntry, AuditEventType, AuditQueryFilters
from backend.audit.audit_storage import AuditStorage
from backend.audit.audit_logger import AuditLogger

@pytest.fixture
def temp_db(tmp_path):
    db_path = str(tmp_path / "test_audit.db")
    return db_path

@pytest.fixture
def storage(temp_db):
    return AuditStorage(temp_db)

@pytest.fixture
def logger(storage):
    return AuditLogger(storage)

# 1. test_audit_storage_creates_db
def test_audit_storage_creates_db(temp_db):
    storage = AuditStorage(temp_db)
    assert os.path.exists(temp_db)

# 2. test_insert_and_retrieve
def test_insert_and_retrieve(storage):
    entry = AuditEntry(
        event_type=AuditEventType.CSV_SCAN,
        session_id="session1",
        input_type="csv",
        input_identifier="test.csv",
        action_taken="scanned"
    )
    storage.insert(entry)
    recent = storage.get_recent(1)
    assert len(recent) == 1
    assert recent[0].event_id == entry.event_id
    assert recent[0].input_identifier == "test.csv"

# 3. test_query_by_risk_level
def test_query_by_risk_level(storage):
    e1 = AuditEntry(event_type=AuditEventType.CSV_SCAN, session_id="s", input_type="csv", input_identifier="1", action_taken="a", risk_level="HIGH")
    e2 = AuditEntry(event_type=AuditEventType.CSV_SCAN, session_id="s", input_type="csv", input_identifier="2", action_taken="a", risk_level="LOW")
    storage.insert(e1)
    storage.insert(e2)
    
    filters = AuditQueryFilters(risk_level="HIGH")
    results = storage.query(filters)
    assert len(results) == 1
    assert results[0].risk_level == "HIGH"

# 4. test_query_by_event_type
def test_query_by_event_type(storage):
    e1 = AuditEntry(event_type=AuditEventType.CSV_SCAN, session_id="s", input_type="csv", input_identifier="1", action_taken="a")
    e2 = AuditEntry(event_type=AuditEventType.CSV_PROCESS, session_id="s", input_type="csv", input_identifier="2", action_taken="a")
    storage.insert(e1)
    storage.insert(e2)
    
    filters = AuditQueryFilters(event_type=AuditEventType.CSV_SCAN)
    results = storage.query(filters)
    assert len(results) == 1
    assert results[0].event_type == AuditEventType.CSV_SCAN

# 5. test_get_summary_counts
def test_get_summary_counts(storage):
    for i in range(3):
        storage.insert(AuditEntry(event_type=AuditEventType.CSV_SCAN, session_id="s", input_type="csv", input_identifier=str(i), action_taken="a"))
    
    summary = storage.get_summary(days=1)
    assert summary.total_events >= 3

# 6. test_no_pii_in_logs
def test_no_pii_in_logs(logger, storage):
    email = "secret@pii.com"
    logger.log_prompt_scan(email, None)
    
    entry = storage.get_recent(1)[0]
    assert email not in entry.input_identifier
    assert email not in json.dumps(entry.entities_detected)
    assert email not in entry.error_message

# 7. test_log_csv_scan_entry
def test_log_csv_scan_entry(logger, storage):
    class MockReport:
        entities_found = {"EMAIL": 1}
        risk_score = 0.5
        risk_level = "MEDIUM"
        processing_time_seconds = 0.1
        
    logger.log_csv_scan("path/to/test.csv", MockReport())
    entry = storage.get_recent(1)[0]
    assert entry.event_type == AuditEventType.CSV_SCAN
    assert entry.action_taken == "scanned"
    assert entry.input_identifier == "test.csv"

# 8. test_log_high_risk_block
def test_log_high_risk_block(logger, storage):
    logger.log_high_risk_block("SSN detected", 0.95)
    entry = storage.get_recent(1)[0]
    assert entry.action_taken == "blocked"
    assert entry.risk_level == "HIGH"
    assert entry.event_type == AuditEventType.HIGH_RISK_BLOCKED

# 9. test_session_id_consistent
def test_session_id_consistent(logger, storage):
    logger.log_system_start("default")
    logger.log_high_risk_block("blocked", 0.9)
    
    recent = storage.get_recent(2)
    assert recent[0].session_id == recent[1].session_id
    assert recent[0].session_id == logger._session_id

# 10. test_export_csv_string
def test_export_csv_string(storage):
    storage.insert(AuditEntry(event_type=AuditEventType.CSV_SCAN, session_id="s", input_type="csv", input_identifier="1", action_taken="a"))
    storage.insert(AuditEntry(event_type=AuditEventType.CSV_SCAN, session_id="s", input_type="csv", input_identifier="2", action_taken="a"))
    
    csv_str = storage.export_to_csv_string()
    assert "event_id,event_type,timestamp" in csv_str
    # 2 data rows + 1 header row = 3 lines
    lines = [l for l in csv_str.strip().split("\n") if l.strip()]
    assert len(lines) == 3
