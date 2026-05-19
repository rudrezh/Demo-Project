import { useState, useMemo, useCallback } from 'react'
import Navbar from './components/Navbar'
import StatsBar from './components/StatsBar'
import PodCard from './components/PodCard'
import PodDetailModal from './components/PodDetailModal'
import FilterBar from './components/FilterBar'
import { LoadingSkeleton, ErrorDisplay, EmptyPods, Toast } from './components/StatusComponents'
import { usePodsPolling, useMonitoringControl } from './hooks/usePolling'

export default function App() {
  const {
    pods,
    monitoringState,
    loading,
    error,
    lastUpdated,
    refresh,
  } = usePodsPolling()

  const {
    startMonitoring,
    stopMonitoring,
    actionLoading,
    actionError,
  } = useMonitoringControl()

  const [selectedPod, setSelectedPod] = useState(null)
  const [toast, setToast] = useState(null)
  const [filters, setFilters] = useState({
    search: '',
    status: 'all',
    namespace: 'all',
  })

  // Show toast notification
  const showToast = useCallback((message, type = 'info') => {
    setToast({ message, type })
    setTimeout(() => setToast(null), 4000)
  }, [])

  // Handle start monitoring
  const handleStart = useCallback(async () => {
    try {
      await startMonitoring()
      showToast('Monitoring started successfully', 'success')
      refresh()
    } catch {
      showToast(actionError || 'Failed to start monitoring', 'error')
    }
  }, [startMonitoring, showToast, refresh, actionError])

  // Handle stop monitoring
  const handleStop = useCallback(async () => {
    try {
      await stopMonitoring()
      showToast('Monitoring stopped', 'warning')
    } catch {
      showToast(actionError || 'Failed to stop monitoring', 'error')
    }
  }, [stopMonitoring, showToast, actionError])

  // Extract unique namespaces for filter
  const namespaces = useMemo(() => {
    const ns = new Set(pods.map(p => p.namespace))
    return Array.from(ns).sort()
  }, [pods])

  // Filter pods based on current filters
  const filteredPods = useMemo(() => {
    let result = [...pods]

    // Status filter
    if (filters.status !== 'all') {
      result = result.filter(p => p.status === filters.status)
    }

    // Namespace filter
    if (filters.namespace !== 'all') {
      result = result.filter(p => p.namespace === filters.namespace)
    }

    // Search filter
    if (filters.search.trim()) {
      const q = filters.search.toLowerCase()
      result = result.filter(p =>
        p.name.toLowerCase().includes(q) ||
        p.namespace.toLowerCase().includes(q) ||
        (p.node_name || '').toLowerCase().includes(q)
      )
    }

    // Sort: critical first, then warning, healthy, protected, unknown
    const order = { critical: 0, warning: 1, healthy: 2, protected: 3, unknown: 4 }
    result.sort((a, b) => (order[a.status] ?? 4) - (order[b.status] ?? 4))

    return result
  }, [pods, filters])

  const isRunning = monitoringState?.is_running ?? false

  return (
    <div className="min-h-screen bg-dark-900 scanline">
      {/* Background grid */}
      <div className="fixed inset-0 bg-grid opacity-100 pointer-events-none" />
      
      {/* Ambient glow blobs */}
      <div
        className="fixed top-0 left-1/4 w-96 h-96 rounded-full pointer-events-none"
        style={{
          background: 'radial-gradient(circle, rgba(0,212,255,0.04) 0%, transparent 70%)',
          filter: 'blur(40px)',
        }}
      />
      <div
        className="fixed bottom-0 right-1/4 w-96 h-96 rounded-full pointer-events-none"
        style={{
          background: 'radial-gradient(circle, rgba(139,92,246,0.04) 0%, transparent 70%)',
          filter: 'blur(40px)',
        }}
      />

      {/* Navigation */}
      <Navbar
        monitoringState={monitoringState}
        onStart={handleStart}
        onStop={handleStop}
        actionLoading={actionLoading}
        lastUpdated={lastUpdated}
      />

      {/* Stats Bar */}
      <StatsBar monitoringState={monitoringState} podCount={pods.length} />

      {/* Main Content */}
      <main className="relative max-w-screen-2xl mx-auto px-4 sm:px-6 lg:px-8 py-6">

        {/* Filter Bar */}
        {pods.length > 0 && (
          <div className="mb-5">
            <FilterBar
              filters={filters}
              onChange={setFilters}
              namespaces={namespaces}
              totalCount={pods.length}
              filteredCount={filteredPods.length}
            />
          </div>
        )}

        {/* Loading State */}
        {loading && <LoadingSkeleton count={8} />}

        {/* Error State */}
        {!loading && error && <ErrorDisplay error={error} onRetry={refresh} />}

        {/* Empty State */}
        {!loading && !error && pods.length === 0 && (
          <EmptyPods isRunning={isRunning} />
        )}

        {/* Pod Grid */}
        {!loading && !error && filteredPods.length > 0 && (
          <>
            {/* Section headers for status groups */}
            {filters.status === 'all' && (
              <PodGrid
                pods={filteredPods}
                onPodClick={setSelectedPod}
              />
            )}
            {filters.status !== 'all' && (
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
                {filteredPods.map((pod, idx) => (
                  <PodCard
                    key={`${pod.namespace}/${pod.name}`}
                    pod={pod}
                    onClick={setSelectedPod}
                    animationDelay={idx * 40}
                  />
                ))}
              </div>
            )}
          </>
        )}

        {/* No results for filters */}
        {!loading && !error && pods.length > 0 && filteredPods.length === 0 && (
          <div className="flex items-center justify-center min-h-[200px]">
            <div className="text-center">
              <p className="text-slate-400 mb-2">No pods match your filters</p>
              <button
                onClick={() => setFilters({ search: '', status: 'all', namespace: 'all' })}
                className="text-accent-cyan text-sm hover:underline"
              >
                Clear filters
              </button>
            </div>
          </div>
        )}

        {/* Not started hint */}
        {!loading && !error && pods.length === 0 && !isRunning && (
          <div className="mt-12 text-center">
            <button
              onClick={handleStart}
              disabled={actionLoading}
              className="
                px-6 py-3 rounded-xl
                border border-accent-green/50 bg-green-950/20
                text-accent-green font-semibold
                hover:bg-green-900/30 hover:border-accent-green
                disabled:opacity-50
                transition-all duration-200
              "
            >
              {actionLoading ? 'Starting...' : '▶ Start Monitoring'}
            </button>
          </div>
        )}
      </main>

      {/* Pod Detail Modal */}
      {selectedPod && (
        <PodDetailModal
          pod={selectedPod}
          onClose={() => setSelectedPod(null)}
        />
      )}

      {/* Toast Notifications */}
      {toast && (
        <div className="fixed bottom-6 right-6 z-50">
          <Toast
            message={toast.message}
            type={toast.type}
            onClose={() => setToast(null)}
          />
        </div>
      )}
    </div>
  )
}

