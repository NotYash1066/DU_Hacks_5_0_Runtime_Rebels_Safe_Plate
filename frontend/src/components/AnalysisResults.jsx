import React from 'react';
import { motion } from 'framer-motion';
import { AlertOctagon, AlertTriangle, CheckCircle, Clock, Info, Sparkles, XCircle } from 'lucide-react';
import { clsx } from 'clsx';

import { Card } from '../ui/Card';
import { Button } from '../ui/Button';

function ScoreCircle({ score }) {
  const getColor = (value) => {
    if (value >= 80) return 'text-emerald-500 border-emerald-500 bg-emerald-500/10'
    if (value >= 50) return 'text-yellow-500 border-yellow-500 bg-yellow-500/10'
    return 'text-red-500 border-red-500 bg-red-500/10'
  }

  return (
    <motion.div
      initial={{ scale: 0.95, opacity: 0 }}
      animate={{ scale: 1, opacity: 1 }}
      className={clsx('relative mx-auto flex h-40 w-40 items-center justify-center rounded-full border-4 shadow-2xl', getColor(score))}
    >
      <div className="text-center">
        <span className="block text-5xl font-bold text-slate-900 dark:text-white">{score}</span>
        <span className="mt-1 block text-xs font-semibold uppercase tracking-[0.18em] text-slate-500 dark:text-slate-400">
          Health Score
        </span>
      </div>
    </motion.div>
  )
}

function SourceBadge({ source }) {
  const label = source === 'database'
    ? 'Database'
    : source === 'gemini'
    ? 'Gemini'
    : source === 'heuristic'
    ? 'Heuristic'
    : source

  return (
    <span className="inline-flex items-center rounded-full border border-slate-300 bg-white px-2 py-1 text-[11px] font-medium text-slate-600 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300">
      {label}
    </span>
  )
}

function IngredientCard({ ingredient }) {
  const getStatusColor = (category) => {
    switch (category) {
      case 'green':
        return 'border-emerald-200 bg-emerald-50 dark:border-emerald-500/20 dark:bg-emerald-500/10'
      case 'yellow':
        return 'border-yellow-200 bg-yellow-50 dark:border-yellow-500/20 dark:bg-yellow-500/10'
      case 'red':
        return 'border-red-200 bg-red-50 dark:border-red-500/20 dark:bg-red-500/10'
      default:
        return 'border-slate-200 bg-slate-50 dark:border-slate-700 dark:bg-slate-800'
    }
  }

  const getIcon = (category) => {
    switch (category) {
      case 'green':
        return <CheckCircle className="h-5 w-5 text-emerald-500" />
      case 'yellow':
        return <AlertTriangle className="h-5 w-5 text-yellow-500" />
      case 'red':
        return <AlertOctagon className="h-5 w-5 text-red-500" />
      default:
        return <Info className="h-5 w-5 text-slate-500" />
    }
  }

  return (
    <div className={clsx('rounded-2xl border p-4 transition-colors', getStatusColor(ingredient.category))}>
      <div className="flex items-start justify-between gap-3">
        <div className="flex-1">
          <div className="mb-1 flex items-center gap-2">
            {getIcon(ingredient.category)}
            <h4 className="font-medium capitalize text-slate-900 dark:text-slate-100">{ingredient.name}</h4>
          </div>
          <p className="text-sm leading-relaxed text-slate-600 dark:text-slate-300">{ingredient.description}</p>
          <div className="mt-3 flex flex-wrap gap-2">
            <SourceBadge source={ingredient.source} />
            {ingredient.is_sugar && (
              <span className="inline-flex items-center rounded-full border border-orange-500/20 bg-orange-500/10 px-2 py-1 text-[11px] font-medium text-orange-600 dark:text-orange-300">
                Sugar • {ingredient.sugar_severity}
              </span>
            )}
          </div>
        </div>
        <span className="rounded-full bg-slate-900/5 px-2 py-1 text-xs font-medium text-slate-500 dark:bg-white/5 dark:text-slate-400">
          {Math.round((ingredient.confidence || 0) * 100)}%
        </span>
      </div>
    </div>
  )
}

