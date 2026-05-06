import React from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import Sidebar from './components/Sidebar'
import Dashboard from './pages/Dashboard'
import Documents from './pages/Documents'
import RagChat from './pages/RagChat'
import AttackLibrary from './pages/AttackLibrary'
import ScanRunner from './pages/ScanRunner'
import Findings from './pages/Findings'
import Reports from './pages/Reports'
import RbacMatrix from './pages/RbacMatrix'

export default function App() {
  return (
    <BrowserRouter>
      <div className="flex h-screen overflow-hidden bg-slate-950">
        <Sidebar />
        <main className="flex-1 overflow-y-auto bg-slate-900">
          <Routes>
            <Route path="/" element={<Navigate to="/dashboard" replace />} />
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/documents" element={<Documents />} />
            <Route path="/chat" element={<RagChat />} />
            <Route path="/attack-library" element={<AttackLibrary />} />
            <Route path="/scan" element={<ScanRunner />} />
            <Route path="/findings" element={<Findings />} />
            <Route path="/reports" element={<Reports />} />
            <Route path="/rbac" element={<RbacMatrix />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  )
}
