import { createWorker } from 'tesseract.js';

class OCRService {
  constructor() {
    this.worker = null;
    this.isInitialized = false;
  }

  async initialize() {
    if (this.isInitialized) return;
    
    try {
      this.worker = await createWorker('eng');
      this.isInitialized = true;
    } catch (error) {
      console.error('Failed to initialize OCR worker:', error);
      throw new Error('OCR initialization failed');
    }
  }

  async extractText(imageFile, onProgress = null) {
    if (!this.isInitialized) {
      await this.initialize();
    }

    try {
      const result = await this.worker.recognize(imageFile, {
        logger: onProgress ? (m) => {
          if (m.status === 'recognizing text') {
            onProgress(Math.round(m.progress * 100));
          }
        } : undefined
      });

      return {
        text: result.data.text,
        confidence: result.data.confidence,
        source: 'ocr'
      };
    } catch (error) {
      console.error('OCR text extraction failed:', error);
      throw new Error('Failed to extract text from image');
    }
  }

  parseIngredients(text) {
    if (!text || typeof text !== 'string') {
      return [];
    }

    // Clean up the text - remove extra whitespace and normalize
    let cleanText = text
      .replace(/\n/g, ' ')
      .replace(/\s+/g, ' ')
      .trim();

    // Remove common prefixes like "Ingredients:" and "Contains:" but keep the rest
    cleanText = cleanText
      .replace(/^ingredients:\s*/i, '')
      .replace(/\bcontains:\s*/gi, '');

    // Split by common separators and clean each ingredient
    const ingredients = cleanText
      .split(/[,;]/)
      .map(ingredient => ingredient.trim())
      .filter(ingredient => ingredient.length > 0)
      // Remove just numbers or empty entries
      .filter(ingredient => {
        return !ingredient.match(/^\d+\.?\s*$/) && // Just numbers
               ingredient.length > 1;
      })
      // Clean up numbered list items (e.g., "1. Salt" -> "Salt")
      .map(ingredient => {
        return ingredient.replace(/^\d+\.\s*/, '').trim();
      })
      .filter(ingredient => ingredient.length > 1);

    return ingredients;
  }

  async terminate() {
    if (this.worker) {
      await this.worker.terminate();
      this.worker = null;
      this.isInitialized = false;
    }
  }
}

// Create a singleton instance
const ocrService = new OCRService();

export default ocrService;