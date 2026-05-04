# Sentinel-DS Architecture Documentation

## 1. System Overview
Sentinel-DS is designed as a stateless security layer (except for audit logs) that intercepts data flow to identify and mitigate privacy risks. It solves the problem of "Shadow AI" where employees might inadvertently send sensitive company or customer data to public LLMs.

## 2. Component Breakdown

### **PII Detection Engine (`backend/detector/`)**
The "Eyes" of the system. Uses a hybrid approach:
- **spaCy NLP**: Identifies PERSON, ORG, GPE, and DATE using transformer models.
- **Regex Orchestrator**: High-performance patterns for SSN, Email, Credit Cards, and PAN Cards.
- **Risk Scorer**: Assigns weighted scores based on entity density and sensitivity.

### **Policy Engine (`backend/policy/`)**
The "Brain". Evaluates "What should we do?"
- Loads a YAML configuration that maps `EntityType -> Action`.
- Supports `column_triggers` to apply context-aware overrides (e.g., if a column is named "Password", redact it even if NLP fails).

### **Secure Gateway (`backend/gateway/`)**
The "Proxy". Sits between the user and the LLM.
- **Sanitizer**: Replaces PII with non-sensitive tokens (e.g., `[USER_01]`).
- **Response Scanner**: Ensures the LLM response hasn't "hallucinated" or leaked any PII from its training data.

### **Audit Storage (`backend/audit/`)**
The "Memory".
- Uses SQLite with WAL mode for fast, concurrent writes.
- Strictly logs metadata only (Event Type, Risk Level, Timestamp). **Raw PII values never touch the disk.**

## 3. Data Flow

### **CSV Processing Flow**
1. User uploads CSV.
2. `CSVProcessor` reads the file stream.
3. Every cell is scanned by `PIIDetector`.
4. `PolicyEngine` decides the action based on the column name and entity type.
5. `PIITransformer` applies the masking/redaction.
6. A "Clean" CSV is generated and streamed back to the user.
7. Audit log is created.

### **LLM Gateway Flow**
1. User sends Prompt.
2. `PromptSanitizer` detects PII and replaces it with unique tokens.
3. Sanitized prompt is sent to `LLMClient`.
4. LLM returns a response.
5. `ResponseScanner` verifies the output is clean.
6. The safe response is delivered to the User.

## 4. Security & Compliance
- **GDPR**: Maintains a clear audit trail for data processing activities.
- **Zero-Trust**: Does not trust the LLM with raw data; all masking happens locally.
- **Anonymization**: Supports K-Anonymity patterns via tokenization.

## 5. Scaling Beyond MVP
- **Redis**: For job queuing if processing multi-gigabyte CSVs.
- **PostgreSQL**: Replace SQLite for high-concurrency enterprise environments.
- **GPU Acceleration**: For faster spaCy NER processing.
