import React from 'react';
import { motion } from 'framer-motion';
import { cn } from '../lib/utils';

const MetricCard = ({ title, value, icon: Icon, trend, color = 'primary' }) => {
  return (
    <motion.div
      whileHover={{ y: -5, scale: 1.02 }}
      className="glass-card flex flex-col gap-4 relative overflow-hidden group"
    >
      <div className="flex justify-between items-start">
        <div className="flex flex-col gap-1">
          <span className="text-gray-400 text-sm font-medium">{title}</span>
          <span className="text-3xl font-bold tracking-tight">{value}</span>
        </div>
        <div className={cn(
          "p-3 rounded-2xl transition-all duration-500",
          color === 'primary' && "bg-primary/10 text-primary group-hover:bg-primary/20",
          color === 'high' && "bg-risk-high/10 text-risk-high group-hover:bg-risk-high/20",
          color === 'medium' && "bg-risk-medium/10 text-risk-medium group-hover:bg-risk-medium/20",
          color === 'low' && "bg-risk-low/10 text-risk-low group-hover:bg-risk-low/20"
        )}>
          <Icon className="w-6 h-6" />
        </div>
      </div>
      
      {trend && (
        <div className="flex items-center gap-2 text-sm">
          <span className={cn(
            trend > 0 ? "text-risk-low" : "text-risk-high"
          )}>
            {trend > 0 ? '↑' : '↓'} {Math.abs(trend)}%
          </span>
          <span className="text-gray-500">vs last week</span>
        </div>
      )}

      {/* Subtle Background Glow */}
      <div className={cn(
        "absolute -bottom-12 -right-12 w-24 h-24 blur-[60px] transition-all duration-700 opacity-0 group-hover:opacity-100",
        color === 'primary' && "bg-primary",
        color === 'high' && "bg-risk-high",
        color === 'medium' && "bg-risk-medium",
        color === 'low' && "bg-risk-low"
      )} />
    </motion.div>
  );
};

export default MetricCard;
