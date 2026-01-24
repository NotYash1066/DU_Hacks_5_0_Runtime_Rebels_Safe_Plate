import { useState, useEffect } from 'react'
import { checkHealth, analyzeIngredients } from './api'
import { Navbar } from './layout/Navbar'
import { StatusBadge } from './components/StatusBadge'
import { AnalysisForm } from './components/AnalysisForm'
import { AnalysisResults } from './components/AnalysisResults'
// App.css is empty/removed in favor of Tailwind

function App() {
  const [backendStatus, setBackendStatus] = useState('checking...')
  const [error, setError] = useState(null)
  const [isLoading, setIsLoading] = useState(false)
  const [analysisResult, setAnalysisResult] = useState(null)

  // Check backend health on mount
  useEffect(() => {
    checkHealth()
      .then((data) => setBackendStatus(data.message || 'Connected'))
      .catch((err) => {
        console.error(err)
        setBackendStatus('Backend not connected')
      })
  }, [])

  const handleAnalysis = async (data) => {
    setIsLoading(true)
    setError(null)

    try {
      const result = await analyzeIngredients(data)
      setAnalysisResult(result)
    } catch (err) {
      console.error(err)
      setError(err.message || 'Failed to analyze ingredients. Please try again.')
    } finally {
      setIsLoading(false)
    }
  }

  const resetAnalysis = () => {
    setAnalysisResult(null)
    setError(null)
  }

  return (
    <div className="min-h-screen bg-slate-950 pb-20">
      <Navbar />

      <main className="pt-24 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-3xl font-bold text-white tracking-tight">Ingredient Analyzer</h1>
            <p className="text-slate-400 mt-1">Check food safety and dietary compatibility instantly.</p>
          </div>
          <StatusBadge status={backendStatus} />
        </div>

        {error && (
          <div className="mb-8 p-4 bg-red-500/10 border border-red-500/20 rounded-xl text-red-400">
            {error}
          </div>
        )}

        <div className="transition-all duration-500 ease-in-out">
          {analysisResult ? (
            <AnalysisResults results={analysisResult} onReset={resetAnalysis} />
          ) : (
            <AnalysisForm onSubmit={handleAnalysis} isLoading={isLoading} />
          )}
        </div>
      </main>
    </div>
  )
}

export default App
