import React, { useEffect, useMemo, useRef, useState } from 'react';
import { AlertTriangle, Check, Leaf, Milk, Nut, Wheat } from 'lucide-react';

import { getPreferences, updatePreferences } from '../api';
import { Card } from '../ui/Card';
import { Button } from '../ui/Button';

const COMMON_ALLERGIES = [
  { id: 'gluten', label: 'Gluten', icon: Wheat, description: 'Contains wheat, barley, or rye.' },
  { id: 'peanuts', label: 'Peanuts', icon: Nut, description: 'Peanut allergy warning.' },
  { id: 'lactose', label: 'Lactose', icon: Milk, description: 'Avoid dairy-derived lactose ingredients.' },
  { id: 'nuts', label: 'Tree Nuts', icon: Nut, description: 'Covers almonds, walnuts, and similar nuts.' },
  { id: 'soy', label: 'Soy', icon: AlertTriangle, description: 'Avoid soy-based ingredients.' },
  { id: 'eggs', label: 'Eggs', icon: AlertTriangle, description: 'Avoid egg-derived ingredients.' },
  { id: 'fish', label: 'Fish', icon: AlertTriangle, description: 'Avoid fish ingredients.' },
  { id: 'shellfish', label: 'Shellfish', icon: AlertTriangle, description: 'Avoid shellfish ingredients.' },
]

const DIETARY_RESTRICTIONS = [
  { id: 'vegan', label: 'Vegan', icon: Leaf, description: 'No animal-derived ingredients.' },
  { id: 'vegetarian', label: 'Vegetarian', icon: Leaf, description: 'No meat or fish ingredients.' },
  { id: 'dairy-free', label: 'Dairy-Free', icon: Milk, description: 'Avoid dairy ingredients.' },
  { id: 'sugar-free', label: 'Sugar-Free', icon: AlertTriangle, description: 'Flag added sugar sources.' },
]

const STORAGE_KEYS = {
  ALLERGIES: 'safeplate_allergies',
  DIETARY_RESTRICTIONS: 'safeplate_dietary_restrictions',
}

function loadLocalPreferences() {
  try {
    return {
      allergies: JSON.parse(sessionStorage.getItem(STORAGE_KEYS.ALLERGIES) || '[]'),
      dietary_restrictions: JSON.parse(sessionStorage.getItem(STORAGE_KEYS.DIETARY_RESTRICTIONS) || '[]'),
    }
  } catch {
    return { allergies: [], dietary_restrictions: [] }
  }
}

function saveLocalPreferences(preferences) {
  sessionStorage.setItem(STORAGE_KEYS.ALLERGIES, JSON.stringify(preferences.allergies))
  sessionStorage.setItem(STORAGE_KEYS.DIETARY_RESTRICTIONS, JSON.stringify(preferences.dietary_restrictions))
}

