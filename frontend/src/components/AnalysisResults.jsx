import React from 'react';
import { motion } from 'framer-motion';
import { AlertTriangle, CheckCircle, XCircle, AlertOctagon } from 'lucide-react';
import { Card } from '../ui/Card';
import { Button } from '../ui/Button';
import { clsx } from 'clsx';

function ScoreCircle({ score }) {
    const getColor = (s) => {
        if (s >= 80) return 'text-emerald-500 border-emerald-500';
        if (s >= 50) return 'text-yellow-500 border-yellow-500';
        return 'text-red-500 border-red-500';
    };

    return (
        <div className={clsx("relative flex items-center justify-center w-32 h-32 rounded-full border-4 mx-auto", getColor(score))}>
            <div className="text-center">
                <span className="text-4xl font-bold text-white">{score}</span>
                <span className="block text-xs uppercase tracking-wider font-medium opacity-80">Health Score</span>
            </div>
        </div>
    );
}

function IngredientCard({ ingredient }) {
    const getStatusColor = (category) => {
        switch (category) {
            case 'green': return 'bg-emerald-500/10 border-emerald-500/20 hover:border-emerald-500/50';
            case 'yellow': return 'bg-yellow-500/10 border-yellow-500/20 hover:border-yellow-500/50';
            case 'red': return 'bg-red-500/10 border-red-500/20 hover:border-red-500/50';
            default: return 'bg-slate-800 border-slate-700';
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
                        <h4 className="font-medium text-slate-100 capitalize">{ingredient.name}</h4>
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
                <Card className="p-6 md:col-span-1 text-center bg-gradient-to-b from-slate-900 to-slate-900/50">
                    <h3 className="text-lg font-medium text-slate-300 mb-6">Overall Rating</h3>
                    <ScoreCircle score={health_score.score} />
                    <p className="mt-6 text-sm text-slate-400">{health_score.explanation}</p>
                </Card>

                {/* Stats & Summary */}
                <div className="md:col-span-2 space-y-6">
                    <Card className="p-6">
                        <h3 className="text-lg font-medium text-slate-300 mb-4">Analysis Summary</h3>
                        <div className="grid grid-cols-2 gap-4">
                            <div className="p-4 rounded-xl bg-slate-950/50 border border-slate-800">
                                <span className="block text-2xl font-bold text-white mb-1">{ingredients.length}</span>
                                <span className="text-sm text-slate-500">Total Ingredients</span>
                            </div>
                            <div className="p-4 rounded-xl bg-slate-950/50 border border-slate-800">
                                <span className={clsx("block text-2xl font-bold mb-1", sugar_count > 0 ? "text-orange-400" : "text-emerald-400")}>
                                    {sugar_count}
                                </span>
                                <span className="text-sm text-slate-500">Added Sugars</span>
                            </div>
                        </div>

                        {banned_ingredients && banned_ingredients.length > 0 && (
                            <div className="mt-4 p-4 rounded-xl bg-red-500/10 border border-red-500/20">
                                <div className="flex items-center gap-2 mb-2">
                                    <XCircle className="w-5 h-5 text-red-500" />
                                    <h4 className="font-medium text-red-400">Dietary Warnings</h4>
                                </div>
                                <p className="text-sm text-red-300/80">
                                    Contains restricted ingredients: <span className="text-white font-medium">{banned_ingredients.join(', ')}</span>
                                </p>
                            </div>
                        )}
                    </Card>
                </div>
            </div>

            <div className="flex items-center justify-between pt-4">
                <h3 className="text-xl font-bold text-white">Ingredient Breakdown</h3>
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
