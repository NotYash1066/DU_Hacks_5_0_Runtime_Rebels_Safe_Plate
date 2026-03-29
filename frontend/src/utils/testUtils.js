/**
 * Test utilities for Safe-Plate frontend testing
 * Provides API mocking, property-based testing helpers, and common test data
 */

import fc from 'fast-check';

// ============================================================================
// API MOCKING UTILITIES
// ============================================================================

/**
 * Mock API responses for testing
 */
export const mockApiResponses = {
  // Mock successful analysis response
  analysisSuccess: {
    id: 'test-analysis-123',
    timestamp: '2024-01-01T12:00:00Z',
    input_mode: 'text',
    analysis_source: 'manual',
    ingredients: [
      {
        name: 'Sugar',
        category: 'red',
        description: 'A simple carbohydrate that provides quick energy.',
        confidence: 1.0,
        is_sugar: true,
        sugar_severity: 'high',
        source: 'database'
      },
      {
        name: 'Water',
        category: 'green',
        description: 'Essential for life and hydration.',
        confidence: 1.0,
        is_sugar: false,
        sugar_severity: 'none',
        source: 'database'
      }
    ],
    health_score: {
      score: 75,
      explanation: 'Moderate score due to added sugar content'
    },
    sugar_count: 1,
    banned_ingredients: [],
    warnings: []
  },

  // Mock analysis with multiple issues
  analysisWithIssues: {
    id: 'test-analysis-456',
    timestamp: '2024-01-01T12:00:00Z',
    input_mode: 'image',
    analysis_source: 'ocr+gemini',
    ingredients: [
      {
        name: 'High Fructose Corn Syrup',
        category: 'red',
        description: 'A processed sweetener made from corn.',
        confidence: 1.0,
        is_sugar: true,
        sugar_severity: 'high',
        source: 'database'
      },
      {
        name: 'BHA',
        category: 'red',
        description: 'Butylated hydroxyanisole, a synthetic antioxidant.',
        confidence: 1.0,
        is_sugar: false,
        sugar_severity: 'none',
        source: 'database'
      }
    ],
    health_score: {
      score: 40,
      explanation: 'Low score due to multiple harmful ingredients'
    },
    sugar_count: 1,
    banned_ingredients: [],
    warnings: ['Gemini corrected one or more unknown ingredients.']
  },

  // Mock API error response
  apiError: {
    error: 'Analysis failed',
    message: 'Unable to process ingredient list',
    code: 'ANALYSIS_ERROR'
  }
};

/**
 * Create a mock fetch function for API testing
 */
export function createMockFetch(responses = {}) {
  return jest.fn((url, options) => {
    const method = options?.method || 'GET';
    const key = `${method} ${url}`;
    
    if (responses[key]) {
      const response = responses[key];
      return Promise.resolve({
        ok: response.ok !== false,
        status: response.status || 200,
        json: () => Promise.resolve(response.data || response)
      });
    }
    
    // Default successful response
    return Promise.resolve({
      ok: true,
      status: 200,
      json: () => Promise.resolve({})
    });
  });
}

/**
 * Setup API mocks for common endpoints
 */
export function setupApiMocks() {
  const mockFetch = createMockFetch({
    'POST /api/analyze': mockApiResponses.analysisSuccess,
    'GET /api/history': [mockApiResponses.analysisSuccess],
    'GET /health': { message: 'Safe Plate API is running', status: 'healthy', version: '2.0.0', services: {} }
  });
  
  global.fetch = mockFetch;
  return mockFetch;
}

// ============================================================================
// PROPERTY-BASED TESTING GENERATORS
// ============================================================================

/**
 * Generator for valid ingredient names
 */
export const ingredientNameArbitrary = fc.oneof(
  fc.constantFrom(
    'Sugar', 'Salt', 'Water', 'Flour', 'Milk', 'Eggs', 'Butter',
    'High Fructose Corn Syrup', 'Sodium Benzoate', 'Citric Acid',
    'Natural Flavors', 'Artificial Colors', 'BHA', 'BHT',
    'Monosodium Glutamate', 'Aspartame', 'Sucralose'
  ),
  fc.string({ minLength: 3, maxLength: 30 }).filter(s => 
    /^[a-zA-Z\s\-()0-9]+$/.test(s) && s.trim().length >= 3
  )
);

/**
 * Generator for ingredient lists (comma-separated strings)
 */
export const ingredientListArbitrary = fc.array(ingredientNameArbitrary, { 
  minLength: 1, 
  maxLength: 20 
}).map(ingredients => ingredients.join(', '));

/**
 * Generator for user preferences
 */
