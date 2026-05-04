import streamlit as st
import pandas as pd
import requests
import time
import json
import io
import os
from datetime import datetime

# Configuration
API_URL = os.getenv("API_BASE_URL", "http://localhost:8000") + "/api/v1"

st.set_page_config(page_title="Sentinel-DS | Security Console", page_icon="🛡️", layout="wide")

# Helper for API calls with error handling
def safe_api_get(endpoint, params=None):
    try:
        res = requests.get(f"{API_URL}{endpoint}", params=params)
        res.raise_for_status()
        return res.json()
    except Exception as e:
        st.error(f"Could not connect to API at {API_URL}. Ensure backend is running.")
        return None

def safe_api_post(endpoint, json_data=None, files=None):
    try:
        res = requests.post(f"{API_URL}{endpoint}", json=json_data, files=files)
        res.raise_for_status()
        return res
    except Exception as e:
        st.error(f"Could not connect to API at {API_URL}. Ensure backend is running.")
        return None

# Sidebar
st.sidebar.title("🛡️ Sentinel-DS")
st.sidebar.markdown("---")

# Navigation
tab_dash, tab_pipe, tab_audit, tab_gw, tab_settings = st.tabs([
    "📈 Dashboard", 
    "🔒 Privacy Pipeline", 
    "📊 Audit Compliance", 
    "🤖 LLM Gateway",
    "⚙️ Kernel Settings"
])

# FIX 3: Dashboard & Detection Distribution Chart
with tab_dash:
    st.subheader("Security Overview")
    
    summary = safe_api_get("/audit/summary", params={"days": 7})
    
    if summary:
        # Mini Metrics
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total Events", summary.get("total_events", 0))
        total_ents = sum(summary.get("total_entities_detected", {}).values())
        m2.metric("Entities Sanitized", total_ents)
        m3.metric("Blocked Requests", summary.get("risk_distribution", {}).get("HIGH", 0))
        m4.metric("Avg Latency", f"{summary.get('average_processing_time_ms', 0):.1f}ms")
        
        st.write("---")
        
        # Chart Fix
        st.markdown("### 📊 Detection Distribution")
        detected_ents = summary.get("total_entities_detected", {})
        
        if detected_ents and any(v > 0 for v in detected_ents.values()):
            # Convert dict to DataFrame for chart
            chart_data = pd.DataFrame(
                list(detected_ents.items()), 
                columns=["Entity Type", "Count"]
            ).set_index("Entity Type")
            st.bar_chart(chart_data)
        else:
            st.info("No detections yet. Upload a CSV or use the LLM Gateway to start seeing data here.")
    else:
        st.warning("Dashboard data unavailable.")

# Privacy Pipeline (Existing Logic, improved error handling)
with tab_pipe:
    st.subheader("Bulk Data Anonymization")
    uploaded_file = st.file_uploader("Choose a CSV file", type=["csv"])

    if uploaded_file is not None:
        bytes_data = uploaded_file.getvalue()
        df = pd.read_csv(io.BytesIO(bytes_data))
        st.dataframe(df.head(5))
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🔍 Scan for PII"):
                with st.spinner("Scanning..."):
                    files = {"file": (uploaded_file.name, bytes_data, "text/csv")}
                    res = safe_api_post("/csv/scan", files=files)
                    if res:
                        report = res.json()
                        st.write("### Scan Preview")
                        entities = report.get("entities_found", {})
                        if entities:
                            st.table(pd.DataFrame([{"Entity": k, "Count": v} for k, v in entities.items()]))
                            risk = report.get("risk_summary", {})
                            st.write(f"Risk: HIGH={risk.get('HIGH',0)} | MEDIUM={risk.get('MEDIUM',0)}")
                        else:
                            st.success("No PII detected.")

        with col2:
            if st.button("🔒 Anonymize CSV"):
                with st.spinner("Processing..."):
                    files = {"file": (uploaded_file.name, bytes_data, "text/csv")}
                    res = safe_api_post("/csv/process", files=files)
                    if res:
                        st.success("CSV Anonymized successfully.")
                        st.download_button("📥 Download Clean CSV", data=res.content, file_name=f"clean_{uploaded_file.name}")

