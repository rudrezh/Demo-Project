import { useState } from 'react'
import { timeAgo } from '../utils/helpers'

/**
 * Top Navigation Bar
 * Shows system title, monitoring controls, and status indicators
 */
export default function Navbar({
  monitoringState,
  onStart,
  onStop,
  actionLoading,
  lastUpdated,
}) {
  const isRunning = monitoringState?.is_running ?? false
  const cycleCount = monitoringState?.cycle_count ?? 0

  return (
    <header className="relative z-30 border-b border-dark-500/60 bg-dark-900/95 backdrop-blur-xl">
      {/* Ambient glow line */}
      <div className="absolute bottom-0 left-0 right-0 h-px bg-gradient-to-r from-transparent via-accent-cyan/40 to-transparent" />

      <div className="max-w-screen-2xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">

          {/* Left: Logo mark */}
          <div className="flex items-center gap-3 min-w-0 flex-shrink-0">
            <div className="relative">
              <div className="w-8 h-8 rounded-lg bg-dark-600 border border-accent-cyan/30 flex items-center justify-center">
                <HexIcon />
              </div>
              {isRunning && (
                <span className="absolute -top-1 -right-1 w-2.5 h-2.5 rounded-full bg-accent-green ring-2 ring-dark-900" />
              )}
            </div>
            <span className="text-xs font-jetbrains text-accent-cyan/60 tracking-widest uppercase hidden sm:block">
              v1.0
            </span>
          </div>

          {/* Center: Title */}
          <div className="absolute left-1/2 -translate-x-1/2 text-center">
            <h1 className="font-orbitron text-sm sm:text-base lg:text-lg font-bold tracking-wider whitespace-nowrap">
              <span className="text-white">AI</span>
              <span className="text-accent-cyan text-glow-cyan">Ops</span>
              <span className="text-slate-400 font-light mx-2">|</span>
              <span className="text-slate-200 font-medium">Self-Heal</span>
              <span className="text-slate-400 mx-2 hidden lg:inline">·</span>
              <span className="text-slate-400 font-light hidden lg:inline">Log Analysis</span>
            </h1>
            {lastUpdated && (
              <p className="text-xs text-slate-500 font-jetbrains mt-0.5 hidden sm:block">
                synced {timeAgo(lastUpdated)}
              </p>
            )}
          </div>

          {/* Right: Controls */}
          <div className="flex items-center gap-2 flex-shrink-0">
            {/* Cycle counter */}
            {isRunning && cycleCount > 0 && (
              <div className="hidden md:flex items-center gap-1.5 px-2.5 py-1 rounded bg-dark-600 border border-dark-500">
                <span className="w-1.5 h-1.5 rounded-full bg-accent-cyan animate-pulse" />
                <span className="text-xs font-jetbrains text-slate-400">
                  cycle <span className="text-accent-cyan">{cycleCount}</span>
                </span>
              </div>
            )}

            {/* Stop button */}
            {isRunning && (
              <button
                onClick={onStop}
                disabled={actionLoading}
                className="
                  flex items-center gap-2 px-3 py-1.5 rounded-lg
                  border border-red-500/50 bg-red-950/30
                  text-red-400 text-xs font-semibold tracking-wide
                  hover:bg-red-900/40 hover:border-red-400
                  disabled:opacity-50 disabled:cursor-not-allowed
                  transition-all duration-200
                "
              >
                {actionLoading ? (
                  <span className="w-3.5 h-3.5 border-2 border-red-400/30 border-t-red-400 rounded-full ring-rotate" />
                ) : (
                  <StopIcon />
                )}
                Stop
              </button>
            )}

            {/* Start button */}
            {!isRunning && (
              <button
                onClick={onStart}
                disabled={actionLoading}
                className="
                  flex items-center gap-2 px-3 py-1.5 rounded-lg
                  border border-accent-green/50 bg-green-950/30
                  text-accent-green text-xs font-semibold tracking-wide
                  hover:bg-green-900/40 hover:border-accent-green
                  disabled:opacity-50 disabled:cursor-not-allowed
                  transition-all duration-200
                "
              >
                {actionLoading ? (
                  <span className="w-3.5 h-3.5 border-2 border-green-400/30 border-t-accent-green rounded-full ring-rotate" />
                ) : (
                  <PlayIcon />
                )}
                Start Monitoring
              </button>
            )}
          </div>
        </div>
      </div>
    </header>
  )
}

const HexIcon = () => (
  <svg width="18" height="18" viewBox="0 0 18 18" fill="none">
    <path
      d="M9 1.5L15.5 5.25V12.75L9 16.5L2.5 12.75V5.25L9 1.5Z"
      stroke="#00d4ff"
      strokeWidth="1.2"
      fill="rgba(0,212,255,0.1)"
    />
    <circle cx="9" cy="9" r="2" fill="#00d4ff" />
  </svg>
)

const PlayIcon = () => (
  <svg width="12" height="12" viewBox="0 0 12 12" fill="currentColor">
    <path d="M2.5 1.5L10.5 6L2.5 10.5V1.5Z" />
  </svg>
)

const StopIcon = () => (
  <svg width="12" height="12" viewBox="0 0 12 12" fill="currentColor">
    <rect x="2" y="2" width="8" height="8" rx="1" />
  </svg>
)
