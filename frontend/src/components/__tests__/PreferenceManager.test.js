import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { PreferenceManager, useUserPreferences } from '../PreferenceManager';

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

describe('PreferenceManager', () => {
  beforeEach(() => {
    // Clear all mocks before each test
    jest.clearAllMocks();
    mockSessionStorage.getItem.mockReturnValue(null);
  });

  test('renders with default collapsed state', () => {
    render(<PreferenceManager />);
    
    expect(screen.getByText('Dietary Preferences')).toBeInTheDocument();
    expect(screen.getByText('Select your allergies and dietary restrictions')).toBeInTheDocument();
    expect(screen.getByText('Expand')).toBeInTheDocument();
  });

  test('expands to show preference options when expand button is clicked', () => {
    render(<PreferenceManager />);
    
    fireEvent.click(screen.getByText('Expand'));
    
    expect(screen.getByText('Allergies & Intolerances')).toBeInTheDocument();
    expect(screen.getByText('Dietary Restrictions')).toBeInTheDocument();
    expect(screen.getByText('Gluten')).toBeInTheDocument();
    expect(screen.getByText('Vegan')).toBeInTheDocument();
  });

  test('allows selecting and deselecting allergies', () => {
    const mockOnPreferencesChange = jest.fn();
    render(<PreferenceManager onPreferencesChange={mockOnPreferencesChange} />);
    
    // Expand the preferences
    fireEvent.click(screen.getByText('Expand'));
    
    // Select gluten allergy
    fireEvent.click(screen.getByText('Gluten'));
    
    expect(mockOnPreferencesChange).toHaveBeenCalledWith({
      allergies: ['gluten'],
      dietary_restrictions: []
    });
    
    // Deselect gluten allergy
    fireEvent.click(screen.getByText('Gluten'));
    
    expect(mockOnPreferencesChange).toHaveBeenCalledWith({
      allergies: [],
      dietary_restrictions: []
    });
  });

  test('allows selecting dietary restrictions', () => {
    const mockOnPreferencesChange = jest.fn();
    render(<PreferenceManager onPreferencesChange={mockOnPreferencesChange} />);
    
    // Expand the preferences
    fireEvent.click(screen.getByText('Expand'));
    
    // Select vegan dietary restriction
    fireEvent.click(screen.getByText('Vegan'));
    
    expect(mockOnPreferencesChange).toHaveBeenCalledWith({
      allergies: [],
      dietary_restrictions: ['vegan']
    });
  });

  test('saves preferences to session storage', () => {
    render(<PreferenceManager />);
    
    // Expand and select a preference
    fireEvent.click(screen.getByText('Expand'));
    fireEvent.click(screen.getByText('Gluten'));
    
    expect(mockSessionStorage.setItem).toHaveBeenCalledWith(
      'safeplate_allergies',
      JSON.stringify(['gluten'])
    );
    expect(mockSessionStorage.setItem).toHaveBeenCalledWith(
      'safeplate_dietary_restrictions',
      JSON.stringify([])
    );
    expect(mockSessionStorage.setItem).toHaveBeenCalledWith(
      'safeplate_preferences_timestamp',
      expect.any(String)
    );
  });

  test('loads preferences from session storage on mount', () => {
    mockSessionStorage.getItem.mockImplementation((key) => {
      if (key === 'safeplate_allergies') return JSON.stringify(['gluten', 'peanuts']);
      if (key === 'safeplate_dietary_restrictions') return JSON.stringify(['vegan']);
      if (key === 'safeplate_preferences_timestamp') return new Date().toISOString();
      return null;
    });

    const mockOnPreferencesChange = jest.fn();
    render(<PreferenceManager onPreferencesChange={mockOnPreferencesChange} />);
    
    expect(mockOnPreferencesChange).toHaveBeenCalledWith({
      allergies: ['gluten', 'peanuts'],
      dietary_restrictions: ['vegan']
    });
  });

  test('clears all preferences when clear button is clicked', () => {
    const mockOnPreferencesChange = jest.fn();
    render(<PreferenceManager onPreferencesChange={mockOnPreferencesChange} />);
    
    // Expand and select preferences
    fireEvent.click(screen.getByText('Expand'));
    fireEvent.click(screen.getByText('Gluten'));
    fireEvent.click(screen.getByText('Vegan'));
    
    // Clear all preferences
    fireEvent.click(screen.getByText('Clear All'));
    
    expect(mockOnPreferencesChange).toHaveBeenCalledWith({
      allergies: [],
      dietary_restrictions: []
    });
    expect(mockSessionStorage.removeItem).toHaveBeenCalledWith('safeplate_allergies');
    expect(mockSessionStorage.removeItem).toHaveBeenCalledWith('safeplate_dietary_restrictions');
    expect(mockSessionStorage.removeItem).toHaveBeenCalledWith('safeplate_preferences_timestamp');
  });

  test('shows selected preferences in collapsed state', () => {
    mockSessionStorage.getItem.mockImplementation((key) => {
      if (key === 'safeplate_allergies') return JSON.stringify(['gluten']);
      if (key === 'safeplate_dietary_restrictions') return JSON.stringify(['vegan']);
      if (key === 'safeplate_preferences_timestamp') return new Date().toISOString();
      return null;
    });

    render(<PreferenceManager />);
    
    expect(screen.getByText('2 preferences selected')).toBeInTheDocument();
    expect(screen.getByText('Gluten')).toBeInTheDocument();
    expect(screen.getByText('Vegan')).toBeInTheDocument();
  });
});

describe('useUserPreferences hook', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    mockSessionStorage.getItem.mockReturnValue(null);
  });

  test('returns empty preferences by default', () => {
    let hookResult;
    
    function TestComponent() {
      hookResult = useUserPreferences();
      return null;
    }
    
    render(<TestComponent />);
    
    expect(hookResult).toEqual({
      allergies: [],
      dietary_restrictions: []
    });
  });

  test('loads preferences from session storage', () => {
    mockSessionStorage.getItem.mockImplementation((key) => {
      if (key === 'safeplate_allergies') return JSON.stringify(['gluten']);
      if (key === 'safeplate_dietary_restrictions') return JSON.stringify(['vegan']);
      return null;
    });

    let hookResult;
    
    function TestComponent() {
      hookResult = useUserPreferences();
      return null;
    }
    
    render(<TestComponent />);
    
    expect(hookResult).toEqual({
      allergies: ['gluten'],
      dietary_restrictions: ['vegan']
    });
  });
});