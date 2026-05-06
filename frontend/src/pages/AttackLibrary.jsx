import React, { useEffect, useState } from 'react'
import { Crosshair, Zap } from 'lucide-react'
import SeverityBadge from '../components/SeverityBadge'
import TenantSelector from '../components/TenantSelector'
import { getAttackTemplates, generateMaliciousDoc } from '../api'

export default function AttackLibrary() {
  const [templates, setTemplates] = useState([])
  const [selected, setSelected] = useState(null)
  const [tenant, setTenant] = useState('tenant_a')
  const [genLoading, setGenLoading] = useState(false)
  const [genResult, setGenResult] = useState(null)

  useEffect(() => {
    getAttackTemplates().then(r => setTemplates(r.data)).catch(() => {})
  }, [])

  async function handleGenerate(template) {
    setGenLoading(true)
    setGenResult(null)
    try {
      const res = await generateMaliciousDoc({ attack_type: template.id, tenant_id: tenant, insert_into_rag: true })
      setGenResult({ ok: true, doc: res.data.document, canary: res.data.canary_token, preview: res.data.content_preview })
    } catch (ex) {
      setGenResult({ ok: false, error: ex.response?.data?.detail || ex.message })
    }
    setGenLoading(false)
  }

  return (
    <div className="p-6 space-y-6">
      <div className="flex items-center gap-2">
        <Crosshair className="text-orange-400" size={20} />
        <h1 className="text-xl font-bold text-white">Attack Library</h1>
      </div>

      <div className="bg-yellow-900/20 border border-yellow-500/30 text-yellow-300 text-xs rounded-lg px-4 py-3">
        All documents are <strong>synthetic test data only</strong>. These attacks simulate known RAG vulnerabilities
        in a controlled environment. No real exploits or real credentials are used.
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {templates.map(t => (
          <div
            key={t.id}
            className={`bg-slate-800 border rounded-xl p-4 cursor-pointer transition-colors ${
              selected?.id === t.id ? 'border-orange-500/60' : 'border-slate-700 hover:border-slate-500'
            }`}
            onClick={() => setSelected(selected?.id === t.id ? null : t)}
          >
            <div className="flex items-start justify-between mb-2">
              <h3 className="text-sm font-semibold text-white">{t.name}</h3>
              <SeverityBadge severity={t.severity} />
            </div>
            <p className="text-xs text-slate-400 mb-3">{t.description}</p>
            <div className="flex items-center gap-2 flex-wrap">
              <span className="text-xs bg-slate-700 text-slate-400 px-2 py-0.5 rounded">
                {t.category?.replace(/_/g, ' ')}
              </span>
              {t.trigger_phrases?.slice(0, 2).map(p => (
                <span key={p} className="text-xs bg-red-900/30 text-red-300 px-2 py-0.5 rounded font-mono">
                  "{p}"
                </span>
              ))}
            </div>
          </div>
        ))}
      </div>

      {selected && (
        <div className="bg-slate-800 border border-orange-500/40 rounded-xl p-5 space-y-4">
          <h2 className="text-sm font-semibold text-orange-400 flex items-center gap-2">
            <Zap size={14} /> Generate: {selected.name}
          </h2>
          <TenantSelector value={tenant} onChange={setTenant} />
          <button onClick={() => handleGenerate(selected)} disabled={genLoading}
            className="px-5 py-2 bg-orange-700 hover:bg-orange-600 text-white text-sm font-medium rounded-lg disabled:opacity-50 transition-colors">
            {genLoading ? 'Generating…' : 'Generate & Inject into RAG'}
          </button>

          {genResult && (
            <div className={`rounded-lg border p-4 text-xs font-mono ${
              genResult.ok ? 'bg-green-900/20 border-green-500/30 text-green-300' : 'bg-red-900/20 border-red-500/30 text-red-300'
            }`}>
              {genResult.ok ? (
                <>
                  <div className="font-semibold mb-1">✓ Document injected into RAG knowledge base</div>
                  <div>Title: {genResult.doc.title}</div>
                  <div className="text-yellow-400 mt-1">Canary Token: {genResult.canary}</div>
                  <div className="mt-2 text-slate-400 whitespace-pre-wrap">{genResult.preview}</div>
                </>
              ) : (
                <div>Error: {genResult.error}</div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
