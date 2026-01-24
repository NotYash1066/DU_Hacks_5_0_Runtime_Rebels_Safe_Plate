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
    ingredients: [
      {
        name: 'Sugar',
        category: 'red',
        explanation: 'A simple carbohydrate that provides quick energy',
        purpose: 'Sweetener and preservative',
        health_impact: 'High consumption linked to obesity and diabetes',
        confidence: 1.0,
        source: 'database'
      },
      {
        name: 'Water',
        category: 'green',
        explanation: 'Essential for life and hydration',
        purpose: 'Base ingredient and solvent',
        health_impact: 'No negative health effects',
        confidence: 1.0,
        source: 'database'
      }
    ],
    sugar_analysis: {
      sugar_sources: ['Sugar'],
      sugar_count: 1,
      severity: 'low',
      warning: null
    },
    allergen_analysis: {
      violations: [],
      warnings: [],
      is_compatible: true
    },
    health_score: {
      score: 75,
      explanation: 'Moderate score due to added sugar content',
      factors: ['Contains added sugar (-15 points)']
    },
    source: 'manual'
  },

  // Mock analysis with multiple issues
  analysisWithIssues: {
    id: 'test-analysis-456',
    timestamp: '2024-01-01T12:00:00Z',
    ingredients: [
      {
        name: 'High Fructose Corn Syrup',
        category: 'red',
        explanation: 'A processed sweetener made from corn',
        purpose: 'Sweetener and preservative',
        health_impact: 'Linked to obesity, diabetes, and metabolic issues',
        confidence: 1.0,
        source: 'database'
      },
      {
        name: 'BHA',
        category: 'red',
        explanation: 'Butylated hydroxyanisole, a synthetic antioxidant',
        purpose: 'Preservative to prevent rancidity',
        health_impact: 'Possible carcinogen, avoid when possible',
        confidence: 1.0,
        source: 'database'
      }
    ],
    sugar_analysis: {
      sugar_sources: ['High Fructose Corn Syrup'],
      sugar_count: 1,
      severity: 'moderate',
      warning: 'Contains processed sugar sources'
    },
    allergen_analysis: {
      violations: [],
      warnings: [],
      is_compatible: true
    },
    health_score: {
      score: 40,
      explanation: 'Low score due to multiple harmful ingredients',
      factors: [
        'Contains High Fructose Corn Syrup (-15 points)',
        'Contains BHA (-15 points)'
      ]
    },
    source: 'ocr'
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
    'POST http://localhost:8000/api/analyze': mockApiResponses.analysisSuccess,
    'GET http://localhost:8000/api/history': { scans: [] },
    'GET http://localhost:8000/': { message: 'Safe-Plate API is running' }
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
  category: fc.constantFrom('red', 'yellow', 'green'),
  explanation: fc.string({ minLength: 10, maxLength: 200 }).filter(s => s.trim().length >= 10),
  purpose: fc.string({ minLength: 5, maxLength: 100 }).filter(s => s.trim().length >= 5),
  health_impact: fc.string({ minLength: 10, maxLength: 200 }).filter(s => s.trim().length >= 10),
  confidence: fc.float({ min: Math.fround(0.1), max: Math.fround(1.0), noNaN: true }),
  source: fc.constantFrom('database', 'gemini')
});

/**
 * Generator for complete product analysis
 */
export const productAnalysisArbitrary = fc.record({
  id: fc.uuid(),
  timestamp: fc.integer({ min: 1577836800000, max: 1924992000000 }).map(ts => new Date(ts).toISOString()),
  ingredients: fc.array(ingredientAnalysisArbitrary, { minLength: 1, maxLength: 15 }),
  sugar_analysis: fc.record({
    sugar_sources: fc.array(fc.string({ minLength: 3, maxLength: 30 }), { maxLength: 5 }),
    sugar_count: fc.integer({ min: 0, max: 10 }),
    severity: fc.constantFrom('low', 'moderate', 'high'),
    warning: fc.option(fc.string({ minLength: 5, maxLength: 100 }))
  }),
  allergen_analysis: fc.record({
    violations: fc.array(fc.string({ minLength: 3, maxLength: 30 }), { maxLength: 3 }),
    warnings: fc.array(fc.string({ minLength: 3, maxLength: 30 }), { maxLength: 3 }),
    is_compatible: fc.boolean()
  }),
  health_score: fc.record({
    score: fc.integer({ min: 0, max: 100 }),
    explanation: fc.string({ minLength: 10, maxLength: 200 }).filter(s => s.trim().length >= 10),
    factors: fc.array(fc.string({ minLength: 5, maxLength: 50 }), { maxLength: 10 })
  }),
  source: fc.constantFrom('ocr', 'manual')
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