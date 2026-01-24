import pytest
from app.services.classifier import Classifier
from app.services.health_scorer import HealthScorer
from app.services.allergen_filter import AllergenFilter
from app.models.schemas import Category, Ingredient, SugarSeverity

# --- Classifier Tests ---
def test_classifier_known_ingredient():
    classifier = Classifier()
    # "sugar" is in our dummy DB as RED
    result = classifier.classify("sugar")
    assert result.name == "sugar"
    assert result.category == Category.RED
    assert result.is_sugar == True

def test_classifier_unknown_ingredient():
    classifier = Classifier()
    result = classifier.classify("unobtainium")
    assert result.category == Category.UNKNOWN
    # AI service provides fallback analysis with 0.8 confidence even when API unavailable
    assert result.confidence == 0.8

# --- Health Scorer Tests ---
def test_health_scorer_perfect():
    scorer = HealthScorer()
    ingredients = [
        Ingredient(name="water", category=Category.GREEN, confidence=1.0),
        Ingredient(name="spinach", category=Category.GREEN, confidence=1.0)
    ]
    score = scorer.calculate_score(ingredients)
    assert score.score == 100

def test_health_scorer_penalties():
    scorer = HealthScorer()
    ingredients = [
        Ingredient(name="sugar", category=Category.RED, confidence=1.0, is_sugar=True, sugar_severity=SugarSeverity.HIGH)
    ]
    # Start 100, -15 (Red), -10 (High Sugar) = 75
    score = scorer.calculate_score(ingredients)
    assert score.score == 75

def test_health_scorer_bounds():
    scorer = HealthScorer()
    # Many red ingredients to force negative
    ingredients = [Ingredient(name="bad", category=Category.RED, confidence=1.0, is_sugar=True, sugar_severity=SugarSeverity.HIGH)] * 10
    score = scorer.calculate_score(ingredients)
    assert score.score == 0

# --- Allergen Filter Tests ---
def test_allergen_filter_detection():
    filter_ = AllergenFilter()
    ingredients = [
        Ingredient(name="milk", category=Category.GREEN, confidence=1.0),
        Ingredient(name="peanuts", category=Category.YELLOW, confidence=1.0)
    ]
    
    violations = filter_.find_violations(ingredients, ["vegan"])
    assert "milk" in violations
    
    violations_pf = filter_.find_violations(ingredients, ["peanut-free"])
    assert "peanuts" in violations_pf
    
    safe = filter_.find_violations(ingredients, ["gluten-free"])
    assert len(safe) == 0

# --- Orchestrator/Integration (Simple) ---
from app.services.analysis_orchestrator import AnalysisOrchestrator
from app.models.schemas import AnalysisRequest

def test_orchestrator_flow():
    orch = AnalysisOrchestrator()
    # Test with ingredients list (current schema)
    req = AnalysisRequest(ingredients=["water", "sugar", "spinach"], user_preferences=None)
    res = orch.analyze(req)
    
    assert len(res.ingredients) == 3
    names = [i.name for i in res.ingredients]
    assert "water" in names
    assert "sugar" in names
    assert "spinach" in names
    
    # Check score: Water(Green), Spinach(Green), Sugar(Red, High Sugar)
    # 100 - 0 - 0 - 15 - 10 = 75
    assert res.health_score.score == 75

def test_orchestrator_text_parsing():
    """Test the new text parsing functionality"""
    orch = AnalysisOrchestrator()
    
    # Test parsing various formats
    result1 = orch.parse_ingredient_text("water, sugar, spinach")
    assert result1 == ["water", "sugar", "spinach"]
    
    result2 = orch.parse_ingredient_text("water; sugar (brown); spinach")
    assert result2 == ["water", "sugar (brown)", "spinach"]
    
    # Test analyze_from_text method
    analysis = orch.analyze_from_text("water, sugar, spinach")
    assert len(analysis.ingredients) == 3
    names = [i.name for i in analysis.ingredients]
    assert "water" in names
    assert "sugar" in names
    assert "spinach" in names
