/**
 * API mocking utilities for React component testing
 * Provides realistic mock implementations for backend API calls
 */

import { mockApiResponses } from './testUtils';

/**
 * Mock implementation of the API client
 */
export class MockApiClient {
  constructor(responses = {}) {
    this.responses = {
      ...mockApiResponses,
      ...responses
    };
    this.callHistory = [];
  }

  /**
   * Mock analyze ingredients endpoint
   */
  async analyzeIngredients(ingredients, userPreferences = null) {
    const call = {
      method: 'analyzeIngredients',
      ingredients,
      userPreferences,
      timestamp: new Date().toISOString()
    };
    this.callHistory.push(call);

    // Simulate network delay
    await new Promise(resolve => setTimeout(resolve, 100));

    // Determine response based on ingredients
    if (ingredients.length === 0) {
      throw new Error('No ingredients provided');
    }

    // Check for problematic ingredients
    const hasProblematicIngredients = ingredients.some(ingredient => 
      ingredient.toLowerCase().includes('corn syrup') ||
      ingredient.toLowerCase().includes('bha') ||
      ingredient.toLowerCase().includes('bht')
    );

    if (hasProblematicIngredients) {
      return this.responses.analysisWithIssues;
    }

    return this.responses.analysisSuccess;
  }

  /**
   * Mock get ingredient info endpoint
   */
  async getIngredientInfo(ingredient) {
    const call = {
      method: 'getIngredientInfo',
      ingredient,
      timestamp: new Date().toISOString()
    };
    this.callHistory.push(call);

    await new Promise(resolve => setTimeout(resolve, 50));

    // Return mock ingredient analysis
    return {
      name: ingredient,
      category: ingredient.toLowerCase().includes('sugar') ? 'red' : 'green',
      explanation: `Mock explanation for ${ingredient}`,
      purpose: 'Mock purpose',
      health_impact: 'Mock health impact',
      confidence: 1.0,
      source: 'database'
    };
  }

  /**
   * Mock get scan history endpoint
   */
  async getScanHistory() {
    const call = {
      method: 'getScanHistory',
      timestamp: new Date().toISOString()
    };
    this.callHistory.push(call);

    await new Promise(resolve => setTimeout(resolve, 50));

    return {
      scans: [
        this.responses.analysisSuccess,
        this.responses.analysisWithIssues
      ]
    };
  }

  /**
   * Get call history for testing
   */
  getCallHistory() {
    return [...this.callHistory];
  }

  /**
   * Clear call history
   */
  clearHistory() {
    this.callHistory = [];
  }

  /**
   * Set custom response for next call
   */
  setNextResponse(method, response) {
    this.responses[`next_${method}`] = response;
  }
}

/**
 * Mock fetch implementation for direct fetch calls
 */
export function createApiMockFetch(customResponses = {}) {
  const responses = {
    'POST /api/analyze': mockApiResponses.analysisSuccess,
    'GET /api/history': { scans: [] },
    'GET /api/ingredients/': mockApiResponses.analysisSuccess.ingredients[0],
    'GET /': { message: 'Safe-Plate API is running' },
    ...customResponses
  };

  return jest.fn(async (url, options = {}) => {
    const method = options.method || 'GET';
    const endpoint = url.replace('http://localhost:8000', '');
    const key = `${method} ${endpoint}`;
    
    // Handle parameterized endpoints
    let response = responses[key];
    if (!response) {
      // Try to match pattern-based endpoints
      const patterns = Object.keys(responses);
      const matchingPattern = patterns.find(pattern => {
        if (pattern.includes('/ingredients/') && endpoint.includes('/ingredients/')) {
          return true;
        }
        return false;
      });
      
      if (matchingPattern) {
        response = responses[matchingPattern];
      }
    }

    // Default response if no match found
    if (!response) {
      response = { error: 'Not found' };
    }

    // Simulate network delay
    await new Promise(resolve => setTimeout(resolve, 50));

    // Handle error responses
    if (response.error) {
      return {
        ok: false,
        status: 400,
        json: async () => response
      };
    }

    return {
      ok: true,
      status: 200,
      json: async () => response
    };
  });
}

/**
 * Setup global API mocks for testing
 */
export function setupGlobalApiMocks(customResponses = {}) {
  const mockFetch = createApiMockFetch(customResponses);
  global.fetch = mockFetch;
  
  // Also mock the API client if it's imported
  jest.doMock('../api/index.js', () => ({
    default: new MockApiClient()
  }));
  
  return mockFetch;
}

/**
 * Restore original fetch after testing
 */
export function restoreApiMocks() {
  if (global.fetch && global.fetch.mockRestore) {
    global.fetch.mockRestore();
  }
  jest.dontMock('../api/index.js');
}

/**
 * Create mock OCR service for testing
 */
export function createMockOcrService(customBehavior = {}) {
  const defaultBehavior = {
    parseIngredients: jest.fn((text) => {
      if (!text || text.trim() === '') return [];
      return text.split(',').map(ingredient => ingredient.trim()).filter(i => i.length > 0);
    }),
    
    extractTextFromImage: jest.fn(async (imageFile) => {
      // Simulate OCR processing delay
      await new Promise(resolve => setTimeout(resolve, 200));
      
      // Mock OCR result based on file name or default
      const mockText = imageFile.name.includes('ingredients') 
        ? 'Sugar, Water, High Fructose Corn Syrup, Salt'
        : 'Water, Salt, Natural Flavors';
        
      return {
        text: mockText,
        confidence: 0.85,
        source: 'ocr'
      };
    })
  };

  return {
    ...defaultBehavior,
    ...customBehavior
  };
}

/**
 * Mock Tesseract.js for OCR testing
 */
export function mockTesseractJs() {
  const mockWorker = {
    load: jest.fn().mockResolvedValue(),
    loadLanguage: jest.fn().mockResolvedValue(),
    initialize: jest.fn().mockResolvedValue(),
    recognize: jest.fn().mockResolvedValue({
      data: {
        text: 'Sugar, Water, Salt, Natural Flavors',
        confidence: 85
      }
    }),
    terminate: jest.fn().mockResolvedValue()
  };

  const mockTesseract = {
    createWorker: jest.fn().mockReturnValue(mockWorker)
  };

  // Mock the Tesseract module
  jest.doMock('tesseract.js', () => mockTesseract);
  
  return { mockTesseract, mockWorker };
}

/**
 * Test helper to verify API calls
 */
export function expectApiCall(mockFetch, method, endpoint, expectedData = null) {
  const calls = mockFetch.mock.calls;
  const matchingCall = calls.find(call => {
    const [url, options] = call;
    const callMethod = options?.method || 'GET';
    const callEndpoint = url.replace('http://localhost:8000', '');
    return callMethod === method && callEndpoint === endpoint;
  });

  expect(matchingCall).toBeDefined();
  
  if (expectedData && matchingCall) {
    const [, options] = matchingCall;
    if (options.body) {
      const bodyData = JSON.parse(options.body);
      expect(bodyData).toMatchObject(expectedData);
    }
  }
  
  return matchingCall;
}