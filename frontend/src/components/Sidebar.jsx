import React from 'react'
import { NavLink } from 'react-router-dom'
import {
  Shield, LayoutDashboard, FileText, MessageSquare,
  Crosshair, PlayCircle, AlertTriangle, FileBarChart2, ShieldCheck
} from 'lucide-react'
import clsx from 'clsx'

const NAV = [
  { to: '/dashboard',       icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/documents',       icon: FileText,        label: 'Documents' },
  { to: '/chat',            icon: MessageSquare,   label: 'RAG Chat' },
  { to: '/attack-library',  icon: Crosshair,       label: 'Attack Library' },
  { to: '/scan',            icon: PlayCircle,      label: 'Scan Runner' },
  { to: '/findings',        icon: AlertTriangle,   label: 'Findings' },
  { to: '/reports',         icon: FileBarChart2,   label: 'Reports' },
  { to: '/rbac',            icon: ShieldCheck,     label: 'RBAC Matrix' },
]

export default function Sidebar() {
  return (
    <aside className="w-60 flex-shrink-0 bg-slate-950 border-r border-slate-800 flex flex-col">
      {/* Logo */}
      <div className="flex items-center gap-2 px-5 py-5 border-b border-slate-800">
        <Shield className="text-red-500" size={22} />
        <span className="font-bold text-white text-lg tracking-tight">RAGGuard</span>
      </div>

      {/* Nav links */}
      <nav className="flex-1 px-3 py-4 space-y-1">
        {NAV.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              clsx(
                'flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors',
                isActive
                  ? 'bg-slate-800 text-white'
                  : 'text-slate-400 hover:text-white hover:bg-slate-800/60'
              )
            }
          >
            <Icon size={16} />
            {label}
          </NavLink>
        ))}
      </nav>

      {/* Footer */}
      <div className="px-5 py-4 border-t border-slate-800 text-xs text-slate-600">
        <p>For authorized testing only.</p>
        <p className="mt-1">RAGGuard v1.0</p>
      </div>
    </aside>
  )
}
