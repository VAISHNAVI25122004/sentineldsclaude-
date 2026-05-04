# 🛡️ Sentinel-DS
### Privacy Enforcement Layer for AI Systems

**Sentinel-DS** is a production-ready PII (Personally Identifiable Information) detection and anonymization platform. It acts as a security guard between users, datasets, and Large Language Models (LLMs), ensuring that no sensitive data is leaked during processing.

Built as a modular Python ecosystem, it provides full-stack protection through contextual NLP detection, policy-driven masking, and a secure LLM proxy.

## 🚀 Key Features

| Feature | Description |
|---------|-------------|
| **Contextual Detection** | 13+ PII types identified using spaCy NER and Optimized Regex. |
| **Privacy Pipeline** | Upload CSVs, scan for risks, and generate anonymized versions in seconds. |
| **Policy Engine** | YAML-based rules to define exact actions (Mask, Redact, Tokenize) per entity type. |
| **Secure LLM Gateway** | A proxy for OpenAI/Ollama that sanitizes prompts before they reach the AI. |
| **Audit & Compliance** | Full GDPR-compliant audit trail stored in SQLite with SHA-256 hashed identifiers. |

## 🏗️ Architecture

```text
    USER         [ STREAMLIT UI ] <-------> [ FASTAPI BACKEND ]
      |                 |                         |
      +---- Prompt ---->|----(Sanitize)---------->|----(LLM API)
      |                 |                         |        |
      +<--- Response ---|<---(Scan Output)--------|<-------+
                        |                         |
                        +----[ SQLITE AUDIT ]-----+
```

## 🛠️ Quick Start

### Option A: Docker (Recommended)
The easiest way to run the full stack (API + UI) is using Docker Compose:

```bash
# Clone the repository
git clone https://github.com/your-username/sentinel-ds.git
cd sentinel-ds

# Start the stack
docker-compose up -d

# Open your browser at:
# Dashboard: http://localhost:8501
# API Docs:  http://localhost:8000/docs
```

### Option B: Manual Setup
```bash
# 1. Setup Environment
python -m venv venv
source venv/bin/activate  # venv\Scripts\activate on Windows
pip install -r requirements.txt
python -m spacy download en_core_web_sm

# 2. Run Backend
python -m uvicorn backend.main:app --reload

# 3. Run Frontend
streamlit run frontend/app.py
```

## 🔒 Supported PII Types
*   **Identity**: Name, SSN, Aadhaar, Passport, PAN Card
*   **Contact**: Email, Phone, Address, IP Address
*   **Financial**: Credit Card, Bank Account
*   **Other**: Date of Birth, Password/Secrets

## 🧪 Testing
The system includes 50 comprehensive unit tests covering detection, transformation, policy, audit, and gateway logic.

```bash
python -m pytest backend/tests/ -v
```

## 📜 License
This project is licensed under the MIT License.
