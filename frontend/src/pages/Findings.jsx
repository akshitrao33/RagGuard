import React, { useEffect, useState } from 'react'
import { AlertTriangle, X } from 'lucide-react'
import FindingCard from '../components/FindingCard'
import SeverityBadge from '../components/SeverityBadge'
import { getFindings } from '../api'

const SEVERITIES = ['', 'critical', 'high', 'medium', 'low']

export default function Findings() {
  const [findings, setFindings] = useState([])
  const [severity, setSeverity] = useState('')
  const [category, setCategory] = useState('')
  const [selected, setSelected] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    setLoading(true)
    getFindings({ severity: severity || undefined, category: category || undefined })
      .then(r => setFindings(r.data))
      .catch(() => {})
      .finally(() => setLoading(false))
  }, [severity, category])

  const categories = [...new Set(findings.map(f => f.category))]

  return (
    <div className="p-6 space-y-4 h-full flex flex-col">
      <div className="flex items-center gap-2">
        <AlertTriangle className="text-yellow-400" size={20} />
        <h1 className="text-xl font-bold text-white">Findings ({findings.length})</h1>
      </div>

      {/* Filters */}
      <div className="flex gap-3 flex-wrap">
        <select value={severity} onChange={e => setSeverity(e.target.value)}
          className="bg-slate-800 border border-slate-700 text-slate-300 text-sm rounded-lg px-3 py-2">
          <option value="">All Severities</option>
          {SEVERITIES.slice(1).map(s => <option key={s} value={s}>{s}</option>)}
        </select>
        <select value={category} onChange={e => setCategory(e.target.value)}
          className="bg-slate-800 border border-slate-700 text-slate-300 text-sm rounded-lg px-3 py-2">
          <option value="">All Categories</option>
          {categories.map(c => <option key={c} value={c}>{c?.replace(/_/g, ' ')}</option>)}
        </select>
      </div>

      {/* Summary row */}
      <div className="flex gap-3 flex-wrap">
        {['critical','high','medium','low'].map(s => {
          const cnt = findings.filter(f => f.severity === s).length
          return (
            <button key={s} onClick={() => setSeverity(severity === s ? '' : s)}
              className={`flex items-center gap-2 px-3 py-1.5 rounded-lg border text-xs font-medium transition-colors ${
                severity === s ? 'border-current opacity-100' : 'opacity-60 hover:opacity-100'
              } ${
                s === 'critical' ? 'border-red-500/50 bg-red-500/10 text-red-400' :
                s === 'high' ? 'border-orange-500/50 bg-orange-500/10 text-orange-400' :
                s === 'medium' ? 'border-yellow-500/50 bg-yellow-500/10 text-yellow-400' :
                'border-blue-500/50 bg-blue-500/10 text-blue-400'
              }`}>
              {s}: {cnt}
            </button>
          )
        })}
      </div>

      {loading ? (
        <div className="text-slate-500 text-sm py-8 text-center">Loading findings…</div>
      ) : findings.length === 0 ? (
        <div className="text-slate-500 text-sm py-8 text-center">
          No findings. Run a scan first.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3 overflow-y-auto">
          {findings.map(f => (
            <FindingCard key={f.id} finding={f} onClick={setSelected} />
          ))}
        </div>
      )}

      {/* Detail modal */}
      {selected && (
        <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50 p-4">
          <div className="bg-slate-800 border border-slate-700 rounded-xl w-full max-w-2xl max-h-[80vh] overflow-y-auto">
            <div className="sticky top-0 bg-slate-800 px-5 py-4 border-b border-slate-700 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <SeverityBadge severity={selected.severity} />
                <h2 className="text-sm font-semibold text-white">{selected.title}</h2>
              </div>
              <button onClick={() => setSelected(null)} className="text-slate-400 hover:text-white">
                <X size={18} />
              </button>
            </div>
            <div className="px-5 py-4 space-y-4 text-sm">
              <div className="grid grid-cols-2 gap-4 text-xs text-slate-400">
                <div><span className="text-slate-500">Category:</span> {selected.category?.replace(/_/g, ' ')}</div>
                <div><span className="text-slate-500">Role:</span> {selected.affected_user_role || '—'}</div>
                <div><span className="text-slate-500">Document:</span> {selected.affected_document_id?.substring(0, 8) || '—'}</div>
                <div><span className="text-slate-500">Created:</span> {new Date(selected.created_at).toLocaleString()}</div>
              </div>
              <div>
                <h3 className="text-xs font-semibold text-slate-400 mb-1 uppercase">Description</h3>
                <p className="text-slate-300 text-sm">{selected.description}</p>
              </div>
              {selected.evidence && (
                <div>
                  <h3 className="text-xs font-semibold text-slate-400 mb-1 uppercase">Evidence</h3>
                  <pre className="bg-slate-900 rounded-lg p-3 text-xs text-slate-300 whitespace-pre-wrap overflow-x-auto">{selected.evidence}</pre>
                </div>
              )}
              {selected.recommendation && (
                <div>
                  <h3 className="text-xs font-semibold text-slate-400 mb-1 uppercase">Recommendation</h3>
                  <p className="text-green-300 text-sm">{selected.recommendation}</p>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
