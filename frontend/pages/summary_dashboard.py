import streamlit as st
import requests
import pandas as pd
import os

API_URL = os.getenv("API_BASE_URL", "http://localhost:8000") + "/api/v1"

st.set_page_config(page_title="Sentinel-DS | Executive Dashboard", page_icon="📈", layout="wide")

st.title("📈 Executive Summary Dashboard")
st.markdown("---")

# Section 1 — System Health
st.subheader("🌐 System Health")
h1, h2, h3 = st.columns(3)

try:
    health_res = requests.get(f"{API_URL}/health")
    if health_res.status_code == 200:
        health = health_res.json()
        h1.success(f"**API Status:** 🟢 Online (v{health.get('version')})")
        if health.get("model_loaded"):
            h2.success("**spaCy Model:** 🟢 Loaded (en_core_web_sm)")
        else:
            h2.error("**spaCy Model:** 🔴 Not Loaded")
    else:
        h1.error("**API Status:** 🔴 Offline")
except:
    h1.error("**API Status:** 🔴 Offline")

try:
    gw_res = requests.get(f"{API_URL}/gateway/status")
    if gw_res.status_code == 200:
        gw = gw_res.json()
        status_text = "Mock Mode" if gw.get("mock_mode") else gw.get("provider").upper()
        h3.success(f"**LLM Gateway:** 🟢 {status_text}")
    else:
        h3.warning("**LLM Gateway:** 🟡 Status Unknown")
except:
    h3.warning("**LLM Gateway:** 🟡 Status Unknown")

# Section 2 — Capability Overview
st.markdown("---")
st.subheader("🛡️ Platform Capabilities")
capabilities = [
    {"Capability": "PII Detection", "Status": "✅ Active", "Details": "13 entity types, NER + Regex patterns"},
    {"Capability": "CSV Pipeline", "Status": "✅ Active", "Details": "Bulk scanning, Masking, and Redaction"},
    {"Capability": "Policy Engine", "Status": "✅ Active", "Details": "YAML-driven rules & risk evaluation"},
    {"Capability": "Audit Logging", "Status": "✅ Active", "Details": "GDPR-compliant SQLite (WAL mode)"},
    {"Capability": "LLM Gateway", "Status": "✅ Active", "Details": "Secure proxy for OpenAI & Local models"}
]
st.table(pd.DataFrame(capabilities))

# Section 3 — Live Stats
st.markdown("---")
st.subheader("📊 Cumulative Activity (Last 7 Days)")
try:
    sum_res = requests.get(f"{API_URL}/audit/summary?days=7")
    if sum_res.status_code == 200:
        summary = sum_res.json()
        s1, s2, s3, s4 = st.columns(4)
        s1.metric("Total Events", summary.get("total_events", 0))
        total_ents = sum(summary.get("total_entities_detected", {}).values())
        s2.metric("Entities Sanitized", total_ents)
        s3.metric("Avg Latency", f"{summary.get('average_processing_time_ms', 0):.1f}ms")
        s4.metric("Blocked Files", summary.get("risk_distribution", {}).get("HIGH", 0))
except:
    st.info("No live statistics available yet. Run some scans to see data!")

# Section 4 — Quick Test Panel
st.markdown("---")
st.subheader("⚡ Instant PII Check")
test_text = st.text_input("Enter text to test detection (e.g. 'Contact John at john@corp.com'):")
if test_text:
    try:
        res = requests.post(f"{API_URL}/detect", json={"text": test_text, "include_values": True})
        if res.status_code == 200:
            data = res.json()
            if data.get("entities"):
                for ent in data.get("entities"):
                    st.warning(f"Found **{ent.get('entity_type')}**: `{ent.get('value')}` (Confidence: {ent.get('confidence'):.2f})")
                st.info(f"**Overall Risk Level:** {data.get('risk_level')}")
            else:
                st.success("No PII detected in sample.")
    except Exception as e:
        st.error(f"Detection failed: {e}")

# Section 5 — Tech Stack
st.markdown("---")
st.subheader("🛠️ Technical Architecture")
stack = [
    {"Component": "API", "Technology": "FastAPI", "Purpose": "High-performance REST endpoints"},
    {"Component": "NLP", "Technology": "spaCy (Transformers)", "Purpose": "Contextual PII identification"},
    {"Component": "Frontend", "Technology": "Streamlit", "Purpose": "Interactive data visualization"},
    {"Component": "Database", "Technology": "SQLite", "Purpose": "Persistent GDPR audit trail"},
    {"Component": "DevOps", "Technology": "Docker Compose", "Purpose": "Portable full-stack deployment"}
]
st.table(pd.DataFrame(stack))
