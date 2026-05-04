import time
from typing import List, Dict, Any
from pydantic import BaseModel
from backend.detector.pii_detector import PIIDetector
from backend.pipeline.transformer import PIITransformer
from backend.policy.policy_engine import PolicyEngine, DecisionContext

class SanitizedPrompt(BaseModel):
    original_prompt: str           # Never sent to LLM
    sanitized_prompt: str          # This goes to LLM
    entities_found: List[str]      # What was detected
    transformations_applied: List[str]  # What was done
    token_map: Dict[str, str]      # TOKEN → original (for restore)
    risk_score: float
    was_modified: bool             # True if any PII was found
    sanitization_time_ms: float

class PromptSanitizer:
    def __init__(self, detector: PIIDetector,
                 transformer: PIITransformer,
                 policy_engine: PolicyEngine):
        self.detector = detector
        self.transformer = transformer
        self.policy_engine = policy_engine

    def sanitize(self, prompt: str) -> SanitizedPrompt:
        start_time = time.time()
        
        # Step 1: Run PII detection on prompt
        detection_result = self.detector.detect(prompt)
        
        sanitized_text = prompt
        entities_found = []
        transformations_applied = []
        token_map = {}
        was_modified = False
        
        # Sort entities by start_pos from right to left
        sorted_entities = sorted(detection_result.entities, key=lambda x: x.start_pos, reverse=True)
        
        for ent in sorted_entities:
            was_modified = True
            entities_found.append(ent.entity_type.name)
            
            # Step 2: For each detected entity:
            # a. Ask policy engine for action
            context = DecisionContext(column_name="prompt", risk_score=ent.confidence)
            decision = self.policy_engine.decide(ent.entity_type, context)
            action = decision.action
            
            # b. Apply transformation
            method = "auto"
            if action in ["redact", "block"]:
                method = "redact"
            elif action == "tokenize":
                method = "tokenize"
            elif action in ["allow", "warn"]:
                transformations_applied.append(f"ALLOWED_{ent.entity_type.name}")
                continue
                
            transform_res = self.transformer.apply(ent.value, ent.entity_type, method=method)
            transformed_value = transform_res.transformed_value
            
            transformations_applied.append(f"{action.upper()}_{ent.entity_type.name}")
            
            if method == "tokenize":
                token_map[transformed_value] = ent.value
                
            # c. Replace entity in prompt text
            # Replace using positions to be exact
            sanitized_text = sanitized_text[:ent.start_pos] + transformed_value + sanitized_text[ent.end_pos:]

        sanitization_time_ms = (time.time() - start_time) * 1000
        
        return SanitizedPrompt(
            original_prompt=prompt,
            sanitized_prompt=sanitized_text,
            entities_found=list(set(entities_found)),
            transformations_applied=transformations_applied,
            token_map=token_map,
            risk_score=detection_result.risk_score,
            was_modified=was_modified,
            sanitization_time_ms=sanitization_time_ms
        )

    def restore(self, response: str, token_map: Dict[str, str]) -> str:
        # If tokenization was used, restore tokens in response
        restored_response = response
        for token, original in token_map.items():
            restored_response = restored_response.replace(token, original)
        return restored_response
