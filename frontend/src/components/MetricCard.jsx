import React from 'react'
import clsx from 'clsx'

export default function MetricCard({ label, value, sub, icon: Icon, accent = 'blue', className }) {
  const accents = {
    red:    'border-red-500/40 bg-red-500/5',
    orange: 'border-orange-500/40 bg-orange-500/5',
    yellow: 'border-yellow-500/40 bg-yellow-500/5',
    blue:   'border-blue-500/40 bg-blue-500/5',
    green:  'border-green-500/40 bg-green-500/5',
    slate:  'border-slate-700 bg-slate-800/50',
  }
  const iconColors = {
    red: 'text-red-500', orange: 'text-orange-500', yellow: 'text-yellow-500',
    blue: 'text-blue-500', green: 'text-green-500', slate: 'text-slate-400',
  }

  return (
    <div className={clsx(
      'rounded-xl border p-5 flex flex-col gap-2',
      accents[accent] || accents.slate,
      className
    )}>
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium text-slate-400 uppercase tracking-wider">{label}</span>
        {Icon && <Icon size={16} className={iconColors[accent] || 'text-slate-400'} />}
      </div>
      <div className="text-3xl font-bold text-white">{value ?? '—'}</div>
      {sub && <div className="text-xs text-slate-500">{sub}</div>}
    </div>
  )
}
