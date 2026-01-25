from app.models.schemas import AnalysisRequest, AnalysisResponse, Ingredient, Category, SugarSeverity, UserPreferences
from typing import List, Optional
from app.services.ocr_service import OCRService
from app.services.ingredient_parser import IngredientParser
from app.services.classifier import Classifier
from app.services.sugar_detector import SugarDetector
from app.services.allergen_filter import AllergenFilter
from app.services.health_scorer import HealthScorer
from app.storage.session_store import SessionStore

class AnalysisOrchestrator:
    def __init__(self):
        self.ocr_service = OCRService()
        self.parser = IngredientParser()
        self.classifier = Classifier()
        self.sugar_detector = SugarDetector()
        self.allergen_filter = AllergenFilter()
        self.scorer = HealthScorer()
        self.session_store = SessionStore()

    def analyze(self, request: AnalysisRequest) -> AnalysisResponse:
        # Get ingredients from request - either directly provided or via OCR
        ingredient_names = []
        
        if request.ingredients:
            # Use directly provided ingredients
            ingredient_names = request.ingredients
        elif request.image_base64:
            # Extract ingredients from image using OCR
            try:
                extracted_text = self.ocr_service.extract_text(request.image_base64)
                if extracted_text:
                    ingredient_names = self.parse_ingredient_text(extracted_text)
                else:
                    # Return empty response if OCR extraction failed
                    return AnalysisResponse(
                        ingredients=[],
                        health_score={"score": 0, "explanation": "OCR extraction failed. No ingredients found."},
                        sugar_count=0,
                        banned_ingredients=[]
                    )
            except Exception as e:
                # Return error response if OCR processing fails
                return AnalysisResponse(
                    ingredients=[],
                    health_score={"score": 0, "explanation": f"OCR processing error: {str(e)}"},
                    sugar_count=0,
                    banned_ingredients=[]
                )
        
        # If no direct ingredients but text provided, parse it
        if not ingredient_names and request.text:
             ingredient_names = self.parse_ingredient_text(request.text)
        
        if not ingredient_names:
            # Return empty response if no ingredients provided
            return AnalysisResponse(
                ingredients=[],
                health_score={"score": 0, "explanation": "No ingredients found. Please provide text or an image."},
                sugar_count=0,
                banned_ingredients=[]
            )

        # 3. Classify & Enrich Ingredients
        classified_ingredients = self.classifier.classify_batch(ingredient_names)
        
        # Post-process for sugar detection/enrichment logic
        final_ingredients = []
        sugar_count = 0
        
        for ingredient in classified_ingredients:
            # Refine unknown ingredients or verify sugar status
            if ingredient.category == Category.UNKNOWN:
                # Basic check if it is a sugar not in DB
                if self.sugar_detector.is_sugar(ingredient.name):
                     ingredient.is_sugar = True
                     # If existing severity is none, check detector
                     if ingredient.sugar_severity == SugarSeverity.NONE:
                        ingredient.sugar_severity = self.sugar_detector.get_severity(ingredient.name, False)
            
            # Double check sugar count
            if ingredient.is_sugar:
                sugar_count += 1
                
            final_ingredients.append(ingredient)
            
        classified_ingredients = final_ingredients

        # 4. Filter Allergens
        user_restrictions = []
        if request.user_preferences:
            user_restrictions = request.user_preferences.allergies + request.user_preferences.dietary_restrictions
        
        banned = self.allergen_filter.find_violations(classified_ingredients, user_restrictions)
        
        # 5. Calculate Score
        score = self.scorer.calculate_score(classified_ingredients)
        
        response = AnalysisResponse(
            ingredients=classified_ingredients,
            health_score=score,
            sugar_count=sugar_count,
            banned_ingredients=banned
        )
        
        # 6. Save to History
        self.session_store.add_scan(response)
        
        return response

    def parse_ingredient_text(self, text: str) -> List[str]:
        """
        Parse raw ingredient text into individual ingredient names.
        This method uses the IngredientParser to handle various formatting.
        
        Args:
            text: Raw ingredient text (comma-separated, semicolon-separated, etc.)
            
        Returns:
            List of individual ingredient names
        """
        return self.parser.parse(text)

    def analyze_from_text(self, text: str, user_preferences: Optional[UserPreferences] = None) -> AnalysisResponse:
        """
        Analyze ingredients from raw text input.
        This method combines text parsing with ingredient analysis.
        
        Args:
            text: Raw ingredient text to parse and analyze
            user_preferences: Optional user dietary preferences
            
        Returns:
            Complete analysis response
        """
        # Parse the text into individual ingredients
        ingredient_names = self.parse_ingredient_text(text)
        
        # Create a request object and analyze
        request = AnalysisRequest(
            ingredients=ingredient_names,
            user_preferences=user_preferences
        )
        
        return self.analyze(request)

    def get_history(self):
        return self.session_store.get_history()
