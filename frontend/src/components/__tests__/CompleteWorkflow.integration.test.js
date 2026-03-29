import React from 'react'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'

import App from '../../App'

jest.mock('../../api', () => ({
  APIError: class APIError extends Error {},
  analyzeIngredients: jest.fn().mockResolvedValue({
    id: 'scan-1',
    timestamp: '2026-03-29T00:00:00Z',
    input_mode: 'text',
    analysis_source: 'manual',
    ingredients: [{ name: 'water', category: 'green', confidence: 1, description: 'Safe', is_sugar: false, sugar_severity: 'none', source: 'database' }],
    health_score: { score: 96, explanation: 'Excellent.' },
    sugar_count: 0,
    banned_ingredients: [],
    warnings: [],
  }),
  checkHealth: jest.fn().mockResolvedValue({
    message: 'Safe Plate API is running',
    status: 'healthy',
    version: '2.0.0',
    services: {
      database: { available: true, detail: 'ok' },
      ocr: { available: true, detail: 'ok' },
      model: { available: true, detail: 'ok' },
      gemini: { available: true, detail: 'ok' },
    },
  }),
  extractTextFromImage: jest.fn(),
  getHistory: jest.fn().mockResolvedValue([]),
  getPreferences: jest.fn().mockResolvedValue({ allergies: [], dietary_restrictions: [] }),
  updatePreferences: jest.fn().mockResolvedValue({ allergies: [], dietary_restrictions: [] }),
}))

jest.mock('../../services/ocrService', () => ({
  extractText: jest.fn(),
  parseIngredients: jest.fn((text) => text.split(',').map((value) => value.trim()).filter(Boolean)),
}))

Object.defineProperty(window, 'sessionStorage', {
  value: {
    getItem: jest.fn(() => null),
    setItem: jest.fn(),
    removeItem: jest.fn(),
  },
})

Object.defineProperty(window, 'matchMedia', {
  writable: true,
  value: jest.fn().mockImplementation(() => ({
    matches: false,
    addEventListener: jest.fn(),
    removeEventListener: jest.fn(),
  })),
})

describe('App workflow', () => {
  test('loads health and completes manual analysis flow', async () => {
    render(<App />)

    await waitFor(() => {
      expect(screen.getByText('Safe Plate API is running')).toBeInTheDocument()
    })

    fireEvent.change(screen.getByPlaceholderText(/Ingredients: Water, Sugar/i), {
      target: { value: 'Ingredients: Water' },
    })
    fireEvent.click(screen.getByText('Analyze Ingredients'))

    await waitFor(() => {
      expect(screen.getByText('Ingredient Breakdown')).toBeInTheDocument()
      expect(screen.getByText('water')).toBeInTheDocument()
    })
  })
})
