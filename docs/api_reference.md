# Sentinel-DS API Reference

Base URL: `http://localhost:8000/api/v1`

## 1. Detection Endpoints

### `POST /detect`
Scan text for PII entities.
**Request:**
```json
{
  "text": "My email is test@example.com",
  "include_values": true
}
```
**Response:**
```json
{
  "entity_count": 1,
  "risk_score": 0.5,
  "risk_level": "MEDIUM",
  "entities": [
    {
      "entity_type": "EMAIL",
      "value": "test@example.com",
      "confidence": 1.0,
      "detection_source": "regex"
    }
  ]
}
```

## 2. CSV Pipeline Endpoints

### `POST /csv/scan`
Upload a CSV to get a risk report without modifying the file.
**Request:** `multipart/form-data` with `file`.

### `POST /csv/process`
Upload a CSV to mask/redact PII and receive the clean file.
**Response:** `text/csv` file stream.

## 3. Policy Endpoints

### `GET /policy`
Retrieve the active YAML configuration.

### `POST /policy/evaluate`
Evaluate the risk of a dataset based on detected entities.

## 4. LLM Gateway Endpoints

### `POST /gateway/chat`
The secure proxy for LLM interaction.
**Request:**
```json
{
  "prompt": "My SSN is 123-45-6789. What is my data risk?",
  "system_prompt": "You are a helpful assistant."
}
```

## 5. Audit Endpoints

### `GET /audit/summary`
Get high-level metrics for the last N days.

### `GET /audit/export`
Download the entire audit log as a CSV file.
