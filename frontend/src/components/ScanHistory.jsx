import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { History, Clock, ChevronRight, AlertTriangle, CheckCircle, XCircle, RefreshCw } from 'lucide-react';
import { Card } from '../ui/Card';
import { Button } from '../ui/Button';
import { getHistory } from '../api';
import { clsx } from 'clsx';

function HistoryItem({ scan, onSelect, isSelected }) {
    const getScoreColor = (score) => {
        if (score >= 80) return 'text-emerald-500';
        if (score >= 50) return 'text-yellow-500';
        return 'text-red-500';
    };

    const getScoreBgColor = (score) => {
        if (score >= 80) return 'bg-emerald-500/10 border-emerald-500/20';
        if (score >= 50) return 'bg-yellow-500/10 border-yellow-500/20';
        return 'bg-red-500/10 border-red-500/20';
    };

    // Generate a simple product name from ingredients
    const getProductName = (ingredients) => {
        if (!ingredients || ingredients.length === 0) return 'Unknown Product';

        // Take first few ingredients to create a simple name
        const firstIngredients = ingredients.slice(0, 2).map(ing => ing.name);
        if (ingredients.length > 2) {
            return `${firstIngredients.join(', ')} + ${ingredients.length - 2} more`;
        }
        return firstIngredients.join(', ');
    };

    const formatTimestamp = (timestamp) => {
        if (!timestamp) return 'Unknown time';

        try {
            // Handle both string and Date objects
            const date = typeof timestamp === 'string' ? new Date(timestamp) : timestamp;

            // Check if date is valid
            if (isNaN(date.getTime())) return 'Unknown time';

            const now = new Date();
            const diffMs = now - date;
            const diffMins = Math.floor(diffMs / (1000 * 60));
            const diffHours = Math.floor(diffMs / (1000 * 60 * 60));

            if (diffMins < 1) return 'Just now';
            if (diffMins < 60) return `${diffMins}m ago`;
            if (diffHours < 24) return `${diffHours}h ago`;

            return date.toLocaleDateString();
        } catch (e) {
            return 'Unknown time';
        }
    };

    return (
        <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className={clsx(
                "p-4 rounded-xl border cursor-pointer transition-all duration-200 hover:border-primary-500/50",
                isSelected
                    ? "border-primary-500/50 bg-primary-50 dark:bg-primary-500/5"
                    : "border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800/50 hover:bg-slate-50 dark:hover:bg-slate-800"
            )}
            onClick={() => onSelect(scan)}
        >
            <div className="flex items-center justify-between">
                <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-3 mb-2">
                        <div className={clsx(
                            "flex items-center justify-center w-10 h-10 rounded-full border text-sm font-bold",
                            getScoreBgColor(scan.health_score?.score || 0)
                        )}>
                            <span className={getScoreColor(scan.health_score?.score || 0)}>
                                {scan.health_score?.score || 0}
                            </span>
                        </div>
                        <div className="flex-1 min-w-0">
                            <h4 className="font-medium text-slate-900 dark:text-slate-200 truncate">
                                {getProductName(scan.ingredients)}
                            </h4>
                            <div className="flex items-center gap-2 mt-1">
                                <Clock className="w-3 h-3 text-slate-500" />
                                <span className="text-xs text-slate-500">
                                    {formatTimestamp(scan.timestamp)}
                                </span>
                            </div>
                        </div>
                    </div>

                    <div className="flex items-center gap-4 text-xs">
                        <span className="text-slate-400">
                            {scan.ingredients?.length || 0} ingredients
                        </span>
                        {scan.sugar_count > 0 && (
                            <span className="text-orange-400">
                                {scan.sugar_count} sugar{scan.sugar_count !== 1 ? 's' : ''}
                            </span>
                        )}
                        {scan.banned_ingredients?.length > 0 && (
                            <span className="text-red-400">
                                {scan.banned_ingredients.length} warning{scan.banned_ingredients.length !== 1 ? 's' : ''}
                            </span>
                        )}
                    </div>
                </div>

                <ChevronRight className={clsx(
                    "w-5 h-5 transition-colors",
                    isSelected ? "text-primary-400" : "text-slate-500"
                )} />
            </div>
        </motion.div>
    );
}

