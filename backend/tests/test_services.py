from app.models.schemas import AnalysisRequest, Category, InputMode, Ingredient, SugarSeverity
from app.services.allergen_filter import AllergenFilter
from app.services.analysis_orchestrator import AnalysisOrchestrator
from app.services.classifier import Classifier
from app.services.health_scorer import HealthScorer


def test_classifier_known_ingredient_uses_database():
    classifier = Classifier()

    result = classifier.classify("sugar")

    assert result.name == "sugar"
    assert result.category == Category.RED
    assert result.is_sugar is True
    assert result.source == "database"


def test_health_scorer_bounds():
    scorer = HealthScorer()
    ingredients = [
        Ingredient(name="water", category=Category.GREEN, confidence=1.0),
        Ingredient(name="sugar", category=Category.RED, confidence=1.0, is_sugar=True, sugar_severity=SugarSeverity.HIGH),
    ]

    score = scorer.calculate_score(ingredients)

    assert 0 <= score.score <= 100
    assert "Details:" in score.explanation


def test_allergen_filter_detects_violations():
    filter_service = AllergenFilter()
    ingredients = [
        Ingredient(name="milk", category=Category.GREEN, confidence=1.0),
        Ingredient(name="peanuts", category=Category.YELLOW, confidence=1.0),
    ]

    violations = filter_service.find_violations(ingredients, ["vegan", "peanut-free"])

    assert "milk" in violations
    assert "peanuts" in violations


def test_orchestrator_accepts_text_mode():
    orchestrator = AnalysisOrchestrator()

    result = orchestrator.analyze(
        AnalysisRequest(
            text="Ingredients: water, sugar, spinach",
            user_preferences={"allergies": [], "dietary_restrictions": []},
        )
    )

    names = [ingredient.name for ingredient in result.ingredients]
    assert result.input_mode == InputMode.TEXT
    assert result.analysis_source == "manual"
    assert "water" in names
    assert "sugar" in names
    assert result.id
    assert result.timestamp
