import React, { useState } from 'react';
import { NavLink, Outlet, useLocation } from 'react-router-dom';
import {
  Users, UploadCloud, FileText, Pill, Activity, LineChart,
  ChevronLeft, ChevronRight, Cpu, Wifi
} from 'lucide-react';

const navItems = [
  { to: '/', icon: <Users size={18} />, label: 'Patient Queue', exact: true },
  { to: '/upload', icon: <UploadCloud size={18} />, label: 'Upload & Viewer' },
  { to: '/draft', icon: <FileText size={18} />, label: 'Summary Draft' },
  { to: '/med-recon', icon: <Pill size={18} />, label: 'Med Reconciliation' },
  { to: '/trace', icon: <Activity size={18} />, label: 'Agent Trace' },
  { to: '/learning', icon: <LineChart size={18} />, label: 'Learning Dashboard' },
];

export default function Layout() {
  const [collapsed, setCollapsed] = useState(false);
  const location = useLocation();

  // Hide sidebar on patient detail pages to give max space
  const isPatientDetail = location.pathname.startsWith('/patient/');

  return (
    <div className="flex h-screen bg-background text-textMain overflow-hidden">
      {/* Sidebar */}
      {!isPatientDetail && (
        <aside
          className={`glass-panel border-r border-white/6 flex flex-col z-10 relative flex-shrink-0 transition-all duration-300 ${collapsed ? 'w-16' : 'w-60'}`}
        >
          {/* Logo */}
          <div className={`p-5 pb-4 flex items-center gap-3 border-b border-white/6 ${collapsed ? 'justify-center' : ''}`}>
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-primary to-accent flex items-center justify-center font-black text-white text-sm shadow-lg shadow-primary/25 flex-shrink-0">
              D
            </div>
            {!collapsed && (
              <div>
                <h1 className="text-base font-bold text-white leading-tight">Dscribe AI</h1>
                <p className="text-xs text-textMuted">Clinical Agent System</p>
              </div>
            )}
          </div>

          {/* Nav */}
          <nav className={`flex-1 py-4 space-y-1 overflow-y-auto ${collapsed ? 'px-2' : 'px-3'}`}>
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.exact}
                title={collapsed ? item.label : undefined}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-lg transition-all duration-200 ${collapsed ? 'justify-center p-3' : 'px-3 py-2.5'} ${
                    isActive
                      ? 'bg-primary/15 text-primary border border-primary/25 shadow-[0_0_12px_rgba(79,142,247,0.1)]'
                      : 'text-textMuted hover:text-white hover:bg-white/5'
                  }`
                }
              >
                <span className="flex-shrink-0">{item.icon}</span>
                {!collapsed && <span className="font-medium text-sm">{item.label}</span>}
              </NavLink>
            ))}
          </nav>

          {/* Footer */}
          <div className={`p-3 border-t border-white/6 space-y-2`}>
            {!collapsed && (
              <div className="bg-surface/50 rounded-lg p-3 border border-white/5">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs text-textMuted font-medium">Backend</span>
                  <div className="flex items-center gap-1.5">
                    <span className="relative flex h-2 w-2">
                      <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-accent opacity-75" />
                      <span className="relative inline-flex rounded-full h-2 w-2 bg-accent" />
                    </span>
                    <span className="text-xs text-accent font-semibold">Online</span>
                  </div>
                </div>
                <div className="flex items-center gap-1.5 text-xs text-textMuted">
                  <Cpu size={11} />
                  <span>FastAPI · Port 8000</span>
                </div>
              </div>
            )}

            {/* Collapse toggle */}
            <button
              onClick={() => setCollapsed(c => !c)}
              className={`w-full flex items-center justify-center gap-2 py-2 rounded-lg text-textMuted hover:text-white hover:bg-white/5 transition-all text-xs font-medium`}
            >
              {collapsed ? <ChevronRight size={14} /> : <><ChevronLeft size={14} /> <span>Collapse</span></>}
            </button>
          </div>
        </aside>
      )}

      {/* Main Content */}
      <main className="flex-1 relative overflow-hidden flex flex-col bg-background">
        <div className="flex-1 overflow-y-auto overflow-x-hidden">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
