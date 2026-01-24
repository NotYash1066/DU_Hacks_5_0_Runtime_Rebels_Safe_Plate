import '@testing-library/jest-dom';
import fc from 'fast-check';

// Make fast-check available globally for property-based tests
global.fc = fc;

// Configure fast-check for consistent test runs
fc.configureGlobal({
  numRuns: 100, // Minimum 100 iterations per property test as per design
  seed: 42, // Fixed seed for reproducible tests in CI
  endOnFailure: true
});

// Mock sessionStorage for all tests
const mockSessionStorage = {
  getItem: jest.fn(),
  setItem: jest.fn(),
  removeItem: jest.fn(),
  clear: jest.fn()
};

Object.defineProperty(window, 'sessionStorage', {
  value: mockSessionStorage,
  writable: true
});

// Mock localStorage for all tests
const mockLocalStorage = {
  getItem: jest.fn(),
  setItem: jest.fn(),
  removeItem: jest.fn(),
  clear: jest.fn()
};

Object.defineProperty(window, 'localStorage', {
  value: mockLocalStorage,
  writable: true
});

// Reset storage mocks before each test
beforeEach(() => {
  if (mockSessionStorage.getItem) {
    mockSessionStorage.getItem.mockReturnValue(null);
    mockSessionStorage.setItem.mockClear();
    mockSessionStorage.removeItem.mockClear();
    mockSessionStorage.clear.mockClear();
  }
  
  if (mockLocalStorage.getItem) {
    mockLocalStorage.getItem.mockReturnValue(null);
    mockLocalStorage.setItem.mockClear();
    mockLocalStorage.removeItem.mockClear();
    mockLocalStorage.clear.mockClear();
  }
});