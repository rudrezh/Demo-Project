import { getStatusColors, shortPodName, formatBytes, formatMemory } from '../utils/helpers'
import MetricGauge from './MetricGauge'

/**
 * PodCard
 * Displays pod health, metrics, and status in a card format.
 * Clicking opens the detail modal.
 */
export default function PodCard({ pod, onClick, animationDelay = 0 }) {
  const colors = getStatusColors(pod.status)
  const hasErrors = pod.error_logs && pod.error_logs.length > 0
  const hasActions = pod.actions_taken && pod.actions_taken.length > 0

  const cardClass = [
    'pod-card card-appear',
    pod.status === 'critical' ? 'critical' : '',
    pod.status === 'warning' ? 'warning' : '',
    pod.status === 'protected' ? 'protected' : '',
  ].filter(Boolean).join(' ')

  return (
    <div
      className={cardClass}
      style={{ animationDelay: `${animationDelay}ms` }}
      onClick={() => onClick(pod)}
      role="button"
      tabIndex={0}
      onKeyDown={(e) => e.key === 'Enter' && onClick(pod)}
      aria-label={`Pod ${pod.name} - status ${pod.status}`}
    >
      {/* Status accent line */}
      <div
        className="absolute top-0 left-0 right-0 h-0.5"
        style={{ backgroundColor: colors.dot, opacity: 0.8 }}
      />

      {/* Critical pulse overlay */}
      {pod.status === 'critical' && (
        <div className="absolute inset-0 rounded-xl pointer-events-none"
          style={{
            background: 'radial-gradient(ellipse at top, rgba(255,51,102,0.05) 0%, transparent 60%)',
          }}
        />
      )}

      <div className="p-4">
        {/* Header */}
        <div className="flex items-start justify-between mb-3">
          <div className="min-w-0 flex-1">
            <div className="flex items-center gap-2 mb-1">
              {/* Status dot */}
              <span
                className="status-dot flex-shrink-0"
                style={{ backgroundColor: colors.dot }}
              />
              <h3 className="text-sm font-semibold text-white truncate font-jetbrains leading-tight">
                {shortPodName(pod.name, 28)}
              </h3>
            </div>
            <p className="text-xs text-slate-500 pl-4">
              <span className="text-slate-600">ns/</span>
              <span className="text-accent-cyan/70">{pod.namespace}</span>
            </p>
          </div>

          <div className="flex flex-col items-end gap-1.5 flex-shrink-0 ml-2">
            {/* Status badge */}
            <span
              className="px-2 py-0.5 rounded text-xs font-bold uppercase tracking-wider font-jetbrains"
              style={{
                color: colors.dot,
                backgroundColor: `${colors.dot}18`,
                border: `1px solid ${colors.dot}40`,
              }}
            >
              {pod.status}
            </span>

            {/* Protected badge */}
            {pod.is_protected && (
              <span className="px-1.5 py-0.5 rounded text-xs bg-purple-950/50 border border-purple-500/30 text-purple-400 font-semibold">
                🛡 Protected
              </span>
            )}
          </div>
        </div>

        {/* Pod phase */}
        <div className="mb-3 flex items-center gap-2">
          <span className="text-xs text-slate-600 font-jetbrains">phase:</span>
          <span className={`text-xs font-jetbrains font-medium ${
            pod.phase === 'Running' ? 'text-status-healthy' :
            pod.phase === 'CrashLoopBackOff' ? 'text-status-critical' :
            pod.phase === 'Pending' ? 'text-status-warning' :
            'text-slate-400'
          }`}>
            {pod.phase || 'Unknown'}
          </span>
          {pod.metrics?.restart_count > 0 && (
            <span className="ml-auto text-xs font-jetbrains text-orange-400">
              ↻ {pod.metrics.restart_count} restart{pod.metrics.restart_count !== 1 ? 's' : ''}
            </span>
          )}
        </div>

        {/* Metrics - Only for non-protected pods */}
        {!pod.is_protected ? (
          <div className="space-y-2.5">
            <MetricGauge
              label="CPU"
              value={pod.metrics?.cpu_percent ?? 0}
              unit="%"
              icon="⚡"
            />
            <MetricGauge
              label="Memory"
              value={pod.metrics?.memory_percent ?? 0}
              unit="%"
              icon="💾"
            />
            
            {/* Network & Disk compact row */}
            <div className="grid grid-cols-2 gap-3 pt-1">
              <div>
                <p className="text-xs text-slate-500 mb-0.5">Net RX</p>
                <p className="text-xs font-jetbrains text-slate-300">
                  {formatBytes(pod.metrics?.network_rx_bytes ?? 0)}
                </p>
              </div>
              <div>
                <p className="text-xs text-slate-500 mb-0.5">Mem Used</p>
                <p className="text-xs font-jetbrains text-slate-300">
                  {formatMemory(pod.metrics?.memory_mb ?? 0)}
                </p>
              </div>
            </div>
          </div>
        ) : (
          <div className="py-2 text-center">
            <p className="text-xs text-purple-400/60 font-jetbrains">
              Metrics collection skipped
            </p>
          </div>
        )}

        {/* Footer indicators */}
        <div className="mt-3 pt-2.5 border-t border-dark-500/50 flex items-center justify-between">
          <div className="flex items-center gap-2">
            {hasErrors && (
              <span className="flex items-center gap-1 text-xs text-red-400">
                <span>⚠</span>
                <span>{pod.error_logs.length} error{pod.error_logs.length !== 1 ? 's' : ''}</span>
              </span>
            )}
            {!hasErrors && !pod.is_protected && (
              <span className="text-xs text-slate-600">No errors</span>
            )}
          </div>

          <div className="flex items-center gap-2">
            {hasActions && (
              <span className="text-xs text-accent-cyan/60 font-jetbrains">
                {pod.actions_taken.length} action{pod.actions_taken.length !== 1 ? 's' : ''}
              </span>
            )}
            <span className="text-xs text-slate-600 hover:text-slate-400 transition-colors">
              Details →
            </span>
          </div>
        </div>
      </div>

      {/* Node label at bottom */}
      {pod.node_name && (
        <div className="px-4 pb-2">
          <span className="text-xs text-slate-600 font-jetbrains">
            <span className="text-slate-700">node:</span> {pod.node_name}
          </span>
        </div>
      )}
    </div>
  )
}
