/**
 * Utility to test session storage functionality for user preferences
 * This demonstrates that preferences are stored for the session only
 */

const STORAGE_KEYS = {
  ALLERGIES: 'safeplate_allergies',
  DIETARY_RESTRICTIONS: 'safeplate_dietary_restrictions',
  TIMESTAMP: 'safeplate_preferences_timestamp'
};

export function testSessionStorage() {
  console.log('=== Session Storage Test ===');
  
  // Test 1: Save preferences
  const testAllergies = ['gluten', 'peanuts'];
  const testDietaryRestrictions = ['vegan'];
  
  sessionStorage.setItem(STORAGE_KEYS.ALLERGIES, JSON.stringify(testAllergies));
  sessionStorage.setItem(STORAGE_KEYS.DIETARY_RESTRICTIONS, JSON.stringify(testDietaryRestrictions));
  sessionStorage.setItem(STORAGE_KEYS.TIMESTAMP, new Date().toISOString());
  
  console.log('✓ Preferences saved to session storage');
  
  // Test 2: Load preferences
  const loadedAllergies = JSON.parse(sessionStorage.getItem(STORAGE_KEYS.ALLERGIES) || '[]');
  const loadedDietaryRestrictions = JSON.parse(sessionStorage.getItem(STORAGE_KEYS.DIETARY_RESTRICTIONS) || '[]');
  const timestamp = sessionStorage.getItem(STORAGE_KEYS.TIMESTAMP);
  
  console.log('✓ Loaded allergies:', loadedAllergies);
  console.log('✓ Loaded dietary restrictions:', loadedDietaryRestrictions);
  console.log('✓ Timestamp:', timestamp);
  
  // Test 3: Verify data integrity
  const allergiesMatch = JSON.stringify(testAllergies) === JSON.stringify(loadedAllergies);
  const dietaryMatch = JSON.stringify(testDietaryRestrictions) === JSON.stringify(loadedDietaryRestrictions);
  
  console.log('✓ Allergies match:', allergiesMatch);
  console.log('✓ Dietary restrictions match:', dietaryMatch);
  
  // Test 4: Clear preferences
  sessionStorage.removeItem(STORAGE_KEYS.ALLERGIES);
  sessionStorage.removeItem(STORAGE_KEYS.DIETARY_RESTRICTIONS);
  sessionStorage.removeItem(STORAGE_KEYS.TIMESTAMP);
  
  const clearedAllergies = sessionStorage.getItem(STORAGE_KEYS.ALLERGIES);
  const clearedDietary = sessionStorage.getItem(STORAGE_KEYS.DIETARY_RESTRICTIONS);
  
  console.log('✓ Preferences cleared:', clearedAllergies === null && clearedDietary === null);
  
  console.log('=== Session Storage Test Complete ===');
  
  return {
    saveTest: true,
    loadTest: allergiesMatch && dietaryMatch,
    clearTest: clearedAllergies === null && clearedDietary === null
  };
}

// Test that preferences are session-only (not persistent across browser restarts)
export function verifySessionOnlyBehavior() {
  console.log('=== Session-Only Behavior Verification ===');
  console.log('Note: This test requires manual verification by closing and reopening the browser');
  
  // Save test data
  sessionStorage.setItem('test_session_only', 'this should disappear when browser is closed');
  
  // Check if data exists
  const testData = sessionStorage.getItem('test_session_only');
  console.log('✓ Test data saved:', testData !== null);
  console.log('✓ Test data value:', testData);
  
  console.log('Instructions for manual verification:');
  console.log('1. Close the browser completely (not just the tab)');
  console.log('2. Reopen the browser and navigate back to this page');
  console.log('3. Run this test again - the test data should be null');
  
  return testData !== null;
}