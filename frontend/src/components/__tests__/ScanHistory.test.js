import React from 'react'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'

import { ScanHistory } from '../ScanHistory'

jest.mock('../../api', () => ({
  getHistory: jest.fn().mockResolvedValue([
    {
      id: 'scan-1',
      timestamp: '2026-03-29T00:00:00Z',
      input_mode: 'text',
      analysis_source: 'manual',
      ingredients: [{ name: 'water' }, { name: 'sugar' }],
      health_score: { score: 72, explanation: 'Good.' },
      sugar_count: 1,
      banned_ingredients: [],
      warnings: [],
    },
  ]),
}))

describe('ScanHistory', () => {
  test('renders persisted scans and passes through backend ids', async () => {
    const onSelectScan = jest.fn()
    render(<ScanHistory onSelectScan={onSelectScan} selectedScanId={null} />)

    await waitFor(() => {
      expect(screen.getByText(/water, sugar/i)).toBeInTheDocument()
    })

    fireEvent.click(screen.getByRole('button', { name: /water, sugar/i }))
    expect(onSelectScan).toHaveBeenCalledWith(expect.objectContaining({ id: 'scan-1' }))
  })
})
