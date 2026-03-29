const EXPLICIT_API_BASE_URL =
  typeof window !== 'undefined'
    ? window.__SAFE_PLATE_API_BASE_URL__?.trim?.()
    : ''

function getApiBaseUrl() {
  if (EXPLICIT_API_BASE_URL) {
    return EXPLICIT_API_BASE_URL.replace(/\/$/, '')
  }

  if (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1') {
    return ''
  }

  return `http://${window.location.hostname}:8000`
}

const API_BASE_URL = getApiBaseUrl()

class APIError extends Error {
  constructor(message, status, details) {
    super(message)
    this.name = 'APIError'
    this.status = status
    this.details = details
  }
}

function countInputSources(data) {
  const sources = [
    Boolean(data?.text?.trim()),
    Boolean(Array.isArray(data?.ingredients) && data.ingredients.length > 0),
    Boolean(data?.image_base64),
  ]

  return sources.filter(Boolean).length
}

async function fetchApi(endpoint, options = {}, maxRetries = 2) {
  const url = endpoint.startsWith('http') ? endpoint : `${API_BASE_URL}${endpoint}`
  const timeout = options.timeout ?? 30000

  for (let attempt = 1; attempt <= maxRetries; attempt += 1) {
    const controller = new AbortController()
    const timeoutId = setTimeout(() => controller.abort(), timeout)
    const mergedOptions = {
      headers: {
        'Content-Type': 'application/json',
        ...(options.headers || {}),
      },
      ...options,
      signal: controller.signal,
    }

    try {
      const response = await fetch(url, mergedOptions)
      clearTimeout(timeoutId)

      if (!response.ok) {
        let details = {}
        let message = `API Error: ${response.status}`

        try {
          details = await response.json()
          message = details.detail || details.message || message
        } catch {
          // Keep default message.
        }

        if (response.status >= 500 && attempt < maxRetries) {
          await new Promise((resolve) => setTimeout(resolve, 500 * attempt))
          continue
        }

        throw new APIError(message, response.status, details)
      }

      return response.json()
    } catch (error) {
      clearTimeout(timeoutId)

      if (error.name === 'AbortError') {
        throw new APIError('Request timed out.', 408, { type: 'timeout' })
      }

      if (error instanceof APIError) {
        throw error
      }

      if (attempt < maxRetries) {
        await new Promise((resolve) => setTimeout(resolve, 500 * attempt))
        continue
      }

      throw new APIError('Unable to connect to the backend service.', 0, {
        type: 'network',
        originalError: error.message,
      })
    }
  }
}

export async function checkHealth() {
  return fetchApi('/health', {}, 1)
}

export async function analyzeIngredients(data) {
  if (countInputSources(data) !== 1) {
    throw new APIError(
      'Exactly one input source is required: text, ingredients, or image.',
      422,
      { type: 'validation_error' },
    )
  }

  return fetchApi('/api/analyze', {
    method: 'POST',
    body: JSON.stringify(data),
  })
}

export async function extractTextFromImage(imageBase64) {
  if (!imageBase64) {
    throw new APIError('Image data is required for OCR preview.', 422, {
      type: 'validation_error',
    })
  }

  return fetchApi('/api/ocr', {
    method: 'POST',
    body: JSON.stringify({ image_base64: imageBase64 }),
  })
}

export async function getHistory() {
  return fetchApi('/api/history')
}

export async function getPreferences() {
  return fetchApi('/api/preferences')
}

export async function updatePreferences(preferences) {
  return fetchApi('/api/preferences', {
    method: 'PUT',
    body: JSON.stringify(preferences),
  })
}

export async function getIngredientInfo(ingredient) {
  if (!ingredient || !ingredient.trim()) {
    throw new APIError('A non-empty ingredient name is required.', 422, {
      type: 'validation_error',
    })
  }

  return fetchApi(`/api/ingredients/${encodeURIComponent(ingredient.trim())}`)
}

export { APIError }

export default {
  analyzeIngredients,
  checkHealth,
  extractTextFromImage,
  getHistory,
  getIngredientInfo,
  getPreferences,
  updatePreferences,
}
