import { getMetricGradient } from '../utils/helpers'

/**
 * MetricGauge - Visual metric bar with label and value
 */
export default function MetricGauge({ label, value, unit = '%', maxValue = 100, icon }) {
  const percent = Math.min((value / maxValue) * 100, 100)
  const gradient = getMetricGradient(value)

  return (
    <div className="space-y-1">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-1.5">
          {icon && <span className="text-slate-500 text-xs">{icon}</span>}
          <span className="text-xs text-slate-400 font-medium">{label}</span>
        </div>
        <span
          className="text-xs font-bold font-jetbrains"
          style={{ color: getValueColor(value) }}
        >
          {typeof value === 'number' ? value.toFixed(1) : value}{unit}
        </span>
      </div>
      <div className="metric-bar">
        <div
          className="metric-fill"
          style={{
            width: `${percent}%`,
            background: gradient,
          }}
        />
      </div>
    </div>
  )
}

function getValueColor(percent) {
  if (percent >= 90) return '#ff3366'
  if (percent >= 75) return '#ffcc00'
  if (percent >= 50) return '#00d4ff'
  return '#00ff88'
}
