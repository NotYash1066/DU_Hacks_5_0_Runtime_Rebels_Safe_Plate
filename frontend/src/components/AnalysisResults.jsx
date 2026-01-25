import React from 'react';
import { motion } from 'framer-motion';
import { AlertTriangle, CheckCircle, XCircle, AlertOctagon } from 'lucide-react';
import { Card } from '../ui/Card';
import { Button } from '../ui/Button';
import { clsx } from 'clsx';

function ScoreCircle({ score }) {
    const getColor = (s) => {
        if (s >= 80) return 'text-emerald-400 border-emerald-400 bg-emerald-500/10';
        if (s >= 50) return 'text-yellow-400 border-yellow-400 bg-yellow-500/10';
        return 'text-red-400 border-red-400 bg-red-500/10';
    };

    const getScoreLabel = (s) => {
        if (s >= 80) return 'Excellent';
        if (s >= 60) return 'Good';
        if (s >= 40) return 'Fair';
        if (s >= 20) return 'Poor';
        return 'Very Poor';
    };

    return (
        <motion.div
            initial={{ scale: 0 }}
            animate={{ scale: 1 }}
            transition={{ type: "spring", stiffness: 200, damping: 15 }}
            className={clsx("relative flex items-center justify-center w-40 h-40 rounded-full border-4 mx-auto shadow-2xl", getColor(score))}
        >
            <div className="text-center">
                <span className="text-5xl font-bold text-slate-800 dark:text-white drop-shadow-lg">{score}</span>
                <span className="block text-xs uppercase tracking-wider font-semibold mt-1 opacity-90 text-slate-600 dark:text-slate-300">Health Score</span>
                <span className={clsx("block text-xs font-medium mt-2", getColor(score).split(' ')[0])}>
                    {getScoreLabel(score)}
                </span>
            </div>
            {/* Animated ring */}
            <div className={clsx("absolute inset-0 rounded-full border-4 opacity-20 animate-pulse", getColor(score).split(' ')[1])} />
        </motion.div>
    );
}

