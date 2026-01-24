import React from 'react';
import { Activity, Wifi, WifiOff } from 'lucide-react';
import { clsx } from 'clsx';

export function StatusBadge({ status }) {
    const isConnected = status !== 'Backend not connected' && status !== 'checking...';

    return (
        <div className={clsx(
            "inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-medium border transition-colors duration-300",
            isConnected
                ? "bg-emerald-500/10 border-emerald-500/20 text-emerald-400"
                : "bg-red-500/10 border-red-500/20 text-red-400"
        )}>
            {isConnected ? <Wifi className="w-3 h-3" /> : <WifiOff className="w-3 h-3" />}
            <span>{status}</span>
        </div>
    );
}
