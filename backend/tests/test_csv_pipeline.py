import pytest
import pandas as pd
import os
from backend.pipeline.transformer import PIITransformer
from backend.detector.entity_types import PIIEntityType
from backend.detector.pii_detector import PIIDetector
from backend.pipeline.csv_processor import CSVProcessor

def test_transformer_email():
    t = PIITransformer()
    assert t.mask_email("john.doe@company.com") == "j***.***@company.com"

def test_transformer_phone():
    t = PIITransformer()
    assert t.mask_phone("+91 9876543210") == "+91 XXXXXX3210"

def test_transformer_credit_card():
    t = PIITransformer()
    assert t.mask_credit_card("4532 1234 5678 9012") == "**** **** **** 9012"

def test_transformer_aadhaar():
    t = PIITransformer()
    assert t.mask_aadhaar("1234 5678 9012") == "XXXX XXXX 9012"

def test_tokenize_consistent():
    t = PIITransformer()
    token1 = t.tokenize("9876543210", "PHONE")
    token2 = t.tokenize("9876543210", "PHONE")
    assert token1 == token2
    assert token1.startswith("TOKEN_PHONE_")

@pytest.fixture
def sample_csv(tmp_path):
    df = pd.DataFrame({
        "id": [1, 2],
        "name": ["John Doe", "Jane Doe"],
        "email": ["john@test.com", "jane@test.com"]
    })
    path = tmp_path / "test.csv"
    df.to_csv(path, index=False)
    return str(path)

def test_csv_process_creates_output(sample_csv, tmp_path):
    detector = PIIDetector()
    detector.load_model()
    processor = CSVProcessor(detector, PIITransformer())
    out_path = str(tmp_path / "out.csv")
    
    report = processor.process(sample_csv, out_path)
    assert os.path.exists(out_path)
    assert report.total_rows == 2

def test_csv_no_pii_unchanged(tmp_path):
    df = pd.DataFrame({"col1": ["hello", "world"]})
    in_path = str(tmp_path / "in.csv")
    out_path = str(tmp_path / "out.csv")
    df.to_csv(in_path, index=False)
    
    detector = PIIDetector()
    detector.load_model()
    processor = CSVProcessor(detector, PIITransformer())
    processor.process(in_path, out_path)
    
    out_df = pd.read_csv(out_path)
    assert out_df.iloc[0]["col1"] == "hello"

def test_scan_does_not_modify(sample_csv):
    detector = PIIDetector()
    detector.load_model()
    processor = CSVProcessor(detector, PIITransformer())
    
    mtime = os.path.getmtime(sample_csv)
    report = processor.scan_only(sample_csv)
    assert os.path.getmtime(sample_csv) == mtime
    assert report.total_rows == 2

def test_report_counts_correct(sample_csv, tmp_path):
    detector = PIIDetector()
    detector.load_model()
    processor = CSVProcessor(detector, PIITransformer())
    out_path = str(tmp_path / "out.csv")
    
    report = processor.process(sample_csv, out_path)
    assert report.entities_found.get(PIIEntityType.EMAIL.value, 0) == 2
    assert report.entities_found.get(PIIEntityType.NAME.value, 0) == 2

def test_empty_cells_handled(tmp_path):
    df = pd.DataFrame({"email": ["john@test.com", None, ""]})
    in_path = str(tmp_path / "in.csv")
    out_path = str(tmp_path / "out.csv")
    df.to_csv(in_path, index=False)
    
    detector = PIIDetector()
    detector.load_model()
    processor = CSVProcessor(detector, PIITransformer())
    
    report = processor.process(in_path, out_path)
    assert report.total_rows == 3
