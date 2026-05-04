import { useState, useRef } from 'react'
import './index.css'

function App() {
  const [query, setQuery] = useState('')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [activeTab, setActiveTab] = useState('text')
  const [dragActive, setDragActive] = useState(false)
  
  // NEW STATE: For the sidebar navigation
  const [activeView, setActiveView] = useState('dashboard')

  const [lineageHistory, setLineageHistory] = useState([
      {
        "trace_id": "trc_110a2b",
        "timestamp": "2026-04-14T10:15:22Z",
        "source": "Slack Integration (#support)",
        "transformations": [
          { "step": "Ingestion Workflow", "status": "Securely pulled payload from gateway" },
          { "step": "PII Auditing Agent", "status": "Detected entities: EMAIL, CREDIT_CARD" },
          { "step": "Policy Compliance Enforcement", "status": "Applied Hash to EMAIL, Redacted CREDIT_CARD completely" }
        ],
        "destination": "gemini-pro (LLM Endpoint)"
      },
      {
        "trace_id": "trc_889c4d",
        "timestamp": "2026-04-14T10:18:45Z",
        "source": "Internal CRM API (batch_export)",
        "transformations": [
          { "step": "Ingestion Workflow", "status": "Securely pulled batched payload" },
          { "step": "PII Auditing Agent", "status": "Detected entities: PERSON, PHONE" },
          { "step": "Synthetic Data Generator", "status": "Replaced real identifiers with highly-realistic fake context" }
        ],
        "destination": "BigQuery Data Warehouse (Sanitized View)"
      }
  ]);

  const fileInputRef = useRef(null)

  const handleTestQuery = async () => {
    if (!query) return;
    setLoading(true);
    setResult(null);
    try {
      const response = await fetch('http://localhost:8001/api/v1/llm-query', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query })
      });
      
      const data = await response.json();
      
      if (!response.ok) {
        throw new Error(data.detail?.[0]?.msg || data.detail || `HTTP Error ${response.status}`);
      }
      
      setResult(data);
      
      const newTrace = {
        trace_id: data.lineage_id || `trc_${Date.now().toString(16)}`,
        timestamp: new Date().toISOString(),
        source: "Agentic Prompt Inspector",
        transformations: [
          { step: "Ingestion Workflow", status: "Securely received manual prompt query" },
          { step: "PII Auditing Agent", status: `Processed payload with computed risk score: ${data.risk_score.toFixed(2)}` },
          { step: "Policy Compliance Enforcement", status: "Dynamic redaction schemas instantly applied via ML NER model" }
        ],
        destination: "gemini-pro (Simulated LLM Gateway)"
      };
      setLineageHistory(prev => [newTrace, ...prev]);
      
    } catch (err) {
      console.error(err);
      setResult({ error: err.message === 'Failed to fetch' ? "Failed to connect to Sentinel-DS backend. Is it running?" : err.message });
    }
    setLoading(false);
  }

  const handleJsonSubmit = async () => {
    if (!query) return;
    setLoading(true);
    setResult(null);
    try {
      let parsedJson;
      try {
        parsedJson = JSON.parse(query);
      } catch (e) {
        throw new Error("Invalid JSON syntax.");
      }
      
      const response = await fetch('http://localhost:8001/api/v1/sanitize-json', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(parsedJson)
      });
      
      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail?.[0]?.msg || data.detail || `HTTP Error ${response.status}`);
      }
      setResult(data);
      
      const newTrace = {
        trace_id: data.lineage_id || `trc_${Date.now().toString(16)}`,
        timestamp: new Date().toISOString(),
        source: "Raw JSON Payload Intake",
        transformations: [
          { step: "Recursive Node Traversal", status: "Successfully mapped & decompiled nested JSON structure" },
          { step: "PII Auditing Agent", status: `Processed extracted text segments with risk score: ${data.risk_score.toFixed(2)}` },
          { step: "Policy Compliance Enforcement", status: "Inline ML redactions successfully preserved JSON structural integrity" }
        ],
        destination: "gemini-pro (Simulated Data Lake)"
      };
      setLineageHistory(prev => [newTrace, ...prev]);
      
    } catch (err) {
      console.error(err);
      setResult({ error: err.message === 'Failed to fetch' ? "Failed to connect to Sentinel-DS backend. Is it running?" : err.message });
    }
    setLoading(false);
  }

  const handleFileUpload = async (file) => {
    if (!file) return;
    if (!file.name.endsWith('.csv')) {
      setResult({ error: "Only .csv files are supported for bulk processing." });
      return;
    }

    setLoading(true);
    setResult(null);
    try {
      const formData = new FormData();
      formData.append("file", file);

      const response = await fetch('http://localhost:8001/api/v1/sanitize-file', {
        method: 'POST',
        body: formData
      });

      if (!response.ok) {
        const errData = await response.json().catch(() => ({}));
        throw new Error(errData.detail || `HTTP Error ${response.status}`);
      }

      // Download the cleansed file automatically
      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `sanitized_${file.name}`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      // Access lineage id from header if available, otherwise generate fallback
      const lineageId = response.headers.get("X-Lineage-Id") || `trc_${Date.now().toString(16)}`;

      const newTrace = {
        trace_id: lineageId,
        timestamp: new Date().toISOString(),
        source: `Batch CSV Processor (${file.name})`,
        transformations: [
          { step: "Ingestion Workflow", status: "Securely parsed multiline CSV structures" },
          { step: "PII Auditing Agent", status: "Processed parallel entity extraction over textual columns" },
          { step: "Policy Compliance Enforcement", status: "Applied bulk ML redactions natively" }
        ],
        destination: "Downloaded locally (Sanitized View)"
      };
      setLineageHistory(prev => [newTrace, ...prev]);
      
      setResult({ success: "File sanitized and downloaded successfully! All PII has been safely masked." });
    } catch (err) {
      console.error(err);
      setResult({ error: err.message === 'Failed to fetch' ? "Failed to connect to backend. Is it running?" : err.message });
    }
    setLoading(false);
  }

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFileUpload(e.dataTransfer.files[0]);
    }
  };

  // Renderer for the main Dashboard View
  const renderDashboard = () => (
    <>
      <div className="header">
          <h1>Privacy Control Center</h1>
          <p>Enterprise-Grade PII Auditing & LangGraph Orchestration</p>
      </div>

      <div className="metrics-grid">
        <div className="metric-card">
          <h3>Queries Audited Today</h3>
          <p className="metric-value">1,204</p>
        </div>
        <div className="metric-card">
          <h3>PII Entities Masked</h3>
          <p className="metric-value" style={{color: 'url(#successGradient)', WebkitTextFillColor: 'transparent', WebkitBackgroundClip: 'text', backgroundImage: 'linear-gradient(45deg, #10b981, #3b82f6)'}}>482</p>
        </div>
        <div className="metric-card">
          <h3>Active Policies</h3>
          <p className="metric-value">12</p>
        </div>
      </div>

      <div className="query-tester">
        <h2>Live NLP Integration Test</h2>
        <p style={{color: 'var(--text-muted)'}}>Run raw textual inputs directly through the SpaCy ML Engine or batch process heavy CSVs securely.</p>
        
        <div className="tabs-container">
            <button 
              className={`tab-button ${activeTab === 'text' ? 'active' : ''}`}
              onClick={() => { setActiveTab('text'); setResult(null); }} 
            >
              Agentic Prompt Inspector
            </button>
            <button 
              className={`tab-button ${activeTab === 'file' ? 'active' : ''}`}
              onClick={() => { setActiveTab('file'); setResult(null); setQuery(''); }} 
            >
              Batch CSV Processor
            </button>
            <button 
              className={`tab-button ${activeTab === 'json' ? 'active' : ''}`}
              onClick={() => { setActiveTab('json'); setResult(null); setQuery(''); }} 
            >
              Raw JSON Payload
            </button>
        </div>

        {activeTab === 'text' && (
          <div className="input-group">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{color: 'var(--text-muted)', marginLeft: '0.5rem'}}><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path></svg>
            <input 
              type="text" 
              placeholder="Pass prompts to test the firewall (e.g. Call John at 555-0198)..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => { if (e.key === 'Enter') handleTestQuery(); }}
            />
            <button className="action-btn" onClick={handleTestQuery} disabled={loading}>
              {loading ? 'Auditing...' : 'Run Audit'}
            </button>
          </div>
        )}

        {activeTab === 'json' && (
          <div className="input-group" style={{flexDirection: 'column', alignItems: 'stretch', gap: '1rem'}}>
            <textarea 
              rows="8"
              placeholder='{"user": "Alice", "email": "alice@enterprise.com"}'
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              style={{width: '100%', padding: '1rem', borderRadius: '8px', border: '1px solid var(--border)', background: 'rgba(255,255,255,0.02)', color: 'var(--text-main)', fontFamily: 'monospace', resize: 'vertical'}}
            />
            <button className="action-btn" onClick={handleJsonSubmit} disabled={loading} style={{alignSelf: 'flex-start'}}>
              {loading ? 'Processing JSON...' : 'Sanitize JSON'}
            </button>
          </div>
        )}

        {activeTab === 'file' && (
          <div 
            className={`drop-zone ${dragActive ? 'active' : ''}`}
            onDragEnter={handleDrag}
            onDragLeave={handleDrag}
            onDragOver={handleDrag}
            onDrop={handleDrop}
            onClick={() => fileInputRef.current.click()}
          >
            <input 
              ref={fileInputRef} 
              type="file" 
              accept=".csv" 
              style={{display: 'none'}} 
              onChange={(e) => handleFileUpload(e.target.files[0])} 
            />
            <svg width="48" height="48" fill="none" stroke="var(--accent)" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" style={{marginBottom: '0.5rem'}}><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path><polyline points="17 8 12 3 7 8"></polyline><line x1="12" y1="3" x2="12" y2="15"></line></svg>
            <p>Drag and drop a <strong>.csv</strong> file here, or <strong>click to browse</strong></p>
            {loading && <p style={{color: 'var(--accent)', marginTop: '0.5rem', fontWeight: 500}}>Sanitizing records securely in bulk via ML Pipeline...</p>}
          </div>
        )}

        {result && result.sanitized_query && (activeTab === 'text' || activeTab === 'json') && (
          <div className={`result-box ${result.error ? 'error' : 'success'}`}>
            <h4>Sanitized Payload (Sent to LLM)</h4>
            <p className="sanitized-output">{result.sanitized_query}</p>
            
            <div className="metadata-grid">
              <div className="meta-item">
                <small>Telemetry Risk Vector</small>
                <div className="value">
                  {typeof result?.risk_score === 'number' ? result.risk_score.toFixed(2) : result?.risk_score}
                </div>
              </div>
              <div className="meta-item">
                <small>Distributed Lineage Tag</small>
                <div className="value mono">{result.lineage_id}</div>
              </div>
            </div>
          </div>
        )}

        {result?.success && activeTab === 'file' && (
          <div className="result-box success">
            <h4>Extraction Complete</h4>
            <p style={{fontSize: '1.1rem', color: 'var(--text-main)', margin: '0.5rem 0 0 0'}}>{result.success}</p>
          </div>
        )}

        {result?.error && (
          <div className="result-box error">
            <h4>System Error</h4>
            <p style={{color: 'var(--danger)', margin: 0}}>{result.error}</p>
          </div>
        )}
      </div>
    </>
  )

  const renderLineage = () => {
    return (
      <div style={{ animation: 'fadeIn 0.5s ease-out' }}>
        <div className="header">
          <h1>Data Lineage Maps</h1>
          <p>Interactive tracking of data provenance and agentic privacy transformations.</p>
        </div>
        
        <div style={{ display: 'grid', gap: '2rem' }}>
          {lineageHistory.map((trace, i) => (
            <div key={i} className="result-box" style={{ background: 'var(--surface-light)', display: 'flex', flexDirection: 'column', gap: '1.5rem', padding: '1.5rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid var(--border)', paddingBottom: '1rem' }}>
                <h3 style={{ margin: 0, display: 'flex', alignItems: 'center', gap: '0.5rem', color: 'var(--accent)' }}>
                  <svg width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"></path></svg>
                  Trace ID: <span className="mono" style={{ color: 'var(--text-main)' }}>{trace.trace_id}</span>
                </h3>
                <span style={{ color: 'var(--text-muted)' }}>{new Date(trace.timestamp).toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})}</span>
              </div>
              
              <div style={{ display: 'flex', alignItems: 'flex-start', position: 'relative', marginLeft: '0.5rem' }}>
                
                {/* Visual Pathway Line */}
                <div style={{ position: 'absolute', top: '24px', bottom: '24px', left: '11px', width: '2px', background: 'var(--border)', zIndex: 0 }}></div>

                <div style={{ display: 'flex', flexDirection: 'column', gap: '2rem', width: '100%', zIndex: 1 }}>
                  
                  <div style={{ display: 'flex', gap: '1.5rem', alignItems: 'center' }}>
                    <div style={{ width: '24px', height: '24px', borderRadius: '50%', background: 'var(--accent)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                      <div style={{ width: '8px', height: '8px', borderRadius: '50%', background: 'var(--surface)' }}></div>
                    </div>
                    <div>
                      <h4 style={{ margin: '0 0 0.25rem 0', color: 'var(--text-main)' }}>Source</h4>
                      <p style={{ margin: 0, color: 'var(--text-muted)', fontSize: '0.9rem' }}>{trace.source}</p>
                    </div>
                  </div>

                  {trace.transformations.map((t, idx) => (
                    <div key={idx} style={{ display: 'flex', gap: '1.5rem', alignItems: 'center' }}>
                      <div style={{ width: '24px', height: '24px', borderRadius: '50%', background: 'var(--surface)', border: '2px solid var(--accent)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}></div>
                      <div style={{ background: 'rgba(255,255,255,0.02)', padding: '0.75rem 1rem', borderRadius: '8px', border: '1px solid var(--border)', flex: 1 }}>
                        <h4 style={{ margin: '0 0 0.25rem 0', color: 'var(--text-main)', fontSize: '0.95rem' }}>{t.step}</h4>
                        <p style={{ margin: 0, color: 'var(--text-muted)', fontSize: '0.9rem' }}>{t.status}</p>
                      </div>
                    </div>
                  ))}

                  <div style={{ display: 'flex', gap: '1.5rem', alignItems: 'center' }}>
                    <div style={{ width: '24px', height: '24px', borderRadius: '50%', background: '#10b981', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="var(--surface)" strokeWidth="3"><polyline points="20 6 9 17 4 12"></polyline></svg>
                    </div>
                    <div>
                      <h4 style={{ margin: '0 0 0.25rem 0', color: 'var(--text-main)' }}>Destination</h4>
                      <p style={{ margin: 0, color: '#10b981', fontSize: '0.9rem' }}>{trace.destination}</p>
                    </div>
                  </div>

                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    );
  }

  const renderPolicies = () => {
    const mockPolicies = [
      { id: "POL-FN-001", name: "Strict Financial Redaction", desc: "Completely drop any plaintext credit cards.", tag: "CREDIT_CARD", action: "REDACT", severity: "CRITICAL", status: "ACTIVE" },
      { id: "POL-ID-012", name: "Email Hashing", desc: "Convert all customer emails to SHA-256.", tag: "EMAIL", action: "HASH", severity: "HIGH", status: "ACTIVE" },
      { id: "POL-GEN-005", name: "Synthetic Names", desc: "Replace detected real names with context-aware fakes.", tag: "PERSON", action: "SYNTHESIZE", severity: "MEDIUM", status: "INACTIVE" }
    ];
    return (
      <div style={{ animation: 'fadeIn 0.5s ease-out' }}>
        <div className="header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end' }}>
          <div>
            <h1>Policy Rules Engine</h1>
            <p>Dynamically control how the ML Firewall enforces redaction.</p>
          </div>
          <button className="action-btn" style={{ fontSize: '0.9rem', padding: '0.5rem 1rem' }}>+ Create Policy</button>
        </div>
        <div style={{ display: 'grid', gap: '1rem' }}>
          {mockPolicies.map((pol, i) => (
             <div key={i} className="result-box" style={{ background: 'var(--surface-light)', display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '1.5rem' }}>
                <div>
                   <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', marginBottom: '0.5rem' }}>
                     <h3 style={{ margin: 0, color: 'var(--text-main)' }}>{pol.name}</h3>
                     <span style={{ fontSize: '0.7rem', padding: '0.2rem 0.5rem', borderRadius: '4px', background: pol.status === 'ACTIVE' ? 'rgba(16, 185, 129, 0.1)' : 'rgba(255,255,255,0.05)', color: pol.status === 'ACTIVE' ? 'var(--success)' : 'var(--text-muted)' }}>{pol.status}</span>
                     <span className="mono" style={{ fontSize: '0.75rem', color: 'var(--accent)' }}>{pol.id}</span>
                   </div>
                   <p style={{ margin: '0 0 1rem 0', color: 'var(--text-muted)', fontSize: '0.95rem' }}>{pol.desc}</p>
                   <div style={{ display: 'flex', gap: '0.5rem' }}>
                     <span style={{ fontSize: '0.8rem', background: 'rgba(255,255,255,0.03)', padding: '0.3rem 0.6rem', borderRadius: '4px', border: '1px solid var(--border)', color: 'var(--text-main)' }}>Condition: <strong>[{pol.tag}]</strong></span>
                     <span style={{ fontSize: '0.8rem', background: 'rgba(255,255,255,0.03)', padding: '0.3rem 0.6rem', borderRadius: '4px', border: '1px solid var(--border)', color: 'var(--text-main)' }}>Action: <strong>{pol.action}</strong></span>
                   </div>
                </div>
                <div>
                    <span style={{ fontSize: '0.8rem', fontWeight: 600, letterSpacing: '1px', color: pol.severity === 'CRITICAL' ? 'var(--danger)' : pol.severity === 'HIGH' ? '#f59e0b' : 'var(--text-muted)' }}>{pol.severity}</span>
                </div>
             </div>
          ))}
        </div>
      </div>
    );
  }

  const renderLogs = () => {
    const mockLogs = [
      { id: "evt_09912", time: "11:01:05", action: "POLICY_EVALUATION", trace: "trc_abc123", actor: "Policy-Engine", detail: "Triggered POL-ID-012. Hashed 1 email address.", status: "SUCCESS" },
      { id: "evt_09913", time: "11:02:14", action: "DATA_BLOCKED", trace: "trc_xyz789", actor: "Gateway-Firewall", detail: "Request blocked due to unhandled HIGH risk entity (SSN).", status: "DENIED" },
      { id: "evt_09914", time: "11:05:30", action: "SYSTEM_STARTUP", trace: "system", actor: "Admin (j.doe)", detail: "Sentinel-DS Backend initialized. DistilBERT model loaded.", status: "INFO" },
      { id: "evt_09915", time: "11:06:45", action: "API_REQUEST", trace: "trc_def456", actor: "LLM-Gateway", detail: "Forwarded sanitized payload to Gemini API.", status: "SUCCESS" }
    ];
    return (
      <div style={{ animation: 'fadeIn 0.5s ease-out' }}>
        <div className="header">
          <h1>Audit Logs</h1>
          <p>Immutable cryptographic ledger of all data access and system events.</p>
        </div>
        <div style={{ background: 'var(--surface-light)', borderRadius: '12px', border: '1px solid var(--border)', overflow: 'hidden' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left' }}>
            <thead>
              <tr style={{ background: 'rgba(255,255,255,0.02)', borderBottom: '1px solid var(--border)' }}>
                <th style={{ padding: '1.2rem 1rem', fontSize: '0.85rem', color: 'var(--text-muted)', letterSpacing: '1px' }}>TIMESTAMP</th>
                <th style={{ padding: '1.2rem 1rem', fontSize: '0.85rem', color: 'var(--text-muted)', letterSpacing: '1px' }}>EVENT</th>
                <th style={{ padding: '1.2rem 1rem', fontSize: '0.85rem', color: 'var(--text-muted)', letterSpacing: '1px' }}>ACTOR</th>
                <th style={{ padding: '1.2rem 1rem', fontSize: '0.85rem', color: 'var(--text-muted)', letterSpacing: '1px' }}>DETAIL</th>
                <th style={{ padding: '1.2rem 1rem', fontSize: '0.85rem', color: 'var(--text-muted)', letterSpacing: '1px' }}>STATUS</th>
              </tr>
            </thead>
            <tbody>
               {mockLogs.map((log, i) => (
                  <tr key={i} style={{ borderBottom: i < mockLogs.length - 1 ? '1px solid var(--border)' : 'none', transition: 'background 0.2s' }}>
                    <td style={{ padding: '1rem', fontSize: '0.9rem', color: 'var(--text-muted)' }}>{log.time}</td>
                    <td style={{ padding: '1rem', fontSize: '0.9rem', color: 'var(--text-main)', fontWeight: 500 }}>{log.action}</td>
                    <td style={{ padding: '1rem', fontSize: '0.9rem', color: 'var(--text-muted)' }}>{log.actor}</td>
                    <td style={{ padding: '1rem', fontSize: '0.9rem', color: 'var(--text-muted)' }}>{log.detail}</td>
                    <td style={{ padding: '1rem' }}>
                       <span style={{ fontSize: '0.75rem', padding: '0.3rem 0.6rem', borderRadius: '4px', background: log.status === 'SUCCESS' ? 'rgba(16, 185, 129, 0.1)' : log.status === 'DENIED' ? 'rgba(239, 68, 68, 0.1)' : 'rgba(255,255,255,0.05)', color: log.status === 'SUCCESS' ? 'var(--success)' : log.status === 'DENIED' ? 'var(--danger)' : 'var(--text-muted)' }}>
                         {log.status}
                       </span>
                    </td>
                  </tr>
               ))}
            </tbody>
          </table>
        </div>
      </div>
    );
  }

  const renderPlaceholder = (title, subtitle) => (
    <div className="header" style={{height: '100%', display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', textAlign: 'center'}}>
      <h1 style={{fontSize: '3rem', opacity: 0.5}}>{title}</h1>
      <p style={{marginTop: '1rem', fontSize: '1.2rem'}}>{subtitle}</p>
      <button className="action-btn" onClick={() => setActiveView('dashboard')} style={{marginTop: '2rem'}}>Return to Dashboard</button>
    </div>
  )

  return (
    <div className="dashboard-container">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon"></div>
          Sentinel-DS
        </div>
        <div className={`nav-item ${activeView === 'dashboard' ? 'active' : ''}`} onClick={() => setActiveView('dashboard')}>
          <svg width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><rect x="3" y="3" width="7" height="7"></rect><rect x="14" y="3" width="7" height="7"></rect><rect x="14" y="14" width="7" height="7"></rect><rect x="3" y="14" width="7" height="7"></rect></svg>
          Dashboard
        </div>
        <div className={`nav-item ${activeView === 'lineage' ? 'active' : ''}`} onClick={() => setActiveView('lineage')}>
          <svg width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"></path><polyline points="7.5 4.21 12 6.81 16.5 4.21"></polyline><polyline points="7.5 19.79 7.5 14.6 3 12"></polyline><polyline points="21 12 16.5 14.6 16.5 19.79"></polyline><polyline points="3.27 6.96 12 12.01 20.73 6.96"></polyline><line x1="12" y1="22.08" x2="12" y2="12"></line></svg>
          Data Lineage
        </div>
        <div className={`nav-item ${activeView === 'policies' ? 'active' : ''}`} onClick={() => setActiveView('policies')}>
          <svg width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect><path d="M7 11V7a5 5 0 0 1 10 0v4"></path></svg>
          Policy Rules
        </div>
        <div className={`nav-item ${activeView === 'logs' ? 'active' : ''}`} onClick={() => setActiveView('logs')}>
          <svg width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline><line x1="16" y1="13" x2="8" y2="13"></line><line x1="16" y1="17" x2="8" y2="17"></line><polyline points="10 9 9 9 8 9"></polyline></svg>
          Audit Logs
        </div>
        <div style={{marginTop: 'auto'}} className={`nav-item ${activeView === 'settings' ? 'active' : ''}`} onClick={() => setActiveView('settings')}>
          <svg width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="12" r="3"></circle><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"></path></svg>
          Settings
        </div>
      </aside>

      <main className="main-content">
        {activeView === 'dashboard' && renderDashboard()}
        {activeView === 'lineage' && renderLineage()}
        {activeView === 'policies' && renderPolicies()}
        {activeView === 'logs' && renderLogs()}
        {activeView === 'settings' && renderPlaceholder("System Settings", "Configure your target LLM endpoints, security keys, and fallback mechanisms here.")}
      </main>
    </div>
  )
}

export default App