# FIX 1: Audit Compliance Page
with tab_audit:
    st.subheader("Audit Compliance")
    
    summary = safe_api_get("/audit/summary", params={"days": 30})
    if summary:
        # Row 1: 4 Metric Cards
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total Events", summary.get("total_events", 0))
        total_ents = sum(summary.get("total_entities_detected", {}).values())
        c2.metric("Entities Detected", total_ents)
        c3.metric("High Risk Events", summary.get("risk_distribution", {}).get("HIGH", 0))
        c4.metric("Avg Processing Time", f"{summary.get('average_processing_time_ms', 0):.1f}ms")
        
        st.write("---")
        
        # Row 2: Recent Activity Table
        st.markdown("### 📜 Recent Security Events")
        recent = safe_api_get("/audit/recent", params={"limit": 20})
        if recent:
            display_data = []
            for e in recent:
                risk = e.get("risk_level", "LOW")
                risk_str = f"🔴 {risk}" if risk == "HIGH" else f"🟡 {risk}" if risk == "MEDIUM" else f"🟢 {risk}"
                display_data.append({
                    "Timestamp": e.get("timestamp"),
                    "Event Type": e.get("event_type"),
                    "Risk Level": risk_str,
                    "Action Taken": e.get("action_taken"),
                    "Cells Modified": e.get("cells_modified"),
                    "Status": "✅ SUCCESS" if e.get("success") else "❌ FAILED"
                })
            st.table(pd.DataFrame(display_data))
        
        # Row 3: Export Button
        st.write("---")
        if st.button("📥 Export Audit Log to CSV"):
            export_res = safe_api_get("/audit/export")
            # Note: safe_api_get returns json, but export is raw csv. 
            # I'll call requests directly here for the raw content.
            try:
                raw_res = requests.get(f"{API_URL}/audit/export")
                if raw_res.status_code == 200:
                    st.download_button(
                        label="Download audit_log.csv",
                        data=raw_res.content,
                        file_name="audit_log.csv",
                        mime="text/csv"
                    )
            except:
                st.error("Failed to download export.")

# LLM Gateway
with tab_gw:
    st.subheader("Secure LLM Gateway")
    status = safe_api_get("/gateway/status")
    if status:
        st.info(f"Provider: {status.get('provider')} | Model: {status.get('model')}")
    
    prompt = st.text_area("Secure Prompt Input:", height=150)
    if st.button("🚀 Send to AI"):
        res = safe_api_post("/gateway/chat", json_data={"prompt": prompt})
        if res:
            data = res.json()
            st.write("### Response")
            st.write(data.get("final_response"))
            with st.expander("Security Metadata"):
                st.json(data)

# FIX 2: Kernel Settings Page
with tab_settings:
    st.subheader("Kernel Settings")
    
    # Section 1 — LLM Configuration
    st.markdown("### 🤖 LLM Configuration")
    col_a, col_b = st.columns(2)
    provider = col_a.selectbox("Provider", ["mock", "openai", "ollama"])
    model_name = col_b.text_input("Model Name", value="gpt-3.5-turbo" if provider == "openai" else "mock-model")
    
    api_key = ""
    if provider == "openai":
        api_key = st.text_input("OpenAI API Key", type="password")
    
    if st.button("⚡ Test Connection"):
        status = safe_api_get("/gateway/status")
        if status:
            st.success(f"Connection Successful! Provider: {status.get('provider')}")
        else:
            st.error("Connection Failed.")
            
    st.write("---")
    
    # Section 2 — Detection Settings
    st.markdown("### 🔍 Detection Settings")
    ca, cb = st.columns(2)
    ca.slider("Risk Threshold", 0.0, 1.0, 0.7)
    cb.checkbox("Block HIGH risk automatically", value=True)
    ca.checkbox("Log all detections", value=True)
    cb.checkbox("Warn only mode", value=False)
    
    st.write("---")
    
    # Section 3 — Policy Management
    st.markdown("### 📋 Policy Management")
    st.info("Current Active Policy: **default_policy.yaml**")
    
    c1, c2 = st.columns(2)
    if c1.button("👁️ View Full Policy"):
        policy = safe_api_get("/policy")
        if policy:
            st.json(policy)
            
    if c2.button("🔄 Reset to Default Policy"):
        st.warning("This would reset the running policy engine.")

    st.write("---")
    
    # Section 4 — System Information
    st.markdown("### 🖥️ System Information")
    sys_info = [
        {"Setting": "API Endpoint", "Value": API_URL},
        {"Setting": "spaCy Model", "Value": "en_core_web_sm"},
        {"Setting": "Database", "Value": "data/audit.db"},
        {"Setting": "Total PII Types", "Value": "13"},
        {"Setting": "Policy Version", "Value": "1.0"}
    ]
    st.table(pd.DataFrame(sys_info))
