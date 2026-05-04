import time
from typing import List, Any
from pydantic import BaseModel
from backend.detector.pii_detector import PIIDetector

class ResponseScanResult(BaseModel):
    response_text: str
    is_safe: bool
    leaked_entities: List[str]      # Any PII found in LLM response
    leak_risk_score: float
    scan_time_ms: float

class ResponseScanner:
    def __init__(self, detector: PIIDetector):
        self.detector = detector

    def scan(self, response: str, original_entities: List[str]) -> ResponseScanResult:
        start_time = time.time()
        
        # Step 1: Run full PII detection on response text
        detection_result = self.detector.detect(response)
        
        leaked_entities = [ent.entity_type.name for ent in detection_result.entities]
        
        # Step 2: Check if any original entity values appear in response
        # (cross-reference with original_entities values)
        # Assuming original_entities is a list of strings (values)
        for original_val in original_entities:
            if original_val and original_val.strip() and original_val in response:
                # We found a direct leak of an original value
                leaked_entities.append("ORIGINAL_VALUE_LEAK")
                
        leaked_entities = list(set(leaked_entities))
        is_safe = len(leaked_entities) == 0
        
        scan_time_ms = (time.time() - start_time) * 1000
        
        return ResponseScanResult(
            response_text=response,
            is_safe=is_safe,
            leaked_entities=leaked_entities,
            leak_risk_score=detection_result.risk_score,
            scan_time_ms=scan_time_ms
        )

    def is_safe(self, result: ResponseScanResult) -> bool:
        return result.is_safe
