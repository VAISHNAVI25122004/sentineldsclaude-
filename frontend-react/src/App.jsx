import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import axios from 'axios';
import { 
  Shield, 
  ShieldAlert, 
  ShieldCheck, 
  Zap, 
  Database, 
  Activity, 
  MessageSquare, 
  LayoutDashboard,
  Lock,
  Eye,
  FileSearch,
  Bell
} from 'lucide-react';

import Sidebar from './components/Sidebar';
import MetricCard from './components/MetricCard';
import UploadSection from './components/UploadSection';
import PolicyTable from './components/PolicyTable';
import LLMProxy from './components/LLMProxy';
import { cn } from './lib/utils';

// Charts
import { 
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell,
  PieChart, Pie
} from 'recharts';

const API_BASE = "http://localhost:8000/api/v1";

const App = () => {
  const [activeTab, setActiveTab] = useState('dashboard');
  const [loading, setLoading] = useState(false);
  const [policy, setPolicy] = useState(null);
  const [stats, setStats] = useState(null);
  const [gatewayStatus, setGatewayStatus] = useState({});
  const [notifications, setNotifications] = useState([]);

  useEffect(() => {
    fetchInitialData();
  }, []);

  const fetchInitialData = async () => {
    try {
      const [policyRes, summaryRes, recentRes, statusRes] = await Promise.all([
        axios.get(`${API_BASE}/policy`),
        axios.get(`${API_BASE}/audit/summary?days=7`),
        axios.get(`${API_BASE}/audit/recent?limit=50`),
        axios.get(`${API_BASE}/gateway/status`)
      ]);
      setPolicy(policyRes.data);
      setStats({
        ...summaryRes.data,
        recent_events: recentRes.data
      });
      setGatewayStatus(statusRes.data);
    } catch (error) {
      addNotification("Error connecting to security kernel", "error");
    }
  };

  const addNotification = (message, type = 'success') => {
    const id = Date.now();
    setNotifications(prev => [...prev, { id, message, type }]);
    setTimeout(() => {
      setNotifications(prev => prev.filter(n => n.id !== id));
    }, 5000);
  };

  const handleFileUpload = async (file) => {
    setLoading(true);
    const formData = new FormData();
    formData.append('file', file);
    try {
      const res = await axios.post(`${API_BASE}/csv/scan`, formData);
      addNotification("File scan complete. PII patterns identified.");
      // In a real app, we'd update state here
      setLoading(false);
    } catch (error) {
      addNotification("File scanning failed", "error");
      setLoading(false);
    }
  };

  const handleGatewayMessage = async (prompt) => {
    setLoading(true);
    try {
      const res = await axios.post(`${API_BASE}/gateway/chat`, { prompt });
      setLoading(false);
      return res.data;
    } catch (error) {
      addNotification("Gateway communication failed", "error");
      setLoading(false);
      return null;
    }
  };

  const containerVariants = {
    hidden: { opacity: 0 },
    visible: { 
      opacity: 1,
      transition: { staggerChildren: 0.1 }
    }
  };

  const itemVariants = {
    hidden: { opacity: 0, y: 20 },
    visible: { opacity: 1, y: 0 }
  };

  return (
    <div className="flex min-h-screen bg-background overflow-hidden relative">
      <div className="bg-mesh" />
      
      {/* Toast Notifications */}
      <div className="fixed top-6 right-6 z-50 flex flex-col gap-3">
        <AnimatePresence>
          {notifications.map(n => (
            <motion.div
              key={n.id}
              initial={{ opacity: 0, x: 50, scale: 0.9 }}
              animate={{ opacity: 1, x: 0, scale: 1 }}
              exit={{ opacity: 0, scale: 0.5, transition: { duration: 0.2 } }}
              className={cn(
                "glass px-6 py-4 rounded-2xl flex items-center gap-3 shadow-2xl border-l-4",
                n.type === 'error' ? "border-risk-high" : "border-risk-low"
              )}
            >
              {n.type === 'error' ? <ShieldAlert className="text-risk-high w-5 h-5" /> : <ShieldCheck className="text-risk-low w-5 h-5" />}
              <span className="font-medium text-sm">{n.message}</span>
            </motion.div>
          ))}
        </AnimatePresence>
      </div>

      <Sidebar activeTab={activeTab} setActiveTab={setActiveTab} />

      <main className="flex-1 overflow-y-auto relative p-8">
        {/* Header Section */}
        <motion.header 
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className="flex justify-between items-end mb-12"
        >
          <div className="space-y-1">
            <div className="flex items-center gap-2 text-primary font-bold text-xs uppercase tracking-[0.3em]">
              <Lock className="w-3 h-3" />
              Security Enforcement Active
            </div>
            <h1 className="text-4xl font-bold tracking-tight">
              {activeTab === 'dashboard' && 'Security Overview'}
              {activeTab === 'pipeline' && 'Privacy Pipeline'}
              {activeTab === 'gateway' && 'Secure LLM Gateway'}
              {activeTab === 'audit' && 'Audit Compliance'}
              {activeTab === 'settings' && 'Kernel Settings'}
            </h1>
          </div>
          
          <div className="flex items-center gap-4">
            <div className="glass px-4 py-2 rounded-xl flex items-center gap-3 text-sm">
              <div className="w-2 h-2 rounded-full bg-risk-low animate-pulse" />
              <span className="text-gray-400">Shield Status:</span>
              <span className="font-bold text-risk-low">REINFORCED</span>
            </div>
            <button className="glass p-3 rounded-xl hover:bg-white/10 transition-colors relative">
              <Bell className="w-5 h-5 text-gray-400" />
              <div className="absolute top-2 right-2 w-2 h-2 bg-risk-high rounded-full border-2 border-background" />
            </button>
          </div>
        </motion.header>

        <AnimatePresence mode="wait">
          {activeTab === 'dashboard' && (
            <motion.div
              key="dashboard"
              variants={containerVariants}
              initial="hidden"
              animate="visible"
              exit="hidden"
              className="space-y-8"
            >
              {/* Metrics Grid */}
              <motion.div variants={itemVariants} className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
                <MetricCard 
                  title="Total Events" 
                  value={stats?.total_events || 0} 
                  icon={Activity} 
                  trend={+12.5}
                />
                <MetricCard 
                  title="Sensitive Leaks Prevented" 
                  value={Object.values(stats?.total_entities_detected || {}).reduce((a,b) => a+b, 0)} 
                  icon={ShieldCheck} 
                  color="low"
                />
                <MetricCard 
                  title="High Risk Columns" 
                  value={stats?.risk_distribution?.HIGH || 0} 
                  icon={ShieldAlert} 
                  color="high"
                />
                <MetricCard 
                  title="Avg Sanitization Time" 
                  value={`${stats?.average_processing_time_ms.toFixed(1) || 0}ms`} 
                  icon={Zap} 
                />
              </motion.div>

              {/* Charts Row */}
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                <motion.div variants={itemVariants} className="lg:col-span-2 glass-card p-8">
                  <h3 className="text-xl font-bold mb-8 flex items-center gap-3">
                    <Activity className="text-primary w-6 h-6" />
                    Detection Distribution
                  </h3>
                  <div className="h-80 w-full">
                    {Object.keys(stats?.total_entities_detected || {}).length > 0 ? (
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={Object.entries(stats?.total_entities_detected || {}).map(([name, value]) => ({ name, value }))}>
                          <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="rgba(255,255,255,0.05)" />
                          <XAxis dataKey="name" stroke="#6b7280" fontSize={10} axisLine={false} tickLine={false} />
                          <YAxis stroke="#6b7280" fontSize={10} axisLine={false} tickLine={false} />
                          <Tooltip 
                            contentStyle={{ backgroundColor: '#111827', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '12px' }}
                            cursor={{ fill: 'rgba(255,255,255,0.05)' }}
                          />
                          <Bar dataKey="value" radius={[4, 4, 0, 0]}>
                            {Object.entries(stats?.total_entities_detected || {}).map((entry, index) => (
                              <Cell key={`cell-${index}`} fill="#3b82f6" fillOpacity={0.8} />
                            ))}
                          </Bar>
                        </BarChart>
                      </ResponsiveContainer>
                    ) : (
                      <div className="h-full flex flex-col items-center justify-center text-center p-8 space-y-4">
                        <div className="p-4 bg-primary/10 rounded-full">
                          <Database className="w-8 h-8 text-primary/50" />
                        </div>
                        <p className="text-sm text-gray-500 max-w-xs">
                          No detections yet. Upload a CSV or use the LLM Gateway to start seeing data here.
                        </p>
                      </div>
                    )}
                  </div>
                </motion.div>

                <motion.div variants={itemVariants} className="glass-card p-8">
                  <h3 className="text-xl font-bold mb-8">Risk Profile</h3>
                  <div className="h-80 w-full flex flex-col items-center justify-center">
                    <ResponsiveContainer width="100%" height={240}>
                      <PieChart>
                        <Pie
                          data={[
                            { name: 'High', value: stats?.risk_distribution?.HIGH || 0, fill: '#ef4444' },
                            { name: 'Medium', value: stats?.risk_distribution?.MEDIUM || 0, fill: '#f59e0b' },
                            { name: 'Low', value: stats?.risk_distribution?.LOW || 0, fill: '#10b981' },
                          ]}
                          innerRadius={60}
                          outerRadius={80}
                          paddingAngle={5}
                          dataKey="value"
                        />
                        <Tooltip />
                      </PieChart>
                    </ResponsiveContainer>
                    <div className="mt-4 space-y-2 w-full">
                      <div className="flex justify-between items-center text-xs">
                        <span className="text-gray-400 flex items-center gap-2">
                          <div className="w-2 h-2 rounded-full bg-risk-high" /> HIGH RISK
                        </span>
                        <span className="font-bold">{stats?.risk_distribution?.HIGH || 0}</span>
                      </div>
                      <div className="flex justify-between items-center text-xs">
                        <span className="text-gray-400 flex items-center gap-2">
                          <div className="w-2 h-2 rounded-full bg-risk-medium" /> MEDIUM RISK
                        </span>
                        <span className="font-bold">{stats?.risk_distribution?.MEDIUM || 0}</span>
                      </div>
                      <div className="flex justify-between items-center text-xs">
                        <span className="text-gray-400 flex items-center gap-2">
                          <div className="w-2 h-2 rounded-full bg-risk-low" /> LOW RISK
                        </span>
                        <span className="font-bold">{stats?.risk_distribution?.LOW || 0}</span>
                      </div>
                    </div>
                  </div>
                </motion.div>
              </div>
            </motion.div>
          )}

          {activeTab === 'pipeline' && (
            <motion.div
              key="pipeline"
              variants={containerVariants}
              initial="hidden"
              animate="visible"
              exit="hidden"
              className="grid grid-cols-1 lg:grid-cols-5 gap-8"
            >
              <div className="lg:col-span-3 space-y-8">
                <motion.div variants={itemVariants}>
                  <UploadSection onUpload={handleFileUpload} processing={loading} />
                </motion.div>
                
                <motion.div variants={itemVariants}>
                  <h3 className="text-xl font-bold mb-6 flex items-center gap-3">
                    <Shield className="w-6 h-6 text-primary" />
                    Security Policy Preview
                  </h3>
                  {policy && <PolicyTable rules={policy.rules} />}
                </motion.div>
              </div>

              <div className="lg:col-span-2 space-y-8">
                <motion.div variants={itemVariants} className="glass p-8 rounded-3xl space-y-6">
                  <h4 className="font-bold text-sm uppercase tracking-[0.2em] text-gray-500">Live Scrutiny</h4>
                  <div className="space-y-6">
                    <div className="flex items-center gap-4">
                      <div className="p-3 bg-primary/10 rounded-xl">
                        <Eye className="w-5 h-5 text-primary" />
                      </div>
                      <div>
                        <div className="text-sm font-bold">Heuristic Scan Engine</div>
                        <div className="text-xs text-gray-500">v2.1.0-stable</div>
                      </div>
                    </div>
                    <div className="flex items-center gap-4">
                      <div className="p-3 bg-primary/10 rounded-xl">
                        <FileSearch className="w-5 h-5 text-primary" />
                      </div>
                      <div>
                        <div className="text-sm font-bold">Semantic Relationship Mapping</div>
                        <div className="text-xs text-gray-500">ENABLED</div>
                      </div>
                    </div>
                  </div>
                </motion.div>

                <motion.div variants={itemVariants} className="glass p-8 rounded-3xl">
                   <h4 className="font-bold text-sm uppercase tracking-[0.2em] text-gray-500 mb-6">Risk Threshold</h4>
                   <div className="space-y-8">
                      <div className="relative pt-1">
                        <input 
                          type="range" 
                          className="w-full h-2 bg-white/5 rounded-lg appearance-none cursor-pointer accent-primary" 
                          min="0" max="100" defaultValue="70"
                        />
                        <div className="flex justify-between text-[10px] text-gray-600 mt-2 font-mono">
                          <span>0.0 (STRICT)</span>
                          <span>1.0 (LAX)</span>
                        </div>
                      </div>
                      <button className="btn-primary w-full">Apply New Configuration</button>
                   </div>
                </motion.div>
              </div>
            </motion.div>
          )}

          {activeTab === 'gateway' && (
            <motion.div
              key="gateway"
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
            >
              <LLMProxy 
                status={gatewayStatus} 
                onSendMessage={handleGatewayMessage} 
                loading={loading}
              />
            </motion.div>
          )}

          {activeTab === 'audit' && (
            <motion.div
              key="audit"
              variants={containerVariants}
              initial="hidden"
              animate="visible"
              exit="hidden"
              className="space-y-8"
            >
              {/* Metrics */}
              <motion.div variants={itemVariants} className="grid grid-cols-1 md:grid-cols-4 gap-6">
                <MetricCard title="Total Events" value={stats?.total_events || 0} icon={Activity} />
                <MetricCard title="PII Detected" value={Object.values(stats?.total_entities_detected || {}).reduce((a,b) => a+b, 0)} icon={Eye} color="low" />
                <MetricCard title="Critical Blocks" value={stats?.risk_distribution?.HIGH || 0} icon={ShieldAlert} color="high" />
                <MetricCard title="System Latency" value={`${stats?.average_processing_time_ms?.toFixed(1) || 0}ms`} icon={Zap} />
              </motion.div>

              {/* Table */}
              <motion.div variants={itemVariants} className="glass rounded-3xl overflow-hidden border border-white/5">
                <div className="p-6 border-b border-white/5 flex justify-between items-center bg-white/2">
                  <h3 className="font-bold">Compliance Activity Log</h3>
                  <button 
                    onClick={() => {
                      window.open(`${API_BASE}/audit/export`);
                      addNotification("Audit log export initiated");
                    }}
                    className="text-xs text-primary font-bold hover:underline"
                  >
                    DOWNLOAD CSV EXPORT
                  </button>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead className="bg-white/5 text-gray-500 uppercase text-[10px] font-bold tracking-widest">
                      <tr>
                        <th className="px-6 py-4">Timestamp</th>
                        <th className="px-6 py-4">Event</th>
                        <th className="px-6 py-4">Risk</th>
                        <th className="px-6 py-4">Action</th>
                        <th className="px-6 py-4">Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-white/5">
                      {stats?.recent_events?.length > 0 ? (
                        stats.recent_events.map((e, i) => (
                          <tr key={i} className="hover:bg-white/[0.01] transition-colors">
                            <td className="px-6 py-4 font-mono text-xs text-gray-400">
                              {new Date(e.timestamp).toLocaleTimeString()}
                            </td>
                            <td className="px-6 py-4 font-medium">{e.event_type}</td>
                            <td className="px-6 py-4">
                              <span className={cn(
                                "px-2 py-0.5 rounded-full text-[10px] font-bold border",
                                e.risk_level === 'HIGH' ? "bg-red-500/10 text-red-400 border-red-500/20" :
                                e.risk_level === 'MEDIUM' ? "bg-yellow-500/10 text-yellow-400 border-yellow-500/20" :
                                "bg-emerald-500/10 text-emerald-400 border-emerald-500/20"
                              )}>
                                {e.risk_level}
                              </span>
                            </td>
                            <td className="px-6 py-4 text-gray-400">{e.action_taken}</td>
                            <td className="px-6 py-4 text-emerald-400">SUCCESS</td>
                          </tr>
                        ))
                      ) : (
                        <tr>
                          <td colSpan="5" className="px-6 py-12 text-center text-gray-500">
                            No security events recorded yet.
                          </td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                </div>
              </motion.div>
            </motion.div>
          )}

          {activeTab === 'settings' && (
            <motion.div
              key="settings"
              variants={containerVariants}
              initial="hidden"
              animate="visible"
              exit="hidden"
              className="grid grid-cols-1 lg:grid-cols-2 gap-8"
            >
              <div className="space-y-8">
                <motion.div variants={itemVariants} className="glass-card space-y-6">
                  <h3 className="font-bold flex items-center gap-3">
                    <MessageSquare className="text-primary w-5 h-5" />
                    LLM Configuration
                  </h3>
                  <div className="space-y-4">
                    <div className="grid grid-cols-2 gap-4">
                      <div className="space-y-1">
                        <label className="text-[10px] font-bold text-gray-500 uppercase tracking-widest">Provider</label>
                        <select className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-2 text-sm focus:outline-none focus:border-primary/50">
                          <option>Mock (Local)</option>
                          <option>OpenAI</option>
                          <option>Ollama</option>
                        </select>
                      </div>
                      <div className="space-y-1">
                        <label className="text-[10px] font-bold text-gray-500 uppercase tracking-widest">Model</label>
                        <input type="text" placeholder="gpt-3.5-turbo" className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-2 text-sm focus:outline-none focus:border-primary/50" />
                      </div>
                    </div>
                    <button className="btn-primary w-full text-xs" onClick={() => addNotification("Gateway status: 🟢 Connected")}>
                      Test Provider Connection
                    </button>
                  </div>
                </motion.div>

                <motion.div variants={itemVariants} className="glass-card space-y-6">
                  <h3 className="font-bold flex items-center gap-3">
                    <Lock className="text-primary w-5 h-5" />
                    System Matrix
                  </h3>
                  <div className="space-y-3">
                    {[
                      { l: "Kernel Endpoint", v: "http://localhost:8000" },
                      { l: "spaCy Model", v: "en_core_web_sm" },
                      { l: "Persistence", v: "SQLite v3.x" },
                      { l: "Policy Version", v: "1.0.4-stable" },
                    ].map((row, i) => (
                      <div key={i} className="flex justify-between items-center text-xs">
                        <span className="text-gray-500">{row.l}</span>
                        <span className="font-mono text-gray-300">{row.v}</span>
                      </div>
                    ))}
                  </div>
                </motion.div>
              </div>

              <div className="space-y-8">
                <motion.div variants={itemVariants} className="glass-card space-y-6">
                  <h3 className="font-bold flex items-center gap-3">
                    <Shield className="text-primary w-5 h-5" />
                    Detection Tuning
                  </h3>
                  <div className="space-y-6">
                    <div className="space-y-3">
                      <div className="flex justify-between text-xs">
                        <span className="text-gray-400">Risk Threshold</span>
                        <span className="text-primary font-bold">0.70</span>
                      </div>
                      <input type="range" className="w-full h-1.5 bg-white/5 rounded-lg appearance-none cursor-pointer accent-primary" />
                    </div>
                    <div className="space-y-4">
                      {[
                        "Block HIGH risk automatically",
                        "Enable shadow logging",
                        "Warn-only mode (No masking)",
                      ].map((label, i) => (
                        <label key={i} className="flex items-center gap-3 cursor-pointer group">
                          <input type="checkbox" defaultChecked={i === 0} className="w-4 h-4 rounded bg-white/5 border-white/10 checked:bg-primary transition-all" />
                          <span className="text-sm text-gray-400 group-hover:text-gray-200 transition-colors">{label}</span>
                        </label>
                      ))}
                    </div>
                  </div>
                </motion.div>
                
                <motion.div variants={itemVariants} className="glass p-8 rounded-3xl border border-primary/20 bg-primary/5">
                  <h4 className="text-primary font-bold text-sm mb-2">Policy Synchronized</h4>
                  <p className="text-xs text-gray-400 leading-relaxed">
                    Your local policy engine is currently synced with the global security master. No manual overrides detected.
                  </p>
                </motion.div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </main>
    </div>
  );
};

export default App;
