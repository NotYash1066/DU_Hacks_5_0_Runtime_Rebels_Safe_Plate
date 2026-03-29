import base64
from unittest.mock import patch

from app.models.schemas import AnalysisRequest
from app.services.analysis_orchestrator import AnalysisOrchestrator


def test_image_analysis_uses_ocr_fallback_when_model_rejected():
    image_payload = base64.b64encode(b"fake-image").decode()
    orchestrator = AnalysisOrchestrator()

    with patch("app.services.ingredient_model_service.IngredientModelService.is_available", return_value=True), patch(
        "app.services.ingredient_model_service.IngredientModelService.predict_from_base64",
        return_value=[("water", 0.05), ("salt", 0.03)],
    ), patch(
        "app.services.ocr_service.OCRService.extract_text_with_confidence",
        return_value=("water, sugar, salt", 0.91),
    ):
        response = orchestrator.analyze(
            AnalysisRequest(
                image_base64=image_payload,
                user_preferences={"allergies": [], "dietary_restrictions": []},
            )
        )

    assert response.input_mode == "image"
    assert response.analysis_source.startswith("ocr")
    assert any("ocr" in warning.lower() for warning in response.warnings)


def test_history_returns_persisted_scans_with_ids():
    orchestrator = AnalysisOrchestrator()
    create_response = orchestrator.analyze(
        AnalysisRequest(
            ingredients=["water", "sugar"],
            user_preferences={"allergies": [], "dietary_restrictions": []},
        )
    )

    history = orchestrator.get_history()

    assert len(history) >= 1
    assert history[0].id
    assert history[0].timestamp