export function AnalysisResults({ results, onReset, isHistoryView = false }) {
  const { analysis_source, banned_ingredients, health_score, id, ingredients, input_mode, sugar_count, timestamp, warnings = [] } = results

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[360px_1fr]">
        <Card className="p-8">
          <h3 className="mb-6 text-lg font-semibold text-slate-900 dark:text-slate-100">Overall Rating</h3>
          <ScoreCircle score={health_score.score} />
          <p className="mt-6 text-sm leading-relaxed text-slate-600 dark:text-slate-300">{health_score.explanation.split('\n')[0]}</p>

          <div className="mt-6 grid grid-cols-2 gap-3 text-sm">
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 dark:border-slate-800 dark:bg-slate-950/40">
              <span className="block text-xs uppercase tracking-[0.2em] text-slate-500">Mode</span>
              <span className="mt-1 block font-medium capitalize text-slate-800 dark:text-slate-200">{input_mode}</span>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 dark:border-slate-800 dark:bg-slate-950/40">
              <span className="block text-xs uppercase tracking-[0.2em] text-slate-500">Source</span>
              <span className="mt-1 block font-medium text-slate-800 dark:text-slate-200">{analysis_source}</span>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 dark:border-slate-800 dark:bg-slate-950/40">
              <span className="block text-xs uppercase tracking-[0.2em] text-slate-500">Ingredients</span>
              <span className="mt-1 block font-medium text-slate-800 dark:text-slate-200">{ingredients.length}</span>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 dark:border-slate-800 dark:bg-slate-950/40">
              <span className="block text-xs uppercase tracking-[0.2em] text-slate-500">Added Sugars</span>
              <span className="mt-1 block font-medium text-slate-800 dark:text-slate-200">{sugar_count}</span>
            </div>
          </div>
        </Card>

        <div className="space-y-6">
          <Card className="p-6">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h3 className="text-lg font-semibold text-slate-900 dark:text-slate-100">Analysis Provenance</h3>
                <p className="mt-1 flex items-center gap-2 text-sm text-slate-500 dark:text-slate-400">
                  <Clock className="h-4 w-4" />
                  {timestamp ? new Date(timestamp).toLocaleString() : 'No timestamp'}
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <span className="rounded-full border border-slate-300 bg-white px-3 py-1 text-xs font-medium text-slate-600 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300">
                  ID {id?.slice(0, 8)}
                </span>
                <span className="inline-flex items-center rounded-full border border-primary-500/20 bg-primary-500/10 px-3 py-1 text-xs font-medium text-primary-700 dark:text-primary-300">
                  <Sparkles className="mr-1 h-3 w-3" />
                  {analysis_source}
                </span>
              </div>
            </div>

            {warnings.length > 0 && (
              <div className="mt-4 rounded-2xl border border-yellow-500/20 bg-yellow-500/10 p-4">
                <h4 className="mb-2 text-sm font-medium text-yellow-800 dark:text-yellow-200">Warnings</h4>
                <ul className="space-y-1 text-sm text-yellow-700 dark:text-yellow-300">
                  {warnings.map((warning) => (
                    <li key={warning}>{warning}</li>
                  ))}
                </ul>
              </div>
            )}

            {banned_ingredients?.length > 0 && (
              <div className="mt-4 rounded-2xl border border-red-500/20 bg-red-500/10 p-4">
                <div className="mb-2 flex items-center gap-2">
                  <XCircle className="h-5 w-5 text-red-500" />
                  <h4 className="text-sm font-medium text-red-800 dark:text-red-300">Preference Conflicts</h4>
                </div>
                <p className="text-sm text-red-700 dark:text-red-200">{banned_ingredients.join(', ')}</p>
              </div>
            )}
          </Card>

          <Card className="p-6">
            <div className="mb-4 flex items-center justify-between">
              <h3 className="text-lg font-semibold text-slate-900 dark:text-slate-100">Ingredient Breakdown</h3>
              <Button variant="ghost" onClick={onReset}>
                {isHistoryView ? 'Back to History' : 'Analyze Another'}
              </Button>
            </div>

            <div className="grid grid-cols-1 gap-3">
              {ingredients.map((ingredient) => (
                <IngredientCard key={`${ingredient.name}-${ingredient.source}`} ingredient={ingredient} />
              ))}
            </div>
          </Card>
        </div>
      </div>
    </div>
  )
}
