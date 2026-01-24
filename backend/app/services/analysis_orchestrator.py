from app.models.schemas import AnalysisRequest, AnalysisResponse, Ingredient, Category, SugarSeverity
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
        # 1. Extract Text
        text = request.text
        if not text and request.image_base64:
            text = self.ocr_service.extract_text(request.image_base64)
            
        if not text:
            # Return empty response if no text found
            return AnalysisResponse(
                ingredients=[],
                health_score={"score": 0, "explanation": "No ingredients found."},
                sugar_count=0,
                banned_ingredients=[]
            )

        # 2. Parse Ingredients
        ingredient_names = self.parser.parse(text)
        
        # 3. Classify & Enrich Ingredients
        classified_ingredients = []
        sugar_count = 0
        
        for name in ingredient_names:
            ingredient = self.classifier.classify(name)
            
            # Refine unknown ingredients or verify sugar status
            if ingredient.category == Category.UNKNOWN:
                # Basic check if it is a sugar not in DB
                if self.sugar_detector.is_sugar(name):
                     ingredient.is_sugar = True
                     ingredient.sugar_severity = self.sugar_detector.get_severity(name, False)
                     # Start as Yellow if it's a sugar but unknown? Or keep unknown?
                     # Let's keep it UNKNOWN category but mark as sugar for the user to see.
            
            # Double check sugar count
            if ingredient.is_sugar:
                sugar_count += 1
                
            classified_ingredients.append(ingredient)

        # 4. Filter Allergens
        banned = self.allergen_filter.find_violations(classified_ingredients, request.user_restrictions)
        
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

    def get_history(self):
        return self.session_store.get_history()
