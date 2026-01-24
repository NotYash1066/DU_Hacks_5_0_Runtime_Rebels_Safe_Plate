import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { ScanHistory } from '../ScanHistory';
import * as api from '../../api';

// Mock the API
jest.mock('../../api');

const mockHistoryData = [
    {
        id: 'scan_1',
        timestamp: new Date().toISOString(),
        ingredients: [
            { name: 'water', category: 'green' },
            { name: 'sugar', category: 'red' }
        ],
        health_score: { score: 75, explanation: 'Moderate health score' },
        sugar_count: 1,
        banned_ingredients: []
    },
    {
        id: 'scan_2',
        timestamp: new Date(Date.now() - 3600000).toISOString(), // 1 hour ago
        ingredients: [
            { name: 'spinach', category: 'green' },
            { name: 'olive oil', category: 'green' }
        ],
        health_score: { score: 95, explanation: 'Excellent health score' },
        sugar_count: 0,
        banned_ingredients: []
    }
];

describe('ScanHistory', () => {
    const mockOnSelectScan = jest.fn();

    beforeEach(() => {
        jest.clearAllMocks();
        api.getHistory.mockResolvedValue(mockHistoryData);
    });

    test('renders loading state initially', () => {
        render(<ScanHistory onSelectScan={mockOnSelectScan} />);
        
        expect(screen.getByText('Scan History')).toBeInTheDocument();
        // Should show loading skeletons
        expect(document.querySelectorAll('.animate-pulse')).toHaveLength(3);
    });

    test('renders history items after loading', async () => {
        render(<ScanHistory onSelectScan={mockOnSelectScan} />);
        
        await waitFor(() => {
            expect(screen.getByText('2 scans')).toBeInTheDocument();
        });

        // Should show both history items
        expect(screen.getByText('water, sugar')).toBeInTheDocument();
        expect(screen.getByText('spinach, olive oil')).toBeInTheDocument();
        
        // Should show health scores
        expect(screen.getByText('75')).toBeInTheDocument();
        expect(screen.getByText('95')).toBeInTheDocument();
    });

    test('handles selecting a scan', async () => {
        render(<ScanHistory onSelectScan={mockOnSelectScan} />);
        
        await waitFor(() => {
            expect(screen.getByText('2 scans')).toBeInTheDocument();
        });

        // Click on the first scan
        const firstScan = screen.getByText('water, sugar').closest('div[role="button"], div');
        fireEvent.click(firstScan);

        expect(mockOnSelectScan).toHaveBeenCalledWith(
            expect.objectContaining({
                ingredients: expect.arrayContaining([
                    expect.objectContaining({ name: 'water' }),
                    expect.objectContaining({ name: 'sugar' })
                ])
            })
        );
    });

    test('handles empty history', async () => {
        api.getHistory.mockResolvedValue([]);
        
        render(<ScanHistory onSelectScan={mockOnSelectScan} />);
        
        await waitFor(() => {
            expect(screen.getByText('No scans yet')).toBeInTheDocument();
        });

        expect(screen.getByText('Your recent ingredient analyses will appear here')).toBeInTheDocument();
    });

    test('handles API error', async () => {
        api.getHistory.mockRejectedValue(new Error('API Error'));
        
        render(<ScanHistory onSelectScan={mockOnSelectScan} />);
        
        await waitFor(() => {
            expect(screen.getByText('Failed to load scan history')).toBeInTheDocument();
        });

        expect(screen.getByText('Try Again')).toBeInTheDocument();
    });

    test('refresh button works', async () => {
        render(<ScanHistory onSelectScan={mockOnSelectScan} />);
        
        await waitFor(() => {
            expect(screen.getByText('2 scans')).toBeInTheDocument();
        });

        // Click refresh button
        const refreshButton = screen.getByRole('button', { name: 'Refresh history' });
        fireEvent.click(refreshButton);

        // Should call getHistory again
        expect(api.getHistory).toHaveBeenCalledTimes(2);
    });

    test('displays time formatting correctly', async () => {
        render(<ScanHistory onSelectScan={mockOnSelectScan} />);
        
        await waitFor(() => {
            expect(screen.getByText('Just now')).toBeInTheDocument();
            expect(screen.getByText('1h ago')).toBeInTheDocument();
        });
    });

    test('shows sugar and warning indicators', async () => {
        const historyWithWarnings = [
            {
                ...mockHistoryData[0],
                sugar_count: 2,
                banned_ingredients: ['gluten']
            }
        ];
        
        api.getHistory.mockResolvedValue(historyWithWarnings);
        
        render(<ScanHistory onSelectScan={mockOnSelectScan} />);
        
        await waitFor(() => {
            expect(screen.getByText('2 sugars')).toBeInTheDocument();
            expect(screen.getByText('1 warning')).toBeInTheDocument();
        });
    });
});