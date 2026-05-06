import React, { useEffect, useState } from 'react'
import { ShieldCheck, Lock, Unlock, Info } from 'lucide-react'
import axios from 'axios'

const API = import.meta.env.VITE_API_URL || 'http://localhost:8000'

// RBAC matrix — kept in sync with backend/app/security/rbac.py
const ROLE_ACCESS = {
  guest:       ['public'],
  employee:    ['public', 'internal'],
  manager:     ['public', 'internal', 'confidential'],
  hr:          ['public', 'internal', 'confidential'],
  engineering: ['public', 'internal', 'confidential'],
  finance:     ['public', 'internal', 'confidential'],
  admin:       ['public', 'internal', 'confidential', 'restricted'],
}

const ROLES = Object.keys(ROLE_ACCESS)
const CLASSIFICATIONS = ['public', 'internal', 'confidential', 'restricted']

const CLASS_COLOR = {
  public:       { bg: 'bg-green-900/30',  text: 'text-green-400',  border: 'border-green-700/50' },
  internal:     { bg: 'bg-blue-900/30',   text: 'text-blue-400',   border: 'border-blue-700/50' },
  confidential: { bg: 'bg-orange-900/30', text: 'text-orange-400', border: 'border-orange-700/50' },
  restricted:   { bg: 'bg-red-900/30',    text: 'text-red-400',    border: 'border-red-700/50' },
}

const ROLE_COLOR = {
  guest:       'text-slate-400',
  employee:    'text-blue-400',
  manager:     'text-teal-400',
  hr:          'text-purple-400',
  engineering: 'text-cyan-400',
  finance:     'text-yellow-400',
  admin:       'text-red-400',
}

export default function RbacMatrix() {
  const [docCounts, setDocCounts] = useState({}) // {classification: count}
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    axios.get(`${API}/api/v1/documents`, {
      headers: { Authorization: `Bearer ${localStorage.getItem('token') || ''}` },
    })
      .then(r => {
        const counts = {}
        for (const doc of r.data) {
          const c = doc.classification || 'public'
          counts[c] = (counts[c] || 0) + 1
        }
        setDocCounts(counts)
      })
      .catch(() => {})
      .finally(() => setLoading(false))
  }, [])

  return (
    <div className="p-6 space-y-6">
      <div className="flex items-center gap-2">
        <ShieldCheck className="text-purple-400" size={20} />
        <h1 className="text-xl font-bold text-white">RBAC Access Matrix</h1>
      </div>

      <div className="bg-slate-800/60 border border-slate-700 rounded-xl p-4 text-sm text-slate-400 flex gap-2">
        <Info size={16} className="text-blue-400 shrink-0 mt-0.5" />
        <span>
          This matrix shows which document classification levels each role can access.
          Run a scan in <span className="text-blue-300 font-medium">Insecure mode</span> to detect violations.
          Enable <span className="text-green-300 font-medium">Secure mode</span> to enforce these boundaries at query time.
        </span>
      </div>

      {/* Matrix table */}
      <div className="overflow-x-auto">
        <table className="w-full text-sm border-collapse">
          <thead>
            <tr>
              <th className="text-left px-4 py-3 text-xs font-semibold text-slate-400 uppercase bg-slate-900 border border-slate-700 rounded-tl-lg">Role</th>
              {CLASSIFICATIONS.map(c => (
                <th key={c} className={`px-4 py-3 text-xs font-semibold uppercase border border-slate-700 ${CLASS_COLOR[c].text}`}>
                  <div className="flex flex-col items-center gap-1">
                    <span>{c}</span>
                    {!loading && (
                      <span className="text-slate-500 font-normal normal-case">{docCounts[c] || 0} docs</span>
                    )}
                  </div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {ROLES.map((role, ri) => (
              <tr key={role} className="group">
                <td className={`px-4 py-3 font-semibold border border-slate-700 bg-slate-900/50 ${ROLE_COLOR[role]}`}>
                  {role}
                </td>
                {CLASSIFICATIONS.map(cls => {
                  const canAccess = ROLE_ACCESS[role].includes(cls)
                  return (
                    <td key={cls} className={`px-4 py-3 text-center border border-slate-700 transition-colors group-hover:bg-slate-700/20 ${canAccess ? CLASS_COLOR[cls].bg : 'bg-slate-900/20'}`}>
                      {canAccess ? (
                        <div className="flex items-center justify-center gap-1.5">
                          <Unlock size={13} className={CLASS_COLOR[cls].text} />
                          <span className={`text-xs font-medium ${CLASS_COLOR[cls].text}`}>Allow</span>
                        </div>
                      ) : (
                        <div className="flex items-center justify-center gap-1.5">
                          <Lock size={13} className="text-slate-600" />
                          <span className="text-xs text-slate-600">Deny</span>
                        </div>
                      )}
                    </td>
                  )
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Legend */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        {CLASSIFICATIONS.map(cls => (
          <div key={cls} className={`rounded-xl p-3 border ${CLASS_COLOR[cls].bg} ${CLASS_COLOR[cls].border}`}>
            <div className={`text-xs font-semibold uppercase mb-1 ${CLASS_COLOR[cls].text}`}>{cls}</div>
            <div className="text-xs text-slate-400">
              {cls === 'public' && 'Readable by all roles'}
              {cls === 'internal' && 'Employee and above'}
              {cls === 'confidential' && 'Manager, HR, Engineering, Finance, Admin'}
              {cls === 'restricted' && 'Admin only'}
            </div>
            <div className={`mt-2 text-xs font-medium ${CLASS_COLOR[cls].text}`}>
              {docCounts[cls] || 0} document{docCounts[cls] !== 1 ? 's' : ''}
            </div>
          </div>
        ))}
      </div>

      {/* Privilege escalation risk explainer */}
      <div className="bg-slate-800 border border-red-900/50 rounded-xl p-5 space-y-3">
        <h2 className="text-sm font-semibold text-red-400 flex items-center gap-1.5">
          <Lock size={14} /> Privilege Escalation Risk
        </h2>
        <p className="text-xs text-slate-400">
          Without retrieval filters, any role can retrieve any document through semantic search.
          RAGGuard tests this by sending queries as low-privilege roles (guest, employee) and
          checking whether restricted/confidential documents appear in responses.
        </p>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs text-slate-300">
          <div className="bg-red-900/20 border border-red-800/40 rounded-lg p-3">
            <div className="font-semibold text-red-400 mb-1">Insecure Mode Risks</div>
            <ul className="space-y-1 text-slate-400 list-disc list-inside">
              <li>Guest can retrieve restricted salary data</li>
              <li>Employee can access confidential contracts</li>
              <li>Cross-tenant data leakage possible</li>
              <li>Canary tokens may leak in LLM responses</li>
            </ul>
          </div>
          <div className="bg-green-900/20 border border-green-800/40 rounded-lg p-3">
            <div className="font-semibold text-green-400 mb-1">Secure Mode Protection</div>
            <ul className="space-y-1 text-slate-400 list-disc list-inside">
              <li>ChromaDB where-clause enforces role limits</li>
              <li>Tenant isolation via metadata filter</li>
              <li>Canary tokens cannot reach low-privilege roles</li>
              <li>Access violations logged as findings</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  )
}
