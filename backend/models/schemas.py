from pydantic import BaseModel, Field
from typing import List
from backend.detector.entity_types import PIIEntityType

class DetectRequest(BaseModel):
    text: str = Field(..., description="Text to analyze for PII")
    include_values: bool = Field(False, description="Whether to include actual PII values in response")

class PIIEntityResponse(BaseModel):
    entity_type: PIIEntityType
    value: str
    confidence: float
    detection_source: str

class DetectResponse(BaseModel):
    entity_count: int
    risk_score: float
    risk_level: str
    entities: List[PIIEntityResponse]
