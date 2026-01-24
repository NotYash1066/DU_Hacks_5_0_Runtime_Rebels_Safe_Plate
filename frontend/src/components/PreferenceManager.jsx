import React, { useState, useEffect } from 'react';
import { X, Check, AlertTriangle, Leaf, Wheat, Milk, Nut } from 'lucide-react';
import { Card } from '../ui/Card';
import { Button } from '../ui/Button';

// Common allergies and dietary restrictions
const COMMON_ALLERGIES = [
  { id: 'gluten', label: 'Gluten', icon: Wheat, description: 'Contains wheat, barley, rye' },
  { id: 'peanuts', label: 'Peanuts', icon: Nut, description: 'Peanut allergies' },
  { id: 'lactose', label: 'Lactose', icon: Milk, description: 'Dairy products' },
  { id: 'nuts', label: 'Tree Nuts', icon: Nut, description: 'Almonds, walnuts, etc.' },
  { id: 'soy', label: 'Soy', icon: AlertTriangle, description: 'Soy products' },
  { id: 'eggs', label: 'Eggs', icon: AlertTriangle, description: 'Egg products' },
  { id: 'fish', label: 'Fish', icon: AlertTriangle, description: 'Fish and seafood' },
  { id: 'shellfish', label: 'Shellfish', icon: AlertTriangle, description: 'Crabs, shrimp, etc.' }
];

const DIETARY_RESTRICTIONS = [
  { id: 'vegan', label: 'Vegan', icon: Leaf, description: 'No animal products' },
  { id: 'vegetarian', label: 'Vegetarian', icon: Leaf, description: 'No meat or fish' },
  { id: 'kosher', label: 'Kosher', icon: AlertTriangle, description: 'Kosher dietary laws' },
  { id: 'halal', label: 'Halal', icon: AlertTriangle, description: 'Halal dietary laws' }
];

// Session storage keys
const STORAGE_KEYS = {
  ALLERGIES: 'safeplate_allergies',
  DIETARY_RESTRICTIONS: 'safeplate_dietary_restrictions',
  TIMESTAMP: 'safeplate_preferences_timestamp'
};

