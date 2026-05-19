/**
 * Utility helpers for the AIOps Dashboard
 */

/**
 * Get status color classes for a pod status
 */
export const getStatusColors = (status) => {
  const map = {
    healthy:   { text: 'text-status-healthy',   bg: 'bg-status-healthy',   border: 'border-status-healthy',   dot: '#00ff88', glow: 'glow-green' },
    warning:   { text: 'text-status-warning',   bg: 'bg-status-warning',   border: 'border-status-warning',   dot: '#ffcc00', glow: 'glow-yellow' },
    critical:  { text: 'text-status-critical',  bg: 'bg-status-critical',  border: 'border-status-critical',  dot: '#ff3366', glow: 'glow-red' },
    protected: { text: 'text-accent-purple',    bg: 'bg-accent-purple',    border: 'border-accent-purple',    dot: '#8b5cf6', glow: '' },
    unknown:   { text: 'text-status-unknown',   bg: 'bg-status-unknown',   border: 'border-status-unknown',   dot: '#64748b', glow: '' },
  }
  return map[status] || map.unknown
}

/**
 * Get metric bar color based on usage percentage
 */
export const getMetricColor = (percent) => {
  if (percent >= 90) return '#ff3366'
  if (percent >= 75) return '#ffcc00'
  return '#00ff88'
}

/**
 * Get background gradient for metric bar
 */
export const getMetricGradient = (percent) => {
  if (percent >= 90) return 'linear-gradient(90deg, #ff3366, #ff6b35)'
  if (percent >= 75) return 'linear-gradient(90deg, #ffcc00, #ff6b35)'
  return 'linear-gradient(90deg, #00ff88, #00d4ff)'
}

/**
 * Format bytes to human readable
 */
export const formatBytes = (bytes) => {
  if (!bytes || bytes === 0) return '0 B/s'
  const k = 1024
  const sizes = ['B/s', 'KB/s', 'MB/s', 'GB/s']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return `${parseFloat((bytes / Math.pow(k, i)).toFixed(1))} ${sizes[i]}`
}

/**
 * Format memory in MB
 */
export const formatMemory = (mb) => {
  if (!mb || mb === 0) return '0 MB'
  if (mb >= 1024) return `${(mb / 1024).toFixed(1)} GB`
  return `${mb.toFixed(0)} MB`
}

/**
 * Format a datetime string to readable
 */
export const formatTime = (dateStr) => {
  if (!dateStr) return 'N/A'
  try {
    const date = new Date(dateStr)
    return date.toLocaleTimeString('en-US', {
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
    })
  } catch {
    return 'N/A'
  }
}

/**
 * Format timestamp as "X seconds/minutes ago"
 */
export const timeAgo = (dateStr) => {
  if (!dateStr) return 'Never'
  try {
    const date = new Date(dateStr)
    const seconds = Math.floor((new Date() - date) / 1000)
    if (seconds < 10) return 'Just now'
    if (seconds < 60) return `${seconds}s ago`
    if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`
    return `${Math.floor(seconds / 3600)}h ago`
  } catch {
    return 'N/A'
  }
}

/**
 * Truncate pod name for display
 */
export const shortPodName = (name, maxLen = 32) => {
  if (!name) return ''
  if (name.length <= maxLen) return name
  // Try to keep the meaningful prefix
  const parts = name.split('-')
  if (parts.length > 3) {
    // For deployment pods: name-replicaset-random → keep name + first chars of hash
    const base = parts.slice(0, -2).join('-')
    const hash = parts.slice(-1)[0].substring(0, 5)
    return `${base}-...${hash}`
  }
  return `${name.substring(0, maxLen - 3)}...`
}

/**
 * Classify log line severity
 */
export const getLogSeverity = (log) => {
  const lower = log.toLowerCase()
  if (lower.includes('fatal') || lower.includes('critical') || lower.includes('crash') || lower.includes('killed')) {
    return 'fatal'
  }
  if (lower.includes('error') || lower.includes('exception') || lower.includes('failed')) {
    return 'error'
  }
  if (lower.includes('warning') || lower.includes('warn')) {
    return 'warning'
  }
  return 'info'
}

/**
 * Get color for log severity
 */
export const getLogSeverityStyle = (severity) => {
  const map = {
    fatal:   { text: 'text-red-300',    border: 'border-red-500',    bg: 'bg-red-950/30' },
    error:   { text: 'text-orange-300', border: 'border-orange-500', bg: 'bg-orange-950/30' },
    warning: { text: 'text-yellow-300', border: 'border-yellow-500', bg: 'bg-yellow-950/30' },
    info:    { text: 'text-slate-300',  border: 'border-slate-600',  bg: 'bg-slate-900/30' },
  }
  return map[severity] || map.info
}
