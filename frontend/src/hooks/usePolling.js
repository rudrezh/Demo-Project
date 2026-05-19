import { useState, useEffect, useRef, useCallback } from 'react'
import { podsApi, monitoringApi } from '../utils/api'

const POLL_INTERVAL = parseInt(import.meta.env.VITE_POLL_INTERVAL || '7000')

/**
 * Custom hook for polling pod data from the backend.
 * Automatically replaces stale data with fresh data every interval.
 * Handles errors with retry logic and exponential backoff.
 */
export function usePodsPolling() {
  const [pods, setPods] = useState([])
  const [monitoringState, setMonitoringState] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [lastUpdated, setLastUpdated] = useState(null)
  const [retryCount, setRetryCount] = useState(0)

  const pollRef = useRef(null)
  const mountedRef = useRef(true)
  const MAX_RETRIES = 5

  const fetchPods = useCallback(async () => {
    try {
      const response = await podsApi.getAll()
      
      if (!mountedRef.current) return

      const data = response.data
      // Always replace with fresh data - no merging
      setPods(data.pods || [])
      setMonitoringState(data.monitoring_state || null)
      setLastUpdated(new Date())
      setError(null)
      setRetryCount(0)
      
      if (loading) setLoading(false)

    } catch (err) {
      if (!mountedRef.current) return
      
      const newRetryCount = retryCount + 1
      setRetryCount(newRetryCount)
      
      if (newRetryCount >= MAX_RETRIES) {
        setError(err.userMessage || 'Failed to fetch pod data. Backend may be down.')
      } else {
        setError(`Fetch failed (retry ${newRetryCount}/${MAX_RETRIES}): ${err.userMessage || 'Connection error'}`)
      }
      
      if (loading && newRetryCount >= 2) setLoading(false)
    }
  }, [loading, retryCount])

  // Start polling
  useEffect(() => {
    mountedRef.current = true
    
    // Immediate first fetch
    fetchPods()

    // Set up interval - use exponential backoff on errors
    const getInterval = () => {
      if (retryCount > 0) {
        return Math.min(POLL_INTERVAL * Math.pow(1.5, retryCount - 1), 30000)
      }
      return POLL_INTERVAL
    }

    pollRef.current = setInterval(fetchPods, getInterval())

    return () => {
      mountedRef.current = false
      if (pollRef.current) clearInterval(pollRef.current)
    }
  }, []) // eslint-disable-line react-hooks/exhaustive-deps

  // Restart polling interval when retry count changes
  useEffect(() => {
    if (pollRef.current) clearInterval(pollRef.current)
    
    const interval = retryCount > 0
      ? Math.min(POLL_INTERVAL * Math.pow(1.5, retryCount - 1), 30000)
      : POLL_INTERVAL

    pollRef.current = setInterval(fetchPods, interval)
    return () => clearInterval(pollRef.current)
  }, [retryCount, fetchPods])

  const refresh = useCallback(() => {
    setRetryCount(0)
    fetchPods()
  }, [fetchPods])

  return {
    pods,
    monitoringState,
    loading,
    error,
    lastUpdated,
    refresh,
  }
}

/**
 * Hook for controlling monitoring start/stop.
 */
export function useMonitoringControl() {
  const [actionLoading, setActionLoading] = useState(false)
  const [actionError, setActionError] = useState(null)

  const startMonitoring = useCallback(async () => {
    setActionLoading(true)
    setActionError(null)
    try {
      const response = await monitoringApi.start()
      return response.data
    } catch (err) {
      const msg = err.userMessage || 'Failed to start monitoring'
      setActionError(msg)
      throw err
    } finally {
      setActionLoading(false)
    }
  }, [])

  const stopMonitoring = useCallback(async () => {
    setActionLoading(true)
    setActionError(null)
    try {
      const response = await monitoringApi.stop()
      return response.data
    } catch (err) {
      const msg = err.userMessage || 'Failed to stop monitoring'
      setActionError(msg)
      throw err
    } finally {
      setActionLoading(false)
    }
  }, [])

  return {
    startMonitoring,
    stopMonitoring,
    actionLoading,
    actionError,
  }
}

/**
 * Hook for fetching individual pod details.
 */
export function usePodDetail(namespace, podName) {
  const [detail, setDetail] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (!namespace || !podName) return

    let cancelled = false

    const fetch = async () => {
      setLoading(true)
      setError(null)
      try {
        const response = await podsApi.getDetail(namespace, podName)
        if (!cancelled) {
          setDetail(response.data)
        }
      } catch (err) {
        if (!cancelled) {
          setError(err.userMessage || `Failed to load pod details for ${namespace}/${podName}`)
        }
      } finally {
        if (!cancelled) setLoading(false)
      }
    }

    fetch()
    return () => { cancelled = true }
  }, [namespace, podName])

  return { detail, loading, error }
}
