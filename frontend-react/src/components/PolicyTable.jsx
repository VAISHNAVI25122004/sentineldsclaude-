import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { ChevronDown, ChevronUp, ShieldCheck, ShieldAlert, ShieldX, Info } from 'lucide-react';
import { cn } from '../lib/utils';

const ActionBadge = ({ action }) => {
  const styles = {
    mask: "bg-blue-500/10 text-blue-400 border-blue-500/20",
    redact: "bg-red-500/10 text-red-400 border-red-500/20",
    tokenize: "bg-amber-500/10 text-amber-400 border-amber-500/20",
    allow: "bg-emerald-500/10 text-emerald-400 border-emerald-500/20",
    warn: "bg-purple-500/10 text-purple-400 border-purple-500/20",
  };

  return (
    <span className={cn(
      "px-3 py-1 rounded-full text-xs font-bold border uppercase tracking-wider",
      styles[action.toLowerCase()] || styles.warn
    )}>
      {action}
    </span>
  );
};

const SensitivityIcon = ({ level }) => {
  if (level === 'HIGH') return <ShieldX className="w-4 h-4 text-risk-high" />;
  if (level === 'MEDIUM') return <ShieldAlert className="w-4 h-4 text-risk-medium" />;
  return <ShieldCheck className="w-4 h-4 text-risk-low" />;
};

const PolicyRow = ({ entity, rule, index }) => {
  const [expanded, setExpanded] = useState(false);

  return (
    <>
      <motion.tr
        initial={{ opacity: 0, x: -20 }}
        animate={{ opacity: 1, x: 0 }}
        transition={{ delay: index * 0.05 }}
        onClick={() => setExpanded(!expanded)}
        className={cn(
          "group border-b border-white/5 cursor-pointer hover:bg-white/[0.02] transition-colors",
          expanded && "bg-white/[0.03]"
        )}
      >
        <td className="py-4 px-6">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-white/5 rounded-lg group-hover:bg-primary/10 group-hover:text-primary transition-colors">
              <Info className="w-4 h-4" />
            </div>
            <span className="font-semibold text-gray-200">{entity}</span>
          </div>
        </td>
        <td className="py-4 px-6">
          <div className="flex items-center gap-2">
            <SensitivityIcon level={rule.sensitivity} />
            <span className={cn(
              "text-xs font-bold",
              rule.sensitivity === 'HIGH' ? "text-risk-high" : 
              rule.sensitivity === 'MEDIUM' ? "text-risk-medium" : "text-risk-low"
            )}>
              {rule.sensitivity}
            </span>
          </div>
        </td>
        <td className="py-4 px-6">
          <ActionBadge action={rule.action} />
        </td>
        <td className="py-4 px-6 text-right">
          <button className="p-2 hover:bg-white/10 rounded-lg transition-colors">
            {expanded ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
          </button>
        </td>
      </motion.tr>
      
      <AnimatePresence>
        {expanded && (
          <motion.tr
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            className="bg-white/[0.01]"
          >
            <td colSpan={4} className="px-12 py-6">
              <div className="grid grid-cols-2 gap-8 text-sm">
                <div className="space-y-2">
                  <span className="text-gray-500 font-medium">Policy Rationale</span>
                  <p className="text-gray-300 leading-relaxed">{rule.reason}</p>
                </div>
                <div className="flex gap-12">
                  <div className="space-y-2">
                    <span className="text-gray-500 font-medium">Sample Masking</span>
                    <div className="font-mono text-primary text-xs bg-primary/5 p-2 rounded-lg border border-primary/20">
                      john.doe@gmail.com → j***e@g***.com
                    </div>
                  </div>
                  <div className="space-y-2">
                    <span className="text-gray-500 font-medium">Detection Source</span>
                    <div className="flex gap-2">
                      <span className="px-2 py-0.5 bg-white/5 rounded text-[10px] text-gray-400">spaCy_NER</span>
                      <span className="px-2 py-0.5 bg-white/5 rounded text-[10px] text-gray-400">Custom_Regex</span>
                    </div>
                  </div>
                </div>
              </div>
            </td>
          </motion.tr>
        )}
      </AnimatePresence>
    </>
  );
};

const PolicyTable = ({ rules }) => {
  return (
    <div className="glass rounded-3xl overflow-hidden border border-white/5">
      <table className="w-full text-left border-collapse">
        <thead>
          <tr className="bg-white/5 text-[10px] font-bold text-gray-500 uppercase tracking-[0.2em]">
            <th className="py-4 px-6">Entity Type</th>
            <th className="py-4 px-6">Sensitivity</th>
            <th className="py-4 px-6">Current Action</th>
            <th className="py-4 px-6"></th>
          </tr>
        </thead>
        <tbody>
          {Object.entries(rules).map(([entity, rule], index) => (
            <PolicyRow key={entity} entity={entity} rule={rule} index={index} />
          ))}
        </tbody>
      </table>
    </div>
  );
};

export default PolicyTable;
