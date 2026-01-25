# Property-Based Testing for Safe-Plate Backend

This directory contains property-based tests for the Safe-Plate backend using the Hypothesis library. Property-based testing validates that universal properties hold across all valid inputs, providing comprehensive coverage beyond traditional unit tests.

## Overview

Property-based tests validate the 13 correctness properties defined in the Safe-Plate design document. Each property is a formal specification that should hold for all valid inputs to the system.

## Test Structure

### Files

- `conftest.py` - Hypothesis configuration and test data generators
- `test_base_properties.py` - Core property tests for all backend components
- `README.md` - This documentation file

### Property Test Categories

1. **Ingredient Parsing Properties** - Text parsing and normalization
2. **Classification Properties** - Ingredient categorization and AI fallback
3. **Sugar Detection Properties** - Sugar alias identification and severity
4. **Allergen Detection Properties** - Dietary restriction matching
5. **Health Scoring Properties** - Score calculation and explanation
6. **Session Storage Properties** - History management and persistence

## Running Property Tests

### All Property Tests
```bash
# From backend directory
python run_property_tests.py

# Or using pytest directly
pytest tests/property/ -m property -v
```

### Specific Test Categories
```bash
# Run only classification properties
pytest tests/property/test_base_properties.py::TestClassificationProperties -v

# Run with increased iterations for thorough testing
pytest tests/property/ -m property --hypothesis-max-examples=200
```

### Integration with CI/CD
```bash
# CI profile with more examples
HYPOTHESIS_PROFILE=ci pytest tests/property/ -m property
```

## Property Test Configuration

### Hypothesis Settings

- **Default Profile**: 100 examples per test (as specified in design document)
- **CI Profile**: 200 examples for thorough validation
- **Dev Profile**: 50 examples for faster development cycles

### Test Data Generators

The `conftest.py` file provides intelligent generators for:

- **ingredient_names()** - Realistic ingredient names (known + generated)
- **ingredient_lists()** - Lists of ingredients with configurable size
- **user_preferences()** - User allergen and dietary preferences
- **sugar_ingredient_lists()** - Lists guaranteed to contain sugar aliases
- **allergen_ingredient_lists()** - Lists containing allergen ingredients

## Property Validation

Each property test validates specific requirements from the design document:

### Property 2: Ingredient Parsing Consistency
- **Validates**: Requirements 1.4, 1.5
- **Tests**: Various formatting styles produce consistent parsing results

### Property 3: Complete Ingredient Classification
- **Validates**: Requirements 2.1, 2.2, 2.3, 2.4
- **Tests**: All database ingredients get complete classification information

### Property 4: Unknown Ingredient Fallback
- **Validates**: Requirements 2.6
- **Tests**: Unknown ingredients trigger AI fallback without failure

### Property 5: Comprehensive Sugar Detection
- **Validates**: Requirements 3.1, 3.2
- **Tests**: All sugar aliases are correctly identified and counted

### Property 6: Sugar Severity Classification
- **Validates**: Requirements 3.3, 3.4, 3.5
- **Tests**: Sugar severity levels are correctly assigned based on count

### Property 7: Allergen Detection Accuracy
- **Validates**: Requirements 4.3, 4.4
- **Tests**: Allergen matching works correctly for all preference combinations

### Property 9: Health Score Calculation
- **Validates**: Requirements 5.1, 5.2, 5.3
- **Tests**: Scores are in valid range with correct penalty application

### Property 10: Score Explanation Generation
- **Validates**: Requirements 5.5
- **Tests**: All scores include meaningful explanations

### Property 11: Scan History Management
- **Validates**: Requirements 6.1, 6.3, 6.4
- **Tests**: History maintains last 10 entries with complete details

## Test Tagging

Each property test is tagged with the format specified in the design document:
```python
"""
Feature: safe-plate, Property {number}: {property_text}
Validates: Requirements X.Y, X.Z
"""
```

This enables traceability between tests, properties, and requirements.

## Debugging Property Test Failures

When a property test fails, Hypothesis provides:

1. **Minimal failing example** - The smallest input that causes failure
2. **Shrinking process** - Automatic reduction to simplest failing case
3. **Reproducible seeds** - Ability to replay specific failures

### Example Failure Analysis
```bash
# Run with verbose output to see failing examples
pytest tests/property/ -v --hypothesis-verbosity=verbose

# Reproduce a specific failure using the seed
pytest tests/property/ --hypothesis-seed=12345
```

## Best Practices

1. **Generator Design** - Create realistic test data that matches production inputs
2. **Assumption Usage** - Use `assume()` to filter invalid test cases
3. **Property Focus** - Test universal properties, not specific examples
4. **Complementary Testing** - Use alongside unit tests for complete coverage

## Integration with Unit Tests

Property tests complement unit tests by:

- **Unit tests** validate specific examples and edge cases
- **Property tests** validate universal correctness across all inputs
- **Together** they provide comprehensive correctness validation

Both test types are essential for ensuring Safe-Plate's reliability and correctness.