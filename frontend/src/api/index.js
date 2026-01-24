/**
 * API Integration Layer
 * Centralized module for all backend API calls
 */

const API_BASE_URL = '/api';

/**
 * Generic fetch wrapper with error handling
 */
async function fetchApi(endpoint, options = {}) {
  const url = `${API_BASE_URL}${endpoint}`;
  
  const defaultOptions = {
    headers: {
      'Content-Type': 'application/json',
    },
  };

  const response = await fetch(url, { ...defaultOptions, ...options });

  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(error.detail || `API Error: ${response.status}`);
  }

  return response.json();
}

/**
 * Health check - verify backend is running
 */
export async function checkHealth() {
  return fetchApi('/health');
}

/**
 * Get all items
 */
export async function getItems() {
  return fetchApi('/items');
}

/**
 * Create a new item
 */
export async function createItem(item) {
  return fetchApi('/items', {
    method: 'POST',
    body: JSON.stringify(item),
  });
}

/**
 * Get a specific item by ID
 */
export async function getItem(id) {
  return fetchApi(`/items/${id}`);
}

/**
 * Delete an item by ID
 */
export async function deleteItem(id) {
  return fetchApi(`/items/${id}`, {
    method: 'DELETE',
  });
}

export default {
  checkHealth,
  getItems,
  createItem,
  getItem,
  deleteItem,
};
