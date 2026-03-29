import React from 'react'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'

import { AnalysisForm } from '../AnalysisForm'
import { updatePreferences } from '../../api'

jest.mock('../../api', () => ({
  extractTextFromImage: jest.fn(),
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

describe('AnalysisForm', () => {
  test('submits text mode payload with preferences', async () => {
    const onSubmit = jest.fn()

    render(<AnalysisForm onSubmit={onSubmit} isLoading={false} health={{ status: 'healthy', services: {} }} />)

    await waitFor(() => {
      expect(updatePreferences).toHaveBeenCalled()
    })

    fireEvent.change(
      screen.getByPlaceholderText(/Ingredients: Water, Sugar/i),
      { target: { value: 'Ingredients: Water, Sugar' } },
    )

    fireEvent.click(screen.getByText('Expand'))
    fireEvent.click(screen.getByText('Gluten'))
    fireEvent.click(screen.getByText('Vegan'))
    await waitFor(() => {
      expect(screen.getByText('2 preferences selected')).toBeInTheDocument()
    })
    fireEvent.click(screen.getByText('Analyze Ingredients'))

    await waitFor(() => {
      expect(onSubmit).toHaveBeenCalledWith({
        text: 'Ingredients: Water, Sugar',
        user_preferences: {
          allergies: ['gluten'],
          dietary_restrictions: ['vegan'],
        },
      })
    })
  })

  test('submits ingredient list mode payload', async () => {
    const onSubmit = jest.fn()

    render(<AnalysisForm onSubmit={onSubmit} isLoading={false} health={{ status: 'healthy', services: {} }} />)

    fireEvent.click(screen.getByText('Ingredient List'))
    fireEvent.change(screen.getByPlaceholderText(/Water, Sugar, Citric Acid/i), {
      target: { value: 'Water\nSugar\nCitric Acid' },
    })
    fireEvent.click(screen.getByText('Analyze Ingredients'))

    await waitFor(() => {
      expect(onSubmit).toHaveBeenCalledWith({
        ingredients: ['Water', 'Sugar', 'Citric Acid'],
        user_preferences: {
          allergies: [],
          dietary_restrictions: [],
        },
      })
    })
  })
})
