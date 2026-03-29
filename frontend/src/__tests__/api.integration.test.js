import api, { APIError } from '../api'

global.fetch = jest.fn()

describe('API client', () => {
  beforeEach(() => {
    fetch.mockClear()
  })

  test('submits normalized analysis payload', async () => {
    const payload = {
      id: 'scan-1',
      timestamp: '2026-03-29T00:00:00Z',
      input_mode: 'text',
      analysis_source: 'manual',
      ingredients: [],
      health_score: { score: 88, explanation: 'Good.' },
      sugar_count: 0,
      banned_ingredients: [],
      warnings: [],
    }

    fetch.mockResolvedValueOnce({
      ok: true,
      json: async () => payload,
    })

    const response = await api.analyzeIngredients({
      text: 'Ingredients: water, salt',
      user_preferences: { allergies: [], dietary_restrictions: [] },
    })

    expect(fetch).toHaveBeenCalledWith(
      '/api/analyze',
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({
          text: 'Ingredients: water, salt',
          user_preferences: { allergies: [], dietary_restrictions: [] },
        }),
      }),
    )
    expect(response).toEqual(payload)
  })

  test('rejects mixed analyze payloads before fetch', async () => {
    await expect(
      api.analyzeIngredients({
        text: 'water',
        ingredients: ['water'],
      }),
    ).rejects.toBeInstanceOf(APIError)

    expect(fetch).not.toHaveBeenCalled()
  })

  test('loads preferences and history', async () => {
    fetch
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({ allergies: ['gluten'], dietary_restrictions: ['vegan'] }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => [{ id: 'scan-1', timestamp: '2026-03-29T00:00:00Z', ingredients: [], health_score: { score: 75, explanation: 'Okay' }, sugar_count: 0, banned_ingredients: [], warnings: [], input_mode: 'text', analysis_source: 'manual' }],
      })

    const preferences = await api.getPreferences()
    const history = await api.getHistory()

    expect(preferences.allergies).toEqual(['gluten'])
    expect(history[0].id).toBe('scan-1')
  })

  test('loads health and OCR preview responses', async () => {
    fetch
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          message: 'Safe Plate API is running',
          status: 'healthy',
          version: '2.0.0',
          services: { database: { available: true, detail: 'ok' }, ocr: { available: true, detail: 'ok' }, model: { available: false, detail: 'off' }, gemini: { available: false, detail: 'off' } },
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          extracted_text: 'water, sugar',
          confidence: 0.92,
          ingredients: ['water', 'sugar'],
          extraction_source: 'ocr',
          warnings: [],
        }),
      })

    const health = await api.checkHealth()
    const preview = await api.extractTextFromImage('abc123')

    expect(health.status).toBe('healthy')
    expect(preview.extracted_text).toBe('water, sugar')
  })
})