export const userPreferencesArbitrary = fc.record({
  allergies: fc.array(fc.constantFrom(
    'gluten', 'peanuts', 'tree_nuts', 'dairy', 'eggs', 'soy', 'fish', 'shellfish'
  ), { maxLength: 5 }),
  dietary_restrictions: fc.array(fc.constantFrom(
    'vegan', 'vegetarian', 'halal', 'kosher', 'keto', 'paleo'
  ), { maxLength: 3 })
});

/**
 * Generator for ingredient analysis objects
 */
export const ingredientAnalysisArbitrary = fc.record({
  name: ingredientNameArbitrary,
  category: fc.constantFrom('red', 'yellow', 'green', 'unknown'),
  description: fc.string({ minLength: 10, maxLength: 200 }).filter(s => s.trim().length >= 10),
  confidence: fc.float({ min: Math.fround(0.1), max: Math.fround(1.0), noNaN: true }),
  is_sugar: fc.boolean(),
  sugar_severity: fc.constantFrom('none', 'low', 'medium', 'high'),
  source: fc.constantFrom('database', 'gemini', 'heuristic')
});

/**
 * Generator for complete product analysis
 */
export const productAnalysisArbitrary = fc.record({
  id: fc.uuid(),
  timestamp: fc.integer({ min: 1577836800000, max: 1924992000000 }).map(ts => new Date(ts).toISOString()),
  input_mode: fc.constantFrom('text', 'ingredients', 'image'),
  analysis_source: fc.constantFrom('manual', 'model', 'model+gemini', 'ocr', 'ocr+gemini'),
  ingredients: fc.array(ingredientAnalysisArbitrary, { minLength: 1, maxLength: 15 }),
  health_score: fc.record({
    score: fc.integer({ min: 0, max: 100 }),
    explanation: fc.string({ minLength: 10, maxLength: 200 }).filter(s => s.trim().length >= 10)
  }),
  sugar_count: fc.integer({ min: 0, max: 10 }),
  banned_ingredients: fc.array(fc.string({ minLength: 3, maxLength: 30 }), { maxLength: 5 }),
  warnings: fc.array(fc.string({ minLength: 3, maxLength: 80 }), { maxLength: 4 })
});

// ============================================================================
// PROPERTY-BASED TEST HELPERS
// ============================================================================

/**
 * Property test wrapper with consistent configuration
 */
export function propertyTest(name, property, options = {}) {
  const config = {
    numRuns: 100,
    ...options
  };
  
  return test(name, () => {
    fc.assert(property, config);
  });
}

/**
 * Async property test wrapper
 */
export function asyncPropertyTest(name, property, options = {}) {
  const config = {
    numRuns: 100,
    ...options
  };
  
  return test(name, async () => {
    await fc.assert(property, config);
  });
}

// ============================================================================
// COMMON TEST DATA
// ============================================================================

/**
 * Sample ingredient lists for testing
 */
export const sampleIngredientLists = {
  simple: 'Sugar, Water, Salt',
  complex: 'High Fructose Corn Syrup, Sodium Benzoate, Natural Flavors, Citric Acid, Red 40',
  withFormatting: 'Sugar,\n  Water,\n High Fructose Corn Syrup,\n   Salt  ',
  withSemicolons: 'Sugar; Water; High Fructose Corn Syrup; Salt',
  withNoise: 'Ingredients: Sugar, Water, Contains: Milk, 1. Salt',
  empty: '',
  singleIngredient: 'Water'
};

/**
 * Sample user preferences for testing
 */
export const sampleUserPreferences = {
  empty: { allergies: [], dietary_restrictions: [] },
  vegan: { allergies: [], dietary_restrictions: ['vegan'] },
  glutenFree: { allergies: ['gluten'], dietary_restrictions: [] },
  multiple: { allergies: ['gluten', 'peanuts'], dietary_restrictions: ['vegan', 'kosher'] }
};

/**
 * OCR confidence levels for testing
 */
export const ocrConfidenceLevels = {
  high: 0.95,
  medium: 0.75,
  low: 0.45,
  veryLow: 0.25
};

// ============================================================================
// COMPONENT TEST HELPERS
// ============================================================================

/**
 * Wait for async operations to complete
 */
export const waitForAsync = (ms = 0) => new Promise(resolve => setTimeout(resolve, ms));

/**
 * Create mock component props
 */
export function createMockProps(overrides = {}) {
  return {
    onAnalysisComplete: jest.fn(),
    onPreferencesChange: jest.fn(),
    onError: jest.fn(),
    ...overrides
  };
}

/**
 * Simulate file upload for testing
 */
export function createMockFile(name = 'test.jpg', type = 'image/jpeg') {
  return new File(['mock file content'], name, { type });
}

/**
 * Mock Tesseract.js for OCR testing
 */
export function mockTesseract() {
  return {
    recognize: jest.fn().mockResolvedValue({
      data: {
        text: 'Sugar, Water, Salt',
        confidence: 85
      }
    }),
    terminate: jest.fn().mockResolvedValue()
  };
}
