import pytest
from backend.detector.pii_detector import PIIDetector
from backend.pipeline.transformer import PIITransformer
from backend.policy.policy_loader import PolicyLoader
from backend.policy.policy_engine import PolicyEngine
from backend.gateway.prompt_sanitizer import PromptSanitizer, SanitizedPrompt
from backend.gateway.response_scanner import ResponseScanner
from backend.gateway.llm_client import LLMClient, LLMProvider
from backend.gateway.llm_gateway import LLMGateway
from backend.audit.audit_storage import AuditStorage
from backend.audit.audit_logger import AuditLogger

@pytest.fixture
def components(tmp_path):
    detector = PIIDetector()
    detector.load_model()
    transformer = PIITransformer()
    loader = PolicyLoader()
    policy = loader.load_from_yaml("backend/policy/default_policy.yaml")
    engine = PolicyEngine(policy)
    
    sanitizer = PromptSanitizer(detector, transformer, engine)
    scanner = ResponseScanner(detector)
    client = LLMClient(LLMProvider.MOCK)
    
    db_path = str(tmp_path / "test_gateway.db")
    storage = AuditStorage(db_path)
    logger = AuditLogger(storage)
    
    gateway = LLMGateway(sanitizer, scanner, client, logger, engine)
    
    return {
        "sanitizer": sanitizer,
        "scanner": scanner,
        "gateway": gateway,
        "storage": storage
    }

# 1. test_sanitizer_removes_email
def test_sanitizer_removes_email(components):
    s = components["sanitizer"]
    prompt = "Contact me at user@example.com"
    res = s.sanitize(prompt)
    assert "user@example.com" not in res.sanitized_prompt
    assert res.was_modified == True
    assert "EMAIL" in res.entities_found

# 2. test_sanitizer_removes_phone
def test_sanitizer_removes_phone(components):
    s = components["sanitizer"]
    prompt = "Call +91 9876543210 for details"
    res = s.sanitize(prompt)
    assert "9876543210" not in res.sanitized_prompt
    assert res.was_modified == True

# 3. test_sanitizer_no_pii_unchanged
def test_sanitizer_no_pii_unchanged(components):
    s = components["sanitizer"]
    prompt = "What is machine learning?"
    res = s.sanitize(prompt)
    assert res.was_modified == False
    assert res.sanitized_prompt == prompt

# 4. test_sanitizer_token_map_populated
def test_sanitizer_token_map_populated(components):
    s = components["sanitizer"]
    # PAN Card trigger
    prompt = "My PAN is ABCDE1234F"
    res = s.sanitize(prompt)
    assert len(res.token_map) > 0

# 5. test_response_scanner_clean
def test_response_scanner_clean(components):
    scanner = components["scanner"]
    res = scanner.scan("This is a clean response.", [])
    assert res.is_safe == True
    assert len(res.leaked_entities) == 0

# 6. test_response_scanner_detects_leak
def test_response_scanner_detects_leak(components):
    scanner = components["scanner"]
    res = scanner.scan("Contact me at john@gmail.com", [])
    assert res.is_safe == False
    assert "EMAIL" in res.leaked_entities

# 7. test_gateway_mock_full_flow
def test_gateway_mock_full_flow(components):
    gateway = components["gateway"]
    prompt = "My email is ceo@corp.com, explain AI"
    res = gateway.process(prompt)
    assert res.was_prompt_modified == True
    assert "ceo@corp.com" not in res.final_response
    assert res.was_blocked == False

# 8. test_gateway_blocks_high_risk
def test_gateway_blocks_high_risk(components):
    gateway = components["gateway"]
    # Force high risk by adding multiple sensitive types or a very sensitive one
    # Default policy blocks risk > 0.9. SSN usually gets high risk.
    prompt = "My SSN is 123-45-6789 and my Credit Card is 1111-2222-3333-4444"
    res = gateway.process(prompt)
    # Note: depends on detector risk scoring. Multiple HIGH risk items = block.
    assert res.was_blocked == True
    assert "BLOCKED" in res.final_response

# 9. test_gateway_scan_only
def test_gateway_scan_only(components):
    # This is normally an endpoint test, but we test the sanitizer here
    # which is what scan-only uses.
    s = components["sanitizer"]
    res = s.sanitize("Test prompt")
    assert isinstance(res, SanitizedPrompt)

# 10. test_gateway_audit_logged
def test_gateway_audit_logged(components):
    gateway = components["gateway"]
    storage = components["storage"]
    
    prompt = "My email is test@test.com"
    gateway.process(prompt)
    
    recent = storage.get_recent(10)
    # Should have PROMPT_SCAN (and potentially SYSTEM_START from fixture init if we used main)
    # Our fixture doesn't log system start, but process logs prompt scan.
    event_types = [e.event_type.value for e in recent]
    assert "PROMPT_SCAN" in event_types
    
    # Assert no raw PII in audit entry
    for entry in recent:
        if entry.event_type.value == "PROMPT_SCAN":
            assert "test@test.com" not in entry.input_identifier
