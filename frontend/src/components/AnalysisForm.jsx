import React, { useRef, useState } from 'react';
import { AlertCircle, Camera, Image as ImageIcon, List, ScanText, Search, Type, Upload } from 'lucide-react';
import { clsx } from 'clsx';

import { extractTextFromImage } from '../api';
import { CameraCapture } from './CameraCapture';
import { PreferenceManager } from './PreferenceManager';
import ocrService from '../services/ocrService';
import { Button } from '../ui/Button';
import { Card } from '../ui/Card';

const FORM_MODES = [
  { id: 'text', label: 'Manual Text', icon: Type },
  { id: 'ingredients', label: 'Ingredient List', icon: List },
  { id: 'image', label: 'Image Scan', icon: ScanText },
]

function parseIngredientList(text) {
  return text
    .split(/[\n,;]/)
    .map((value) => value.trim())
    .filter(Boolean)
}

export function AnalysisForm({ onSubmit, isLoading, health }) {
  const [mode, setMode] = useState('text')
  const [textInput, setTextInput] = useState('')
  const [ingredientInput, setIngredientInput] = useState('')
  const [userPreferences, setUserPreferences] = useState({ allergies: [], dietary_restrictions: [] })
  const [image, setImage] = useState(null)
  const [previewUrl, setPreviewUrl] = useState(null)
  const [ocrResult, setOcrResult] = useState(null)
  const [ocrProgress, setOcrProgress] = useState(0)
  const [isProcessingOCR, setIsProcessingOCR] = useState(false)
  const [ocrError, setOcrError] = useState(null)
  const [showCamera, setShowCamera] = useState(false)

  const fileInputRef = useRef(null)
  const userPreferencesRef = useRef(userPreferences)

  const normalizeConfidence = (value) => (value <= 1 ? Math.round(value * 100) : Math.round(value))

  const setModeSafely = (nextMode) => {
    setMode(nextMode)
  }

  const handleImageUpload = async (event) => {
    const file = event.target.files?.[0]
    if (!file) return

    const reader = new FileReader()
    reader.onloadend = async () => {
      const base64 = reader.result.split(',')[1]
      setImage(base64)
      setPreviewUrl(reader.result)
      setModeSafely('image')
      await processOCR(file, base64)
    }
    reader.readAsDataURL(file)
  }

  const handleCameraCapture = async (base64Data, imageSrc) => {
    setImage(base64Data)
    setPreviewUrl(imageSrc)
    setShowCamera(false)
    setModeSafely('image')

    const response = await fetch(imageSrc)
    const blob = await response.blob()
    const file = new File([blob], 'camera-capture.jpg', { type: 'image/jpeg' })
    await processOCR(file, base64Data)
  }

  const processOCR = async (imageFile, base64Data) => {
    setIsProcessingOCR(true)
    setOcrError(null)
    setOcrResult(null)
    setOcrProgress(0)

    try {
      const browserResult = await ocrService.extractText(imageFile, setOcrProgress)
      const confidence = normalizeConfidence(browserResult.confidence)
      const ingredients = ocrService.parseIngredients(browserResult.text)

      setOcrResult({
        extractedText: browserResult.text,
        confidence,
        ingredients,
        source: 'browser-ocr',
        warnings: [],
      })
    } catch (browserError) {
      try {
        const backendResult = await extractTextFromImage(base64Data)
        setOcrResult({
          extractedText: backendResult.extracted_text,
          confidence: normalizeConfidence(backendResult.confidence),
          ingredients: backendResult.ingredients || [],
          source: backendResult.extraction_source || 'ocr',
          warnings: backendResult.warnings || [],
        })
      } catch (backendError) {
        console.error('OCR preview failed:', backendError)
        setOcrError(backendError.message || 'OCR preview failed.')
      }
    } finally {
      setIsProcessingOCR(false)
      setOcrProgress(0)
    }
  }

  const clearImage = () => {
    setImage(null)
    setPreviewUrl(null)
    setOcrResult(null)
    setOcrError(null)
    if (fileInputRef.current) fileInputRef.current.value = ''
  }

  const switchImageToText = () => {
    if (ocrResult?.extractedText) {
      setTextInput(ocrResult.extractedText)
    }
    setModeSafely('text')
  }

  const switchImageToIngredients = () => {
    if (ocrResult?.ingredients?.length) {
      setIngredientInput(ocrResult.ingredients.join(', '))
    }
    setModeSafely('ingredients')
  }

  const handleSubmit = (event) => {
    event.preventDefault()

    const payload = { user_preferences: userPreferencesRef.current }

    if (mode === 'text') {
      if (!textInput.trim()) return
      payload.text = textInput.trim()
    } else if (mode === 'ingredients') {
      const ingredients = parseIngredientList(ingredientInput)
      if (ingredients.length === 0) return
      payload.ingredients = ingredients
    } else {
      if (!image) return
      payload.image_base64 = image
    }

    onSubmit(payload)
  }

  const backendUnavailable = !health || health.status === 'offline'
  const modelUnavailable = health?.services?.model && !health.services.model.available
  const geminiUnavailable = health?.services?.gemini && !health.services.gemini.available

  const handlePreferencesChange = (nextPreferences) => {
    userPreferencesRef.current = nextPreferences
    setUserPreferences(nextPreferences)
  }

  return (
    <Card className="mx-auto max-w-4xl p-6">
      <div className="mb-8">
        <h2 className="text-2xl font-bold text-slate-900 dark:text-white">Analyze Your Food</h2>
        <p className="mt-2 text-slate-500 dark:text-slate-400">
          Choose a submission mode, keep OCR as a preview aid, and let the backend perform the final analysis.
        </p>
      </div>

      <div className="mb-6 flex flex-wrap gap-3">
        {FORM_MODES.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            type="button"
            onClick={() => setModeSafely(id)}
            className={clsx(
              'inline-flex items-center gap-2 rounded-full border px-4 py-2 text-sm font-medium transition-colors',
              mode === id
                ? 'border-primary-500 bg-primary-500/10 text-primary-700 dark:text-primary-300'
                : 'border-slate-200 bg-white text-slate-600 hover:border-slate-300 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-400 dark:hover:border-slate-600',
            )}
          >
            <Icon className="h-4 w-4" />
            {label}
          </button>
        ))}
      </div>

      {(backendUnavailable || modelUnavailable || geminiUnavailable) && (
        <div className="mb-6 rounded-2xl border border-yellow-500/20 bg-yellow-500/10 p-4 text-sm text-yellow-800 dark:text-yellow-200">
          {backendUnavailable && <p>The backend is unavailable. Submission and saved preferences will fail until it reconnects.</p>}
          {!backendUnavailable && modelUnavailable && <p>The image model is unavailable, so image scans will rely on OCR fallback.</p>}
          {!backendUnavailable && geminiUnavailable && <p>Gemini enrichment is unavailable, so unknown ingredients will fall back to heuristics.</p>}
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-6">
        {mode === 'image' && (
          <div className="space-y-4">
            {!previewUrl ? (
              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                <label
                  htmlFor="image-upload"
                  className="relative flex h-40 cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-slate-300 bg-slate-50 text-slate-600 transition-colors hover:border-primary-500 hover:bg-primary-500/5 dark:border-slate-700 dark:bg-slate-900/40 dark:text-slate-300 dark:hover:border-primary-500"
                >
                  <div className="mb-3 rounded-full bg-white p-4 shadow-lg dark:bg-slate-800">
                    <Upload className="h-6 w-6 text-primary-500" />
                  </div>
                  <span className="font-semibold">Upload Photo</span>
                  <span className="mt-1 text-xs text-slate-500">Select an ingredient label image</span>
                </label>

                <button
                  type="button"
                  onClick={() => setShowCamera(true)}
                  className="flex h-40 flex-col items-center justify-center rounded-2xl border-2 border-dashed border-slate-300 bg-slate-50 text-slate-600 transition-colors hover:border-blue-500 hover:bg-blue-500/5 dark:border-slate-700 dark:bg-slate-900/40 dark:text-slate-300 dark:hover:border-blue-500"
                >
                  <div className="mb-3 rounded-full bg-white p-4 shadow-lg dark:bg-slate-800">
                    <Camera className="h-6 w-6 text-blue-500" />
                  </div>
                  <span className="font-semibold">Take Photo</span>
                  <span className="mt-1 text-xs text-slate-500">Use your device camera</span>
                </button>
              </div>
            ) : (
              <div className="space-y-4">
                <div className="overflow-hidden rounded-2xl border border-slate-200 bg-slate-950 dark:border-slate-800">
                  <div className="relative flex aspect-video items-center justify-center bg-slate-950/80">
                    <img src={previewUrl} alt="Ingredient label preview" className="max-h-72 w-auto object-contain" />
                    <button
                      type="button"
                      onClick={clearImage}
                      className="absolute right-3 top-3 rounded-full bg-black/60 p-2 text-white transition-colors hover:bg-black/80"
                    >
                      <AlertCircle className="h-4 w-4" />
                    </button>
                  </div>

                  {isProcessingOCR && (
                    <div className="space-y-3 border-t border-slate-800 p-4 text-white">
                      <div className="flex items-center gap-3">
                        <ImageIcon className="h-5 w-5 text-primary-400" />
                        <span className="font-medium">Generating OCR preview...</span>
                      </div>
                      <div className="h-2 overflow-hidden rounded-full bg-slate-800">
                        <div className="h-full rounded-full bg-primary-500 transition-all duration-300" style={{ width: `${Math.max(5, ocrProgress)}%` }} />
                      </div>
                    </div>
                  )}
                </div>

                {ocrResult && !isProcessingOCR && (
                  <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4 dark:border-slate-800 dark:bg-slate-900/40">
                    <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <h3 className="font-semibold text-slate-900 dark:text-slate-100">OCR Preview</h3>
                        <p className="text-sm text-slate-500 dark:text-slate-400">
                          Source: {ocrResult.source} • Confidence: {ocrResult.confidence}%
                        </p>
                      </div>
                      <div className="flex flex-wrap gap-2">
                        <Button type="button" size="sm" variant="outline" onClick={switchImageToText}>
                          Edit As Text
                        </Button>
                        <Button type="button" size="sm" variant="outline" onClick={switchImageToIngredients}>
                          Use Ingredient List
                        </Button>
                      </div>
                    </div>

                    {ocrResult.extractedText && (
                      <div className="rounded-xl border border-slate-200 bg-white p-3 text-sm text-slate-700 dark:border-slate-800 dark:bg-slate-950/50 dark:text-slate-300">
                        {ocrResult.extractedText}
                      </div>
                    )}

                    {ocrResult.warnings?.length > 0 && (
                      <div className="mt-3 rounded-xl border border-yellow-500/20 bg-yellow-500/10 px-3 py-2 text-xs text-yellow-800 dark:text-yellow-200">
                        {ocrResult.warnings.join(' ')}
                      </div>
                    )}
                  </div>
                )}

                {ocrError && (
                  <div className="rounded-2xl border border-red-500/20 bg-red-500/10 p-4 text-sm text-red-700 dark:text-red-200">
                    {ocrError}
                  </div>
                )}
              </div>
            )}

            <input
              ref={fileInputRef}
              id="image-upload"
              aria-label="Click to upload photo"
              type="file"
              accept="image/*"
              className="hidden"
              onChange={handleImageUpload}
            />
          </div>
        )}

        {mode === 'text' && (
          <div className="space-y-2">
            <label className="text-sm font-medium text-slate-700 dark:text-slate-300">Paste ingredient label text</label>
            <textarea
              placeholder="e.g. Ingredients: Water, Sugar, High Fructose Corn Syrup..."
              value={textInput}
              onChange={(event) => setTextInput(event.target.value)}
              className="min-h-[140px] w-full resize-y rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3 text-slate-900 outline-none transition-colors focus:border-primary-500 focus:ring-2 focus:ring-primary-500/20 dark:border-slate-800 dark:bg-slate-950/40 dark:text-slate-200"
            />
          </div>
        )}

        {mode === 'ingredients' && (
          <div className="space-y-2">
            <label className="text-sm font-medium text-slate-700 dark:text-slate-300">Enter ingredient list</label>
            <textarea
              placeholder="e.g. Water, Sugar, Citric Acid"
              value={ingredientInput}
              onChange={(event) => setIngredientInput(event.target.value)}
              className="min-h-[140px] w-full resize-y rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3 text-slate-900 outline-none transition-colors focus:border-primary-500 focus:ring-2 focus:ring-primary-500/20 dark:border-slate-800 dark:bg-slate-950/40 dark:text-slate-200"
            />
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Separate ingredients with commas or line breaks.
            </p>
          </div>
        )}

        <PreferenceManager onPreferencesChange={handlePreferencesChange} />

        <Button
          type="submit"
          isLoading={isLoading}
          className="w-full py-4 text-lg"
          disabled={
            (mode === 'text' && !textInput.trim()) ||
            (mode === 'ingredients' && parseIngredientList(ingredientInput).length === 0) ||
            (mode === 'image' && !image)
          }
        >
          <Search className="mr-2 h-5 w-5" />
          Analyze Ingredients
        </Button>
      </form>

      {showCamera && <CameraCapture onCapture={handleCameraCapture} onClose={() => setShowCamera(false)} />}
    </Card>
  )
}
