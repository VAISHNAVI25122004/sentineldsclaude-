import yaml
from typing import Dict, List, Optional
from pydantic import BaseModel
from backend.detector.entity_types import PIIEntityType

class PolicyRule(BaseModel):
    action: str
    sensitivity: str
    reason: str

class PolicySettings(BaseModel):
    block_on_high_risk: bool = True
    log_all_detections: bool = True
    allow_partial_processing: bool = True

class ColumnTriggers(BaseModel):
    high_risk_columns: List[str] = []
    medium_risk_columns: List[str] = []

class Policy(BaseModel):
    name: str
    version: str
    description: str
    settings: PolicySettings
    rules: Dict[str, PolicyRule]
    column_triggers: ColumnTriggers

class ValidationResult(BaseModel):
    is_valid: bool
    errors: List[str]
    warnings: List[str]

class PolicyValidationError(Exception):
    pass

class PolicyLoader:
    def load_from_yaml(self, path: str) -> Policy:
        try:
            with open(path, 'r') as f:
                data = yaml.safe_load(f)
        except Exception as e:
            raise PolicyValidationError(f"Failed to read YAML: {e}")
            
        if "policy" not in data:
            raise PolicyValidationError("Missing root 'policy' key in YAML")
            
        return self.load_from_dict(data["policy"])

    def load_from_dict(self, config: dict) -> Policy:
        try:
            return Policy(**config)
        except Exception as e:
            raise PolicyValidationError(f"Invalid policy structure: {e}")

    def validate(self, policy: Policy) -> ValidationResult:
        errors = []
        warnings = []
        valid_actions = {"mask", "tokenize", "redact", "block", "warn", "allow"}
        
        for entity_type, rule in policy.rules.items():
            if rule.action not in valid_actions:
                errors.append(f"Invalid action '{rule.action}' for entity '{entity_type}'. Must be one of {valid_actions}")
                
        for entity in PIIEntityType:
            if entity.name not in policy.rules:
                warnings.append(f"Missing rule for entity type: {entity.name}. Will default to 'redact'.")
                
        is_valid = len(errors) == 0
        return ValidationResult(is_valid=is_valid, errors=errors, warnings=warnings)
