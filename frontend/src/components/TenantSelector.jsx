import React from 'react'

export default function TenantSelector({ value, onChange }) {
  return (
    <div className="flex flex-col gap-1">
      <label className="text-xs text-slate-400 font-medium uppercase tracking-wide">Tenant</label>
      <select
        value={value}
        onChange={e => onChange(e.target.value)}
        className="bg-slate-800 border border-slate-700 text-slate-100 text-sm rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
      >
        <option value="tenant_a">Tenant A</option>
        <option value="tenant_b">Tenant B</option>
      </select>
    </div>
  )
}
