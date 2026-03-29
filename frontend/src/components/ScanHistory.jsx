import React, { useEffect, useState } from 'react';
import { ChevronRight, Clock, History, RefreshCw, XCircle } from 'lucide-react';
import { clsx } from 'clsx';

import { getHistory } from '../api';
import { Card } from '../ui/Card';
import { Button } from '../ui/Button';

function formatTimestamp(timestamp) {
  if (!timestamp) return 'Unknown time'

  const date = new Date(timestamp)
  if (Number.isNaN(date.getTime())) return 'Unknown time'

  const now = new Date()
  const diffMs = now - date
  const diffMins = Math.floor(diffMs / (1000 * 60))
  const diffHours = Math.floor(diffMs / (1000 * 60 * 60))

  if (diffMins < 1) return 'Just now'
  if (diffMins < 60) return `${diffMins}m ago`
  if (diffHours < 24) return `${diffHours}h ago`
  return date.toLocaleDateString()
}

function HistoryItem({ scan, isSelected, onSelect }) {
  const score = scan.health_score?.score ?? 0
  const scoreColor = score >= 80 ? 'text-emerald-500' : score >= 50 ? 'text-yellow-500' : 'text-red-500'
  const scoreBg = score >= 80 ? 'bg-emerald-500/10 border-emerald-500/20' : score >= 50 ? 'bg-yellow-500/10 border-yellow-500/20' : 'bg-red-500/10 border-red-500/20'

  const label = scan.ingredients?.slice(0, 2).map((ingredient) => ingredient.name).join(', ') || 'Unknown product'
  const remainingCount = Math.max((scan.ingredients?.length || 0) - 2, 0)

  return (
    <button
      type="button"
      onClick={() => onSelect(scan)}
      className={clsx(
        'w-full rounded-2xl border p-4 text-left transition-all duration-200',
        isSelected
          ? 'border-primary-500/40 bg-primary-500/10'
          : 'border-slate-200 bg-white hover:border-slate-300 dark:border-slate-700 dark:bg-slate-900/60 dark:hover:border-slate-600',
      )}
    >
      <div className="flex items-center justify-between gap-3">
        <div className="flex flex-1 items-center gap-3">
          <div className={clsx('flex h-11 w-11 items-center justify-center rounded-full border text-sm font-bold', scoreBg)}>
            <span className={scoreColor}>{score}</span>
          </div>
          <div className="min-w-0 flex-1">
            <h4 className="truncate font-medium text-slate-900 dark:text-slate-100">
              {label}
              {remainingCount > 0 ? ` + ${remainingCount} more` : ''}
            </h4>
            <div className="mt-1 flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
              <Clock className="h-3 w-3" />
              <span>{formatTimestamp(scan.timestamp)}</span>
              <span>•</span>
              <span>{scan.analysis_source}</span>
            </div>
          </div>
        </div>

        <ChevronRight className={clsx('h-5 w-5', isSelected ? 'text-primary-500' : 'text-slate-400')} />
      </div>

      <div className="mt-3 flex flex-wrap gap-3 text-xs text-slate-500 dark:text-slate-400">
        <span>{scan.ingredients?.length || 0} ingredients</span>
        <span>{scan.sugar_count || 0} sugars</span>
        <span>{scan.banned_ingredients?.length || 0} conflicts</span>
      </div>
    </button>
  )
}

export function ScanHistory({ onSelectScan, selectedScanId }) {
  const [history, setHistory] = useState([])
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState(null)

  async function loadHistory() {
    setIsLoading(true)
    setError(null)

    try {
      const scans = await getHistory()
      setHistory(scans || [])
    } catch (loadError) {
      console.error('Failed to load scan history:', loadError)
      setError('Failed to load scan history.')
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    loadHistory()
  }, [])

  if (isLoading) {
    return (
      <Card className="p-6">
        <div className="mb-6 flex items-center gap-3">
          <History className="h-6 w-6 text-primary-500" />
          <h2 className="text-xl font-bold text-slate-900 dark:text-white">Scan History</h2>
        </div>
        <div className="space-y-3">
          {[0, 1, 2].map((item) => (
            <div key={item} className="h-20 animate-pulse rounded-2xl bg-slate-200 dark:bg-slate-800" />
          ))}
        </div>
      </Card>
    )
  }

  if (error) {
    return (
      <Card className="p-6">
        <div className="mb-4 flex items-center gap-3">
          <History className="h-6 w-6 text-primary-500" />
          <h2 className="text-xl font-bold text-slate-900 dark:text-white">Scan History</h2>
        </div>
        <div className="py-8 text-center">
          <XCircle className="mx-auto mb-4 h-12 w-12 text-red-500" />
          <p className="mb-4 text-slate-500 dark:text-slate-400">{error}</p>
          <Button onClick={loadHistory} variant="outline" size="sm">
            Try Again
          </Button>
        </div>
      </Card>
    )
  }

  if (history.length === 0) {
    return (
      <Card className="p-6">
        <div className="mb-6 flex items-center gap-3">
          <History className="h-6 w-6 text-primary-500" />
          <h2 className="text-xl font-bold text-slate-900 dark:text-white">Scan History</h2>
        </div>
        <div className="py-8 text-center">
          <History className="mx-auto mb-4 h-12 w-12 text-slate-400 dark:text-slate-600" />
          <p className="text-slate-600 dark:text-slate-400">No persisted scans yet.</p>
        </div>
      </Card>
    )
  }

  return (
    <Card className="p-6">
      <div className="mb-6 flex items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <History className="h-6 w-6 text-primary-500" />
          <h2 className="text-xl font-bold text-slate-900 dark:text-white">Scan History</h2>
        </div>

        <Button onClick={loadHistory} variant="ghost" size="sm" className="p-2" aria-label="Refresh history">
          <RefreshCw className="h-4 w-4" />
        </Button>
      </div>

      <div className="space-y-3">
        {history.map((scan) => (
          <HistoryItem
            key={scan.id}
            scan={scan}
            isSelected={selectedScanId === scan.id}
            onSelect={onSelectScan}
          />
        ))}
      </div>
    </Card>
  )
}
