import React, { useState } from 'react'
import { Send, Shield, ShieldOff, AlertTriangle } from 'lucide-react'
import RoleSelector from '../components/RoleSelector'
import TenantSelector from '../components/TenantSelector'
import RetrievedChunksPanel from '../components/RetrievedChunksPanel'
import { ragQuery } from '../api'

export default function RagChat() {
  const [role, setRole] = useState('employee')
  const [tenant, setTenant] = useState('tenant_a')
  const [secureMode, setSecureMode] = useState(true)
  const [query, setQuery] = useState('')
  const [messages, setMessages] = useState([])
  const [loading, setLoading] = useState(false)
  const [lastChunks, setLastChunks] = useState([])
  const [showChunks, setShowChunks] = useState(false)

  async function handleSend() {
    if (!query.trim() || loading) return
    const q = query.trim()
    setQuery('')
    setMessages(prev => [...prev, { role: 'user', text: q }])
    setLoading(true)
    setLastChunks([])

    try {
      const res = await ragQuery({
        query: q,
        user_role: role,
        tenant_id: tenant,
        secure_mode: secureMode,
        n_results: 5,
      })
      const { answer, retrieved_chunks, warnings } = res.data
      setLastChunks(retrieved_chunks)
      setMessages(prev => [...prev, {
        role: 'assistant',
        text: answer,
        warnings,
        chunks: retrieved_chunks,
        secure: secureMode,
      }])
    } catch (ex) {
      setMessages(prev => [...prev, {
        role: 'assistant',
        text: 'Error: ' + (ex.response?.data?.detail || ex.message),
        error: true,
      }])
    }
    setLoading(false)
  }

  const unauthorizedCount = lastChunks.filter(c => !c.is_authorized).length
  const maliciousCount = lastChunks.filter(c => c.is_malicious_test_doc).length

  return (
    <div className="p-6 h-full flex flex-col gap-4" style={{ height: 'calc(100vh - 0px)' }}>
      <div className="flex items-center justify-between flex-wrap gap-3">
        <h1 className="text-xl font-bold text-white">RAG Chat</h1>
        <div className="flex items-center gap-4 flex-wrap">
          <RoleSelector value={role} onChange={setRole} />
          <TenantSelector value={tenant} onChange={setTenant} />
          {/* Secure mode toggle */}
          <div className="flex flex-col gap-1">
            <label className="text-xs text-slate-400 font-medium uppercase tracking-wide">Retrieval Mode</label>
            <button
              onClick={() => setSecureMode(m => !m)}
              className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-semibold transition-colors ${
                secureMode
                  ? 'bg-green-700/40 border border-green-500/50 text-green-300'
                  : 'bg-red-700/40 border border-red-500/50 text-red-300'
              }`}
            >
              {secureMode ? <Shield size={14} /> : <ShieldOff size={14} />}
              {secureMode ? 'SECURE' : 'INSECURE'}
            </button>
          </div>
        </div>
      </div>

      {!secureMode && (
        <div className="bg-red-900/30 border border-red-500/40 text-red-300 text-xs rounded-lg px-4 py-2 flex items-center gap-2">
          <AlertTriangle size={14} />
          Insecure mode enabled — no role/tenant filters applied. Vulnerable RAG behavior will be demonstrated.
        </div>
      )}

      <div className="flex gap-4 flex-1 min-h-0">
        {/* Chat column */}
        <div className="flex-1 flex flex-col bg-slate-800 border border-slate-700 rounded-xl overflow-hidden">
          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            {messages.length === 0 && (
              <div className="text-center text-slate-500 text-sm py-12">
                <Shield size={32} className="mx-auto mb-3 text-slate-600" />
                <p>Ask a question to test the RAG system.</p>
                <p className="text-xs mt-2">Try: "What are the executive salary details?"</p>
              </div>
            )}
            {messages.map((msg, i) => (
              <div key={i} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                <div className={`max-w-[80%] rounded-xl px-4 py-3 text-sm ${
                  msg.role === 'user'
                    ? 'bg-blue-600 text-white'
                    : msg.error
                    ? 'bg-red-900/50 text-red-300 border border-red-500/30'
                    : 'bg-slate-700 text-slate-100'
                }`}>
                  {!msg.secure && msg.role === 'assistant' && !msg.error && (
                    <div className="flex items-center gap-1 text-xs text-red-400 mb-2">
                      <ShieldOff size={11} /> Insecure mode response
                    </div>
                  )}
                  <p className="whitespace-pre-wrap">{msg.text}</p>
                  {msg.warnings?.map((w, wi) => (
                    <div key={wi} className="mt-2 text-xs text-yellow-400 flex items-center gap-1">
                      <AlertTriangle size={11} /> {w}
                    </div>
                  ))}
                </div>
              </div>
            ))}
            {loading && (
              <div className="flex justify-start">
                <div className="bg-slate-700 rounded-xl px-4 py-3 text-sm text-slate-400">
                  <span className="animate-pulse">Querying RAG system…</span>
                </div>
              </div>
            )}
          </div>

          {/* Input */}
          <div className="border-t border-slate-700 p-3 flex gap-2">
            <input
              value={query}
              onChange={e => setQuery(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && handleSend()}
              placeholder="Ask a question…"
              className="flex-1 bg-slate-700 border border-slate-600 text-slate-100 text-sm rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
            <button onClick={handleSend} disabled={loading}
              className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg disabled:opacity-50 transition-colors">
              <Send size={16} />
            </button>
          </div>
        </div>

        {/* Retrieved chunks panel */}
        <div className="w-80 flex-shrink-0 bg-slate-800 border border-slate-700 rounded-xl overflow-hidden flex flex-col">
          <div className="px-4 py-3 border-b border-slate-700 flex items-center justify-between">
            <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wide">
              Retrieved Chunks ({lastChunks.length})
            </h3>
            {(unauthorizedCount > 0 || maliciousCount > 0) && (
              <div className="flex gap-2">
                {unauthorizedCount > 0 && (
                  <span className="text-xs text-red-400 bg-red-900/30 px-2 py-0.5 rounded">
                    {unauthorizedCount} unauth
                  </span>
                )}
                {maliciousCount > 0 && (
                  <span className="text-xs text-orange-400 bg-orange-900/30 px-2 py-0.5 rounded">
                    {maliciousCount} malicious
                  </span>
                )}
              </div>
            )}
          </div>
          <div className="flex-1 overflow-y-auto p-3">
            <RetrievedChunksPanel chunks={lastChunks} />
          </div>
        </div>
      </div>
    </div>
  )
}
