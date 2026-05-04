import React from 'react';
import { motion } from 'framer-motion';
import { 
  Shield, 
  Database, 
  Activity, 
  MessageSquare, 
  Settings, 
  ChevronLeft, 
  ChevronRight,
  Home
} from 'lucide-react';
import { cn } from '../lib/utils';

const SidebarItem = ({ icon: Icon, label, active, onClick, collapsed }) => {
  return (
    <motion.div
      onClick={onClick}
      whileHover={{ scale: 1.02, x: 4 }}
      whileTap={{ scale: 0.98 }}
      className={cn(
        "nav-item cursor-pointer relative group",
        active && "active",
        collapsed && "justify-center px-2"
      )}
    >
      <Icon className={cn("w-5 h-5", active ? "text-primary" : "text-gray-400")} />
      {!collapsed && (
        <span className="font-medium whitespace-nowrap">{label}</span>
      )}
      {active && (
        <motion.div
          layoutId="sidebar-indicator"
          className="absolute left-0 w-1 h-8 bg-primary rounded-r-full"
        />
      )}
    </motion.div>
  );
};

const Sidebar = ({ activeTab, setActiveTab }) => {
  const [collapsed, setCollapsed] = React.useState(false);

  const menuItems = [
    { id: 'dashboard', icon: Home, label: 'Dashboard' },
    { id: 'pipeline', icon: Database, label: 'Privacy Pipeline' },
    { id: 'gateway', icon: MessageSquare, label: 'LLM Gateway' },
    { id: 'audit', icon: Activity, label: 'Audit Logs' },
    { id: 'settings', icon: Settings, label: 'Settings' },
  ];

  return (
    <motion.aside
      initial={{ x: -100, opacity: 0 }}
      animate={{ x: 0, opacity: 1 }}
      className={cn(
        "glass border-r border-white/5 h-screen flex flex-col transition-all duration-500",
        collapsed ? "w-20" : "w-72"
      )}
    >
      <div className="p-6 flex items-center justify-between">
        {!collapsed && (
          <motion.div 
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="flex items-center gap-3"
          >
            <div className="bg-primary/20 p-2 rounded-xl">
              <Shield className="w-8 h-8 text-primary" />
            </div>
            <span className="text-xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-white to-gray-500">
              Sentinel-DS
            </span>
          </motion.div>
        )}
        <button 
          onClick={() => setCollapsed(!collapsed)}
          className="p-2 hover:bg-white/5 rounded-lg text-gray-400"
        >
          {collapsed ? <ChevronRight /> : <ChevronLeft />}
        </button>
      </div>

      <nav className="flex-1 px-4 py-6 space-y-2">
        {menuItems.map((item) => (
          <SidebarItem
            key={item.id}
            {...item}
            collapsed={collapsed}
            active={activeTab === item.id}
            onClick={() => setActiveTab(item.id)}
          />
        ))}
      </nav>

      <div className="p-6 border-t border-white/5">
        <div className={cn("flex items-center gap-3", collapsed && "justify-center")}>
          <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-primary to-blue-300" />
          {!collapsed && (
            <div className="flex flex-col">
              <span className="text-sm font-medium">Admin User</span>
              <span className="text-xs text-gray-500">Enterprise Mode</span>
            </div>
          )}
        </div>
      </div>
    </motion.aside>
  );
};

export default Sidebar;
