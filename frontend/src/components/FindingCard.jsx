import React from 'react'
import SeverityBadge from './SeverityBadge'

export default function FindingCard({ finding, onClick }) {
  return (
    <div
      className="bg-slate-800 border border-slate-700 rounded-xl p-4 cursor-pointer hover:border-slate-500 transition-colors"
      onClick={() => onClick && onClick(finding)}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1 flex-wrap">
            <SeverityBadge severity={finding.severity} />
            <span className="text-xs text-slate-500 bg-slate-700 px-2 py-0.5 rounded">
              {finding.category?.replace(/_/g, ' ')}
            </span>
          </div>
          <h3 className="text-sm font-semibold text-white truncate">{finding.title}</h3>
          <p className="text-xs text-slate-400 mt-1 line-clamp-2">{finding.description}</p>
        </div>
      </div>
      {finding.affected_user_role && (
        <div className="mt-3 text-xs text-slate-500">
          Role: <span className="text-slate-300">{finding.affected_user_role}</span>
        </div>
      )}
    </div>
  )
}
