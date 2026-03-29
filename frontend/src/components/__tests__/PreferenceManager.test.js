import React from 'react'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'

import { PreferenceManager } from '../PreferenceManager'

jest.mock('../../api', () => ({
  getPreferences: jest.fn().mockResolvedValue({ allergies: ['gluten'], dietary_restrictions: ['vegan'] }),
  updatePreferences: jest.fn().mockResolvedValue({ allergies: ['gluten'], dietary_restrictions: ['vegan'] }),
}))

Object.defineProperty(window, 'sessionStorage', {
  value: {
    getItem: jest.fn(() => null),
    setItem: jest.fn(),
    removeItem: jest.fn(),
  },
})

describe('PreferenceManager', () => {
  test('loads backend preferences and reports updates', async () => {
    const onPreferencesChange = jest.fn()
    render(<PreferenceManager onPreferencesChange={onPreferencesChange} />)

    await waitFor(() => {
      expect(screen.getByText('2 preferences selected')).toBeInTheDocument()
    })

    fireEvent.click(screen.getByText('Expand'))
    fireEvent.click(screen.getByText('Sugar-Free'))

    await waitFor(() => {
      expect(onPreferencesChange).toHaveBeenCalledWith(
        expect.objectContaining({
          allergies: ['gluten'],
          dietary_restrictions: expect.arrayContaining(['vegan', 'sugar-free']),
        }),
      )
    })
  })
})
