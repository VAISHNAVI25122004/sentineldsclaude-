import time
import spacy
import pandas as pd
from typing import List, Dict, Any, Optional
from pydantic import BaseModel

from .entity_types import PIIEntityType
from .patterns import REGEX_PATTERNS

VAGUE_DATE_WORDS = {
    "today", "yesterday", "tomorrow", "monday", "tuesday",
    "wednesday", "thursday", "friday", "saturday", "sunday",
    "january", "february", "march", "april", "may", "june",
    "july", "august", "september", "october", "november", "december",
    "morning", "evening", "night", "week", "month", "year",
    "now", "recently", "soon", "later", "ago"
}

class PIIEntity(BaseModel):
    entity_type: PIIEntityType
    value: str
    start_pos: int
    end_pos: int
    confidence: float
    detection_source: str

class DetectionResult(BaseModel):
    entities: List[PIIEntity]
    risk_score: float
    risk_level: str
    detection_method: str
    processing_time_ms: float

class DataFrameDetectionResult(BaseModel):
    cell_results: Dict[str, Dict[int, DetectionResult]]
    column_results: Dict[str, DetectionResult]

class PIIDetector:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(PIIDetector, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
            
        self.nlp = None
        self.patterns = REGEX_PATTERNS
        self._initialized = True

    def load_model(self):
        if self.nlp is None:
            self.nlp = spacy.load("en_core_web_sm")

    def detect(self, text: str) -> DetectionResult:
        start_time = time.time()
        
        if self.nlp is None:
            self.load_model()
            
        entities = []
        
        # 1. Regex Detection
        for entity_type, pattern in self.patterns.items():
            for match in pattern.finditer(text):
                entities.append(PIIEntity(
                    entity_type=entity_type,
                    value=match.group(),
                    start_pos=match.start(),
                    end_pos=match.end(),
                    confidence=0.95,
                    detection_source="regex"
                ))
                
        # 2. NER Detection
        doc = self.nlp(text)
        ner_mapping = {
            "PERSON": PIIEntityType.NAME,
            "GPE": PIIEntityType.ADDRESS,
            "LOC": PIIEntityType.ADDRESS,
            "FAC": PIIEntityType.ADDRESS,
            "ORG": PIIEntityType.UNKNOWN,
            "DATE": PIIEntityType.DATE_OF_BIRTH,
        }
        
        for ent in doc.ents:
            # When processing spaCy DATE entities, skip vague words
            if ent.label_ == "DATE":
                if ent.text.lower().strip() in VAGUE_DATE_WORDS:
                    continue  # Skip this entity — not real PII
                if len(ent.text.strip()) < 6:  # Too short to be a real date
                    continue

            mapped_type = ner_mapping.get(ent.label_)
            if mapped_type:
                entities.append(PIIEntity(
                    entity_type=mapped_type,
                    value=ent.text,
                    start_pos=ent.start_char,
                    end_pos=ent.end_char,
                    confidence=0.80,
                    detection_source="spacy"
                ))
                
        # 3. Merge results and remove duplicates
        merged_entities = self._merge_entities(entities)
        
        # 4. Calculate Risk
        risk_score = self._calculate_risk_score(merged_entities)
        if risk_score < 0.15:
            risk_level = "LOW"
        elif risk_score < 0.7:
            risk_level = "MEDIUM"
        else:
            risk_level = "HIGH"
            
        # 5. Detection method
        sources = {e.detection_source for e in merged_entities}
        if "both" in sources or ("regex" in sources and "spacy" in sources):
            method = "HYBRID"
        elif "regex" in sources:
            method = "REGEX"
        elif "spacy" in sources:
            method = "NER"
        else:
            method = "HYBRID" # Default for empty
            
        processing_time_ms = (time.time() - start_time) * 1000
        
        return DetectionResult(
            entities=merged_entities,
            risk_score=risk_score,
            risk_level=risk_level,
            detection_method=method,
            processing_time_ms=processing_time_ms
        )

    def _merge_entities(self, entities: List[PIIEntity]) -> List[PIIEntity]:
        merged = []
        entities.sort(key=lambda x: (x.start_pos, -x.end_pos))
        
        for entity in entities:
            overlap = False
            for existing in merged:
                if max(entity.start_pos, existing.start_pos) < min(entity.end_pos, existing.end_pos):
                    overlap = True
                    if existing.detection_source != entity.detection_source:
                        existing.detection_source = "both"
                    existing.confidence = max(existing.confidence, entity.confidence)
                    
                    if entity.detection_source == "regex" and existing.detection_source == "spacy":
                        existing.entity_type = entity.entity_type
                    elif existing.entity_type == PIIEntityType.UNKNOWN:
                        existing.entity_type = entity.entity_type
                        
                    if len(entity.value) > len(existing.value):
                        existing.value = entity.value
                        existing.start_pos = entity.start_pos
                        existing.end_pos = entity.end_pos
                    break
            if not overlap:
                merged.append(entity)
                
        return [e for e in merged if e.entity_type != PIIEntityType.UNKNOWN]

    def detect_in_dataframe(self, df: pd.DataFrame) -> DataFrameDetectionResult:
        cell_results = {}
        column_results = {}
        
        for col in df.columns:
            cell_results[col] = {}
            col_entities = []
            
            for idx, val in df[col].items():
                if isinstance(val, str):
                    res = self.detect(val)
                    cell_results[col][idx] = res
                    col_entities.extend(res.entities)
                    
            types = list({e.entity_type for e in col_entities})
            risk_score = self._calculate_risk_score([PIIEntity(entity_type=t, value="", start_pos=0, end_pos=0, confidence=1.0, detection_source="aggregate") for t in types])
            
            if risk_score < 0.15:
                risk_level = "LOW"
            elif risk_score < 0.7:
                risk_level = "MEDIUM"
            else:
                risk_level = "HIGH"
                
            column_results[col] = DetectionResult(
                entities=[],
                risk_score=risk_score,
                risk_level=risk_level,
                detection_method="AGGREGATE",
                processing_time_ms=0.0
            )
            
        return DataFrameDetectionResult(cell_results=cell_results, column_results=column_results)
        
    def _calculate_risk_score(self, entities: List[PIIEntity]) -> float:
        unique_types = {e.entity_type for e in entities}
        score = 0.0
        
        for entity_type in unique_types:
            level = entity_type.sensitivity_level
            if level == "HIGH":
                score += 0.4
            elif level == "MEDIUM":
                score += 0.2
            elif level == "LOW":
                score += 0.1
                
        return min(score, 1.0)