// ─── Pod Grid with status grouping ───────────────────────

function PodGrid({ pods, onPodClick }) {
  // Group by status for visual organization
  const critical = pods.filter(p => p.status === 'critical')
  const warning = pods.filter(p => p.status === 'warning')
  const healthy = pods.filter(p => p.status === 'healthy')
  const other = pods.filter(p => !['critical', 'warning', 'healthy'].includes(p.status))

  let globalIdx = 0

  const renderGroup = (groupPods, label, accent) => {
    if (!groupPods.length) return null
    return (
      <div className="mb-6">
        <div className="flex items-center gap-2 mb-3">
          <span className="w-1.5 h-1.5 rounded-full" style={{ backgroundColor: accent }} />
          <span className="text-xs font-semibold uppercase tracking-widest font-jetbrains"
            style={{ color: accent }}>
            {label}
          </span>
          <span className="text-xs text-slate-600">({groupPods.length})</span>
          <div className="flex-1 h-px" style={{ background: `linear-gradient(90deg, ${accent}20, transparent)` }} />
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
          {groupPods.map((pod) => {
            const delay = (globalIdx++) * 40
            return (
              <PodCard
                key={`${pod.namespace}/${pod.name}`}
                pod={pod}
                onClick={onPodClick}
                animationDelay={delay}
              />
            )
          })}
        </div>
      </div>
    )
  }

  return (
    <div>
      {renderGroup(critical, 'Critical', '#ff3366')}
      {renderGroup(warning, 'Warning', '#ffcc00')}
      {renderGroup(healthy, 'Healthy', '#00ff88')}
      {renderGroup(other, 'Other', '#64748b')}
    </div>
  )
}