import React from 'react';
import { RefreshCw, Wifi, WifiOff } from 'lucide-react';
import { clsx } from 'clsx';

function ServicePill({ name, available }) {
  return (
    <span
      className={clsx(
        'inline-flex items-center rounded-full border px-2 py-0.5 text-[11px] font-medium',
        available
          ? 'border-emerald-500/20 bg-emerald-500/10 text-emerald-600 dark:text-emerald-300'
          : 'border-yellow-500/20 bg-yellow-500/10 text-yellow-700 dark:text-yellow-300',
      )}
    >
      {name}
    </span>
  )
}

export function StatusBadge({ health, isChecking = false, onRetry }) {
  const status = health?.status || (isChecking ? 'checking' : 'offline')
  const services = health?.services || {}

  const isHealthy = status === 'healthy'

  return (
    <div className="flex flex-col items-end gap-2">
      <div
        className={clsx(
          'inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium transition-colors duration-300',
          isChecking
            ? 'border-yellow-500/20 bg-yellow-500/10 text-yellow-700 dark:text-yellow-300'
            : isHealthy
            ? 'border-emerald-500/20 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300'
            : 'border-red-500/20 bg-red-500/10 text-red-700 dark:text-red-300',
        )}
      >
        {isChecking ? (
          <RefreshCw className="h-3 w-3 animate-spin" />
        ) : isHealthy ? (
          <Wifi className="h-3 w-3" />
        ) : (
          <WifiOff className="h-3 w-3" />
        )}
        <span>{health?.message || (isChecking ? 'Checking backend' : 'Backend unavailable')}</span>
        {onRetry && !isChecking && (
          <button
            type="button"
            onClick={onRetry}
            className="ml-1 rounded p-0.5 hover:bg-black/5 dark:hover:bg-white/10"
            title="Retry backend check"
          >
            <RefreshCw className="h-3 w-3" />
          </button>
        )}
      </div>

      {Object.keys(services).length > 0 && (
        <div className="flex flex-wrap justify-end gap-1">
          <ServicePill name="DB" available={services.database?.available} />
          <ServicePill name="OCR" available={services.ocr?.available} />
          <ServicePill name="Model" available={services.model?.available} />
          <ServicePill name="Gemini" available={services.gemini?.available} />
        </div>
      )}
    </div>
  )
}
