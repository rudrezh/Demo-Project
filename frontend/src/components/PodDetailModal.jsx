import { useEffect } from 'react'
import { usePodDetail } from '../hooks/usePolling'
import { getStatusColors, getLogSeverity, getLogSeverityStyle, formatBytes, timeAgo } from '../utils/helpers'
import MetricGauge from './MetricGauge'

/**
 * PodDetailModal
 * Full-screen modal showing logs, AI analysis, and action history for a pod
 */
export default function PodDetailModal({ pod, onClose }) {
  const { detail, loading, error } = usePodDetail(pod?.namespace, pod?.name)

  // Close on Escape key
  useEffect(() => {
    const handler = (e) => { if (e.key === 'Escape') onClose() }
    document.addEventListener('keydown', handler)
    return () => document.removeEventListener('keydown', handler)
  }, [onClose])

  // Prevent scroll when modal is open
  useEffect(() => {
    document.body.style.overflow = 'hidden'
    return () => { document.body.style.overflow = '' }
  }, [])

  if (!pod) return null

  const colors = getStatusColors(pod.status)
  const activePod = detail?.pod || pod
  const logs = detail?.logs || pod.error_logs || []
  const analysis = detail?.ai_analysis || pod.ai_analysis
  const actions = detail?.actions_taken || pod.actions_taken || []

  return (
    <div className="modal-backdrop animate-fade-in" onClick={onClose}>
      <div
        className="
          relative w-full max-w-3xl max-h-[90vh] rounded-2xl overflow-hidden
          bg-dark-800 border border-dark-500
          flex flex-col animate-slide-up
        "
        style={{ borderColor: `${colors.dot}30` }}
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header accent */}
        <div className="absolute top-0 left-0 right-0 h-px"
          style={{ background: `linear-gradient(90deg, transparent, ${colors.dot}, transparent)` }}
        />

        {/* Modal Header */}
        <div className="flex items-start justify-between p-5 border-b border-dark-500/50">
          <div>
            <div className="flex items-center gap-2.5 mb-1">
              <span
                className="w-3 h-3 rounded-full"
                style={{ backgroundColor: colors.dot, boxShadow: `0 0 8px ${colors.dot}` }}
              />
              <h2 className="text-base font-bold text-white font-jetbrains">
                {pod.name}
              </h2>
              {pod.is_protected && (
                <span className="px-2 py-0.5 rounded text-xs bg-purple-950/50 border border-purple-500/30 text-purple-400 font-bold">
                  🛡 Protected
                </span>
              )}
            </div>
            <div className="flex items-center gap-3 text-xs text-slate-500 font-jetbrains pl-5">
              <span>namespace: <span className="text-accent-cyan/70">{pod.namespace}</span></span>
              {pod.node_name && <span>node: <span className="text-slate-400">{pod.node_name}</span></span>}
              <span
                className="px-1.5 py-0.5 rounded font-semibold"
                style={{ color: colors.dot, backgroundColor: `${colors.dot}18` }}
              >
                {pod.status}
              </span>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-500 hover:text-slate-300 hover:bg-dark-600 transition-colors"
          >
            <svg width="18" height="18" viewBox="0 0 18 18" fill="currentColor">
              <path d="M4 4L14 14M14 4L4 14" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"/>
            </svg>
          </button>
        </div>

        {/* Scrollable Content */}
        <div className="overflow-y-auto flex-1">
          {loading && !detail ? (
            <div className="flex items-center justify-center py-16">
              <div className="text-center">
                <div className="w-8 h-8 border-2 border-dark-500 border-t-accent-cyan rounded-full ring-rotate mx-auto mb-3" />
                <p className="text-sm text-slate-500">Loading pod details...</p>
              </div>
            </div>
          ) : (
            <div className="p-5 space-y-6">

              {/* Metrics Section */}
              {!pod.is_protected && (
                <Section title="Metrics" icon="📊">
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    <MetricGauge label="CPU Usage" value={activePod.metrics?.cpu_percent ?? 0} unit="%" icon="⚡" />
                    <MetricGauge label="Memory Usage" value={activePod.metrics?.memory_percent ?? 0} unit="%" icon="💾" />
                    <div className="sm:col-span-2 grid grid-cols-2 sm:grid-cols-4 gap-3">
                      <MiniStat label="Mem Used" value={`${(activePod.metrics?.memory_mb ?? 0).toFixed(0)} MB`} />
                      <MiniStat label="Net RX" value={formatBytes(activePod.metrics?.network_rx_bytes ?? 0)} />
                      <MiniStat label="Net TX" value={formatBytes(activePod.metrics?.network_tx_bytes ?? 0)} />
                      <MiniStat label="Restarts" value={activePod.metrics?.restart_count ?? 0} highlight={activePod.metrics?.restart_count > 3} />
                    </div>
                  </div>
                </Section>
              )}

              {/* AI Analysis */}
              <Section title="AI Analysis" icon="🤖" badge={analysis ? 'Gemini' : null}>
                {analysis ? (
                  <div className="space-y-3">
                    <AnalysisRow
                      label="Root Cause"
                      value={analysis.root_cause}
                      color="text-red-300"
                      icon="🔍"
                    />
                    <AnalysisRow
                      label="Impact"
                      value={analysis.impact}
                      color="text-orange-300"
                      icon="💥"
                    />
                    <AnalysisRow
                      label="Possible Fix"
                      value={analysis.possible_fix}
                      color="text-green-300"
                      icon="🔧"
                    />
                    {analysis.analyzed_at && (
                      <p className="text-xs text-slate-600 font-jetbrains pt-1">
                        Analyzed {timeAgo(analysis.analyzed_at)}
                      </p>
                    )}
                  </div>
                ) : (
                  <EmptyState message="No AI analysis available — no error logs detected" />
                )}
              </Section>

              {/* Error Logs */}
              <Section title="Error Logs" icon="📋" badge={logs.length > 0 ? `${logs.length} entries` : null}>
                {logs.length > 0 ? (
                  <div className="space-y-1.5 max-h-60 overflow-y-auto">
                    {logs.map((log, idx) => {
                      const severity = getLogSeverity(log)
                      const style = getLogSeverityStyle(severity)
                      return (
                        <div
                          key={idx}
                          className={`log-line ${style.text} ${style.bg} ${style.border}`}
                        >
                          <code className="text-xs break-all whitespace-pre-wrap leading-relaxed">
                            {log}
                          </code>
                        </div>
                      )
                    })}
                  </div>
                ) : (
                  <EmptyState message="✅ No error logs detected — pod is operating normally" green />
                )}
              </Section>

              {/* Self-Healing Actions */}
              <Section title="Self-Healing Actions" icon="🔧" badge={actions.length > 0 ? `${actions.length} total` : null}>
                {actions.length > 0 ? (
                  <div className="space-y-2 max-h-48 overflow-y-auto">
                    {[...actions].reverse().map((action, idx) => (
                      <ActionRow key={idx} action={action} />
                    ))}
                  </div>
                ) : (
                  <EmptyState message="No automated actions have been taken for this pod" />
                )}
              </Section>

            </div>
          )}

          {error && (
            <div className="mx-5 mb-5 p-3 rounded-lg bg-red-950/30 border border-red-500/30">
              <p className="text-xs text-red-400">{error}</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

// ─── Sub-components ───────────────────────────────────

function Section({ title, icon, badge, children }) {
  return (
    <div>
      <div className="flex items-center gap-2 mb-3">
        <span className="text-sm">{icon}</span>
        <h3 className="text-sm font-semibold text-slate-200 tracking-wide">{title}</h3>
        {badge && (
          <span className="px-1.5 py-0.5 rounded text-xs bg-dark-600 border border-dark-500 text-slate-400 font-jetbrains">
            {badge}
          </span>
        )}
      </div>
      <div className="bg-dark-900/60 rounded-xl p-4 border border-dark-500/40">
        {children}
      </div>
    </div>
  )
}

function MiniStat({ label, value, highlight = false }) {
  return (
    <div className="bg-dark-700/50 rounded-lg px-3 py-2">
      <p className="text-xs text-slate-500 mb-0.5">{label}</p>
      <p className={`text-sm font-bold font-jetbrains ${highlight ? 'text-status-warning' : 'text-slate-200'}`}>
        {value}
      </p>
    </div>
  )
}

function AnalysisRow({ label, value, color, icon }) {
  return (
    <div className="flex gap-3">
      <span className="text-sm flex-shrink-0 mt-0.5">{icon}</span>
      <div>
        <p className="text-xs text-slate-500 font-semibold uppercase tracking-wider mb-0.5">{label}</p>
        <p className={`text-sm ${color} leading-relaxed`}>{value}</p>
      </div>
    </div>
  )
}

function ActionRow({ action }) {
  const typeColors = {
    restart: { color: 'text-orange-400', bg: 'bg-orange-950/40', border: 'border-orange-500/30', icon: '🔄' },
    scale: { color: 'text-blue-400', bg: 'bg-blue-950/40', border: 'border-blue-500/30', icon: '⚖️' },
    alert: { color: 'text-yellow-400', bg: 'bg-yellow-950/40', border: 'border-yellow-500/30', icon: '🔔' },
    skipped: { color: 'text-slate-400', bg: 'bg-slate-900/40', border: 'border-slate-600/30', icon: '⏭️' },
  }
  const style = typeColors[action.action_type] || typeColors.alert

  return (
    <div className={`flex items-start gap-2.5 p-2.5 rounded-lg border ${style.bg} ${style.border}`}>
      <span className="text-sm flex-shrink-0">{style.icon}</span>
      <div className="min-w-0 flex-1">
        <div className="flex items-center gap-2 mb-0.5">
          <span className={`text-xs font-bold uppercase font-jetbrains ${style.color}`}>
            {action.action_type}
          </span>
          <span className={`text-xs px-1.5 rounded font-semibold ${action.success ? 'text-green-400 bg-green-950/50' : 'text-red-400 bg-red-950/50'}`}>
            {action.success ? 'SUCCESS' : 'FAILED'}
          </span>
        </div>
        <p className="text-xs text-slate-300 leading-relaxed">{action.reason}</p>
        {action.error_message && (
          <p className="text-xs text-red-400 mt-1">{action.error_message}</p>
        )}
        <p className="text-xs text-slate-600 font-jetbrains mt-1">
          {timeAgo(action.timestamp)}
        </p>
      </div>
    </div>
  )
}

function EmptyState({ message, green = false }) {
  return (
    <div className="text-center py-4">
      <p className={`text-sm ${green ? 'text-green-400/70' : 'text-slate-500'}`}>
        {message}
      </p>
    </div>
  )
}
