import { createWorker } from 'tesseract.js';

class OCRService {
  constructor() {
    this.worker = null;
    this.isInitialized = false;
    this.progressCallback = null;
  }

  async initialize() {
    if (this.isInitialized) return;

    try {
      if (this.progressCallback) this.progressCallback(15);
      this.worker = await createWorker('eng', 1);
      this.isInitialized = true;
      if (this.progressCallback) this.progressCallback(40);
    } catch (error) {
      console.error('Failed to initialize OCR worker:', error);
      throw new Error('OCR initialization failed');
    }
  }

  async extractText(imageFile, onProgress = null) {
    if (!this.isInitialized) {
      // Store callback if provided, so it works even during initialization if needed,
      // though typically initialization happens before recognition.
      // But mainly we want to attach the logger during creation.
      // If we are already initialized, we might have missed the chance to set the logger 
      // if we didn't expect to need one. 
      // Tesseract.js createWorker 3rd arg is params including logger.
      // We only recreate worker if we want to change logger, effectively.
      // Simplified approach: Initialize always calls createWorker with the dynamic logger.
      this.progressCallback = onProgress;
      await this.initialize();
    } else {
      // If already initialized, just update the callback
      this.progressCallback = onProgress;
    }

    try {
      if (this.progressCallback) this.progressCallback(65);
      const result = await this.worker.recognize(imageFile);
      if (this.progressCallback) this.progressCallback(100);

      return {
        text: result.data.text,
        confidence: result.data.confidence,
        source: 'ocr'
      };
    } catch (error) {
      console.error('OCR text extraction failed:', error);
      throw new Error('Failed to extract text from image');
    } finally {
      this.progressCallback = null;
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
      this.progressCallback = null;
    }
  }
}

// Create a singleton instance
const ocrService = new OCRService();

export default ocrService;
