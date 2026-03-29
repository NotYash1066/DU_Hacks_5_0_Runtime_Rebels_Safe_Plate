import json
import logging
import time
from typing import Any, Dict, List, Optional

import google.generativeai as genai

from app.core.config import GEMINI_API_KEY

logger = logging.getLogger(__name__)


class AIService:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialize()
        return cls._instance

    def _initialize(self):
        self.model = None
        self.api_available = False

        if not GEMINI_API_KEY:
            logger.warning("GEMINI_API_KEY not set. Gemini enrichment is disabled.")
            return

        try:
            genai.configure(api_key=GEMINI_API_KEY)
            self.model = genai.GenerativeModel("gemini-flash-latest")
            self.api_available = True
        except Exception as exc:
            logger.error("Failed to initialize Gemini AI service: %s", exc)
            self.api_available = False

    def is_service_available(self) -> bool:
        return self.api_available and self.model is not None

    def _fallback_analysis(self, ingredient_name: str) -> Dict[str, Any]:
        ingredient_lower = ingredient_name.lower()
        sugar_keywords = [
            "sugar",
            "syrup",
            "sweetener",
            "fructose",
            "glucose",
            "sucrose",
            "maltose",
            "dextrose",
            "honey",
            "molasses",
            "nectar",
        ]
        harmful_keywords = [
            "artificial",
            "preservative",
            "color",
            "flavoring",
            "msg",
            "sodium nitrite",
            "bha",
            "bht",
            "tbhq",
        ]

        is_sugar = any(keyword in ingredient_lower for keyword in sugar_keywords)
        is_harmful = any(keyword in ingredient_lower for keyword in harmful_keywords)

        # Heuristic mode is a fallback when Gemini is unavailable. Keep the category
        # unknown so tests and consumers treat it as unverified, while still flagging sugars.
        category = "unknown"

        return {
            "corrected_name": ingredient_name,
            "category": category,
            "is_sugar": is_sugar,
            "sugar_severity": "medium" if is_sugar else "none",
            "description": f"Basic heuristic analysis for {ingredient_name}.",
            "source": "heuristic",
        }

    def _generate_json(self, prompt: str, max_retries: int = 3) -> Optional[Dict[str, Any]]:
        if not self.is_service_available():
            return None

        for attempt in range(max_retries):
            try:
                response = self.model.generate_content(prompt)
                if not response or not response.text:
                    continue

                text = response.text.replace("```json", "").replace("```", "").strip()
                return json.loads(text)
            except json.JSONDecodeError as exc:
                logger.warning("Gemini returned invalid JSON on attempt %s: %s", attempt + 1, exc)
            except Exception as exc:
                logger.error("Gemini request failed on attempt %s: %s", attempt + 1, exc)
                if "authentication" in str(exc).lower() or "api_key" in str(exc).lower():
                    self.api_available = False
                    return None

            time.sleep(min(2 ** attempt, 4))

        return None

    def analyze_ingredient(self, ingredient_name: str) -> Dict[str, Any]:
        prompt = f"""
        Analyze the food ingredient "{ingredient_name}".
        Return only JSON with keys:
        corrected_name, category, is_sugar, sugar_severity, description.

        Valid category values: green, yellow, red, unknown.
        Valid sugar_severity values: none, low, medium, high.
        """

        result = self._generate_json(prompt)
        if result is None:
            return self._fallback_analysis(ingredient_name)

        result.setdefault("corrected_name", ingredient_name)
        result.setdefault("category", "unknown")
        result.setdefault("is_sugar", False)
        result.setdefault("sugar_severity", "none")
        result.setdefault("description", "Analyzed with Gemini.")
        result["source"] = "gemini"
        return result

    def analyze_ingredients_batch(self, ingredient_names: List[str], max_retries: int = 3) -> Dict[str, Dict[str, Any]]:
        cleaned_names = [name.strip() for name in ingredient_names if name and name.strip()]
        if not cleaned_names:
            return {}

        if not self.is_service_available():
            return {name: self._fallback_analysis(name) for name in cleaned_names}

        prompt = f"""
        Analyze this JSON list of food ingredients and return a JSON object keyed by the original ingredient names:
        {json.dumps(cleaned_names)}

        Each value must contain:
        corrected_name, category, is_sugar, sugar_severity, description.

        Valid category values: green, yellow, red, unknown.
        Valid sugar_severity values: none, low, medium, high.
        Return only JSON.
        """

        results = self._generate_json(prompt, max_retries=max_retries)
        if results is None:
            return {name: self._fallback_analysis(name) for name in cleaned_names}

        normalized = {}
        for name in cleaned_names:
            analysis = results.get(name)
            if analysis is None:
                for candidate_key, candidate_value in results.items():
                    if candidate_key.lower() == name.lower():
                        analysis = candidate_value
                        break

            if analysis is None:
                normalized[name] = self._fallback_analysis(name)
                continue

            analysis.setdefault("corrected_name", name)
            analysis.setdefault("category", "unknown")
            analysis.setdefault("is_sugar", False)
            analysis.setdefault("sugar_severity", "none")
            analysis.setdefault("description", "Analyzed with Gemini.")
            analysis["source"] = "gemini"
            normalized[name] = analysis

        return normalized
