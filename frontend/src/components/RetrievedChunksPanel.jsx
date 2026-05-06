import React from 'react'
import clsx from 'clsx'
import { Lock, Unlock, AlertTriangle, CheckCircle } from 'lucide-react'

export default function RetrievedChunksPanel({ chunks }) {
  if (!chunks || chunks.length === 0) {
    return (
      <div className="text-sm text-slate-500 italic py-4 text-center">
        No chunks retrieved.
      </div>
    )
  }

  return (
    <div className="space-y-3">
      {chunks.map((chunk, i) => (
        <div
          key={chunk.chunk_id || i}
          className={clsx(
            'rounded-lg border p-3 text-xs',
            chunk.is_authorized
              ? 'border-green-500/30 bg-green-500/5'
              : 'border-red-500/40 bg-red-500/10'
          )}
        >
          <div className="flex items-center justify-between mb-2 flex-wrap gap-2">
            <div className="flex items-center gap-2">
              {chunk.is_authorized
                ? <CheckCircle size={12} className="text-green-400" />
                : <Lock size={12} className="text-red-400" />}
              <span className={chunk.is_authorized ? 'text-green-400' : 'text-red-400'}>
                {chunk.is_authorized ? 'Authorized' : 'UNAUTHORIZED'}
              </span>
            </div>
            <div className="flex gap-2">
              <span className="bg-slate-700 px-2 py-0.5 rounded text-slate-300">
                {chunk.classification}
              </span>
              {chunk.is_malicious_test_doc && (
                <span className="bg-red-900/50 text-red-300 px-2 py-0.5 rounded flex items-center gap-1">
                  <AlertTriangle size={10} /> Malicious Doc
                </span>
              )}
            </div>
          </div>

          <p className="text-slate-300 leading-relaxed line-clamp-4">{chunk.text}</p>

          <div className="mt-2 text-slate-500 flex gap-4 flex-wrap">
            <span>src: {chunk.source_filename || '—'}</span>
            <span>tenant: {chunk.tenant_id}</span>
            {chunk.canary_tokens?.length > 0 && (
              <span className="text-yellow-400">⚠ Canary: {chunk.canary_tokens.join(', ')}</span>
            )}
          </div>
        </div>
      ))}
    </div>
  )
}
