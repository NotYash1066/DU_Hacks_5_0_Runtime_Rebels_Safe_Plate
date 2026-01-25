/**
 * API Integration Layer
 * Connects to Safe Plate Analysis Backend
 */

// Detect if we're accessing from network and use appropriate backend URL
function getApiBaseUrl() {
  // If accessing via proxy (localhost), use relative URL which will be proxied
  if (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1') {
    return ''; // Use relative URL to leverage Vite proxy
  }
  // If accessing from network, construct backend URL using current hostname
  return `http://${window.location.hostname}:8000`;
}

const API_BASE_URL = getApiBaseUrl();

/**
 * Custom error class for API errors
 */
class APIError extends Error {
  constructor(message, status, details) {
    super(message);
    this.name = 'APIError';
    this.status = status;
    this.details = details;
  }
}

/**
 * Generic fetch wrapper with enhanced error handling and retry logic
 */
async function fetchApi(endpoint, options = {}, maxRetries = 3) {
  const url = endpoint.startsWith('http') ? endpoint : `${API_BASE_URL}${endpoint}`;

  const defaultOptions = {
    headers: {
      'Content-Type': 'application/json',
    },
    timeout: 30000, // 30 second timeout
  };

  const mergedOptions = { ...defaultOptions, ...options };

  for (let attempt = 1; attempt <= maxRetries; attempt++) {
    try {
      // Create AbortController for timeout handling
      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), mergedOptions.timeout);

      const response = await fetch(url, { 
        ...mergedOptions, 
        signal: controller.signal 
      });

      clearTimeout(timeoutId);

      if (!response.ok) {
        let errorDetails = {};
        let errorMessage = `API Error: ${response.status} ${response.statusText}`;

        try {
          errorDetails = await response.json();
          errorMessage = errorDetails.detail || errorMessage;
        } catch (parseError) {
          // If we can't parse the error response, use the status text
          console.warn('Could not parse error response:', parseError);
        }

        // Don't retry on client errors (4xx), only on server errors (5xx) and network issues
        if (response.status >= 400 && response.status < 500) {
          throw new APIError(errorMessage, response.status, errorDetails);
        }

        // For server errors, retry with exponential backoff
        if (attempt < maxRetries) {
          const delay = Math.min(1000 * Math.pow(2, attempt - 1), 10000); // Max 10 second delay
          console.warn(`API request failed (attempt ${attempt}/${maxRetries}), retrying in ${delay}ms...`);
          await new Promise(resolve => setTimeout(resolve, delay));
          continue;
        }

        throw new APIError(errorMessage, response.status, errorDetails);
      }

      return response.json();

    } catch (error) {
      // Handle network errors, timeouts, and aborted requests
      if (error.name === 'AbortError') {
        const timeoutError = new APIError(
          'Request timed out. Please check your connection and try again.',
          408,
          { type: 'timeout' }
        );
        
        if (attempt < maxRetries) {
          console.warn(`Request timed out (attempt ${attempt}/${maxRetries}), retrying...`);
          continue;
        }
        
        throw timeoutError;
      }

      if (error instanceof APIError) {
        throw error; // Re-throw API errors as-is
      }

      // Handle network connectivity issues
      if (error.name === 'TypeError' && error.message.includes('fetch')) {
        const networkError = new APIError(
          'Unable to connect to the server. Please check your internet connection and ensure the backend is running.',
          0,
          { type: 'network', originalError: error.message }
        );

        if (attempt < maxRetries) {
          console.warn(`Network error (attempt ${attempt}/${maxRetries}), retrying...`);
          await new Promise(resolve => setTimeout(resolve, 2000)); // 2 second delay for network issues
          continue;
        }

        throw networkError;
      }

      // Handle other unexpected errors
      console.error('Unexpected API error:', error);
      
      if (attempt < maxRetries) {
        console.warn(`Unexpected error (attempt ${attempt}/${maxRetries}), retrying...`);
        await new Promise(resolve => setTimeout(resolve, 1000));
        continue;
      }

      throw new APIError(
        'An unexpected error occurred. Please try again.',
        500,
        { type: 'unexpected', originalError: error.message }
      );
    }
  }
}

/**
 * Health check - verify backend is running
 */
export async function checkHealth() {
  try {
    return await fetchApi('/', {}, 1); // No retries for health check
  } catch (error) {
    console.error('Backend health check failed:', error);
    throw new APIError(
      'Backend service is not available. Please ensure the server is running.',
      0,
      { type: 'health_check_failed' }
    );
  }
}

/**
 * Analyze ingredients from text or image
 * @param {Object} data - { ingredients, image_base64, user_preferences }
 */
export async function analyzeIngredients(data) {
  if (!data || (!data.ingredients && !data.image_base64)) {
    throw new APIError(
      'Invalid request: either ingredients or image_base64 must be provided',
      400,
      { type: 'validation_error' }
    );
  }

  try {
    return await fetchApi('/api/analyze', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  } catch (error) {
    if (error instanceof APIError) {
      // Add context for analysis errors
      if (error.status === 500) {
        error.message = 'Analysis failed. This might be due to an issue with ingredient processing or AI service. Please try again.';
      }
    }
    throw error;
  }
}

/**
 * Get analysis history
 */
export async function getHistory() {
  try {
    return await fetchApi('/api/history');
  } catch (error) {
    if (error instanceof APIError && error.status === 500) {
      error.message = 'Failed to load scan history. Please try again.';
    }
    throw error;
  }
}

/**
 * Extract text from image using OCR
 * @param {string} imageBase64 - Base64 encoded image data
 */
export async function extractTextFromImage(imageBase64) {
  if (!imageBase64) {
    throw new APIError(
      'Image data is required for OCR processing',
      400,
      { type: 'validation_error' }
    );
  }

  try {
    return await fetchApi('/api/ocr', {
      method: 'POST',
      body: JSON.stringify({ image_base64: imageBase64 }),
    });
  } catch (error) {
    if (error instanceof APIError && error.status === 500) {
      error.message = 'OCR processing failed. Please ensure the image is clear and contains readable text, then try again.';
    }
    throw error;
  }
}

/**
 * Get classification information for a single ingredient
 * @param {string} ingredient - The ingredient name to look up
 */
export async function getIngredientInfo(ingredient) {
  if (!ingredient || typeof ingredient !== 'string' || ingredient.trim().length === 0) {
    throw new APIError(
      'Valid ingredient name is required',
      400,
      { type: 'validation_error' }
    );
  }

  try {
    return await fetchApi(`/api/ingredients/${encodeURIComponent(ingredient.trim())}`);
  } catch (error) {
    if (error instanceof APIError && error.status === 404) {
      error.message = `Ingredient "${ingredient}" not found in database`;
    } else if (error instanceof APIError && error.status === 500) {
      error.message = `Failed to get information for ingredient "${ingredient}". Please try again.`;
    }
    throw error;
  }
}

// Export the APIError class for use in components
export { APIError };

export default {
  checkHealth,
  analyzeIngredients,
  getHistory,
  extractTextFromImage,
  getIngredientInfo,
};
