"""
Configuration and fixtures for property-based testing.
Sets up Hypothesis configuration and common test utilities.
"""

import pytest
from hypothesis import settings, Verbosity
from hypothesis.strategies import text, lists, sampled_from, composite, just
from typing import List
import string

# Configure Hypothesis for property-based testing
# Minimum 100 iterations per property test as specified in design document
settings.register_profile("default", max_examples=100, verbosity=Verbosity.normal)
settings.register_profile("ci", max_examples=200, verbosity=Verbosity.verbose)
settings.register_profile("dev", max_examples=50, verbosity=Verbosity.normal)

# Load the appropriate profile
settings.load_profile("default")

# Common ingredient names for testing
KNOWN_INGREDIENTS = [
    "water", "sugar", "salt", "flour", "milk", "eggs", "butter", "oil",
    "vinegar", "baking soda", "vanilla extract", "cocoa powder",
    "high fructose corn syrup", "dextrose", "maltose", "sucrose",
    "sodium benzoate", "citric acid", "ascorbic acid", "calcium carbonate",
    "monosodium glutamate", "sodium nitrite", "potassium sorbate",
    "artificial vanilla flavor", "natural flavor", "caramel color",
    "red dye 40", "yellow dye 5", "blue dye 1", "titanium dioxide"
]

SUGAR_ALIASES = [
    "sugar", "high fructose corn syrup", "dextrose", "maltose", "sucrose",
    "fructose", "glucose", "corn syrup", "honey", "maple syrup",
    "agave nectar", "brown sugar", "raw sugar", "cane sugar"
]

ALLERGEN_INGREDIENTS = [
    "milk", "eggs", "peanuts", "tree nuts", "soy", "wheat", "fish", "shellfish",
    "sesame", "gluten", "lactose", "casein", "whey"
]

DIETARY_RESTRICTIONS = ["vegan", "vegetarian", "gluten-free", "dairy-free", "nut-free"]
ALLERGEN_TYPES = ["peanuts", "tree nuts", "dairy", "eggs", "soy", "wheat", "fish", "shellfish"]

@composite
def ingredient_names(draw):
    """Generate realistic ingredient names for testing."""
    # Mix of known ingredients and generated ones
    if draw(sampled_from([True, False])):
        return draw(sampled_from(KNOWN_INGREDIENTS))
    else:
        # Generate plausible ingredient names
        base_words = ["sodium", "calcium", "potassium", "natural", "artificial", "organic"]
        suffixes = ["extract", "powder", "acid", "oil", "flavor", "color", "preservative"]
        
        if draw(sampled_from([True, False])):
            return draw(sampled_from(base_words)) + " " + draw(sampled_from(suffixes))
        else:
            return draw(text(alphabet=string.ascii_lowercase + " ", min_size=3, max_size=20).filter(
                lambda x: x.strip() and not x.startswith(" ") and not x.endswith(" ")
            ))

@composite
def ingredient_lists(draw, min_size=1, max_size=10):
    """Generate lists of ingredient names for testing."""
    return draw(lists(ingredient_names(), min_size=min_size, max_size=max_size, unique=True))

@composite
def user_preferences(draw):
    """Generate user preference objects for testing."""
    allergies = draw(lists(sampled_from(ALLERGEN_TYPES), max_size=3, unique=True))
    dietary_restrictions = draw(lists(sampled_from(DIETARY_RESTRICTIONS), max_size=2, unique=True))
    
    return {
        "allergies": allergies,
        "dietary_restrictions": dietary_restrictions
    }

@composite
def sugar_ingredient_lists(draw):
    """Generate ingredient lists that contain sugar aliases."""
    # Ensure at least one sugar ingredient
    sugar_count = draw(sampled_from([1, 2, 3, 4, 5]))
    sugars = draw(lists(sampled_from(SUGAR_ALIASES), min_size=sugar_count, max_size=sugar_count, unique=True))
    
    # Add some non-sugar ingredients
    other_ingredients = draw(lists(
        sampled_from([ing for ing in KNOWN_INGREDIENTS if ing not in SUGAR_ALIASES]),
        max_size=5,
        unique=True
    ))
    
    return sugars + other_ingredients

@composite
def allergen_ingredient_lists(draw):
    """Generate ingredient lists that contain allergens."""
    # Ensure at least one allergen
    allergen_count = draw(sampled_from([1, 2, 3]))
    allergens = draw(lists(sampled_from(ALLERGEN_INGREDIENTS), min_size=allergen_count, max_size=allergen_count, unique=True))
    
    # Add some non-allergen ingredients
    other_ingredients = draw(lists(
        sampled_from([ing for ing in KNOWN_INGREDIENTS if ing not in ALLERGEN_INGREDIENTS]),
        max_size=5,
        unique=True
    ))
    
    return allergens + other_ingredients

# Pytest fixtures for property testing
@pytest.fixture
def hypothesis_settings():
    """Fixture to provide Hypothesis settings for tests."""
    return settings(max_examples=100, deadline=None)