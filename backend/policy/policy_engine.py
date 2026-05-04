from typing import List, Optional, Any
from pydantic import BaseModel
from backend.detector.entity_types import PIIEntityType
from backend.policy.policy_loader import Policy

class DecisionContext(BaseModel):
    column_name: str
    risk_score: float
    dataset_context: Optional[dict] = None

class PolicyDecision(BaseModel):
    entity_type: str
    action: str
    reason: str
    override_applied: bool

class DatasetRiskEvaluation(BaseModel):
    overall_risk_score: float
    should_block: bool
    block_reason: Optional[str]
    high_risk_columns: List[str]
    recommendations: List[str]

class PolicyEngine:
    def __init__(self, policy: Policy):
        self.policy = policy
        
    def get_action(self, entity_type: PIIEntityType) -> str:
        rule = self.policy.rules.get(entity_type.name)
        if rule:
            return rule.action
        return "redact" # Default fail-safe
        
    def _apply_column_trigger_override(self, column_name: str, action: str) -> str:
        col_lower = column_name.lower()
        
        # High risk column trigger -> upgrade to redact
        if any(trigger in col_lower for trigger in self.policy.column_triggers.high_risk_columns):
            return "redact"
            
        # Medium risk column trigger -> upgrade mask to tokenize
        if any(trigger in col_lower for trigger in self.policy.column_triggers.medium_risk_columns):
            if action == "mask":
                return "tokenize"
                
        return action

    def decide(self, entity_type: PIIEntityType, context: DecisionContext) -> PolicyDecision:
        base_action = self.get_action(entity_type)
        rule = self.policy.rules.get(entity_type.name)
        reason = rule.reason if rule else "Default security measure (fail-safe)"
        
        # Apply overrides
        override_action = self._apply_column_trigger_override(context.column_name, base_action)
        override_applied = override_action != base_action
        
        return PolicyDecision(
            entity_type=entity_type.name,
            action=override_action,
            reason=f"Column-based security override applied. {reason}" if override_applied else reason,
            override_applied=override_applied
        )

    def decide_for_column(self, column_name: str, entities: list) -> List[PolicyDecision]:
        decisions = []
        for ent in entities:
            # ent is expected to be a PIIEntity or similar object with entity_type
            etype = getattr(ent, 'entity_type', PIIEntityType.UNKNOWN)
            context = DecisionContext(column_name=column_name, risk_score=0.0)
            decisions.append(self.decide(etype, context))
        return decisions

    def evaluate_dataset_risk(self, scan_report: Any) -> DatasetRiskEvaluation:
        # scan_report is a ScanReport object
        high_risk_cols = []
        # Access attributes safely from the Pydantic model
        columns_with_pii = getattr(scan_report, 'columns_with_pii', [])
        risk_summary = getattr(scan_report, 'risk_summary', {})
        
        for col in columns_with_pii:
            col_lower = col.lower()
            if any(trigger in col_lower for trigger in self.policy.column_triggers.high_risk_columns):
                high_risk_cols.append(col)
                
        # Calculate overall dataset risk score
        overall_risk_score = 0.0
        if risk_summary.get("HIGH", 0) > 0:
            overall_risk_score = 0.95
        elif risk_summary.get("MEDIUM", 0) > 0:
            overall_risk_score = 0.5
        elif risk_summary.get("LOW", 0) > 0:
            overall_risk_score = 0.2
            
        should_block = False
        block_reason = None
        if self.policy.settings.block_on_high_risk and overall_risk_score > 0.9:
            should_block = True
            block_reason = "Dataset contains High-Risk PII (SSN, Aadhaar, etc.) and policy is set to block high-risk transfers."
            
        recommendations = []
        if should_block:
            recommendations.append("Processing blocked: please remove sensitive identity columns before retry.")
        elif high_risk_cols:
            recommendations.append("Warning: High-risk columns detected. Applying full redaction.")
        else:
            recommendations.append("Dataset risk is within acceptable limits for automated processing.")
            
        return DatasetRiskEvaluation(
            overall_risk_score=overall_risk_score,
            should_block=should_block,
            block_reason=block_reason,
            high_risk_columns=high_risk_cols,
            recommendations=recommendations
        )
