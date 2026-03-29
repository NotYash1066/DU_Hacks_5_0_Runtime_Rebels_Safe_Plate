import { useEffect, useState } from 'react'

import { analyzeIngredients, APIError, checkHealth } from './api'
import { AnalysisForm } from './components/AnalysisForm'
import { AnalysisResults } from './components/AnalysisResults'
import { ScanHistory } from './components/ScanHistory'
import { StatusBadge } from './components/StatusBadge'
import { ThemeProvider } from './context/ThemeContext'
import { Navbar } from './layout/Navbar'

function App() {
  const [health, setHealth] = useState(null)
  const [isCheckingHealth, setIsCheckingHealth] = useState(true)
  const [error, setError] = useState(null)
  const [isLoading, setIsLoading] = useState(false)
  const [analysisResult, setAnalysisResult] = useState(null)
  const [currentView, setCurrentView] = useState('analyze')
  const [selectedHistoryScan, setSelectedHistoryScan] = useState(null)

  const loadHealth = async () => {
    setIsCheckingHealth(true)
    try {
      const status = await checkHealth()
      setHealth(status)
      setError(null)
    } catch (healthError) {
      console.error('Backend health check failed:', healthError)
      setHealth({ message: 'Backend unavailable', status: 'offline', services: {} })
    } finally {
      setIsCheckingHealth(false)
    }
  }

  useEffect(() => {
    loadHealth()
  }, [])

  const handleAnalysis = async (data) => {
    setIsLoading(true)
    setError(null)

    try {
      const result = await analyzeIngredients(data)
      setAnalysisResult(result)
      setSelectedHistoryScan(null)
      await loadHealth()
    } catch (analysisError) {
      console.error('Analysis failed:', analysisError)
      if (analysisError instanceof APIError) {
        setError(analysisError.message)
      } else {
        setError('Analysis failed. Please try again.')
      }
    } finally {
      setIsLoading(false)
    }
  }

  const resetAnalysis = () => {
    setAnalysisResult(null)
    setSelectedHistoryScan(null)
    setError(null)
    setCurrentView('analyze')
  }

  const handleSelectHistoryScan = (scan) => {
    setSelectedHistoryScan(scan)
    setAnalysisResult(scan)
    setCurrentView('analyze')
    setError(null)
  }

  return (
    <ThemeProvider>
      <div className="min-h-screen bg-slate-50 pb-20 transition-colors duration-300 dark:bg-slate-950">
        <Navbar onNavigate={setCurrentView} currentView={currentView} />

        <main className="mx-auto max-w-7xl px-4 pt-24 sm:px-6 lg:px-8">
          <div className="mb-8 flex flex-col justify-between gap-6 lg:flex-row lg:items-center">
            <div>
              <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
                {currentView === 'history' ? 'Scan History' : 'Ingredient Analyzer'}
              </h1>
              <p className="mt-1 text-slate-500 dark:text-slate-400">
                Portfolio-ready food label analysis with persistent history, OCR preview, and model-backed image scans.
              </p>
            </div>

            <StatusBadge health={health} isChecking={isCheckingHealth} onRetry={loadHealth} />
          </div>

          {error && (
            <div className="mb-6 rounded-2xl border border-red-500/20 bg-red-500/10 p-4 text-sm text-red-700 dark:text-red-200">
              {error}
            </div>
          )}

          {currentView === 'history' ? (
            <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
              <div className="lg:col-span-1">
                <ScanHistory onSelectScan={handleSelectHistoryScan} selectedScanId={selectedHistoryScan?.id} />
              </div>
              <div className="lg:col-span-2">
                {selectedHistoryScan ? (
                  <AnalysisResults results={selectedHistoryScan} onReset={() => setCurrentView('history')} isHistoryView />
                ) : (
                  <div className="rounded-2xl border border-slate-200 bg-white p-8 text-center text-slate-500 shadow-xl dark:border-slate-800 dark:bg-slate-900/60 dark:text-slate-400">
                    Select a saved scan to review the full analysis.
                  </div>
                )}
              </div>
            </div>
          ) : analysisResult ? (
            <AnalysisResults results={analysisResult} onReset={resetAnalysis} />
          ) : (
            <AnalysisForm onSubmit={handleAnalysis} isLoading={isLoading} health={health} />
          )}
        </main>
      </div>
    </ThemeProvider>
  )
}

export default App
