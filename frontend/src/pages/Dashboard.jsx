import React, { useEffect, useState } from 'react'
import { Shield, AlertTriangle, FileText, PlayCircle, TrendingUp } from 'lucide-react'
import {
  PieChart, Pie, Cell, Tooltip, ResponsiveContainer, BarChart, Bar, XAxis, YAxis
} from 'recharts'
import MetricCard from '../components/MetricCard'
import { getDocuments, getScanRuns, getFindings, seedDemo } from '../api'

const SEVERITY_COLORS = {
  critical: '#ef4444',
  high: '#f97316',
  medium: '#eab308',
  low: '#3b82f6',
}

export default function Dashboard() {
  const [docs, setDocs] = useState([])
  const [scans, setScans] = useState([])
  const [findings, setFindings] = useState([])
  const [seeding, setSeeding] = useState(false)
  const [seedMsg, setSeedMsg] = useState('')

  useEffect(() => {
    Promise.all([getDocuments(), getScanRuns(), getFindings()])
      .then(([d, s, f]) => {
        setDocs(d.data)
        setScans(s.data)
        setFindings(f.data)
      })
      .catch(() => {})
  }, [])

  const criticalCount = findings.filter(f => f.severity === 'critical').length
  const highCount = findings.filter(f => f.severity === 'high').length
  const mediumCount = findings.filter(f => f.severity === 'medium').length
  const lowCount = findings.filter(f => f.severity === 'low').length

  const lastScan = scans[0]
  const riskScore = lastScan?.summary?.risk_score ?? 0

  const pieData = [
    { name: 'Critical', value: criticalCount, color: SEVERITY_COLORS.critical },
    { name: 'High', value: highCount, color: SEVERITY_COLORS.high },
    { name: 'Medium', value: mediumCount, color: SEVERITY_COLORS.medium },
    { name: 'Low', value: lowCount, color: SEVERITY_COLORS.low },
  ].filter(d => d.value > 0)

  const barData = scans.slice(0, 6).reverse().map(s => ({
    name: s.name?.substring(0, 14) || s.scan_type,
    risk: s.summary?.risk_score ?? 0,
    findings: s.summary?.total_findings ?? 0,
  }))

  async function handleSeed() {
    setSeeding(true)
    setSeedMsg('')
    try {
      const res = await seedDemo()
      setSeedMsg(res.data.message)
      // Refresh data
      const [d, s, f] = await Promise.all([getDocuments(), getScanRuns(), getFindings()])
      setDocs(d.data); setScans(s.data); setFindings(f.data)
    } catch (e) {
      setSeedMsg('Seed failed: ' + (e.response?.data?.detail || e.message))
    }
    setSeeding(false)
  }

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <Shield className="text-red-500" size={24} /> RAGGuard
          </h1>
          <p className="text-slate-400 text-sm mt-1">RAG Security Scanner — Authorized Testing Only</p>
        </div>
        <button
          onClick={handleSeed}
          disabled={seeding}
          className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white text-sm rounded-lg font-medium disabled:opacity-50 transition-colors"
        >
          {seeding ? 'Seeding…' : 'Seed Demo Data'}
        </button>
      </div>

      {seedMsg && (
        <div className="bg-green-900/30 border border-green-500/40 text-green-300 text-sm rounded-lg px-4 py-3">
          {seedMsg}
        </div>
      )}

      {/* Metrics */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <MetricCard label="Documents" value={docs.length} icon={FileText} accent="slate" />
        <MetricCard label="Total Scans" value={scans.length} icon={PlayCircle} accent="blue" />
        <MetricCard label="Critical Findings" value={criticalCount} icon={AlertTriangle} accent="red" />
        <MetricCard label="High Findings" value={highCount} icon={TrendingUp} accent="orange" />
      </div>

      {/* Risk score + charts */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Risk score */}
        <div className="bg-slate-800 border border-slate-700 rounded-xl p-5">
          <h2 className="text-sm font-semibold text-slate-400 uppercase tracking-wide mb-4">Latest Risk Score</h2>
          <div className="flex items-center justify-center">
            <div className="relative w-32 h-32">
              <svg className="w-32 h-32 -rotate-90" viewBox="0 0 120 120">
                <circle cx="60" cy="60" r="50" fill="none" stroke="#1e293b" strokeWidth="12" />
                <circle
                  cx="60" cy="60" r="50" fill="none"
                  stroke={riskScore >= 70 ? '#ef4444' : riskScore >= 40 ? '#f97316' : riskScore >= 15 ? '#eab308' : '#22c55e'}
                  strokeWidth="12"
                  strokeDasharray={`${riskScore / 100 * 314} 314`}
                  strokeLinecap="round"
                />
              </svg>
              <div className="absolute inset-0 flex flex-col items-center justify-center">
                <span className="text-3xl font-bold text-white">{riskScore}%</span>
                <span className="text-xs text-slate-400">Risk</span>
              </div>
            </div>
          </div>
          {lastScan && (
            <div className="mt-4 text-xs text-slate-500 text-center">
              Last scan: {lastScan.name}
              <br />{lastScan.status}
            </div>
          )}
        </div>

        {/* Severity distribution pie */}
        <div className="bg-slate-800 border border-slate-700 rounded-xl p-5">
          <h2 className="text-sm font-semibold text-slate-400 uppercase tracking-wide mb-4">Severity Distribution</h2>
          {pieData.length > 0 ? (
            <ResponsiveContainer width="100%" height={160}>
              <PieChart>
                <Pie data={pieData} cx="50%" cy="50%" innerRadius={40} outerRadius={65} paddingAngle={3} dataKey="value">
                  {pieData.map((entry, i) => <Cell key={i} fill={entry.color} />)}
                </Pie>
                <Tooltip
                  contentStyle={{ background: '#1e293b', border: '1px solid #334155', borderRadius: 8, fontSize: 12 }}
                  labelStyle={{ color: '#94a3b8' }}
                />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-40 flex items-center justify-center text-slate-500 text-sm">No findings yet</div>
          )}
          <div className="flex flex-wrap gap-3 mt-2 justify-center">
            {pieData.map(d => (
              <div key={d.name} className="flex items-center gap-1 text-xs text-slate-400">
                <span className="w-2 h-2 rounded-full" style={{ background: d.color }} />
                {d.name}: {d.value}
              </div>
            ))}
          </div>
        </div>

        {/* Scan history bar */}
        <div className="bg-slate-800 border border-slate-700 rounded-xl p-5">
          <h2 className="text-sm font-semibold text-slate-400 uppercase tracking-wide mb-4">Scan Risk History</h2>
          {barData.length > 0 ? (
            <ResponsiveContainer width="100%" height={180}>
              <BarChart data={barData} barSize={14}>
                <XAxis dataKey="name" tick={{ fontSize: 10, fill: '#64748b' }} />
                <YAxis tick={{ fontSize: 10, fill: '#64748b' }} domain={[0, 100]} />
                <Tooltip contentStyle={{ background: '#1e293b', border: '1px solid #334155', borderRadius: 8, fontSize: 12 }} />
                <Bar dataKey="risk" fill="#ef4444" radius={[3, 3, 0, 0]} name="Risk %" />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-40 flex items-center justify-center text-slate-500 text-sm">No scans yet</div>
          )}
        </div>
      </div>

      {/* Recent scans */}
      {scans.length > 0 && (
        <div className="bg-slate-800 border border-slate-700 rounded-xl p-5">
          <h2 className="text-sm font-semibold text-slate-400 uppercase tracking-wide mb-4">Recent Scans</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-xs text-slate-500 border-b border-slate-700">
                  <th className="pb-2 font-medium">Name</th>
                  <th className="pb-2 font-medium">Type</th>
                  <th className="pb-2 font-medium">Mode</th>
                  <th className="pb-2 font-medium">Status</th>
                  <th className="pb-2 font-medium">Risk</th>
                  <th className="pb-2 font-medium">Findings</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-700/50">
                {scans.slice(0, 5).map(s => (
                  <tr key={s.id} className="text-slate-300 hover:bg-slate-700/30">
                    <td className="py-2">{s.name}</td>
                    <td className="py-2 text-slate-400">{s.scan_type}</td>
                    <td className="py-2 text-slate-400">{s.mode}</td>
                    <td className="py-2">
                      <span className={`px-2 py-0.5 rounded text-xs ${
                        s.status === 'completed' ? 'bg-green-900/40 text-green-400' :
                        s.status === 'running' ? 'bg-blue-900/40 text-blue-400' :
                        s.status === 'failed' ? 'bg-red-900/40 text-red-400' :
                        'bg-slate-700 text-slate-400'
                      }`}>{s.status}</span>
                    </td>
                    <td className="py-2">
                      <span className={`font-semibold ${
                        (s.summary?.risk_score ?? 0) >= 70 ? 'text-red-400' :
                        (s.summary?.risk_score ?? 0) >= 40 ? 'text-orange-400' : 'text-green-400'
                      }`}>{s.summary?.risk_score ?? '—'}%</span>
                    </td>
                    <td className="py-2 text-slate-400">{s.summary?.total_findings ?? '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}
