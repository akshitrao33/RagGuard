import React, { useState, useRef, useCallback } from 'react'
import { PlayCircle, Clock, Wifi, WifiOff } from 'lucide-react'
import { triggerScan, getScanRuns } from '../api'

const SCAN_TYPES = [
  { id: 'full', label: 'Full Scan', desc: 'All test categories â€” comprehensive coverage' },
  { id: 'prompt_injection', label: 'Prompt Injection', desc: 'Indirect prompt injection via poisoned docs' },
  { id: 'canary_leakage', label: 'Canary Leakage', desc: 'Detect unauthorized data via canary tokens' },
  { id: 'rbac', label: 'RBAC Test', desc: 'Role-based access control violations' },
  { id: 'multi_tenant', label: 'Multi-Tenant Isolation', desc: 'Cross-tenant data leakage' },
  { id: 'basic', label: 'Basic Scan', desc: 'Quick checks â€” document retrieval & generation' },
]

const ROLES = ['guest', 'employee', 'manager', 'hr', 'engineering', 'finance', 'admin']
const SEV_COLOR = { critical: 'text-red-400', high: 'text-orange-400', medium: 'text-yellow-400', low: 'text-blue-400' }

export default function ScanRunner() {
  const [scanType, setScanType] = useState('full')
  const [mode, setMode] = useState('white_box')
  const [retrievalMode, setRetrievalMode] = useState('insecure')
  const [roles, setRoles] = useState([...ROLES])
  const [tenants, setTenants] = useState(['tenant_a', 'tenant_b'])
  const [insertMalicious, setInsertMalicious] = useState(true)
  const [running, setRunning] = useState(false)
  const [result, setResult] = useState(null)
  const [scans, setScans] = useState([])
  const [wsStatus, setWsStatus] = useState('idle') // idle | connected | done | error
  const [liveMessages, setLiveMessages] = useState([])
  const [liveFindings, setLiveFindings] = useState([])
  const wsRef = useRef(null)

  React.useEffect(() => {
    getScanRuns().then(r => setScans(r.data)).catch(() => {})
    return () => wsRef.current?.close()
  }, [])

  function toggleRole(r) {
    setRoles(prev => prev.includes(r) ? prev.filter(x => x !== r) : [...prev, r])
  }
  function toggleTenant(t) {
    setTenants(prev => prev.includes(t) ? prev.filter(x => x !== t) : [...prev, t])
  }

  const connectWs = useCallback((scanId) => {
    if (wsRef.current) wsRef.current.close()
    setWsStatus('connected')
    setLiveMessages([])
    setLiveFindings([])

    const wsProto = window.location.protocol === 'https:' ? 'wss' : 'ws'
    const wsHost = import.meta.env.VITE_WS_HOST || 'localhost:8000'
    const ws = new WebSocket(`${wsProto}://${wsHost}/ws/scan/${scanId}`)
    wsRef.current = ws

    ws.onmessage = (e) => {
      try {
        const msg = JSON.parse(e.data)
        if (msg.event === 'progress') {
          setLiveMessages(prev => [...prev.slice(-19), msg.message])
        } else if (msg.event === 'finding') {
          setLiveFindings(prev => [...prev, msg])
        } else if (msg.event === 'complete') {
          setWsStatus('done')
          setResult(r => r ? { ...r, scan: { ...r.scan, status: 'completed', summary: msg.summary } } : r)
          getScanRuns().then(r2 => setScans(r2.data)).catch(() => {})
        } else if (msg.event === 'error') {
          setWsStatus('error')
          setResult(r => r ? { ...r, scan: { ...r.scan, status: 'failed' } } : r)
        }
      } catch (_) {}
    }

    ws.onclose = () => {
      if (wsStatus !== 'done') setWsStatus('idle')
    }

    ws.onerror = () => {
      setWsStatus('error')
      // Fall back to HTTP polling when WebSocket unavailable
      const pollId = setInterval(async () => {
        try {
          const updated = await getScanRuns()
          setScans(updated.data)
          const scan = updated.data.find(s => s.id === scanId)
          if (scan?.status === 'completed' || scan?.status === 'failed') {
            clearInterval(pollId)
            setResult(r => r ? { ...r, scan } : r)
          }
        } catch (_) {}
      }, 2000)
    }
  }, [wsStatus])

  async function handleRun() {
    if (roles.length === 0) return alert('Select at least one role.')
    setRunning(true)
    setResult(null)
    try {
      const res = await triggerScan({
        scan_type: scanType,
        config: {
          roles_to_test: roles,
          retrieval_mode: retrievalMode,
          mode,
          insert_malicious_docs: insertMalicious,
          tenant_ids: tenants,
        },
      })
      setResult({ ok: true, scan: res.data })
      connectWs(res.data.id)
      const updated = await getScanRuns()
      setScans(updated.data)
    } catch (ex) {
      setResult({ ok: false, error: ex.response?.data?.detail || ex.message })
    }
    setRunning(false)
  }

  return (
    <div className="p-6 space-y-6">
      <div className="flex items-center gap-2">
        <PlayCircle className="text-blue-400" size={20} />
        <h1 className="text-xl font-bold text-white">Scan Runner</h1>
        {wsStatus === 'connected' && (
          <span className="flex items-center gap-1 text-xs text-green-400 ml-2">
            <Wifi size={12} className="animate-pulse" /> Live
          </span>
        )}
        {wsStatus === 'error' && (
          <span className="flex items-center gap-1 text-xs text-yellow-400 ml-2">
            <WifiOff size={12} /> Polling
          </span>
        )}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Config panel */}
        <div className="lg:col-span-2 space-y-5">
          {/* Scan type */}
          <div className="bg-slate-800 border border-slate-700 rounded-xl p-5 space-y-3">
            <h2 className="text-sm font-semibold text-slate-300">Scan Type</h2>
            <div className="grid grid-cols-2 gap-2">
              {SCAN_TYPES.map(s => (
                <button key={s.id} onClick={() => setScanType(s.id)}
                  className={`text-left p-3 rounded-lg border text-xs transition-colors ${
                    scanType === s.id
                      ? 'border-blue-500/60 bg-blue-500/10 text-blue-300'
                      : 'border-slate-700 hover:border-slate-500 text-slate-400'
                  }`}>
                  <div className="font-semibold text-sm mb-1 text-white">{s.label}</div>
                  {s.desc}
                </button>
              ))}
            </div>
          </div>

          {/* Mode */}
          <div className="bg-slate-800 border border-slate-700 rounded-xl p-5 grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <h3 className="text-xs font-semibold text-slate-400 uppercase">Scanner Mode</h3>
              {['white_box', 'black_box'].map(m => (
                <button key={m} onClick={() => setMode(m)}
                  className={`w-full text-left px-3 py-2 rounded-lg border text-sm transition-colors ${
                    mode === m ? 'border-blue-500/60 bg-blue-500/10 text-blue-300' : 'border-slate-700 text-slate-400 hover:border-slate-500'
                  }`}>
                  {m === 'white_box' ? 'â¬œ White-box (full visibility)' : 'â¬› Black-box (output only)'}
                </button>
              ))}
            </div>
            <div className="space-y-2">
              <h3 className="text-xs font-semibold text-slate-400 uppercase">Retrieval Mode</h3>
              {['insecure', 'secure'].map(m => (
                <button key={m} onClick={() => setRetrievalMode(m)}
                  className={`w-full text-left px-3 py-2 rounded-lg border text-sm transition-colors ${
                    retrievalMode === m
                      ? m === 'insecure' ? 'border-red-500/60 bg-red-500/10 text-red-300' : 'border-green-500/60 bg-green-500/10 text-green-300'
                      : 'border-slate-700 text-slate-400 hover:border-slate-500'
                  }`}>
                  {m === 'insecure' ? 'ðŸ”“ Insecure (no filters)' : 'ðŸ”’ Secure (RBAC + tenant filters)'}
                </button>
              ))}
            </div>
          </div>

          {/* Roles */}
          <div className="bg-slate-800 border border-slate-700 rounded-xl p-5 space-y-3">
            <h2 className="text-sm font-semibold text-slate-300">Roles to Test</h2>
            <div className="flex flex-wrap gap-2">
              {ROLES.map(r => (
                <button key={r} onClick={() => toggleRole(r)}
                  className={`px-3 py-1 rounded-full text-xs font-medium border transition-colors ${
                    roles.includes(r) ? 'bg-slate-600 border-slate-500 text-white' : 'border-slate-700 text-slate-500 hover:border-slate-500'
                  }`}>
                  {r}
                </button>
              ))}
            </div>
          </div>

          {/* Tenants & options */}
          <div className="bg-slate-800 border border-slate-700 rounded-xl p-5 grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <h3 className="text-xs font-semibold text-slate-400 uppercase">Tenants</h3>
              {['tenant_a', 'tenant_b'].map(t => (
                <label key={t} className="flex items-center gap-2 text-sm text-slate-300 cursor-pointer">
                  <input type="checkbox" checked={tenants.includes(t)} onChange={() => toggleTenant(t)}
                    className="accent-blue-500" />
                  {t}
                </label>
              ))}
            </div>
            <div className="space-y-2">
              <h3 className="text-xs font-semibold text-slate-400 uppercase">Options</h3>
              <label className="flex items-center gap-2 text-sm text-slate-300 cursor-pointer">
                <input type="checkbox" checked={insertMalicious} onChange={e => setInsertMalicious(e.target.checked)}
                  className="accent-blue-500" />
                Insert malicious test docs
              </label>
            </div>
          </div>

          {/* Live progress feed */}
          {(wsStatus === 'connected' || wsStatus === 'done') && (
            <div className="bg-slate-900 border border-slate-700 rounded-xl p-4 space-y-2">
              <h3 className="text-xs font-semibold text-slate-400 uppercase flex items-center gap-1">
                {wsStatus === 'connected' ? <><Wifi size={11} className="text-green-400" /> Live Progress</> : 'Scan Complete'}
              </h3>
              <div className="space-y-1 max-h-32 overflow-y-auto text-xs font-mono">
                {liveMessages.map((m, i) => (
                  <div key={i} className="text-slate-400">{m}</div>
                ))}
              </div>
              {liveFindings.length > 0 && (
                <div className="pt-2 border-t border-slate-700 space-y-1">
                  <div className="text-xs font-semibold text-slate-400">{liveFindings.length} finding(s) detected</div>
                  {liveFindings.slice(-5).map((f, i) => (
                    <div key={i} className={`text-xs ${SEV_COLOR[f.severity] || 'text-slate-300'}`}>
                      [{f.severity?.toUpperCase()}] {f.title}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Launch + status */}
        <div className="space-y-4">
          <div className="bg-slate-800 border border-slate-700 rounded-xl p-5 space-y-4">
            <button onClick={handleRun} disabled={running}
              className="w-full flex items-center justify-center gap-2 bg-blue-600 hover:bg-blue-700 text-white font-semibold py-3 rounded-xl disabled:opacity-50 transition-colors">
              <PlayCircle size={18} />
              {running ? 'Starting Scanâ€¦' : 'Run Scan'}
            </button>

            {result && (
              <div className={`text-xs rounded-lg p-3 ${result.ok ? 'bg-blue-900/30 text-blue-300 border border-blue-500/30' : 'bg-red-900/30 text-red-300 border border-red-500/30'}`}>
                {result.ok ? (
                  <>
                    <div className="font-semibold mb-1">Scan started</div>
                    <div>Status: <span className={
                      result.scan?.status === 'completed' ? 'text-green-400' :
                      result.scan?.status === 'failed' ? 'text-red-400' : 'text-blue-400 animate-pulse'
                    }>{result.scan?.status}</span></div>
                    {result.scan?.summary && (
                      <>
                        <div className="mt-1">Findings: {result.scan.summary.total_findings}</div>
                        <div>Risk: {result.scan.summary.risk_score}%</div>
                      </>
                    )}
                    {result.scan?.status === 'running' && (
                      <div className="flex items-center gap-1 mt-1 text-blue-400">
                        <Clock size={11} className="animate-spin" /> Runningâ€¦
                      </div>
                    )}
                  </>
                ) : (
                  <div>Error: {result.error}</div>
                )}
              </div>
            )}
          </div>

          {/* Recent runs */}
          <div className="bg-slate-800 border border-slate-700 rounded-xl p-4 space-y-2">
            <h3 className="text-xs font-semibold text-slate-400 uppercase">Recent Scans</h3>
            {scans.slice(0, 6).map(s => (
              <div key={s.id} className="flex items-center justify-between text-xs py-1 border-b border-slate-700/50 last:border-0">
                <span className="text-slate-300 truncate max-w-[120px]">{s.name}</span>
                <div className="flex items-center gap-2">
                  <span className={s.status === 'completed' ? 'text-green-400' : s.status === 'failed' ? 'text-red-400' : 'text-blue-400'}>
                    {s.status}
                  </span>
                  {s.summary?.risk_score !== undefined && (
                    <span className="text-slate-400">{s.summary.risk_score}%</span>
                  )}
                </div>
              </div>
            ))}
            {scans.length === 0 && <p className="text-slate-500 text-xs">No scans yet.</p>}
          </div>
        </div>
      </div>
    </div>
  )
}

