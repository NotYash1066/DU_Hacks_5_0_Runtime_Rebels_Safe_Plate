import uuid
from datetime import datetime
from typing import List

from app.core.config import MODEL_CONFIDENCE_THRESHOLD, MODEL_MIN_PREDICTIONS, MODEL_TOP_K
from app.models.schemas import (
    AnalysisRequest,
    AnalysisResponse,
    AnalysisScore,
    AnalysisSource,
    InputMode,
    OCRResponse,
    UserPreferences,
)
from app.services.allergen_filter import AllergenFilter
from app.services.classifier import Classifier
from app.services.health_scorer import HealthScorer
from app.services.ingredient_model_service import IngredientModelService
from app.services.ingredient_parser import IngredientParser
from app.services.ocr_service import OCRService
from app.services.sugar_detector import SugarDetector
from app.storage.session_store import SessionStore


class AnalysisOrchestrator:
    def __init__(self):
        self.ocr_service = OCRService()
        self.ingredient_model_service = IngredientModelService()
        self.parser = IngredientParser()
        self.classifier = Classifier()
        self.sugar_detector = SugarDetector()
        self.allergen_filter = AllergenFilter()
        self.scorer = HealthScorer()
        self.session_store = SessionStore()

    def _resolve_input_mode(self, request: AnalysisRequest) -> InputMode:
        populated_sources = []
        if request.text and request.text.strip():
            populated_sources.append(InputMode.TEXT)
        if request.ingredients:
            populated_sources.append(InputMode.INGREDIENTS)
        if request.image_base64 and request.image_base64.strip():
            populated_sources.append(InputMode.IMAGE)

        if len(populated_sources) != 1:
            raise ValueError("Provide exactly one of text, ingredients, or image_base64.")

        return populated_sources[0]

    def _build_response(
        self,
        input_mode: InputMode,
        analysis_source: str,
        ingredients,
        warnings,
        banned_ingredients,
        raw_input: str | None,
    ) -> AnalysisResponse:
        response = AnalysisResponse(
            id=str(uuid.uuid4()),
            timestamp=datetime.utcnow(),
            input_mode=input_mode,
            analysis_source=analysis_source,
            ingredients=ingredients,
            health_score=self.scorer.calculate_score(ingredients)
            if ingredients
            else AnalysisScore(score=0, explanation="No ingredients found to analyze."),
            sugar_count=sum(1 for ingredient in ingredients if ingredient.is_sugar),
            banned_ingredients=banned_ingredients,
            warnings=warnings,
        )
        self.session_store.add_scan(response, raw_input=raw_input)
        return response

    def _accept_model_predictions(self, predictions):
        filtered = [(name, confidence) for name, confidence in predictions if confidence >= MODEL_CONFIDENCE_THRESHOLD]
        if len(filtered) < MODEL_MIN_PREDICTIONS:
            return []
        return [name for name, _confidence in filtered]

    def parse_ingredient_text(self, text: str) -> List[str]:
        return self.parser.parse(text)

    def extract_ocr_preview(self, image_base64: str) -> OCRResponse:
        warnings = []

        if not self.ocr_service.tesseract_available:
            warnings.append("Backend OCR is unavailable. Install Tesseract to enable server-side OCR.")
            return OCRResponse(
                extracted_text="",
                confidence=0.0,
                ingredients=[],
                extraction_source="ocr",
                warnings=warnings,
            )

        extracted_text, confidence = self.ocr_service.extract_text_with_confidence(image_base64)
        ingredients = self.parse_ingredient_text(extracted_text) if extracted_text else []

        if not extracted_text:
            warnings.append("No readable text was extracted from the image.")

        return OCRResponse(
            extracted_text=extracted_text,
            confidence=confidence,
            ingredients=ingredients,
            extraction_source="ocr",
            warnings=warnings,
        )

    def analyze(self, request: AnalysisRequest) -> AnalysisResponse:
        input_mode = self._resolve_input_mode(request)
        warnings = []
        ingredient_names = []
        raw_input = None
        analysis_source = AnalysisSource.MANUAL.value

        if input_mode == InputMode.TEXT:
            raw_input = request.text.strip()
            ingredient_names = self.parse_ingredient_text(raw_input)
        elif input_mode == InputMode.INGREDIENTS:
            ingredient_names = [ingredient.strip() for ingredient in request.ingredients or [] if ingredient and ingredient.strip()]
            raw_input = ", ".join(ingredient_names)
        else:
            raw_input = "[image]"
            analysis_source = AnalysisSource.MODEL.value

            if self.ingredient_model_service.is_available():
                try:
                    predictions = self.ingredient_model_service.predict_from_base64(
                        request.image_base64,
                        top_k=MODEL_TOP_K,
                        threshold=MODEL_CONFIDENCE_THRESHOLD,
                    )
                    ingredient_names = self._accept_model_predictions(predictions)
                    if not ingredient_names:
                        warnings.append(
                            "Image model predictions did not meet the confidence policy, so OCR was used instead."
                        )
                except Exception as exc:
                    warnings.append(f"Image model failed; using OCR fallback. ({exc})")
            else:
                warnings.append("Image model unavailable; using OCR fallback.")

            if not ingredient_names:
                analysis_source = AnalysisSource.OCR.value
                extracted_text, confidence = self.ocr_service.extract_text_with_confidence(request.image_base64)
                if not extracted_text:
                    warnings.append("OCR could not extract readable ingredients from the image.")
                    return self._build_response(
                        input_mode=input_mode,
                        analysis_source=analysis_source,
                        ingredients=[],
                        warnings=warnings,
                        banned_ingredients=[],
                        raw_input=raw_input,
                    )
                if confidence < 0.6:
                    warnings.append("OCR confidence is low. Verify the extracted ingredients before trusting the result.")
                ingredient_names = self.parse_ingredient_text(extracted_text)
                raw_input = extracted_text

        if not ingredient_names:
            warnings.append("No ingredients were found in the submitted input.")
            return self._build_response(
                input_mode=input_mode,
                analysis_source=analysis_source,
                ingredients=[],
                warnings=warnings,
                banned_ingredients=[],
                raw_input=raw_input,
            )

        classified_ingredients = self.classifier.classify_batch(ingredient_names)

        for ingredient in classified_ingredients:
            if ingredient.category.value == "unknown" and self.sugar_detector.is_sugar(ingredient.name):
                ingredient.is_sugar = True
                ingredient.sugar_severity = self.sugar_detector.get_severity(ingredient.name, False)

        if any(ingredient.source == "heuristic" for ingredient in classified_ingredients):
            warnings.append("Some ingredients used heuristic classification because Gemini was unavailable or failed.")

        if input_mode == InputMode.IMAGE and any(ingredient.source == "gemini" for ingredient in classified_ingredients):
            if analysis_source == AnalysisSource.MODEL.value:
                analysis_source = AnalysisSource.MODEL_GEMINI.value
            else:
                analysis_source = AnalysisSource.OCR_GEMINI.value

        user_preferences = request.user_preferences or UserPreferences()
        user_restrictions = user_preferences.allergies + user_preferences.dietary_restrictions
        banned_ingredients = self.allergen_filter.find_violations(classified_ingredients, user_restrictions)
        if banned_ingredients:
            warnings.append("One or more ingredients violate the saved dietary preferences.")

        return self._build_response(
            input_mode=input_mode,
            analysis_source=analysis_source,
            ingredients=classified_ingredients,
            warnings=warnings,
            banned_ingredients=banned_ingredients,
            raw_input=raw_input,
        )

    def get_history(self):
        return self.session_store.get_history()

    def get_preferences(self) -> UserPreferences:
        return self.session_store.get_preferences()

    def update_preferences(self, preferences: UserPreferences) -> UserPreferences:
        return self.session_store.update_preferences(preferences)

    def analyze_single_ingredient(self, ingredient_name: str):
        return self.classifier.classify(ingredient_name)
