import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { AnalysisForm } from '../AnalysisForm';

// Mock the OCR service
jest.mock('../../services/ocrService', () => ({
  extractText: jest.fn(),
  parseIngredients: jest.fn()
}));

// Mock sessionStorage
const mockSessionStorage = {
  getItem: jest.fn(),
  setItem: jest.fn(),
  removeItem: jest.fn(),
  clear: jest.fn()
};

Object.defineProperty(window, 'sessionStorage', {
  value: mockSessionStorage
});

describe('AnalysisForm Integration with PreferenceManager', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    mockSessionStorage.getItem.mockReturnValue(null);
  });

  test('submits form with user preferences from PreferenceManager', async () => {
    const mockOnSubmit = jest.fn();
    render(<AnalysisForm onSubmit={mockOnSubmit} isLoading={false} />);
    
    // Enter ingredient text
    const textArea = screen.getByPlaceholderText(/e.g. Sugar, Water/);
    fireEvent.change(textArea, { target: { value: 'Sugar, Water, Salt' } });
    
    // Expand preferences and select some options
    fireEvent.click(screen.getByText('Expand'));
    fireEvent.click(screen.getByText('Gluten'));
    fireEvent.click(screen.getByText('Vegan'));
    
    // Submit the form
    fireEvent.click(screen.getByText('Analyze Ingredients'));
    
    expect(mockOnSubmit).toHaveBeenCalledWith({
      text: 'Sugar, Water, Salt',
      image_base64: null,
      user_preferences: {
        allergies: ['gluten'],
        dietary_restrictions: ['vegan']
      }
    });
  });

  test('loads saved preferences on form mount', () => {
    mockSessionStorage.getItem.mockImplementation((key) => {
      if (key === 'safeplate_allergies') return JSON.stringify(['peanuts']);
      if (key === 'safeplate_dietary_restrictions') return JSON.stringify(['vegetarian']);
      if (key === 'safeplate_preferences_timestamp') return new Date().toISOString();
      return null;
    });

    const mockOnSubmit = jest.fn();
    render(<AnalysisForm onSubmit={mockOnSubmit} isLoading={false} />);
    
    // Check that preferences are loaded and displayed
    expect(screen.getByText('2 preferences selected')).toBeInTheDocument();
    
    // Enter ingredient text and submit
    const textArea = screen.getByPlaceholderText(/e.g. Sugar, Water/);
    fireEvent.change(textArea, { target: { value: 'Flour, Eggs' } });
    fireEvent.click(screen.getByText('Analyze Ingredients'));
    
    expect(mockOnSubmit).toHaveBeenCalledWith({
      text: 'Flour, Eggs',
      image_base64: null,
      user_preferences: {
        allergies: ['peanuts'],
        dietary_restrictions: ['vegetarian']
      }
    });
  });

  test('submits empty preferences when none are selected', () => {
    const mockOnSubmit = jest.fn();
    render(<AnalysisForm onSubmit={mockOnSubmit} isLoading={false} />);
    
    // Enter ingredient text
    const textArea = screen.getByPlaceholderText(/e.g. Sugar, Water/);
    fireEvent.change(textArea, { target: { value: 'Water, Salt' } });
    
    // Submit without selecting any preferences
    fireEvent.click(screen.getByText('Analyze Ingredients'));
    
    expect(mockOnSubmit).toHaveBeenCalledWith({
      text: 'Water, Salt',
      image_base64: null,
      user_preferences: {
        allergies: [],
        dietary_restrictions: []
      }
    });
  });
});