export function PreferenceManager({ onPreferencesChange, className = '' }) {
  const [selectedAllergies, setSelectedAllergies] = useState([]);
  const [selectedDietaryRestrictions, setSelectedDietaryRestrictions] = useState([]);
  const [isExpanded, setIsExpanded] = useState(false);

  // Load preferences from session storage on mount
  useEffect(() => {
    loadPreferencesFromStorage();
  }, []);

  // Save preferences to session storage and notify parent when they change
  useEffect(() => {
    savePreferencesToStorage();
    notifyPreferencesChange();
  }, [selectedAllergies, selectedDietaryRestrictions]);

  const loadPreferencesFromStorage = () => {
    try {
      const allergies = JSON.parse(sessionStorage.getItem(STORAGE_KEYS.ALLERGIES) || '[]');
      const dietaryRestrictions = JSON.parse(sessionStorage.getItem(STORAGE_KEYS.DIETARY_RESTRICTIONS) || '[]');
      const timestamp = sessionStorage.getItem(STORAGE_KEYS.TIMESTAMP);

      // Check if preferences are from current session (basic session validation)
      if (timestamp && allergies && dietaryRestrictions) {
        setSelectedAllergies(allergies);
        setSelectedDietaryRestrictions(dietaryRestrictions);
      }
    } catch (error) {
      console.error('Failed to load preferences from storage:', error);
      // Reset to empty if there's an error
      clearPreferences();
    }
  };

  const savePreferencesToStorage = () => {
    try {
      sessionStorage.setItem(STORAGE_KEYS.ALLERGIES, JSON.stringify(selectedAllergies));
      sessionStorage.setItem(STORAGE_KEYS.DIETARY_RESTRICTIONS, JSON.stringify(selectedDietaryRestrictions));
      sessionStorage.setItem(STORAGE_KEYS.TIMESTAMP, new Date().toISOString());
    } catch (error) {
      console.error('Failed to save preferences to storage:', error);
    }
  };

  const notifyPreferencesChange = () => {
    if (onPreferencesChange) {
      onPreferencesChange({
        allergies: selectedAllergies,
        dietary_restrictions: selectedDietaryRestrictions
      });
    }
  };

  const toggleAllergy = (allergyId) => {
    setSelectedAllergies(prev => 
      prev.includes(allergyId) 
        ? prev.filter(id => id !== allergyId)
        : [...prev, allergyId]
    );
  };

  const toggleDietaryRestriction = (restrictionId) => {
    setSelectedDietaryRestrictions(prev => 
      prev.includes(restrictionId) 
        ? prev.filter(id => id !== restrictionId)
        : [...prev, restrictionId]
    );
  };

  const clearPreferences = () => {
    setSelectedAllergies([]);
    setSelectedDietaryRestrictions([]);
    sessionStorage.removeItem(STORAGE_KEYS.ALLERGIES);
    sessionStorage.removeItem(STORAGE_KEYS.DIETARY_RESTRICTIONS);
    sessionStorage.removeItem(STORAGE_KEYS.TIMESTAMP);
  };

  const hasPreferences = selectedAllergies.length > 0 || selectedDietaryRestrictions.length > 0;

  const PreferenceTag = ({ item, isSelected, onToggle, type }) => {
    const Icon = item.icon;
    return (
      <button
        type="button"
        onClick={() => onToggle(item.id)}
        className={`
          flex items-center space-x-2 px-3 py-2 rounded-lg border transition-all duration-200
          ${isSelected 
            ? 'bg-primary-500/20 border-primary-500 text-primary-300' 
            : 'bg-slate-800 border-slate-700 text-slate-400 hover:border-slate-600 hover:text-slate-300'
          }
        `}
        title={item.description}
      >
        <Icon className="w-4 h-4" />
        <span className="text-sm font-medium">{item.label}</span>
        {isSelected && <Check className="w-4 h-4" />}
      </button>
    );
  };

  return (
    <Card className={`${className}`}>
      <div className="p-4">
        {/* Header */}
        <div className="flex items-center justify-between mb-4">
          <div>
            <h3 className="text-lg font-semibold text-white">Dietary Preferences</h3>
            <p className="text-sm text-slate-400">
              {hasPreferences 
                ? `${selectedAllergies.length + selectedDietaryRestrictions.length} preferences selected`
                : 'Select your allergies and dietary restrictions'
              }
            </p>
          </div>
          <div className="flex items-center space-x-2">
            {hasPreferences && (
              <Button
                type="button"
                variant="ghost"
                size="sm"
                onClick={clearPreferences}
                className="text-slate-400 hover:text-white"
              >
                Clear All
              </Button>
            )}
            <Button
              type="button"
              variant="ghost"
              size="sm"
              onClick={() => setIsExpanded(!isExpanded)}
              className="text-slate-400 hover:text-white"
            >
              {isExpanded ? 'Collapse' : 'Expand'}
            </Button>
          </div>
        </div>

        {/* Quick Summary (when collapsed) */}
        {!isExpanded && hasPreferences && (
          <div className="flex flex-wrap gap-2">
            {selectedAllergies.map(allergyId => {
              const allergy = COMMON_ALLERGIES.find(a => a.id === allergyId);
              return allergy ? (
                <span key={allergyId} className="inline-flex items-center space-x-1 px-2 py-1 bg-red-500/20 text-red-300 rounded-md text-xs">
                  <allergy.icon className="w-3 h-3" />
                  <span>{allergy.label}</span>
                </span>
              ) : null;
            })}
            {selectedDietaryRestrictions.map(restrictionId => {
              const restriction = DIETARY_RESTRICTIONS.find(r => r.id === restrictionId);
              return restriction ? (
                <span key={restrictionId} className="inline-flex items-center space-x-1 px-2 py-1 bg-green-500/20 text-green-300 rounded-md text-xs">
                  <restriction.icon className="w-3 h-3" />
                  <span>{restriction.label}</span>
                </span>
              ) : null;
            })}
          </div>
        )}

        {/* Expanded Preferences */}
        {isExpanded && (
          <div className="space-y-6">
            {/* Allergies Section */}
            <div>
              <h4 className="text-md font-medium text-white mb-3 flex items-center">
                <AlertTriangle className="w-4 h-4 mr-2 text-red-400" />
                Allergies & Intolerances
              </h4>
              <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-2">
                {COMMON_ALLERGIES.map(allergy => (
                  <PreferenceTag
                    key={allergy.id}
                    item={allergy}
                    isSelected={selectedAllergies.includes(allergy.id)}
                    onToggle={toggleAllergy}
                    type="allergy"
                  />
                ))}
              </div>
            </div>

            {/* Dietary Restrictions Section */}
            <div>
              <h4 className="text-md font-medium text-white mb-3 flex items-center">
                <Leaf className="w-4 h-4 mr-2 text-green-400" />
                Dietary Restrictions
              </h4>
              <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-2">
                {DIETARY_RESTRICTIONS.map(restriction => (
                  <PreferenceTag
                    key={restriction.id}
                    item={restriction}
                    isSelected={selectedDietaryRestrictions.includes(restriction.id)}
                    onToggle={toggleDietaryRestriction}
                    type="dietary"
                  />
                ))}
              </div>
            </div>

            {/* Session Notice */}
            <div className="text-xs text-slate-500 bg-slate-800/50 rounded-lg p-3">
              <div className="flex items-center space-x-2">
                <AlertTriangle className="w-4 h-4" />
                <span>Preferences are saved for this session only and will be cleared when you close the browser.</span>
              </div>
            </div>
          </div>
        )}
      </div>
    </Card>
  );
}

// Hook for using preferences in other components
export function useUserPreferences() {
  const [preferences, setPreferences] = useState({
    allergies: [],
    dietary_restrictions: []
  });

  useEffect(() => {
    const loadPreferences = () => {
      try {
        const allergies = JSON.parse(sessionStorage.getItem(STORAGE_KEYS.ALLERGIES) || '[]');
        const dietaryRestrictions = JSON.parse(sessionStorage.getItem(STORAGE_KEYS.DIETARY_RESTRICTIONS) || '[]');
        setPreferences({
          allergies,
          dietary_restrictions: dietaryRestrictions
        });
      } catch (error) {
        console.error('Failed to load preferences:', error);
      }
    };

    loadPreferences();

    // Listen for storage changes (in case preferences are updated in another component)
    const handleStorageChange = () => {
      loadPreferences();
    };

    window.addEventListener('storage', handleStorageChange);
    return () => window.removeEventListener('storage', handleStorageChange);
  }, []);

  return preferences;
}