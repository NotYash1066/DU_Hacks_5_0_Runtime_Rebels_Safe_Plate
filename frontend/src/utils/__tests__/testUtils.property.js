/**
 * Property-based tests for test utilities
 * Demonstrates property-based testing setup and validates test utilities
 */

import fc from 'fast-check';
import {
  ingredientNameArbitrary,
  ingredientListArbitrary,
  userPreferencesArbitrary,
  productAnalysisArbitrary,
  createMockFetch,
  mockApiResponses,
  sampleIngredientLists
} from '../testUtils';

describe('Test Utils Property Tests', () => {
  
  // **Feature: safe-plate, Property Test: Ingredient Name Generation**
  test('ingredient name generator produces valid ingredient names', () => {
    fc.assert(fc.property(
      ingredientNameArbitrary,
      (ingredientName) => {
        // Property: All generated ingredient names should be valid strings
        expect(typeof ingredientName).toBe('string');
        expect(ingredientName.trim().length).toBeGreaterThanOrEqual(3);
        expect(ingredientName.trim().length).toBeLessThanOrEqual(30);
        // Should only contain letters, numbers, spaces, hyphens, and parentheses
        expect(/^[a-zA-Z\s\-()0-9]+$/.test(ingredientName)).toBe(true);
      }
    ), { numRuns: 100 });
  });

  // **Feature: safe-plate, Property Test: Ingredient List Generation**
  test('ingredient list generator produces parseable lists', () => {
    fc.assert(fc.property(
      ingredientListArbitrary,
      (ingredientList) => {
        // Property: All generated ingredient lists should be parseable
        expect(typeof ingredientList).toBe('string');
        expect(ingredientList.length).toBeGreaterThan(0);
        
        // Should contain at least one ingredient when split by comma
        const ingredients = ingredientList.split(',').map(i => i.trim()).filter(i => i.length > 0);
        expect(ingredients.length).toBeGreaterThanOrEqual(1);
        expect(ingredients.length).toBeLessThanOrEqual(20);
        
        // Each ingredient should be valid
        ingredients.forEach(ingredient => {
          expect(ingredient.length).toBeGreaterThanOrEqual(3);
          expect(/^[a-zA-Z\s\-()0-9]+$/.test(ingredient)).toBe(true);
        });
      }
    ), { numRuns: 100 });
  });

  // **Feature: safe-plate, Property Test: User Preferences Generation**
  test('user preferences generator produces valid preference objects', () => {
    fc.assert(fc.property(
      userPreferencesArbitrary,
      (preferences) => {
        // Property: All generated preferences should have valid structure
        expect(preferences).toHaveProperty('allergies');
        expect(preferences).toHaveProperty('dietary_restrictions');
        expect(Array.isArray(preferences.allergies)).toBe(true);
        expect(Array.isArray(preferences.dietary_restrictions)).toBe(true);
        
        // Allergies should be from valid set
        const validAllergies = ['gluten', 'peanuts', 'tree_nuts', 'dairy', 'eggs', 'soy', 'fish', 'shellfish'];
        preferences.allergies.forEach(allergy => {
          expect(validAllergies).toContain(allergy);
        });
        
        // Dietary restrictions should be from valid set
        const validRestrictions = ['vegan', 'vegetarian', 'halal', 'kosher', 'keto', 'paleo'];
        preferences.dietary_restrictions.forEach(restriction => {
          expect(validRestrictions).toContain(restriction);
        });
        
        // Should not exceed reasonable limits
        expect(preferences.allergies.length).toBeLessThanOrEqual(5);
        expect(preferences.dietary_restrictions.length).toBeLessThanOrEqual(3);
      }
    ), { numRuns: 100 });
  });

  // **Feature: safe-plate, Property Test: Product Analysis Generation**
  test('product analysis generator produces valid analysis objects', () => {
    fc.assert(fc.property(
      productAnalysisArbitrary,
      (analysis) => {
        // Property: All generated analyses should have complete valid structure
        expect(analysis).toHaveProperty('id');
        expect(analysis).toHaveProperty('timestamp');
        expect(analysis).toHaveProperty('input_mode');
        expect(analysis).toHaveProperty('analysis_source');
        expect(analysis).toHaveProperty('ingredients');
        expect(analysis).toHaveProperty('health_score');
        expect(analysis).toHaveProperty('warnings');
        
        // Validate ingredients array
        expect(Array.isArray(analysis.ingredients)).toBe(true);
        expect(analysis.ingredients.length).toBeGreaterThanOrEqual(1);
        expect(analysis.ingredients.length).toBeLessThanOrEqual(15);
        
        // Validate each ingredient
        analysis.ingredients.forEach(ingredient => {
          expect(ingredient).toHaveProperty('name');
          expect(ingredient).toHaveProperty('category');
          expect(ingredient).toHaveProperty('confidence');
          expect(['red', 'yellow', 'green', 'unknown']).toContain(ingredient.category);
          expect(ingredient.confidence).toBeGreaterThanOrEqual(0.1);
          expect(ingredient.confidence).toBeLessThanOrEqual(1.0);
          expect(['database', 'gemini', 'heuristic']).toContain(ingredient.source);
        });
        
        // Validate health score
        expect(analysis.health_score.score).toBeGreaterThanOrEqual(0);
        expect(analysis.health_score.score).toBeLessThanOrEqual(100);
        
        expect(['text', 'ingredients', 'image']).toContain(analysis.input_mode);
      }
    ), { numRuns: 100 });
  });

  // Unit test for mock fetch functionality
  test('mock fetch handles basic API calls correctly', async () => {
    const testUrl = 'http://localhost:8000/api/test';
    const responseData = { message: 'test', timestamp: new Date().toISOString() };
    const mockFetch = createMockFetch({
      [`GET ${testUrl}`]: responseData
    });
    
    const response = await mockFetch(testUrl, { method: 'GET' });
    
    expect(response.ok).toBe(true);
    expect(response.status).toBe(200);
    
    const data = await response.json();
    expect(data).toEqual(responseData);
  });

  // Unit test for sample data consistency
  test('sample ingredient lists are properly formatted', () => {
    Object.entries(sampleIngredientLists).forEach(([key, list]) => {
      if (key === 'empty') {
        expect(list).toBe('');
      } else {
        expect(typeof list).toBe('string');
        if (list.length > 0) {
          expect(list.trim().length).toBeGreaterThan(0);
        }
      }
    });
  });

  // Unit test for mock API responses structure
  test('mock API responses have correct structure', () => {
    expect(mockApiResponses.analysisSuccess).toHaveProperty('id');
    expect(mockApiResponses.analysisSuccess).toHaveProperty('ingredients');
    expect(mockApiResponses.analysisSuccess).toHaveProperty('health_score');
    
    expect(mockApiResponses.analysisWithIssues).toHaveProperty('id');
    expect(mockApiResponses.analysisWithIssues).toHaveProperty('ingredients');
    expect(mockApiResponses.analysisWithIssues.health_score.score).toBeLessThan(50);
    
    expect(mockApiResponses.apiError).toHaveProperty('error');
    expect(mockApiResponses.apiError).toHaveProperty('message');
  });
});
