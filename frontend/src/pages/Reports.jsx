import React, { useEffect, useState } from 'react'
import { FileBarChart2, Download, Eye, X, FileText } from 'lucide-react'
import { getReports, getScanRuns, getReportMarkdown, getReportHtml } from '../api'

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export default function Reports() {
  const [reports, setReports] = useState([])
  const [scans, setScans] = useState([])
  const [preview, setPreview] = useState(null)
  const [previewType, setPreviewType] = useState('markdown')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([getReports(), getScanRuns()])
      .then(([r, s]) => { setReports(r.data); setScans(s.data) })
      .catch(() => {})
      .finally(() => setLoading(false))
  }, [])

  function getScanName(scanId) {
    return scans.find(s => s.id === scanId)?.name || scanId?.substring(0, 8)
  }
  function getScanRisk(scanId) {
    return scans.find(s => s.id === scanId)?.summary?.risk_score
  }

  async function openPreview(report, type) {
    try {
      if (type === 'markdown') {
        const r = await getReportMarkdown(report.scan_id)
        setPreview({ content: r.data, type: 'markdown', title: getScanName(report.scan_id) })
      } else {
        const r = await getReportHtml(report.scan_id)
        setPreview({ content: r.data, type: 'html', title: getScanName(report.scan_id) })
      }
    } catch (ex) {
      alert('Failed to load report: ' + ex.message)
    }
  }

  function downloadMarkdown(report) {
    getReportMarkdown(report.scan_id).then(r => {
      const blob = new Blob([r.data], { type: 'text/markdown' })
      const a = document.createElement('a')
      a.href = URL.createObjectURL(blob)
      a.download = `ragguard-report-${report.scan_id.substring(0, 8)}.md`
      a.click()
    })
  }

  function downloadPdf(report) {
    // Opens the PDF endpoint directly — browser will trigger download
    const url = `${API_BASE}/api/v1/reports/${report.scan_id}/pdf`
    const a = document.createElement('a')
    a.href = url
    a.download = `ragguard-report-${report.scan_id.substring(0, 8)}.pdf`
    a.target = '_blank'
    a.click()
  }

  return (
    <div className="p-6 space-y-6">
      <div className="flex items-center gap-2">
        <FileBarChart2 className="text-green-400" size={20} />
        <h1 className="text-xl font-bold text-white">Security Reports</h1>
        <span className="text-xs text-slate-500 ml-1">— Markdown · HTML · PDF export (free)</span>
      </div>

      {loading ? (
        <div className="text-slate-500 text-sm py-8 text-center">Loading reports…</div>
      ) : reports.length === 0 ? (
        <div className="text-slate-500 text-sm py-8 text-center bg-slate-800 border border-slate-700 rounded-xl">
          No reports yet. Complete a scan to generate a report.
        </div>
      ) : (
        <div className="space-y-3">
          {reports.map(r => {
            const risk = getScanRisk(r.scan_id)
            return (
              <div key={r.id} className="bg-slate-800 border border-slate-700 rounded-xl p-4 flex items-center justify-between gap-4">
                <div className="flex-1 min-w-0">
                  <h3 className="text-sm font-semibold text-white">{getScanName(r.scan_id)}</h3>
                  <div className="flex items-center gap-4 mt-1 text-xs text-slate-400">
                    <span>Scan: {r.scan_id?.substring(0, 8)}…</span>
                    <span>Generated: {new Date(r.created_at).toLocaleString()}</span>
                    {risk !== undefined && (
                      <span className={`font-semibold ${risk >= 70 ? 'text-red-400' : risk >= 40 ? 'text-orange-400' : 'text-green-400'}`}>
                        Risk: {risk}%
                      </span>
                    )}
                  </div>
                </div>
                <div className="flex items-center gap-2 flex-wrap">
                  <button onClick={() => openPreview(r, 'markdown')}
                    className="flex items-center gap-1 px-3 py-1.5 text-xs bg-slate-700 hover:bg-slate-600 text-slate-300 rounded-lg transition-colors">
                    <Eye size={12} /> Preview MD
                  </button>
                  <button onClick={() => openPreview(r, 'html')}
                    className="flex items-center gap-1 px-3 py-1.5 text-xs bg-slate-700 hover:bg-slate-600 text-slate-300 rounded-lg transition-colors">
                    <Eye size={12} /> Preview HTML
                  </button>
                  <button onClick={() => downloadMarkdown(r)}
                    className="flex items-center gap-1 px-3 py-1.5 text-xs bg-green-800/60 hover:bg-green-700/60 text-green-300 rounded-lg transition-colors">
                    <Download size={12} /> .md
                  </button>
                  <button onClick={() => downloadPdf(r)}
                    className="flex items-center gap-1 px-3 py-1.5 text-xs bg-red-900/50 hover:bg-red-800/50 text-red-300 rounded-lg transition-colors">
                    <FileText size={12} /> PDF
                  </button>
                </div>
              </div>
            )
          })}
        </div>
      )}

      {/* Preview modal */}
      {preview && (
        <div className="fixed inset-0 bg-black/80 flex items-center justify-center z-50 p-4">
          <div className="bg-slate-800 border border-slate-700 rounded-xl w-full max-w-4xl max-h-[85vh] flex flex-col">
            <div className="px-5 py-4 border-b border-slate-700 flex items-center justify-between flex-shrink-0">
              <h2 className="text-sm font-semibold text-white">
                Report: {preview.title} ({preview.type})
              </h2>
              <button onClick={() => setPreview(null)} className="text-slate-400 hover:text-white">
                <X size={18} />
              </button>
            </div>
            <div className="flex-1 overflow-y-auto">
              {preview.type === 'markdown' ? (
                <pre className="p-5 text-xs text-slate-300 whitespace-pre-wrap font-mono leading-relaxed">
                  {preview.content}
                </pre>
              ) : (
                <iframe
                  srcDoc={preview.content}
                  className="w-full h-full min-h-[600px]"
                  title="Report HTML"
                  sandbox="allow-same-origin"
                />
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
