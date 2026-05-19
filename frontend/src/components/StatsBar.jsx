/**
 * Stats Bar
 * Shows cluster-wide health summary below the navbar
 */
export default function StatsBar({ monitoringState, podCount }) {
  const stats = [
    {
      label: 'Total Pods',
      value: monitoringState?.total_pods ?? podCount ?? 0,
      color: 'text-slate-300',
      dot: null,
    },
    {
      label: 'Healthy',
      value: monitoringState?.healthy_pods ?? 0,
      color: 'text-status-healthy',
      dot: '#00ff88',
    },
    {
      label: 'Warning',
      value: monitoringState?.warning_pods ?? 0,
      color: 'text-status-warning',
      dot: '#ffcc00',
    },
    {
      label: 'Critical',
      value: monitoringState?.critical_pods ?? 0,
      color: 'text-status-critical',
      dot: '#ff3366',
    },
    {
      label: 'Protected',
      value: monitoringState?.protected_pods ?? 0,
      color: 'text-accent-purple',
      dot: '#8b5cf6',
    },
    {
      label: 'Actions Taken',
      value: monitoringState?.total_actions_taken ?? 0,
      color: 'text-accent-cyan',
      dot: null,
    },
  ]

  const isRunning = monitoringState?.is_running ?? false

  return (
    <div className="border-b border-dark-500/40 bg-dark-800/60 backdrop-blur">
      <div className="max-w-screen-2xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between py-2.5 overflow-x-auto gap-4">
          
          {/* Status indicator */}
          <div className="flex items-center gap-2 flex-shrink-0">
            <div className={`w-2 h-2 rounded-full ${isRunning ? 'bg-accent-green animate-pulse' : 'bg-slate-600'}`} />
            <span className="text-xs font-jetbrains text-slate-400 tracking-wide">
              {isRunning ? (
                <span className="text-accent-green">MONITORING ACTIVE</span>
              ) : (
                <span>MONITORING IDLE</span>
              )}
            </span>
          </div>

          {/* Divider */}
          <div className="w-px h-4 bg-dark-500 flex-shrink-0" />

          {/* Stats */}
          <div className="flex items-center gap-5 sm:gap-8 flex-1 overflow-x-auto">
            {stats.map((stat) => (
              <div key={stat.label} className="flex items-center gap-2 flex-shrink-0">
                {stat.dot && (
                  <span
                    className="w-1.5 h-1.5 rounded-full flex-shrink-0"
                    style={{ backgroundColor: stat.dot }}
                  />
                )}
                <div>
                  <span className={`text-sm font-bold font-jetbrains ${stat.color}`}>
                    {stat.value}
                  </span>
                  <span className="text-xs text-slate-500 ml-1.5 hidden sm:inline">
                    {stat.label}
                  </span>
                  <span className="text-xs text-slate-500 ml-1.5 sm:hidden">
                    {stat.label.split(' ')[0]}
                  </span>
                </div>
              </div>
            ))}
          </div>

          {/* Last cycle info */}
          {monitoringState?.last_cycle_at && (
            <div className="flex-shrink-0 hidden lg:block">
              <span className="text-xs font-jetbrains text-slate-500">
                Last cycle:{' '}
                <span className="text-slate-400">
                  {new Date(monitoringState.last_cycle_at).toLocaleTimeString()}
                </span>
              </span>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
