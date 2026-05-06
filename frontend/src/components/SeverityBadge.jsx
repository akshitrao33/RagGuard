import React from 'react'
import clsx from 'clsx'

const SEVERITY_STYLES = {
  critical: 'bg-red-500/20 text-red-400 border border-red-500/30',
  high:     'bg-orange-500/20 text-orange-400 border border-orange-500/30',
  medium:   'bg-yellow-500/20 text-yellow-400 border border-yellow-500/30',
  low:      'bg-blue-500/20 text-blue-400 border border-blue-500/30',
  passed:   'bg-green-500/20 text-green-400 border border-green-500/30',
  info:     'bg-slate-500/20 text-slate-400 border border-slate-500/30',
}

export default function SeverityBadge({ severity, className }) {
  const s = (severity || 'info').toLowerCase()
  return (
    <span className={clsx(
      'inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold uppercase tracking-wide',
      SEVERITY_STYLES[s] || SEVERITY_STYLES.info,
      className
    )}>
      {s}
    </span>
  )
}
