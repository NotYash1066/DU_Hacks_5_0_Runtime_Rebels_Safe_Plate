import base64
from unittest.mock import patch

from app.models.schemas import AnalysisRequest, UserPreferences
from app.services.analysis_orchestrator import AnalysisOrchestrator


def test_text_analysis_flow_returns_normalized_contract():
    orchestrator = AnalysisOrchestrator()
    response = orchestrator.analyze(
        AnalysisRequest(
            text="Ingredients: water, sugar, citric acid",
            user_preferences={"allergies": [], "dietary_restrictions": ["sugar-free"]},
        )
    )

    assert response.input_mode == "text"
    assert response.analysis_source == "manual"
    assert response.id
    assert response.timestamp
    assert isinstance(response.warnings, list)
    assert any(ingredient.name == "sugar" for ingredient in response.ingredients)


def test_ocr_preview_endpoint_returns_preview_contract():
    image_payload = base64.b64encode(b"fake-image").decode()
    orchestrator = AnalysisOrchestrator()
    orchestrator.ocr_service.tesseract_available = True

    with patch("app.services.ocr_service.OCRService.extract_text_with_confidence") as mock_ocr:
        mock_ocr.return_value = ("water, sugar, salt", 0.82)

        response = orchestrator.extract_ocr_preview(image_payload)

    assert response.extracted_text == "water, sugar, salt"
    assert response.ingredients == ["water", "sugar", "salt"]
    assert response.extraction_source == "ocr"


def test_preferences_round_trip():
    orchestrator = AnalysisOrchestrator()
    updated = orchestrator.update_preferences(
        UserPreferences(allergies=["gluten"], dietary_restrictions=["vegan"])
    )
    assert updated == UserPreferences(allergies=["gluten"], dietary_restrictions=["vegan"])

    read_response = orchestrator.get_preferences()
    assert read_response == UserPreferences(allergies=["gluten"], dietary_restrictions=["vegan"])


def test_mixed_input_rejected_with_422():
    orchestrator = AnalysisOrchestrator()
    try:
        orchestrator.analyze(
            AnalysisRequest(
                text="water, sugar",
                ingredients=["water", "sugar"],
                user_preferences={"allergies": [], "dietary_restrictions": []},
            )
        )
    except ValueError as exc:
        assert "Provide exactly one" in str(exc)
    else:
        raise AssertionError("Expected ValueError for mixed input sources.")
