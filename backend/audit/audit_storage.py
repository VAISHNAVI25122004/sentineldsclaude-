import sqlite3
import json
import os
import csv
import io
from datetime import datetime, timedelta
from typing import List, Optional
from backend.audit.audit_models import AuditEntry, AuditQueryFilters, AuditSummary, AuditEventType

class AuditStorage:
    def __init__(self, db_path: str = "data/audit.db"):
        self.db_path = db_path
        dirname = os.path.dirname(db_path)
        if dirname:
            os.makedirs(dirname, exist_ok=True)
        self._initialize_schema()

    def _get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        # PRAGMA journal_mode=WAL for concurrent writes
        conn.execute("PRAGMA journal_mode=WAL")
        return conn

    def _initialize_schema(self):
        with self._get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS audit_log (
                    event_id          TEXT PRIMARY KEY,
                    event_type        TEXT NOT NULL,
                    timestamp         TEXT NOT NULL,
                    session_id        TEXT NOT NULL,
                    input_type        TEXT,
                    input_identifier  TEXT,
                    entities_detected TEXT,   -- stored as JSON string
                    risk_score        REAL,
                    risk_level        TEXT,
                    action_taken      TEXT,
                    cells_modified    INTEGER DEFAULT 0,
                    policy_applied    TEXT,
                    processing_time_ms REAL,
                    success           INTEGER DEFAULT 1,
                    error_message     TEXT DEFAULT ''
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_timestamp ON audit_log(timestamp)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_risk_level ON audit_log(risk_level)")
            conn.commit()

    def insert(self, entry: AuditEntry) -> bool:
        try:
            with self._get_connection() as conn:
                conn.execute("""
                    INSERT INTO audit_log (
                        event_id, event_type, timestamp, session_id, input_type,
                        input_identifier, entities_detected, risk_score, risk_level,
                        action_taken, cells_modified, policy_applied, processing_time_ms,
                        success, error_message
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    entry.event_id,
                    entry.event_type.value,
                    entry.timestamp.isoformat(),
                    entry.session_id,
                    entry.input_type,
                    entry.input_identifier,
                    json.dumps(entry.entities_detected),
                    entry.risk_score,
                    entry.risk_level,
                    entry.action_taken,
                    entry.cells_modified,
                    entry.policy_applied,
                    entry.processing_time_ms,
                    1 if entry.success else 0,
                    entry.error_message
                ))
                conn.commit()
                return True
        except Exception as e:
            # NEVER raise exceptions — catch all errors internally
            print(f"AuditStorage Insert Error: {e}")
            return False

    def query(self, filters: AuditQueryFilters) -> List[AuditEntry]:
        query = "SELECT * FROM audit_log WHERE 1=1"
        params = []

        if filters.date_from:
            query += " AND timestamp >= ?"
            params.append(filters.date_from.isoformat())
        if filters.date_to:
            query += " AND timestamp <= ?"
            params.append(filters.date_to.isoformat())
        if filters.event_type:
            query += " AND event_type = ?"
            params.append(filters.event_type.value)
        if filters.risk_level:
            query += " AND risk_level = ?"
            params.append(filters.risk_level)
        if filters.success_only:
            query += " AND success = 1"

        query += " ORDER BY timestamp DESC LIMIT ?"
        params.append(filters.limit)

        try:
            with self._get_connection() as conn:
                rows = conn.execute(query, params).fetchall()
                return [self._row_to_entry(row) for row in rows]
        except Exception as e:
            print(f"AuditStorage Query Error: {e}")
            return []

    def get_summary(self, days: int = 7) -> AuditSummary:
        since = (datetime.utcnow() - timedelta(days=days)).isoformat()
        try:
            with self._get_connection() as conn:
                rows = conn.execute("SELECT * FROM audit_log WHERE timestamp >= ?", (since,)).fetchall()
                entries = [self._row_to_entry(row) for row in rows]

                total_events = len(entries)
                total_cells_modified = sum(e.cells_modified for e in entries)
                total_entities_detected = {}
                events_by_type = {}
                risk_distribution = {"HIGH": 0, "MEDIUM": 0, "LOW": 0}
                total_time = 0.0

                for e in entries:
                    for etype, count in e.entities_detected.items():
                        total_entities_detected[etype] = total_entities_detected.get(etype, 0) + count
                    events_by_type[e.event_type.value] = events_by_type.get(e.event_type.value, 0) + 1
                    risk_distribution[e.risk_level] = risk_distribution.get(e.risk_level, 0) + 1
                    total_time += e.processing_time_ms

                avg_time = total_time / total_events if total_events > 0 else 0.0
                
                start_date = entries[-1].timestamp if entries else datetime.utcnow()
                end_date = entries[0].timestamp if entries else datetime.utcnow()

                return AuditSummary(
                    total_events=total_events,
                    total_entities_detected=total_entities_detected,
                    total_cells_modified=total_cells_modified,
                    events_by_type=events_by_type,
                    risk_distribution=risk_distribution,
                    average_processing_time_ms=avg_time,
                    date_range={"start": start_date, "end": end_date}
                )
        except Exception as e:
            print(f"AuditStorage Summary Error: {e}")
            return AuditSummary(
                total_events=0, total_entities_detected={}, total_cells_modified=0,
                events_by_type={}, risk_distribution={"HIGH": 0, "MEDIUM": 0, "LOW": 0},
                average_processing_time_ms=0.0, date_range={"start": datetime.utcnow(), "end": datetime.utcnow()}
            )

    def get_recent(self, limit: int = 50) -> List[AuditEntry]:
        try:
            with self._get_connection() as conn:
                rows = conn.execute("SELECT * FROM audit_log ORDER BY timestamp DESC LIMIT ?", (limit,)).fetchall()
                return [self._row_to_entry(row) for row in rows]
        except Exception as e:
            print(f"AuditStorage GetRecent Error: {e}")
            return []

    def export_to_csv_string(self) -> str:
        try:
            with self._get_connection() as conn:
                rows = conn.execute("SELECT event_id, event_type, timestamp, risk_level, action_taken, cells_modified, success, processing_time_ms FROM audit_log ORDER BY timestamp DESC").fetchall()
                output = io.StringIO()
                writer = csv.writer(output)
                writer.writerow(["event_id", "event_type", "timestamp", "risk_level", "action_taken", "cells_modified", "success", "processing_time_ms"])
                for row in rows:
                    writer.writerow(list(row))
                return output.getvalue()
        except Exception as e:
            print(f"AuditStorage Export Error: {e}")
            return ""

    def _row_to_entry(self, row) -> AuditEntry:
        return AuditEntry(
            event_id=row["event_id"],
            event_type=AuditEventType(row["event_type"]),
            timestamp=datetime.fromisoformat(row["timestamp"]),
            session_id=row["session_id"],
            input_type=row["input_type"],
            input_identifier=row["input_identifier"],
            entities_detected=json.loads(row["entities_detected"]),
            risk_score=row["risk_score"],
            risk_level=row["risk_level"],
            action_taken=row["action_taken"],
            cells_modified=row["cells_modified"],
            policy_applied=row["policy_applied"],
            processing_time_ms=row["processing_time_ms"],
            success=bool(row["success"]),
            error_message=row["error_message"]
        )