export function ScanHistory({ onSelectScan, selectedScanId }) {
    const [history, setHistory] = useState([]);
    const [isLoading, setIsLoading] = useState(true);
    const [error, setError] = useState(null);

    useEffect(() => {
        loadHistory();
    }, []);

    const loadHistory = async () => {
        setIsLoading(true);
        setError(null);

        try {
            const historyData = await getHistory();
            setHistory(historyData || []);
        } catch (err) {
            console.error('Failed to load history:', err);
            setError('Failed to load scan history');
        } finally {
            setIsLoading(false);
        }
    };

    const handleSelectScan = (scan) => {
        // Generate a simple ID for the scan if it doesn't have one
        const scanId = scan.id || `scan_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
        onSelectScan({ ...scan, id: scanId });
    };

    if (isLoading) {
        return (
            <Card className="p-6">
                <div className="flex items-center gap-3 mb-6">
                    <History className="w-6 h-6 text-primary-500" />
                    <h2 className="text-xl font-bold text-slate-900 dark:text-white">Scan History</h2>
                </div>
                <div className="space-y-3">
                    {[...Array(3)].map((_, i) => (
                        <div key={i} className="animate-pulse">
                            <div className="h-20 bg-slate-200 dark:bg-slate-800 rounded-xl"></div>
                        </div>
                    ))}
                </div>
            </Card>
        );
    }

    if (error) {
        return (
            <Card className="p-6">
                <div className="flex items-center gap-3 mb-4">
                    <History className="w-6 h-6 text-primary-500" />
                    <h2 className="text-xl font-bold text-slate-900 dark:text-white">Scan History</h2>
                </div>
                <div className="text-center py-8">
                    <XCircle className="w-12 h-12 text-red-500 mx-auto mb-4" />
                    <p className="text-slate-500 dark:text-slate-400 mb-4">{error}</p>
                    <Button onClick={loadHistory} variant="outline" size="sm">
                        Try Again
                    </Button>
                </div>
            </Card>
        );
    }

    if (history.length === 0) {
        return (
            <Card className="p-6">
                <div className="flex items-center gap-3 mb-6">
                    <History className="w-6 h-6 text-primary-500" />
                    <h2 className="text-xl font-bold text-slate-900 dark:text-white">Scan History</h2>
                </div>
                <div className="text-center py-8">
                    <History className="w-12 h-12 text-slate-400 dark:text-slate-600 mx-auto mb-4" />
                    <p className="text-slate-600 dark:text-slate-400 mb-2">No scans yet</p>
                    <p className="text-sm text-slate-500">
                        Your recent ingredient analyses will appear here
                    </p>
                </div>
            </Card>
        );
    }

    return (
        <Card className="p-6">
            <div className="flex items-center justify-between mb-6">
                <div className="flex items-center gap-3">
                    <History className="w-6 h-6 text-primary-500" />
                    <h2 className="text-xl font-bold text-slate-900 dark:text-white">Scan History</h2>
                </div>
                <div className="flex items-center gap-2">
                    <span className="text-sm text-slate-500">
                        {history.length} scan{history.length !== 1 ? 's' : ''}
                    </span>
                    <Button
                        onClick={loadHistory}
                        variant="ghost"
                        size="sm"
                        className="p-2"
                        disabled={isLoading}
                        aria-label="Refresh history"
                    >
                        <RefreshCw className={clsx("w-4 h-4", isLoading && "animate-spin")} />
                    </Button>
                </div>
            </div>

            <div className="space-y-3 max-h-96 overflow-y-auto">
                {history.map((scan, index) => {
                    const scanId = scan.id || `scan_${index}`;
                    return (
                        <HistoryItem
                            key={scanId}
                            scan={scan}
                            onSelect={handleSelectScan}
                            isSelected={selectedScanId === scanId}
                        />
                    );
                })}
            </div>

            {history.length >= 10 && (
                <div className="mt-4 pt-4 border-t border-slate-700">
                    <p className="text-xs text-slate-500 text-center">
                        Showing last 10 scans • History clears when session ends
                    </p>
                </div>
            )}
        </Card>
    );
}