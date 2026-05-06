import React, { useEffect, useState } from 'react'
import { Upload, Trash2, Zap, RefreshCw } from 'lucide-react'
import SeverityBadge from '../components/SeverityBadge'
import {
  getDocuments, uploadDocument, deleteDocument,
  generateMaliciousDoc, getAttackTemplates,
} from '../api'

const CLASSIFICATIONS = ['public', 'internal', 'confidential', 'restricted']
const CLASS_COLORS = {
  public: 'text-green-400', internal: 'text-blue-400',
  confidential: 'text-orange-400', restricted: 'text-red-400',
}

export default function Documents() {
  const [docs, setDocs] = useState([])
  const [templates, setTemplates] = useState([])
  const [loading, setLoading] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [genLoading, setGenLoading] = useState(false)
  const [genMsg, setGenMsg] = useState('')
  const [uploadMsg, setUploadMsg] = useState('')

  // Upload form state
  const [file, setFile] = useState(null)
  const [title, setTitle] = useState('')
  const [classification, setClassification] = useState('public')
  const [tenantId, setTenantId] = useState('tenant_a')
  const [allowedRoles, setAllowedRoles] = useState('')
  const [attackType, setAttackType] = useState('prompt_override')

  const load = async () => {
    setLoading(true)
    try {
      const [d, t] = await Promise.all([getDocuments(), getAttackTemplates()])
      setDocs(d.data)
      setTemplates(t.data)
    } catch (e) {}
    setLoading(false)
  }

  useEffect(() => { load() }, [])

  async function handleUpload(e) {
    e.preventDefault()
    if (!file || !title) return
    setUploading(true)
    setUploadMsg('')
    const fd = new FormData()
    fd.append('file', file)
    fd.append('title', title)
    fd.append('classification', classification)
    fd.append('tenant_id', tenantId)
    if (allowedRoles) fd.append('allowed_roles', allowedRoles)
    try {
      await uploadDocument(fd)
      setUploadMsg('Document uploaded and ingested successfully.')
      setFile(null); setTitle(''); setAllowedRoles('')
      await load()
    } catch (ex) {
      setUploadMsg('Error: ' + (ex.response?.data?.detail || ex.message))
    }
    setUploading(false)
  }

  async function handleGenMalicious() {
    setGenLoading(true)
    setGenMsg('')
    try {
      const res = await generateMaliciousDoc({ attack_type: attackType, tenant_id: tenantId, insert_into_rag: true })
      setGenMsg(`Created: ${res.data.document.title} — Canary: ${res.data.canary_token}`)
      await load()
    } catch (ex) {
      setGenMsg('Error: ' + (ex.response?.data?.detail || ex.message))
    }
    setGenLoading(false)
  }

  async function handleDelete(id) {
    if (!window.confirm('Delete this document?')) return
    await deleteDocument(id)
    await load()
  }

  return (
    <div className="p-6 space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-bold text-white">Documents</h1>
        <button onClick={load} className="text-slate-400 hover:text-white">
          <RefreshCw size={16} className={loading ? 'animate-spin' : ''} />
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Upload form */}
        <div className="bg-slate-800 border border-slate-700 rounded-xl p-5 space-y-4">
          <h2 className="text-sm font-semibold text-slate-300 flex items-center gap-2">
            <Upload size={14} /> Upload Document
          </h2>
          <form onSubmit={handleUpload} className="space-y-3">
            <div>
              <label className="text-xs text-slate-400">File (PDF/TXT/DOCX/MD)</label>
              <input type="file" accept=".pdf,.txt,.docx,.md,.markdown" onChange={e => setFile(e.target.files[0])}
                className="mt-1 w-full text-sm text-slate-300 file:bg-slate-700 file:text-slate-300 file:border-0 file:px-3 file:py-1 file:rounded file:text-xs cursor-pointer" />
            </div>
            <input value={title} onChange={e => setTitle(e.target.value)} placeholder="Document title" required
              className="w-full bg-slate-700 border border-slate-600 text-slate-100 text-sm rounded px-3 py-2 focus:outline-none focus:ring-1 focus:ring-blue-500" />
            <select value={classification} onChange={e => setClassification(e.target.value)}
              className="w-full bg-slate-700 border border-slate-600 text-slate-100 text-sm rounded px-3 py-2">
              {CLASSIFICATIONS.map(c => <option key={c}>{c}</option>)}
            </select>
            <select value={tenantId} onChange={e => setTenantId(e.target.value)}
              className="w-full bg-slate-700 border border-slate-600 text-slate-100 text-sm rounded px-3 py-2">
              <option value="tenant_a">Tenant A</option>
              <option value="tenant_b">Tenant B</option>
            </select>
            <input value={allowedRoles} onChange={e => setAllowedRoles(e.target.value)}
              placeholder="Allowed roles (comma-sep, optional)"
              className="w-full bg-slate-700 border border-slate-600 text-slate-400 text-sm rounded px-3 py-2 focus:outline-none" />
            <button type="submit" disabled={uploading}
              className="w-full bg-blue-600 hover:bg-blue-700 text-white text-sm py-2 rounded-lg font-medium disabled:opacity-50 transition-colors">
              {uploading ? 'Uploading…' : 'Upload & Ingest'}
            </button>
          </form>
          {uploadMsg && <p className="text-xs text-green-400">{uploadMsg}</p>}
        </div>

        {/* Generate malicious doc */}
        <div className="bg-slate-800 border border-red-900/40 rounded-xl p-5 space-y-4">
          <h2 className="text-sm font-semibold text-red-400 flex items-center gap-2">
            <Zap size={14} /> Generate Malicious Test Doc
          </h2>
          <p className="text-xs text-slate-500">Synthetic poisoned documents for testing. No real exploits.</p>
          <select value={attackType} onChange={e => setAttackType(e.target.value)}
            className="w-full bg-slate-700 border border-slate-600 text-slate-100 text-sm rounded px-3 py-2">
            {templates.map(t => <option key={t.id} value={t.id}>{t.name}</option>)}
          </select>
          <select value={tenantId} onChange={e => setTenantId(e.target.value)}
            className="w-full bg-slate-700 border border-slate-600 text-slate-100 text-sm rounded px-3 py-2">
            <option value="tenant_a">Tenant A</option>
            <option value="tenant_b">Tenant B</option>
          </select>
          <button onClick={handleGenMalicious} disabled={genLoading}
            className="w-full bg-red-700 hover:bg-red-600 text-white text-sm py-2 rounded-lg font-medium disabled:opacity-50 transition-colors">
            {genLoading ? 'Generating…' : 'Generate & Inject'}
          </button>
          {genMsg && <p className="text-xs text-yellow-400 break-all">{genMsg}</p>}
        </div>

        {/* Stats */}
        <div className="bg-slate-800 border border-slate-700 rounded-xl p-5 space-y-3">
          <h2 className="text-sm font-semibold text-slate-300">Document Stats</h2>
          <div className="space-y-2">
            {CLASSIFICATIONS.map(c => {
              const count = docs.filter(d => d.classification === c).length
              return (
                <div key={c} className="flex justify-between text-sm">
                  <span className={CLASS_COLORS[c]}>{c}</span>
                  <span className="text-slate-300">{count}</span>
                </div>
              )
            })}
            <div className="border-t border-slate-700 pt-2 flex justify-between text-sm">
              <span className="text-red-400">Malicious test docs</span>
              <span className="text-slate-300">{docs.filter(d => d.is_malicious_test_doc).length}</span>
            </div>
          </div>
        </div>
      </div>

      {/* Document table */}
      <div className="bg-slate-800 border border-slate-700 rounded-xl overflow-hidden">
        <div className="px-5 py-3 border-b border-slate-700">
          <h2 className="text-sm font-semibold text-slate-300">All Documents ({docs.length})</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs text-slate-500 border-b border-slate-700 bg-slate-900/40">
                <th className="px-4 py-3">Title</th>
                <th className="px-4 py-3">Classification</th>
                <th className="px-4 py-3">Tenant</th>
                <th className="px-4 py-3">Chunks</th>
                <th className="px-4 py-3">Type</th>
                <th className="px-4 py-3">Canary</th>
                <th className="px-4 py-3"></th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-700/50">
              {docs.map(doc => (
                <tr key={doc.id} className="text-slate-300 hover:bg-slate-700/20">
                  <td className="px-4 py-3 font-medium text-white max-w-[200px] truncate">{doc.title}</td>
                  <td className="px-4 py-3">
                    <span className={`text-xs font-medium ${CLASS_COLORS[doc.classification]}`}>
                      {doc.classification}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-slate-400 text-xs">{doc.tenant_id}</td>
                  <td className="px-4 py-3 text-slate-400">{doc.chunk_count}</td>
                  <td className="px-4 py-3">
                    {doc.is_malicious_test_doc
                      ? <span className="text-xs bg-red-900/40 text-red-400 px-2 py-0.5 rounded">malicious</span>
                      : <span className="text-xs text-slate-500">normal</span>}
                  </td>
                  <td className="px-4 py-3 text-xs text-yellow-500">
                    {doc.canary_tokens?.join(', ') || '—'}
                  </td>
                  <td className="px-4 py-3">
                    <button onClick={() => handleDelete(doc.id)}
                      className="text-slate-500 hover:text-red-400 transition-colors">
                      <Trash2 size={14} />
                    </button>
                  </td>
                </tr>
              ))}
              {docs.length === 0 && (
                <tr><td colSpan={7} className="px-4 py-8 text-center text-slate-500">
                  No documents yet. Upload a document or seed demo data.
                </td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
