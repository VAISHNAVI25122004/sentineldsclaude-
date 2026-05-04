from typing import List, Dict, Any

class PolicyEngine:
    def __init__(self, config: Dict[str, Any] = None):
        # Default rules
        self.rules = config or {
            "strict_gdpr": {
                "PERSON": "mask",
                "EMAIL": "encrypt",
                "PHONE": "mask",
                "SSN": "block",
                "CREDIT_CARD": "block",
                "GPE": "mask_regional"
            },
            "standard": {
                "PERSON": "mask",
                "EMAIL": "mask",
                "PHONE": "mask",
                "SSN": "mask",
                "CREDIT_CARD": "mask"
            }
        }

    def apply(self, text: str, entities: List[Dict[str, Any]], profile: str = "standard") -> str:
        ruleset = self.rules.get(profile, self.rules["standard"])
        
        # Sort entities by start position in reverse so we don't mess up offsets
        sorted_entities = sorted(entities, key=lambda x: x["start"], reverse=True)
        
        sanitized_text = text
        for ent in sorted_entities:
            action = ruleset.get(ent["label"], "keep")
            
            replacement = ent["text"]
            if action == "mask":
                replacement = f"<{ent['label']}>"
            elif action == "block":
                replacement = "[REDACTED]"
            elif action == "encrypt":
                # Simulated encryption
                replacement = f"[ENC-{id(ent['text'])}]"
            elif action == "mask_regional":
                replacement = "[LOCATION]"
            
            sanitized_text = sanitized_text[:ent["start"]] + replacement + sanitized_text[ent["end"]:]
            
        return sanitized_text
