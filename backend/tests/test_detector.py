import pytest
from backend.detector.pii_detector import PIIDetector
from backend.detector.entity_types import PIIEntityType

@pytest.fixture(scope="module")
def detector():
    d = PIIDetector()
    d.load_model()
    return d

def test_detect_email_and_phone(detector):
    text = "My email is john.doe@company.com and phone is +91 9876543210"
    result = detector.detect(text)
    
    types = {e.entity_type for e in result.entities}
    assert PIIEntityType.EMAIL in types
    assert PIIEntityType.PHONE in types
    assert result.risk_score >= 0.4
    
def test_detect_support_email(detector):
    text = "Please contact support@gmail.com for assistance"
    result = detector.detect(text)
    
    types = {e.entity_type for e in result.entities}
    assert PIIEntityType.EMAIL in types
    assert result.risk_score == 0.2

def test_detect_ssn_and_cc(detector):
    text = "SSN: 123-45-6789 and credit card 4532 1234 5678 9012"
    result = detector.detect(text)
    
    types = {e.entity_type for e in result.entities}
    assert PIIEntityType.SSN in types
    assert PIIEntityType.CREDIT_CARD in types
    assert result.risk_score >= 0.8
    assert result.risk_level == "HIGH"

def test_detect_aadhaar(detector):
    text = "My Aadhaar number is 1234 5678 9012"
    result = detector.detect(text)
    
    types = {e.entity_type for e in result.entities}
    assert PIIEntityType.AADHAAR in types
    assert result.risk_score >= 0.4

def test_detect_pan_card(detector):
    text = "PAN card: ABCDE1234F belongs to the account holder"
    result = detector.detect(text)
    
    types = {e.entity_type for e in result.entities}
    assert PIIEntityType.PAN_CARD in types

def test_detect_date(detector):
    text = "Send the report to no-reply@internal.org by 15/08/2024"
    result = detector.detect(text)
    
    types = {e.entity_type for e in result.entities}
    assert PIIEntityType.EMAIL in types
    assert PIIEntityType.DATE_OF_BIRTH in types

def test_detect_ip_address(detector):
    text = "IP address 192.168.1.1 accessed the system at 10:30"
    result = detector.detect(text)
    
    types = {e.entity_type for e in result.entities}
    assert PIIEntityType.IP_ADDRESS in types

def test_no_pii(detector):
    text = "Hello, how are you today? The weather is nice."
    result = detector.detect(text)
    
    assert len(result.entities) == 0
    assert result.risk_score < 0.1
    assert result.risk_level == "LOW"

def test_name_only(detector):
    text = "John visited the office yesterday"
    result = detector.detect(text)
    
    types = {e.entity_type for e in result.entities}
    assert PIIEntityType.NAME in types
    assert result.risk_level == "LOW"

def test_multiple_high_risk(detector):
    text = "Account 9876543210, card 4111-1111-1111-1111, email ceo@corp.com"
    result = detector.detect(text)
    
    types = {e.entity_type for e in result.entities}
    assert len(types) >= 3
    assert result.risk_level == "HIGH"
