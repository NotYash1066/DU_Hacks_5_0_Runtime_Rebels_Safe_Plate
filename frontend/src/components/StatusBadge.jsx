import React from 'react';
import { Activity, Wifi, WifiOff, RefreshCw } from 'lucide-react';
import { clsx } from 'clsx';

export function StatusBadge({ status, onRetry }) {
    const isConnected = status !== 'Backend not connected' && 
                       status !== 'Backend not available' && 
                       status !== 'Connection error' && 
                       status !== 'checking...';
    
    const isChecking = status === 'checking...';

    return (
        <div className={clsx(
            "inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-medium border transition-colors duration-300",
            isConnected
                ? "bg-emerald-500/10 border-emerald-500/20 text-emerald-400"
                : isChecking
                ? "bg-yellow-500/10 border-yellow-500/20 text-yellow-400"
                : "bg-red-500/10 border-red-500/20 text-red-400"
        )}>
            {isConnected ? (
                <Wifi className="w-3 h-3" />
            ) : isChecking ? (
                <RefreshCw className="w-3 h-3 animate-spin" />
            ) : (
                <WifiOff className="w-3 h-3" />
            )}
            <span>{status}</span>
            {onRetry && !isChecking && (
                <button
                    onClick={onRetry}
                    className="ml-1 p-0.5 rounded hover:bg-red-500/20 transition-colors"
                    title="Retry connection"
                >
                    <RefreshCw className="w-3 h-3" />
                </button>
            )}
        </div>
    );
}