export function PreferenceManager({ onPreferencesChange, className = '' }) {
  const [selectedAllergies, setSelectedAllergies] = useState([])
  const [selectedDietaryRestrictions, setSelectedDietaryRestrictions] = useState([])
  const [isExpanded, setIsExpanded] = useState(false)
  const [isLoaded, setIsLoaded] = useState(false)
  const [syncError, setSyncError] = useState(null)
  const selectedAllergiesRef = useRef([])
  const selectedDietaryRestrictionsRef = useRef([])

  const preferences = useMemo(() => ({
    allergies: selectedAllergies,
    dietary_restrictions: selectedDietaryRestrictions,
  }), [selectedAllergies, selectedDietaryRestrictions])

  useEffect(() => {
    let isActive = true

    async function hydratePreferences() {
      try {
        const remotePreferences = await getPreferences()
        if (!isActive) return

        selectedAllergiesRef.current = remotePreferences.allergies || []
        selectedDietaryRestrictionsRef.current = remotePreferences.dietary_restrictions || []
        setSelectedAllergies(remotePreferences.allergies || [])
        setSelectedDietaryRestrictions(remotePreferences.dietary_restrictions || [])
        saveLocalPreferences(remotePreferences)
        onPreferencesChange?.(remotePreferences)
      } catch (error) {
        const localPreferences = loadLocalPreferences()
        if (!isActive) return

        selectedAllergiesRef.current = localPreferences.allergies
        selectedDietaryRestrictionsRef.current = localPreferences.dietary_restrictions
        setSelectedAllergies(localPreferences.allergies)
        setSelectedDietaryRestrictions(localPreferences.dietary_restrictions)
        setSyncError('Preferences are using local fallback storage until the backend is available.')
        onPreferencesChange?.(localPreferences)
      } finally {
        if (isActive) {
          setIsLoaded(true)
        }
      }
    }

    hydratePreferences()

    return () => {
      isActive = false
    }
  }, [])

  useEffect(() => {
    if (!isLoaded) return

    saveLocalPreferences(preferences)

    let cancelled = false
    updatePreferences(preferences)
      .then(() => {
        if (!cancelled) setSyncError(null)
      })
      .catch(() => {
        if (!cancelled) {
          setSyncError('Preference changes were saved locally but could not be synced to the backend.')
        }
      })

    return () => {
      cancelled = true
    }
  }, [isLoaded, preferences])

  const toggleAllergy = (value) => {
    const nextAllergies = selectedAllergiesRef.current.includes(value)
      ? selectedAllergiesRef.current.filter((item) => item !== value)
      : [...selectedAllergiesRef.current, value]

    selectedAllergiesRef.current = nextAllergies
    setSelectedAllergies(nextAllergies)
    onPreferencesChange?.({
      allergies: nextAllergies,
      dietary_restrictions: selectedDietaryRestrictionsRef.current,
    })
  }

  const toggleDietaryRestriction = (value) => {
    const nextRestrictions = selectedDietaryRestrictionsRef.current.includes(value)
      ? selectedDietaryRestrictionsRef.current.filter((item) => item !== value)
      : [...selectedDietaryRestrictionsRef.current, value]

    selectedDietaryRestrictionsRef.current = nextRestrictions
    setSelectedDietaryRestrictions(nextRestrictions)
    onPreferencesChange?.({
      allergies: selectedAllergiesRef.current,
      dietary_restrictions: nextRestrictions,
    })
  }

  const clearPreferences = () => {
    selectedAllergiesRef.current = []
    selectedDietaryRestrictionsRef.current = []
    setSelectedAllergies([])
    setSelectedDietaryRestrictions([])
    onPreferencesChange?.({ allergies: [], dietary_restrictions: [] })
  }

  const hasPreferences = selectedAllergies.length > 0 || selectedDietaryRestrictions.length > 0

  const PreferenceTag = ({ item, isSelected, onToggle }) => {
    const Icon = item.icon

    return (
      <button
        type="button"
        onClick={onToggle}
        className={`flex items-center space-x-2 rounded-lg border px-3 py-2 text-sm transition-all duration-200 ${
          isSelected
            ? 'border-primary-500 bg-primary-500/15 text-primary-700 dark:text-primary-300'
            : 'border-slate-200 bg-white text-slate-600 hover:border-slate-300 hover:text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-400 dark:hover:border-slate-600 dark:hover:text-slate-200'
        }`}
        title={item.description}
      >
        <Icon className="h-4 w-4" />
        <span>{item.label}</span>
        {isSelected && <Check className="h-4 w-4" />}
      </button>
    )
  }

  return (
    <Card className={className}>
      <div className="p-4">
        <div className="mb-4 flex items-center justify-between gap-4">
          <div>
            <h3 className="text-lg font-semibold text-slate-900 dark:text-white">Dietary Preferences</h3>
            <p className="text-sm text-slate-500 dark:text-slate-400">
              {hasPreferences
                ? `${selectedAllergies.length + selectedDietaryRestrictions.length} preferences selected`
                : 'Choose the filters Safe Plate should enforce in every analysis.'}
            </p>
          </div>

          <div className="flex items-center gap-2">
            {hasPreferences && (
              <Button type="button" variant="ghost" size="sm" onClick={clearPreferences}>
                Clear All
              </Button>
            )}
            <Button type="button" variant="ghost" size="sm" onClick={() => setIsExpanded((value) => !value)}>
              {isExpanded ? 'Collapse' : 'Expand'}
            </Button>
          </div>
        </div>

        {!isExpanded && hasPreferences && (
          <div className="flex flex-wrap gap-2">
            {selectedAllergies.map((id) => {
              const item = COMMON_ALLERGIES.find((entry) => entry.id === id)
              return item ? (
                <span key={id} className="rounded-md bg-red-500/10 px-2 py-1 text-xs text-red-500 dark:text-red-300">
                  {item.label}
                </span>
              ) : null
            })}
            {selectedDietaryRestrictions.map((id) => {
              const item = DIETARY_RESTRICTIONS.find((entry) => entry.id === id)
              return item ? (
                <span key={id} className="rounded-md bg-emerald-500/10 px-2 py-1 text-xs text-emerald-600 dark:text-emerald-300">
                  {item.label}
                </span>
              ) : null
            })}
          </div>
        )}

        {isExpanded && (
          <div className="space-y-6">
            <div>
              <h4 className="mb-3 flex items-center text-sm font-medium text-slate-800 dark:text-slate-200">
                <AlertTriangle className="mr-2 h-4 w-4 text-red-500" />
                Allergies & Intolerances
              </h4>
              <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-4">
                {COMMON_ALLERGIES.map((item) => (
                  <PreferenceTag
                    key={item.id}
                    item={item}
                    isSelected={selectedAllergies.includes(item.id)}
                    onToggle={() => toggleAllergy(item.id)}
                  />
                ))}
              </div>
            </div>

            <div>
              <h4 className="mb-3 flex items-center text-sm font-medium text-slate-800 dark:text-slate-200">
                <Leaf className="mr-2 h-4 w-4 text-emerald-500" />
                Dietary Restrictions
              </h4>
              <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-4">
                {DIETARY_RESTRICTIONS.map((item) => (
                  <PreferenceTag
                    key={item.id}
                    item={item}
                    isSelected={selectedDietaryRestrictions.includes(item.id)}
                    onToggle={() => toggleDietaryRestriction(item.id)}
                  />
                ))}
              </div>
            </div>
          </div>
        )}

        {syncError && (
          <div className="mt-4 rounded-lg border border-yellow-500/20 bg-yellow-500/10 px-3 py-2 text-xs text-yellow-700 dark:text-yellow-300">
            {syncError}
          </div>
        )}
      </div>
    </Card>
  )
}
