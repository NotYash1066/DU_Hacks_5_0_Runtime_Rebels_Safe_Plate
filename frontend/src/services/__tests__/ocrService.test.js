import ocrService from '../ocrService';

describe('OCRService', () => {
  describe('parseIngredients', () => {
    test('should parse comma-separated ingredients correctly', () => {
      const text = 'Sugar, Water, High Fructose Corn Syrup, Salt';
      const result = ocrService.parseIngredients(text);
      
      expect(result).toEqual([
        'Sugar',
        'Water', 
        'High Fructose Corn Syrup',
        'Salt'
      ]);
    });

    test('should handle semicolon separators', () => {
      const text = 'Sugar; Water; High Fructose Corn Syrup; Salt';
      const result = ocrService.parseIngredients(text);
      
      expect(result).toEqual([
        'Sugar',
        'Water', 
        'High Fructose Corn Syrup',
        'Salt'
      ]);
    });

    test('should handle newlines and extra whitespace', () => {
      const text = 'Sugar,\n  Water,\n High Fructose Corn Syrup,\n   Salt  ';
      const result = ocrService.parseIngredients(text);
      
      expect(result).toEqual([
        'Sugar',
        'Water', 
        'High Fructose Corn Syrup',
        'Salt'
      ]);
    });

    test('should filter out common non-ingredient text', () => {
      const text = 'Ingredients: Sugar, Water, Contains: Milk, 1. Salt';
      const result = ocrService.parseIngredients(text);
      
      expect(result).toEqual([
        'Sugar',
        'Water',
        'Milk',
        'Salt'
      ]);
    });

    test('should handle empty or invalid input', () => {
      expect(ocrService.parseIngredients('')).toEqual([]);
      expect(ocrService.parseIngredients(null)).toEqual([]);
      expect(ocrService.parseIngredients(undefined)).toEqual([]);
    });

    test('should filter out very short ingredients', () => {
      const text = 'Sugar, A, Water, B, Salt';
      const result = ocrService.parseIngredients(text);
      
      expect(result).toEqual([
        'Sugar',
        'Water',
        'Salt'
      ]);
    });
  });
});