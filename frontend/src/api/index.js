/**
 * API Integration Layer
 * Connects to Safe Plate Analysis Backend
 */

const API_BASE_URL = 'http://localhost:8000'; // Direct URL since we might need to handle CORS directly or proxy

/**
 * Generic fetch wrapper with error handling
 */
async function fetchApi(endpoint, options = {}) {
  const url = endpoint.startsWith('http') ? endpoint : `${API_BASE_URL}${endpoint}`;

  const defaultOptions = {
    headers: {
      'Content-Type': 'application/json',
    },
  };

  try {
    const response = await fetch(url, { ...defaultOptions, ...options });

    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      throw new Error(error.detail || `API Error: ${response.status}`);
    }

    return response.json();
  } catch (error) {
    console.error('API Call Failed:', error);
    throw error;
  }
}

/**
 * Health check - verify backend is running
 */
export async function checkHealth() {
  return fetchApi('/');
}

/**
 * Analyze ingredients from text or image
 * @param {Object} data - { text, image_base64, user_restrictions }
 */
export async function analyzeIngredients(data) {
  return fetchApi('/analyze', {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

/**
 * Get analysis history
 */
export async function getHistory() {
  return fetchApi('/history');
}

export default {
  checkHealth,
  analyzeIngredients,
  getHistory,
};