function IngredientCard({ ingredient }) {
    const getStatusColor = (category) => {
        switch (category) {
            case 'green': return 'bg-emerald-50 dark:bg-emerald-500/10 border-emerald-200 dark:border-emerald-500/20 hover:border-emerald-300 dark:hover:border-emerald-500/50';
            case 'yellow': return 'bg-yellow-50 dark:bg-yellow-500/10 border-yellow-200 dark:border-yellow-500/20 hover:border-yellow-300 dark:hover:border-yellow-500/50';
            case 'red': return 'bg-red-50 dark:bg-red-500/10 border-red-200 dark:border-red-500/20 hover:border-red-300 dark:hover:border-red-500/50';
            default: return 'bg-slate-50 dark:bg-slate-800 border-slate-200 dark:border-slate-700';
        }
    };

    const getIcon = (category) => {
        switch (category) {
            case 'green': return <CheckCircle className="w-5 h-5 text-emerald-500" />;
            case 'yellow': return <AlertTriangle className="w-5 h-5 text-yellow-500" />;
            case 'red': return <AlertOctagon className="w-5 h-5 text-red-500" />;
            default: return null;
        }
    };

    return (
        <div className={clsx("p-4 rounded-xl border transition-colors", getStatusColor(ingredient.category))}>
            <div className="flex items-start justify-between gap-3">
                <div className="flex-1">
                    <div className="flex items-center gap-2 mb-1">
                        {getIcon(ingredient.category)}
                        <h4 className="font-medium text-slate-900 dark:text-slate-100 capitalize">{ingredient.name}</h4>
                    </div>
                    <p className="text-sm text-slate-400 leading-relaxed">{ingredient.description}</p>
                    {ingredient.is_sugar && (
                        <div className="mt-2 inline-flex items-center px-2 py-1 rounded bg-orange-500/10 text-orange-400 text-xs font-medium border border-orange-500/20">
                            Sugar Source • {ingredient.sugar_severity}
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}

export function AnalysisResults({ results, onReset, isHistoryView = false }) {
    const { health_score, ingredients, sugar_count, banned_ingredients } = results;

    return (
        <div className="space-y-6 animate-in fade-in slide-in-from-bottom-4 duration-500">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                {/* Score Card */}
                <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.1 }}
                >
                    <Card className="p-8 md:col-span-1 text-center bg-white dark:bg-gradient-to-br dark:from-slate-900 dark:via-slate-900/95 dark:to-slate-800/50 backdrop-blur-xl border-slate-200 dark:border-slate-800 shadow-2xl">
                        <h3 className="text-lg font-semibold text-slate-800 dark:text-slate-200 mb-8 tracking-wide">Overall Rating</h3>
                        <ScoreCircle score={health_score.score} />
                        <div className="mt-8 space-y-3">
                            <p className="text-sm font-medium text-slate-600 dark:text-slate-300 leading-relaxed">
                                {health_score.explanation.split('\n')[0]}
                            </p>
                            {health_score.explanation.includes('Details:') && (
                                <details className="text-left mt-4">
                                    <summary className="text-xs text-slate-500 dark:text-slate-400 cursor-pointer hover:text-slate-700 dark:hover:text-slate-300 transition-colors font-medium">
                                        View scoring details
                                    </summary>
                                    <div className="mt-3 p-3 rounded-lg bg-slate-50 dark:bg-slate-950/50 border border-slate-200 dark:border-slate-800 max-h-48 overflow-y-auto">
                                        <div className="text-xs text-slate-500 dark:text-slate-400 space-y-1 font-mono">
                                            {health_score.explanation.split('\n').slice(1).map((line, idx) => (
                                                line.trim() && (
                                                    <div key={idx} className="py-1 border-b border-slate-200/50 dark:border-slate-800/50 last:border-0">
                                                        {line}
                                                    </div>
                                                )
                                            ))}
                                        </div>
                                    </div>
                                </details>
                            )}
                        </div>
                    </Card>
                </motion.div>

                {/* Stats & Summary */}
                <div className="md:col-span-2 space-y-6">
                    <Card className="p-6">
                        <h3 className="text-lg font-medium text-slate-800 dark:text-slate-300 mb-4">Analysis Summary</h3>
                        <div className="grid grid-cols-2 gap-4">
                            <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-950/50 border border-slate-200 dark:border-slate-800">
                                <span className="block text-2xl font-bold text-slate-900 dark:text-white mb-1">{ingredients.length}</span>
                                <span className="text-sm text-slate-500">Total Ingredients</span>
                            </div>
                            <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-950/50 border border-slate-200 dark:border-slate-800">
                                <span className={clsx("block text-2xl font-bold mb-1", sugar_count > 0 ? "text-orange-500 dark:text-orange-400" : "text-emerald-500 dark:text-emerald-400")}>
                                    {sugar_count}
                                </span>
                                <span className="text-sm text-slate-500">Added Sugars</span>
                            </div>
                        </div>

                        {banned_ingredients && banned_ingredients.length > 0 && (
                            <div className="mt-4 p-4 rounded-xl bg-red-50 dark:bg-red-500/10 border border-red-100 dark:border-red-500/20">
                                <div className="flex items-center gap-2 mb-2">
                                    <XCircle className="w-5 h-5 text-red-500" />
                                    <h4 className="font-medium text-red-700 dark:text-red-400">Dietary Warnings</h4>
                                </div>
                                <p className="text-sm text-red-600/80 dark:text-red-300/80">
                                    Contains restricted ingredients: <span className="text-red-800 dark:text-white font-medium">{banned_ingredients.join(', ')}</span>
                                </p>
                            </div>
                        )}
                    </Card>
                </div>
            </div>

            <div className="flex items-center justify-between pt-4">
                <h3 className="text-xl font-bold text-slate-900 dark:text-white">Ingredient Breakdown</h3>
                <div className="flex items-center gap-2">
                    {isHistoryView && (
                        <Button variant="ghost" onClick={onReset} className="text-sm">
                            Back to History
                        </Button>
                    )}
                    {!isHistoryView && (
                        <Button variant="ghost" onClick={onReset} className="text-sm">
                            Analyze Another
                        </Button>
                    )}
                </div>
            </div>

            <div className="grid grid-cols-1 gap-3">
                {ingredients.map((ing, idx) => (
                    <IngredientCard key={idx} ingredient={ing} />
                ))}
            </div>

            <div className="pt-8 flex justify-center">
                <Button
                    onClick={onReset}
                    variant="secondary"
                    className="w-full md:w-auto min-w-[200px]"
                >
                    {isHistoryView ? 'Back to History' : 'Start New Analysis'}
                </Button>
            </div>
        </div>
    );
}
