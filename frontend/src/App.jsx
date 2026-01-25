import { useState, useEffect } from 'react'
import { checkHealth, analyzeIngredients, APIError } from './api'
import { Navbar } from './layout/Navbar'
import { StatusBadge } from './components/StatusBadge'
import { AnalysisForm } from './components/AnalysisForm'
import { AnalysisResults } from './components/AnalysisResults'
import { ScanHistory } from './components/ScanHistory'
import { ThemeProvider } from './context/ThemeContext' // Import context provider

function App() {
  const [backendStatus, setBackendStatus] = useState('checking...')
  const [error, setError] = useState(null)
  const [isLoading, setIsLoading] = useState(false)
  const [analysisResult, setAnalysisResult] = useState(null)
  const [currentView, setCurrentView] = useState('analyze')
  const [selectedHistoryScan, setSelectedHistoryScan] = useState(null)

  // ... (health check effect remains the same)
  useEffect(() => {
    checkHealth()
      .then((data) => setBackendStatus(data.message || 'Connected'))
      .catch((err) => {
        console.error('Backend health check failed:', err)
        if (err instanceof APIError) {
          setBackendStatus('Backend not available')
        } else {
          setBackendStatus('Connection error')
        }
      })
  }, [])

  const handleAnalysis = async (data) => {
    setIsLoading(true)
    setError(null)

    try {
      const result = await analyzeIngredients(data)
      setAnalysisResult(result)
    } catch (err) {
      console.error('Analysis failed:', err)

      let errorMessage = 'Failed to analyze ingredients. Please try again.'

      if (err instanceof APIError) {
        errorMessage = err.message

        if (err.details?.type === 'network') {
          errorMessage += ' Please check that the backend server is running on port 8000.'
        } else if (err.details?.type === 'timeout') {
          errorMessage += ' The request took too long. Please try with a smaller image or simpler text.'
        } else if (err.status === 500) {
          errorMessage += ' This might be a temporary issue with our analysis service.'
        }
      }

      setError(errorMessage)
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

  const handleViewHistory = () => {
    setCurrentView('history')
    setAnalysisResult(null)
    setSelectedHistoryScan(null)
    setError(null)
  }

  const handleBackToAnalyze = () => {
    setCurrentView('analyze')
    setSelectedHistoryScan(null)
    setError(null)
  }

  const handleSelectHistoryScan = (scan) => {
    setSelectedHistoryScan(scan)
    setAnalysisResult(scan)
    setCurrentView('analyze')
  }

  const handleNavigation = (view) => {
    if (view === 'analyze') {
      handleBackToAnalyze()
    } else if (view === 'history') {
      handleViewHistory()
    }
  }

  const handleRetryConnection = async () => {
    setBackendStatus('checking...')
    try {
      const data = await checkHealth()
      setBackendStatus(data.message || 'Connected')
      setError(null)
    } catch (err) {
      console.error('Retry connection failed:', err)
      setBackendStatus('Backend not available')
      setError('Unable to connect to the backend service. Please ensure the server is running.')
    }
  }

  return (
    <ThemeProvider>
      <div className="min-h-screen bg-slate-50 dark:bg-slate-950 pb-20 transition-colors duration-300">
        <Navbar onNavigate={handleNavigation} currentView={currentView} />

        <main className="pt-24 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between mb-8">
            <div>
              <h1 className="text-3xl font-bold text-slate-900 dark:text-white tracking-tight">
                {currentView === 'history' ? 'Scan History' : 'Ingredient Analyzer'}
              </h1>
              <p className="text-slate-500 dark:text-slate-400 mt-1">
                {currentView === 'history'
                  ? 'Review your recent ingredient analyses'
                  : 'Check food safety and dietary compatibility instantly.'
                }
              </p>
            </div>
            <div className="flex items-center gap-4">
              <StatusBadge
                status={backendStatus}
                onRetry={backendStatus.includes('not') ? handleRetryConnection : null}
              />
              {currentView === 'analyze' && (
                <button
                  onClick={handleViewHistory}
                  className="px-4 py-2 text-sm font-medium text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white border border-slate-200 dark:border-slate-700 hover:border-slate-300 dark:hover:border-slate-600 rounded-lg transition-colors"
                >
                  View History
                </button>
              )}
              {currentView === 'history' && (
                <button
                  onClick={handleBackToAnalyze}
                  className="px-4 py-2 text-sm font-medium text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white border border-slate-200 dark:border-slate-700 hover:border-slate-300 dark:hover:border-slate-600 rounded-lg transition-colors"
                >
                  New Analysis
                </button>
              )}
            </div>
          </div>

          {error && (
            <div className="mb-8 p-4 bg-red-50 dark:bg-red-500/10 border border-red-200 dark:border-red-500/20 rounded-xl">
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <h3 className="text-red-800 dark:text-red-400 font-medium mb-1">Error</h3>
                  <p className="text-red-600 dark:text-red-300 text-sm">{error}</p>
                </div>
                <button
                  onClick={() => setError(null)}
                  className="text-red-600 dark:text-red-400 hover:text-red-800 dark:hover:text-red-300 ml-4"
                  aria-label="Dismiss error"
                >
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                  </svg>
                </button>
              </div>
            </div>
          )}

          <div className="transition-all duration-500 ease-in-out">
            {currentView === 'history' ? (
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                <div className="lg:col-span-1">
                  <ScanHistory
                    onSelectScan={handleSelectHistoryScan}
                    selectedScanId={selectedHistoryScan?.id}
                  />
                </div>
                <div className="lg:col-span-2">
                  {selectedHistoryScan ? (
                    <AnalysisResults
                      results={selectedHistoryScan}
                      onReset={resetAnalysis}
                      isHistoryView={true}
                    />
                  ) : (
                    <div className="bg-white/50 dark:bg-slate-900/50 border border-slate-200 dark:border-slate-800 rounded-xl p-8 text-center">
                      <h3 className="text-lg font-medium text-slate-900 dark:text-slate-300 mb-2">
                        Select a scan to view details
                      </h3>
                      <p className="text-slate-500 dark:text-slate-500">
                        Choose a scan from your history to see the full analysis
                      </p>
                    </div>
                  )}
                </div>
              </div>
            ) : analysisResult ? (
              <AnalysisResults results={analysisResult} onReset={resetAnalysis} />
            ) : (
              <AnalysisForm onSubmit={handleAnalysis} isLoading={isLoading} />
            )}
          </div>
        </main>
      </div>
    </ThemeProvider>
  )
}

export default App
