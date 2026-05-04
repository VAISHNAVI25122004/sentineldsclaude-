import pandas as pd
from datetime import datetime
from typing import Dict, List, Tuple
from pydantic import BaseModel
from backend.detector.pii_detector import PIIDetector
from backend.pipeline.transformer import PIITransformer, PIIEntityType

class ProcessingReport(BaseModel):
    input_file: str
    output_file: str
    total_rows: int
    total_columns: int
    total_cells_scanned: int
    cells_modified: int
    entities_found: Dict[str, int]
    columns_with_pii: List[str]
    risk_summary: Dict[str, int]
    processing_time_seconds: float
    timestamp: datetime

class ScanReport(BaseModel):
    input_file: str
    total_rows: int
    total_columns: int
    total_cells_scanned: int
    entities_found: Dict[str, int]
    columns_with_pii: List[str]
    risk_summary: Dict[str, int]
    processing_time_seconds: float
    timestamp: datetime

class CSVProcessor:
    def __init__(self, detector: PIIDetector, transformer: PIITransformer, policy_engine=None):
        self.detector = detector
        self.transformer = transformer
        self.policy_engine = policy_engine

    def _process_cell(self, cell_value: str, col_name: str = "") -> Tuple[str, list]:
        if pd.isna(cell_value) or str(cell_value).strip() == "":
            return str(cell_value), []
        
        val_str = str(cell_value)
        detection_result = self.detector.detect(val_str)
        
        if not detection_result.entities:
            return val_str, []
            
        entities = sorted(detection_result.entities, key=lambda x: len(x.value), reverse=True)
        transformed_val = val_str
        
        for ent in entities:
            method = "auto"
            if self.policy_engine:
                from backend.policy.policy_engine import DecisionContext
                context = DecisionContext(column_name=col_name, risk_score=0.0)
                decision = self.policy_engine.decide(ent.entity_type, context)
                method = decision.action
                
                if method in ["allow", "warn"]:
                    continue
                elif method == "mask":
                    method = "auto"
                elif method in ["redact", "block"]:
                    method = "redact"
                    
            transform_res = self.transformer.apply(ent.value, ent.entity_type, method=method)
            transformed_val = transformed_val.replace(ent.value, transform_res.transformed_value)
            
        return transformed_val, detection_result.entities

    def process(self, input_path: str, output_path: str) -> ProcessingReport:
        import time
        start_time = time.time()
        
        df = pd.read_csv(input_path)
        total_rows, total_columns = df.shape
        total_cells_scanned = 0
        cells_modified = 0
        entities_found = {}
        columns_with_pii = set()
        risk_summary = {"HIGH": 0, "MEDIUM": 0, "LOW": 0}
        
        for col in df.columns:
            if any(k in col.lower() for k in ['ssn', 'aadhaar', 'pan', 'credit', 'card']):
                columns_with_pii.add(col)
        
        for col in df.columns:
            modified_col = []
            col_has_pii = False
            for val in df[col]:
                total_cells_scanned += 1
                new_val, ents = self._process_cell(val, col)
                modified_col.append(new_val)
                
                if ents:
                    cells_modified += 1
                    col_has_pii = True
                    for e in ents:
                        entities_found[e.entity_type.value] = entities_found.get(e.entity_type.value, 0) + 1
                        risk_summary[e.entity_type.sensitivity_level] += 1
                        
            if col_has_pii:
                columns_with_pii.add(col)
                
            df[col] = modified_col
            
        df.to_csv(output_path, index=False)
        
        return ProcessingReport(
            input_file=input_path,
            output_file=output_path,
            total_rows=total_rows,
            total_columns=total_columns,
            total_cells_scanned=total_cells_scanned,
            cells_modified=cells_modified,
            entities_found=entities_found,
            columns_with_pii=list(columns_with_pii),
            risk_summary=risk_summary,
            processing_time_seconds=time.time() - start_time,
            timestamp=datetime.now()
        )

    def scan_only(self, input_path: str) -> ScanReport:
        import time
        start_time = time.time()
        
        df = pd.read_csv(input_path)
        total_rows, total_columns = df.shape
        total_cells_scanned = 0
        entities_found = {}
        columns_with_pii = set()
        risk_summary = {"HIGH": 0, "MEDIUM": 0, "LOW": 0}
        
        for col in df.columns:
            if any(k in col.lower() for k in ['ssn', 'aadhaar', 'pan', 'credit', 'card', 'email', 'phone']):
                columns_with_pii.add(col)
                
        for col in df.columns:
            col_has_pii = False
            for val in df[col]:
                total_cells_scanned += 1
                if pd.isna(val) or str(val).strip() == "":
                    continue
                
                res = self.detector.detect(str(val))
                if res.entities:
                    col_has_pii = True
                    for e in res.entities:
                        entities_found[e.entity_type.value] = entities_found.get(e.entity_type.value, 0) + 1
                        risk_summary[e.entity_type.sensitivity_level] += 1
                        
            if col_has_pii:
                columns_with_pii.add(col)
                
        return ScanReport(
            input_file=input_path,
            total_rows=total_rows,
            total_columns=total_columns,
            total_cells_scanned=total_cells_scanned,
            entities_found=entities_found,
            columns_with_pii=list(columns_with_pii),
            risk_summary=risk_summary,
            processing_time_seconds=time.time() - start_time,
            timestamp=datetime.now()
        )
