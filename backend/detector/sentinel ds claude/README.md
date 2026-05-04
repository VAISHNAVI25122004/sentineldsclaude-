# Sentinel-DS

Sentinel-DS is a privacy enforcement system for AI pipelines. It acts as a shield to detect and mask Personally Identifiable Information (PII) before it reaches language models or training datasets.

## Setup Instructions

1. Install requirements:
   ```bash
   pip install -r requirements.txt
   ```
2. Download spaCy model:
   ```bash
   python -m spacy download en_core_web_sm
   ```
3. Run the development server:
   ```bash
   uvicorn backend.main:app --reload
   ```

## API Usage Example

```bash
curl -X POST "http://localhost:8000/api/v1/detect" \
  -H "Content-Type: application/json" \
  -d '{"text": "Call me at +91 9876543210 or email raj@example.com", "include_values": false}'
```

### Sample Output

```json
{
  "entity_count": 2,
  "risk_score": 0.4,
  "risk_level": "MEDIUM",
  "entities": [
    {
      "entity_type": "PHONE",
      "value": "[REDACTED]",
      "confidence": 0.95,
      "detection_source": "regex"
    },
    {
      "entity_type": "EMAIL",
      "value": "[REDACTED]",
      "confidence": 0.95,
      "detection_source": "regex"
    }
  ]
}
```
