
import json
import google.generativeai as genai
from app.core.config import GEMINI_API_KEY
from app.models.schemas import Ingredient, Category, SugarSeverity

class AIService:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(AIService, cls).__new__(cls)
            cls._instance._initialize()
        return cls._instance

    def _initialize(self):
        if not GEMINI_API_KEY:
            print("Warning: GEMINI_API_KEY not set. AI fallback will not work.")
            self.model = None
            return

        genai.configure(api_key=GEMINI_API_KEY)
        self.model = genai.GenerativeModel('gemini-pro')

    def analyze_ingredient(self, ingredient_name: str) -> dict:
        """
        Analyzes an ingredient using Gemini AI to determine its properties.
        """
        if not self.model:
            return None

        prompt = f"""
        Analyze the food ingredient "{ingredient_name}" and provide a JSON response with the following fields:
        - category: One of "green" (healthy/unprocessed), "yellow" (moderate/processed), "red" (unhealthy/high-sugar/additives), "unknown"
        - is_sugar: boolean (true if it represents added sugar or sweetener)
        - sugar_severity: One of "none", "low", "medium", "high"
        - description: A short, health-focused description (max 1 sentence).

        Return ONLY the JSON.
        """

        try:
            response = self.model.generate_content(prompt)
            # Cleanup markdown code blocks if present
            text = response.text.replace("```json", "").replace("```", "").strip()
            return json.loads(text)
        except Exception as e:
            print(f"Error calling AI service for {ingredient_name}: {e}")
            return None
