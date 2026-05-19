/**
 * Loading skeleton for pod grid
 */
export function LoadingSkeleton({ count = 6 }) {
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
      {Array.from({ length: count }).map((_, i) => (
        <div
          key={i}
          className="rounded-xl bg-dark-800 border border-dark-500/50 p-4 space-y-3"
          style={{ animationDelay: `${i * 80}ms` }}
        >
          {/* Header skeleton */}
          <div className="flex items-start justify-between">
            <div className="space-y-2 flex-1">
              <div className="h-3.5 bg-dark-600 rounded w-3/4 animate-pulse" />
              <div className="h-2.5 bg-dark-600/60 rounded w-1/2 animate-pulse" />
            </div>
            <div className="h-6 w-16 bg-dark-600 rounded animate-pulse" />
          </div>

          {/* Metric skeletons */}
          <div className="space-y-2.5 pt-2">
            {[0.7, 0.5].map((w, j) => (
              <div key={j} className="space-y-1">
                <div className="flex justify-between">
                  <div className="h-2 bg-dark-600/60 rounded" style={{ width: `${w * 50}%` }} />
                  <div className="h-2 bg-dark-600/60 rounded w-10" />
                </div>
                <div className="h-1.5 bg-dark-600 rounded-full">
                  <div
                    className="h-full bg-dark-500 rounded-full animate-pulse"
                    style={{ width: `${20 + Math.random() * 60}%` }}
                  />
                </div>
              </div>
            ))}
          </div>

          {/* Footer skeleton */}
          <div className="pt-2 border-t border-dark-500/30">
            <div className="h-2 bg-dark-600/40 rounded w-2/5 animate-pulse" />
          </div>
        </div>
      ))}
    </div>
  )
}

/**
 * Error display component with retry
 */
export function ErrorDisplay({ error, onRetry }) {
  return (
    <div className="flex items-center justify-center min-h-[300px]">
      <div className="text-center max-w-md">
        <div className="w-14 h-14 rounded-2xl bg-red-950/40 border border-red-500/30 flex items-center justify-center mx-auto mb-4">
          <span className="text-2xl">⚠️</span>
        </div>
        <h3 className="text-base font-semibold text-red-400 mb-2">Connection Error</h3>
        <p className="text-sm text-slate-400 mb-5 leading-relaxed">{error}</p>
        <button
          onClick={onRetry}
          className="
            px-4 py-2 rounded-lg border border-accent-cyan/40 bg-dark-700
            text-accent-cyan text-sm font-medium
            hover:bg-dark-600 hover:border-accent-cyan/70
            transition-all duration-200
          "
        >
          Retry Connection
        </button>
        <p className="text-xs text-slate-600 mt-3 font-jetbrains">
          Make sure the backend is running on port 8000
        </p>
      </div>
    </div>
  )
}

/**
 * Empty state when no pods are available
 */
export function EmptyPods({ isRunning }) {
  return (
    <div className="flex items-center justify-center min-h-[300px]">
      <div className="text-center max-w-sm">
        <div className="w-14 h-14 rounded-2xl bg-dark-700 border border-dark-500 flex items-center justify-center mx-auto mb-4">
          <span className="text-2xl">🔍</span>
        </div>
        <h3 className="text-base font-semibold text-slate-300 mb-2">
          {isRunning ? 'Discovering Pods...' : 'No Pods Discovered'}
        </h3>
        <p className="text-sm text-slate-500 leading-relaxed">
          {isRunning
            ? 'Fetching pods from the cluster. This may take a few seconds...'
            : 'Start monitoring to discover pods in your Kubernetes cluster.'
          }
        </p>
        {isRunning && (
          <div className="mt-4 flex justify-center gap-1">
            {[0, 1, 2].map(i => (
              <div
                key={i}
                className="w-1.5 h-1.5 rounded-full bg-accent-cyan animate-bounce"
                style={{ animationDelay: `${i * 200}ms` }}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

/**
 * Toast notification
 */
export function Toast({ message, type = 'info', onClose }) {
  const styles = {
    info:    { border: 'border-accent-cyan/40',  text: 'text-accent-cyan',  bg: 'bg-dark-700', icon: 'ℹ️' },
    success: { border: 'border-accent-green/40', text: 'text-accent-green', bg: 'bg-dark-700', icon: '✅' },
    error:   { border: 'border-red-500/40',       text: 'text-red-400',      bg: 'bg-dark-700', icon: '❌' },
    warning: { border: 'border-accent-yellow/40', text: 'text-accent-yellow', bg: 'bg-dark-700', icon: '⚠️' },
  }
  const s = styles[type] || styles.info

  return (
    <div className={`
      flex items-center gap-3 px-4 py-3 rounded-xl border ${s.border} ${s.bg}
      shadow-2xl backdrop-blur-sm animate-slide-up
      max-w-sm w-full
    `}>
      <span className="text-base flex-shrink-0">{s.icon}</span>
      <p className={`text-sm ${s.text} flex-1`}>{message}</p>
      <button
        onClick={onClose}
        className="text-slate-500 hover:text-slate-300 transition-colors flex-shrink-0"
      >
        ✕
      </button>
    </div>
  )
}
