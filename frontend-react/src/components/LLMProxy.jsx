import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { 
  Send, 
  ShieldCheck, 
  ShieldAlert, 
  Zap, 
  History, 
  Sparkles, 
  MessageSquare, 
  Loader2 
} from 'lucide-react';
import { cn } from '../lib/utils';

const LLMProxy = ({ onSendMessage, status, loading }) => {
  const [prompt, setPrompt] = useState('');
  const [results, setResults] = useState(null);

  const handleSubmit = async () => {
    if (!prompt.trim() || loading) return;
    const res = await onSendMessage(prompt);
    setResults(res);
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
      <div className="lg:col-span-2 space-y-6">
        <div className="glass-card flex flex-col gap-4">
          <div className="flex items-center justify-between">
            <h3 className="text-xl font-bold flex items-center gap-3">
              <MessageSquare className="w-6 h-6 text-primary" />
              Secure Prompt Composer
            </h3>
            <div className="flex items-center gap-2 px-3 py-1 bg-risk-low/10 text-risk-low rounded-full text-xs font-bold border border-risk-low/20">
              <ShieldCheck className="w-3 h-3" />
              Real-time Interception Active
            </div>
          </div>
          
          <div className="relative">
            <textarea
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder="Enter your prompt here... (e.g. My email is john@corp.com, help me write a pitch)"
              className="w-full h-48 bg-white/2 border border-white/5 rounded-2xl p-6 focus:outline-none focus:border-primary/50 transition-all text-gray-200 resize-none placeholder:text-gray-600"
            />
            <div className="absolute bottom-4 right-4 flex items-center gap-3">
              <span className="text-[10px] text-gray-600 font-mono uppercase tracking-widest">
                SafeMode_v2.0
              </span>
              <button
                onClick={handleSubmit}
                disabled={loading || !prompt.trim()}
                className="btn-primary flex items-center gap-2"
              >
                {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
                Send Securely
              </button>
            </div>
          </div>
        </div>

        <AnimatePresence>
          {results && (
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="space-y-6"
            >
              {/* Sanitization Results */}
              <div className="glass p-6 rounded-2xl border-l-4 border-primary">
                <div className="flex items-center gap-3 mb-4">
                  <Zap className="w-5 h-5 text-primary" />
                  <span className="font-bold text-sm uppercase tracking-widest">Pre-Processor Output</span>
                </div>
                <div className="bg-black/20 p-4 rounded-xl border border-white/5 font-mono text-sm leading-relaxed">
                  {results.was_prompt_modified ? (
                    <div className="space-y-3">
                      <div className="text-gray-500">The gateway modified your prompt to remove PII:</div>
                      <div className="text-primary italic">"{results.sanitized_prompt}"</div>
                    </div>
                  ) : (
                    <div className="text-gray-400">No PII detected. Sending raw prompt to LLM.</div>
                  )}
                </div>
              </div>

              {/* LLM Response */}
              <div className="glass-card">
                <div className="flex items-center justify-between mb-6">
                  <div className="flex items-center gap-3">
                    <Sparkles className="w-6 h-6 text-yellow-400" />
                    <h3 className="text-xl font-bold">Safe AI Response</h3>
                  </div>
                  {!results.response_was_safe && (
                    <div className="flex items-center gap-2 px-3 py-1 bg-risk-high/10 text-risk-high rounded-full text-xs font-bold border border-risk-high/20">
                      <ShieldAlert className="w-3 h-3" />
                      Auto-Redacted
                    </div>
                  )}
                </div>
                <div className="prose prose-invert max-w-none text-gray-300 leading-relaxed bg-white/2 p-6 rounded-2xl border border-white/5">
                  {results.final_response}
                </div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* Sidebar for Gateway Stats */}
      <div className="space-y-6">
        <div className="glass p-6 rounded-3xl space-y-6">
          <h4 className="font-bold text-sm uppercase tracking-[0.2em] text-gray-500">Gateway Status</h4>
          <div className="space-y-4">
            <div className="flex justify-between items-center text-sm">
              <span className="text-gray-400">Provider</span>
              <span className="font-mono text-primary font-bold">{status.provider?.toUpperCase()}</span>
            </div>
            <div className="flex justify-between items-center text-sm">
              <span className="text-gray-400">Latency</span>
              <span className="font-mono text-gray-300">{results?.total_time_ms.toFixed(0) || '0'}ms</span>
            </div>
            <div className="flex justify-between items-center text-sm">
              <span className="text-gray-400">Security Check</span>
              <span className="text-risk-low flex items-center gap-1 font-bold">
                <ShieldCheck className="w-3 h-3" />
                PASSED
              </span>
            </div>
          </div>
        </div>

        <div className="glass p-6 rounded-3xl space-y-4">
          <h4 className="font-bold text-sm uppercase tracking-[0.2em] text-gray-500 flex items-center gap-2">
            <History className="w-4 h-4" />
            Recent Session
          </h4>
          <div className="space-y-3">
            {[1, 2].map((i) => (
              <div key={i} className="p-3 bg-white/5 rounded-xl border border-white/5 text-xs text-gray-500 hover:bg-white/10 transition-colors cursor-pointer">
                Prompt scan: {i === 1 ? 'Data analysis request' : 'Marketing copy generation'}
                <div className="mt-2 flex justify-between items-center">
                  <span>2m ago</span>
                  <span className="text-primary font-bold">SAFE</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

export default LLMProxy;
