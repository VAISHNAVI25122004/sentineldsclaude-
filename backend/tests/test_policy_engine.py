import pytest
import os
from datetime import datetime
from backend.policy.policy_loader import PolicyLoader, PolicyRule
from backend.policy.policy_engine import PolicyEngine, DecisionContext
from backend.detector.entity_types import PIIEntityType
from backend.pipeline.csv_processor import ScanReport

@pytest.fixture
def policy_loader():
    return PolicyLoader()

@pytest.fixture
def default_policy(policy_loader):
    return policy_loader.load_from_yaml("backend/policy/default_policy.yaml")

@pytest.fixture
def engine(default_policy):
    return PolicyEngine(default_policy)

# 1. test_load_default_policy: verify YAML loads without error
def test_load_default_policy(policy_loader):
    policy = policy_loader.load_from_yaml("backend/policy/default_policy.yaml")
    assert policy.name == "default"
    assert policy.version == "1.0"
    assert "EMAIL" in policy.rules

# 2. test_validate_policy_valid: default policy passes validation
def test_validate_policy_valid(policy_loader, default_policy):
    result = policy_loader.validate(default_policy)
    assert result.is_valid
    assert len(result.errors) == 0

# 3. test_validate_policy_invalid: policy with bad action fails
def test_validate_policy_invalid(policy_loader, default_policy):
    default_policy.rules["EMAIL"].action = "invalid_action_xyz"
    result = policy_loader.validate(default_policy)
    assert not result.is_valid
    assert any("Invalid action" in err for err in result.errors)

# 4. test_decide_email_action: EMAIL entity returns "mask" action
def test_decide_email_action(engine):
    context = DecisionContext(column_name="some_col", risk_score=0.0)
    decision = engine.decide(PIIEntityType.EMAIL, context)
    assert decision.action == "mask"
    assert "Email addresses" in decision.reason

# 5. test_decide_ssn_action: SSN entity returns "redact" action
def test_decide_ssn_action(engine):
    context = DecisionContext(column_name="some_col", risk_score=0.0)
    decision = engine.decide(PIIEntityType.SSN, context)
    assert decision.action == "redact"
    assert "SSNs are critical" in decision.reason

# 6. test_column_trigger_password: column named "password" upgrades to redact
def test_column_trigger_password(engine):
    # Even a LOW risk entity should be redacted in a "password" column
    context = DecisionContext(column_name="user_password", risk_score=0.0)
    decision = engine.decide(PIIEntityType.NAME, context)
    assert decision.action == "redact"
    assert decision.override_applied

# 7. test_column_trigger_email: column named "email" stays as configured
def test_column_trigger_email(engine):
    # In the default policy, "email" is in medium_risk_columns.
    # The policy engine upgrades "mask" -> "tokenize" for medium risk columns.
    context = DecisionContext(column_name="customer_email", risk_score=0.0)
    decision = engine.decide(PIIEntityType.EMAIL, context)
    assert decision.action == "tokenize"
    assert decision.override_applied

# 8. test_dataset_risk_low: dataset with only names = low risk evaluation
def test_dataset_risk_low(engine):
    report = ScanReport(
        input_file="test.csv",
        total_rows=10,
        total_columns=2,
        total_cells_scanned=20,
        entities_found={"NAME": 5},
        columns_with_pii=["name"],
        risk_summary={"HIGH": 0, "MEDIUM": 0, "LOW": 5},
        processing_time_seconds=0.1,
        timestamp=datetime.now()
    )
    evaluation = engine.evaluate_dataset_risk(report)
    assert evaluation.overall_risk_score <= 0.3
    assert not evaluation.should_block

# 9. test_dataset_risk_high: dataset with SSN+CC = high risk, should_block=True
def test_dataset_risk_high(engine):
    report = ScanReport(
        input_file="test.csv",
        total_rows=10,
        total_columns=3,
        total_cells_scanned=30,
        entities_found={"SSN": 1, "CREDIT_CARD": 1},
        columns_with_pii=["ssn", "cc"],
        risk_summary={"HIGH": 2, "MEDIUM": 0, "LOW": 0},
        processing_time_seconds=0.1,
        timestamp=datetime.now()
    )
    evaluation = engine.evaluate_dataset_risk(report)
    assert evaluation.overall_risk_score > 0.9
    assert evaluation.should_block
    assert "High-Risk PII" in evaluation.block_reason

# 10. test_policy_override_warn_mode: warn-only mode never returns block action
def test_policy_override_warn_mode(engine):
    # Set the policy rule for SSN to 'warn'
    engine.policy.rules["SSN"].action = "warn"
    context = DecisionContext(column_name="generic", risk_score=0.0)
    decision = engine.decide(PIIEntityType.SSN, context)
    # The engine should return "warn", which is not a blocking action in this context
    assert decision.action == "warn"
    assert "warn" in decision.action
