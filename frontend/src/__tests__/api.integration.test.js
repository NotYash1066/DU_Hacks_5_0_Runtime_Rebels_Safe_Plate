/**
 * API Integration Tests
 * Tests actual frontend-backend communication without mocking the API layer
 */

import api, { APIError } from '../api';

// Mock fetch for controlled testing
global.fetch = jest.fn();

describe('API Integration Tests', () => {
  beforeEach(() => {
    fetch.mockClear();
  });

  describe('Successful API Communication', () => {
    test('analyzeIngredients successful request and response', async () => {
      const mockResponse = {
        ingredients: [
          {
            name: 'water',
            category: 'green',
            explanation: 'Essential for life',
            confidence: 1.0,
            is_sugar: false
          }
        ],
        health_score: {
          score: 95,
          explanation: 'Excellent health score'
        },
        sugar_count: 0,
        banned_ingredients: []
      };

      fetch.mockResolvedValueOnce({
        ok: true,
        json: async () => mockResponse
      });

      const requestData = {
        ingredients: ['water'],
        user_preferences: {
          allergies: [],
          dietary_restrictions: []
        }
      };

      const result = await api.analyzeIngredients(requestData);

      expect(fetch).toHaveBeenCalledWith(
        'http://localhost:8000/api/analyze',
        expect.objectContaining({
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify(requestData)
        })
      );

      expect(result).toEqual(mockResponse);
    });

    test('getHistory successful request', async () => {
      const mockHistory = [
        {
          id: '1',
          timestamp: '2024-01-01T00:00:00Z',
          ingredients: [],
          health_score: { score: 80, explanation: 'Good' },
          sugar_count: 0,
          banned_ingredients: []
        }
      ];

      fetch.mockResolvedValueOnce({
        ok: true,
        json: async () => mockHistory
      });

      const result = await api.getHistory();

      expect(fetch).toHaveBeenCalledWith(
        'http://localhost:8000/api/history',
        expect.objectContaining({
          headers: {
            'Content-Type': 'application/json'
          }
        })
      );

      expect(result).toEqual(mockHistory);
    });

    test('extractTextFromImage successful request', async () => {
      const mockOCRResponse = {
        extracted_text: 'water, sugar, salt',
        confidence: 0.85,
        ingredients: ['water', 'sugar', 'salt']
      };

      fetch.mockResolvedValueOnce({
        ok: true,
        json: async () => mockOCRResponse
      });

      const imageBase64 = 'base64encodedimage';
      const result = await api.extractTextFromImage(imageBase64);

      expect(fetch).toHaveBeenCalledWith(
        'http://localhost:8000/api/ocr',
        expect.objectContaining({
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({ image_base64: imageBase64 })
        })
      );

      expect(result).toEqual(mockOCRResponse);
    });

    test('getIngredientInfo successful request', async () => {
      const mockIngredientInfo = {
        name: 'sugar',
        category: 'red',
        explanation: 'High in calories',
        confidence: 1.0
      };

      fetch.mockResolvedValueOnce({
        ok: true,
        json: async () => mockIngredientInfo
      });

      const result = await api.getIngredientInfo('sugar');

      expect(fetch).toHaveBeenCalledWith(
        'http://localhost:8000/api/ingredients/sugar',
        expect.objectContaining({
          headers: {
            'Content-Type': 'application/json'
          }
        })
      );

      expect(result).toEqual(mockIngredientInfo);
    });

    test('checkHealth successful request', async () => {
      const mockHealthResponse = {
        message: 'Safe-Plate API is running',
        status: 'healthy'
      };

      fetch.mockResolvedValueOnce({
        ok: true,
        json: async () => mockHealthResponse
      });

      const result = await api.checkHealth();

      expect(fetch).toHaveBeenCalledWith(
        'http://localhost:8000/',
        expect.objectContaining({
          headers: {
            'Content-Type': 'application/json'
          }
        })
      );

      expect(result).toEqual(mockHealthResponse);
    });
  });

  describe('Error Handling and Recovery', () => {
    test('handles 400 validation errors', async () => {
      const errorResponse = {
        detail: 'Invalid request: either ingredients or image_base64 must be provided'
      };

      fetch.mockResolvedValueOnce({
        ok: false,
        status: 400,
        statusText: 'Bad Request',
        json: async () => errorResponse
      });

      await expect(api.analyzeIngredients({})).rejects.toThrow(APIError);
      
      try {
        await api.analyzeIngredients({});
      } catch (error) {
        expect(error).toBeInstanceOf(APIError);
        expect(error.status).toBe(400);
        expect(error.message).toBe(errorResponse.detail);
      }
    });

    test('handles 500 server errors with retry', async () => {
      const errorResponse = {
        detail: 'Internal server error'
      };

      // Mock first two calls to fail, third to succeed
      fetch
        .mockResolvedValueOnce({
          ok: false,
          status: 500,
          statusText: 'Internal Server Error',
          json: async () => errorResponse
        })
        .mockResolvedValueOnce({
          ok: false,
          status: 500,
          statusText: 'Internal Server Error',
          json: async () => errorResponse
        })
        .mockResolvedValueOnce({
          ok: true,
          json: async () => ({ ingredients: [], health_score: { score: 0, explanation: 'Success' }, sugar_count: 0, banned_ingredients: [] })
        });

      const result = await api.analyzeIngredients({ ingredients: ['water'] });

      // Should have retried 3 times total
      expect(fetch).toHaveBeenCalledTimes(3);
      expect(result.health_score.explanation).toBe('Success');
    });

    test('handles network errors with retry', async () => {
      // Mock network error
      fetch
        .mockRejectedValueOnce(new TypeError('Failed to fetch'))
        .mockRejectedValueOnce(new TypeError('Failed to fetch'))
        .mockResolvedValueOnce({
          ok: true,
          json: async () => ({ ingredients: [], health_score: { score: 0, explanation: 'Success' }, sugar_count: 0, banned_ingredients: [] })
        });

      const result = await api.analyzeIngredients({ ingredients: ['water'] });

      expect(fetch).toHaveBeenCalledTimes(3);
      expect(result.health_score.explanation).toBe('Success');
    });

    test('handles timeout errors', async () => {
      // Mock timeout by using AbortController
      const mockAbortController = {
        abort: jest.fn(),
        signal: { aborted: false }
      };
      
      global.AbortController = jest.fn(() => mockAbortController);
      
      // Mock fetch to never resolve (simulating timeout)
      fetch.mockImplementationOnce(() => {
        return new Promise((resolve, reject) => {
          // Simulate timeout by rejecting with AbortError after a short delay
          setTimeout(() => {
            const error = new Error('The operation was aborted');
            error.name = 'AbortError';
            reject(error);
          }, 100);
        });
      });

      await expect(api.analyzeIngredients({ ingredients: ['water'] })).rejects.toThrow(APIError);
      
      try {
        await api.analyzeIngredients({ ingredients: ['water'] });
      } catch (error) {
        expect(error).toBeInstanceOf(APIError);
        expect(error.status).toBe(408);
        expect(error.message).toContain('timed out');
      }
    }, 10000); // Increase timeout for this test

    test('handles malformed JSON responses', async () => {
      fetch.mockResolvedValueOnce({
        ok: false,
        status: 500,
        statusText: 'Internal Server Error',
        json: async () => {
          throw new Error('Invalid JSON');
        }
      });

      await expect(api.analyzeIngredients({ ingredients: ['water'] })).rejects.toThrow(APIError);
    }, 10000); // Increase timeout for this test

    test('validates request data before sending', async () => {
      // Test empty request
      await expect(api.analyzeIngredients(null)).rejects.toThrow(APIError);
      await expect(api.analyzeIngredients({})).rejects.toThrow(APIError);
      
      // Test invalid image data
      await expect(api.extractTextFromImage('')).rejects.toThrow(APIError);
      await expect(api.extractTextFromImage(null)).rejects.toThrow(APIError);
      
      // Test invalid ingredient name
      await expect(api.getIngredientInfo('')).rejects.toThrow(APIError);
      await expect(api.getIngredientInfo('   ')).rejects.toThrow(APIError);
    });
  });

  describe('Request Format Validation', () => {
    test('sends correct headers and content type', async () => {
      fetch.mockResolvedValueOnce({
        ok: true,
        json: async () => ({ ingredients: [], health_score: { score: 0, explanation: 'Test' }, sugar_count: 0, banned_ingredients: [] })
      });

      await api.analyzeIngredients({ ingredients: ['water'] });

      expect(fetch).toHaveBeenCalledWith(
        expect.any(String),
        expect.objectContaining({
          headers: expect.objectContaining({
            'Content-Type': 'application/json'
          })
        })
      );
    });

    test('properly encodes URL parameters', async () => {
      fetch.mockResolvedValueOnce({
        ok: true,
        json: async () => ({ name: 'test ingredient', category: 'green', explanation: 'Test', confidence: 1.0 })
      });

      await api.getIngredientInfo('test ingredient with spaces');

      expect(fetch).toHaveBeenCalledWith(
        'http://localhost:8000/api/ingredients/test%20ingredient%20with%20spaces',
        expect.any(Object)
      );
    });

    test('handles special characters in ingredient names', async () => {
      fetch.mockResolvedValueOnce({
        ok: true,
        json: async () => ({ name: 'test', category: 'green', explanation: 'Test', confidence: 1.0 })
      });

      await api.getIngredientInfo('ingredient with & special / characters');

      expect(fetch).toHaveBeenCalledWith(
        'http://localhost:8000/api/ingredients/ingredient%20with%20%26%20special%20%2F%20characters',
        expect.any(Object)
      );
    });
  });

  describe('Response Format Validation', () => {
    test('validates analysis response structure', async () => {
      const validResponse = {
        ingredients: [
          {
            name: 'water',
            category: 'green',
            explanation: 'Essential for life',
            confidence: 1.0
          }
        ],
        health_score: {
          score: 95,
          explanation: 'Excellent'
        },
        sugar_count: 0,
        banned_ingredients: []
      };

      fetch.mockResolvedValueOnce({
        ok: true,
        json: async () => validResponse
      });

      const result = await api.analyzeIngredients({ ingredients: ['water'] });

      // Verify all required fields are present
      expect(result).toHaveProperty('ingredients');
      expect(result).toHaveProperty('health_score');
      expect(result).toHaveProperty('sugar_count');
      expect(result).toHaveProperty('banned_ingredients');

      // Verify ingredient structure
      expect(result.ingredients[0]).toHaveProperty('name');
      expect(result.ingredients[0]).toHaveProperty('category');
      expect(result.ingredients[0]).toHaveProperty('explanation');
      expect(result.ingredients[0]).toHaveProperty('confidence');

      // Verify health score structure
      expect(result.health_score).toHaveProperty('score');
      expect(result.health_score).toHaveProperty('explanation');
    });

    test('validates OCR response structure', async () => {
      const validOCRResponse = {
        extracted_text: 'water, sugar',
        confidence: 0.85,
        ingredients: ['water', 'sugar']
      };

      fetch.mockResolvedValueOnce({
        ok: true,
        json: async () => validOCRResponse
      });

      const result = await api.extractTextFromImage('base64image');

      expect(result).toHaveProperty('extracted_text');
      expect(result).toHaveProperty('confidence');
      expect(result).toHaveProperty('ingredients');
      expect(Array.isArray(result.ingredients)).toBe(true);
    });
  });

  describe('Concurrent Request Handling', () => {
    test('handles multiple simultaneous requests', async () => {
      const mockResponse = {
        ingredients: [],
        health_score: { score: 0, explanation: 'Test' },
        sugar_count: 0,
        banned_ingredients: []
      };

      fetch.mockResolvedValue({
        ok: true,
        json: async () => mockResponse
      });

      // Make multiple concurrent requests
      const requests = [
        api.analyzeIngredients({ ingredients: ['water'] }),
        api.analyzeIngredients({ ingredients: ['sugar'] }),
        api.analyzeIngredients({ ingredients: ['salt'] })
      ];

      const results = await Promise.all(requests);

      expect(results).toHaveLength(3);
      expect(fetch).toHaveBeenCalledTimes(3);
      results.forEach(result => {
        expect(result).toEqual(mockResponse);
      });
    });

    test('handles mixed success and failure in concurrent requests', async () => {
      fetch
        .mockResolvedValueOnce({
          ok: true,
          json: async () => ({ ingredients: [], health_score: { score: 0, explanation: 'Success' }, sugar_count: 0, banned_ingredients: [] })
        })
        .mockResolvedValueOnce({
          ok: false,
          status: 400,
          json: async () => ({ detail: 'Invalid request: either ingredients or image_base64 must be provided' })
        })
        .mockResolvedValueOnce({
          ok: true,
          json: async () => ({ ingredients: [], health_score: { score: 0, explanation: 'Success' }, sugar_count: 0, banned_ingredients: [] })
        });

      const requests = [
        api.analyzeIngredients({ ingredients: ['water'] }),
        api.analyzeIngredients({}), // This should fail
        api.analyzeIngredients({ ingredients: ['salt'] })
      ];

      const results = await Promise.allSettled(requests);

      expect(results[0].status).toBe('fulfilled');
      expect(results[1].status).toBe('rejected');
      expect(results[2].status).toBe('fulfilled');
    });
  });
});