/**
 * FilterBar
 * Allows filtering pods by status, namespace, and searching by name
 */
export default function FilterBar({ filters, onChange, namespaces = [], totalCount, filteredCount }) {
  const statusOptions = [
    { value: 'all', label: 'All', color: '#94a3b8' },
    { value: 'critical', label: 'Critical', color: '#ff3366' },
    { value: 'warning', label: 'Warning', color: '#ffcc00' },
    { value: 'healthy', label: 'Healthy', color: '#00ff88' },
    { value: 'protected', label: 'Protected', color: '#8b5cf6' },
    { value: 'unknown', label: 'Unknown', color: '#64748b' },
  ]

  return (
    <div className="flex flex-wrap items-center gap-3">
      {/* Search */}
      <div className="relative flex-1 min-w-48 max-w-64">
        <span className="absolute left-2.5 top-1/2 -translate-y-1/2 text-slate-500 text-xs">🔍</span>
        <input
          type="text"
          placeholder="Search pods..."
          value={filters.search}
          onChange={(e) => onChange({ ...filters, search: e.target.value })}
          className="
            w-full pl-7 pr-3 py-1.5 rounded-lg
            bg-dark-700 border border-dark-500
            text-sm text-slate-300 placeholder-slate-600
            focus:outline-none focus:border-accent-cyan/40
            font-jetbrains transition-colors
          "
        />
      </div>

      {/* Status filter */}
      <div className="flex items-center gap-1.5 bg-dark-800 rounded-lg p-1 border border-dark-500">
        {statusOptions.map((opt) => (
          <button
            key={opt.value}
            onClick={() => onChange({ ...filters, status: opt.value })}
            className={`
              px-2.5 py-1 rounded-md text-xs font-semibold transition-all duration-150
              ${filters.status === opt.value
                ? 'text-dark-900'
                : 'text-slate-500 hover:text-slate-300'
              }
            `}
            style={filters.status === opt.value ? {
              backgroundColor: opt.color,
              color: '#060912',
            } : {}}
          >
            {opt.label}
          </button>
        ))}
      </div>

      {/* Namespace filter */}
      {namespaces.length > 1 && (
        <select
          value={filters.namespace}
          onChange={(e) => onChange({ ...filters, namespace: e.target.value })}
          className="
            px-3 py-1.5 rounded-lg
            bg-dark-700 border border-dark-500
            text-sm text-slate-300
            focus:outline-none focus:border-accent-cyan/40
            font-jetbrains cursor-pointer
          "
        >
          <option value="all">All Namespaces</option>
          {namespaces.map(ns => (
            <option key={ns} value={ns}>{ns}</option>
          ))}
        </select>
      )}

      {/* Count indicator */}
      <span className="text-xs text-slate-500 font-jetbrains ml-auto">
        {filteredCount !== totalCount
          ? <><span className="text-slate-300">{filteredCount}</span> of {totalCount}</>
          : <><span className="text-slate-300">{totalCount}</span> pods</>
        }
      </span>
    </div>
  )
}
