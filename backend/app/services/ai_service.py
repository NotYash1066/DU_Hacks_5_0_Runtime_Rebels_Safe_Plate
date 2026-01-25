
import json
import time
import logging
from typing import Optional, Dict, Any, List
import google.generativeai as genai
from app.core.config import GEMINI_API_KEY
from app.models.schemas import Ingredient, Category, SugarSeverity

logger = logging.getLogger(__name__)

class AIService:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(AIService, cls).__new__(cls)
            cls._instance._initialize()
        return cls._instance

    def _initialize(self):
        """Initialize the Gemini AI service with proper error handling."""
        self.model = None
        self.api_available = False
        
        if not GEMINI_API_KEY:
            logger.warning("GEMINI_API_KEY not set. AI fallback will not work.")
            return

        try:
            genai.configure(api_key=GEMINI_API_KEY)
            self.model = genai.GenerativeModel('gemini-flash-latest')
            self.api_available = True
            logger.info("Gemini AI service initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Gemini AI service: {str(e)}")
            self.model = None
            self.api_available = False

    def analyze_ingredient(self, ingredient_name: str, max_retries: int = 3) -> Optional[Dict[str, Any]]:
        """
        Analyzes an ingredient using Gemini AI to determine its properties.
        
        Args:
            ingredient_name: The ingredient to analyze
            max_retries: Maximum number of retry attempts
            
        Returns:
            Dictionary with ingredient analysis or None if failed
        """
        if not self.api_available or not self.model:
            logger.warning("Gemini AI service not available for ingredient analysis")
            return self._get_fallback_analysis(ingredient_name)

        prompt = f"""
        Analyze the food ingredient "{ingredient_name}". This input might contain OCR typos.
        Provide a JSON response with the following fields:
        - corrected_name: The likely intended ingredient name if there are typos (e.g. "c0rn syrup" -> "corn syrup"). If correct, use the original name.
        - category: One of "green" (healthy/unprocessed), "yellow" (moderate/processed), "red" (unhealthy/high-sugar/additives), "unknown"
        - is_sugar: boolean (true if it represents added sugar or sweetener)
        - sugar_severity: One of "none", "low", "medium", "high"
        - description: A short, health-focused description (max 1 sentence).

        Return ONLY the JSON, no additional text or formatting.
        """

        for attempt in range(max_retries):
            try:
                logger.debug(f"Attempting Gemini AI analysis for '{ingredient_name}' (attempt {attempt + 1}/{max_retries})")
                
                response = self.model.generate_content(prompt)
                
                if not response or not response.text:
                    logger.warning(f"Empty response from Gemini AI for '{ingredient_name}'")
                    continue
                
                # Cleanup markdown code blocks and extra formatting
                text = response.text.replace("```json", "").replace("```", "").strip()
                
                # Parse JSON response
                result = json.loads(text)
                
                # Validate required fields
                required_fields = ['category', 'is_sugar', 'sugar_severity', 'description']
                if not all(field in result for field in required_fields):
                    logger.warning(f"Incomplete response from Gemini AI for '{ingredient_name}': missing fields")
                    continue
                
                # Validate field values
                if result['category'] not in ['green', 'yellow', 'red', 'unknown']:
                    logger.warning(f"Invalid category from Gemini AI for '{ingredient_name}': {result['category']}")
                    result['category'] = 'unknown'
                
                if result['sugar_severity'] not in ['none', 'low', 'medium', 'high']:
                    logger.warning(f"Invalid sugar_severity from Gemini AI for '{ingredient_name}': {result['sugar_severity']}")
                    result['sugar_severity'] = 'none'
                
                logger.info(f"Successfully analyzed '{ingredient_name}' with Gemini AI")
                return result
                
            except json.JSONDecodeError as e:
                logger.warning(f"Invalid JSON response from Gemini AI for '{ingredient_name}' (attempt {attempt + 1}): {str(e)}")
                if attempt < max_retries - 1:
                    time.sleep(1)  # Brief delay before retry
                continue
                
            except Exception as e:
                logger.error(f"Gemini AI error for '{ingredient_name}' (attempt {attempt + 1}): {str(e)}")
                
                # Check for specific API errors
                if "quota" in str(e).lower() or "limit" in str(e).lower():
                    logger.error("Gemini API quota/rate limit exceeded")
                    break  # Don't retry on quota errors
                elif "authentication" in str(e).lower() or "api_key" in str(e).lower():
                    logger.error("Gemini API authentication error")
                    self.api_available = False
                    break  # Don't retry on auth errors
                
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)  # Exponential backoff
                continue
        
        logger.warning(f"All Gemini AI attempts failed for '{ingredient_name}', using fallback")
        return self._get_fallback_analysis(ingredient_name)

    def _get_fallback_analysis(self, ingredient_name: str) -> Dict[str, Any]:
        """
        Provides a basic fallback analysis when AI service is unavailable.
        
        Args:
            ingredient_name: The ingredient to analyze
            
        Returns:
            Basic analysis dictionary
        """
        # Simple heuristic-based analysis
        ingredient_lower = ingredient_name.lower()
        
        # Check for common sugar indicators
        sugar_keywords = [
            'sugar', 'syrup', 'sweetener', 'fructose', 'glucose', 'sucrose',
            'maltose', 'dextrose', 'honey', 'molasses', 'nectar'
        ]
        is_sugar = any(keyword in ingredient_lower for keyword in sugar_keywords)
        
        # Check for common harmful additives
        harmful_keywords = [
            'artificial', 'preservative', 'color', 'flavoring', 'msg',
            'sodium nitrite', 'bha', 'bht', 'tbhq'
        ]
        is_harmful = any(keyword in ingredient_lower for keyword in harmful_keywords)
        
        # Determine category based on simple rules
        if is_harmful:
            category = 'red'
        elif is_sugar:
            category = 'yellow'
        elif any(natural in ingredient_lower for natural in ['water', 'salt', 'oil', 'flour', 'milk']):
            category = 'green'
        else:
            category = 'unknown'
        
        return {
            'corrected_name': ingredient_name, # Fallback assumes name is as-is
            'category': category,
            'is_sugar': is_sugar,
            'sugar_severity': 'medium' if is_sugar else 'none',
            'description': f"Basic analysis of {ingredient_name} (AI service unavailable)"
        }

    def analyze_ingredients_batch(self, ingredient_names: List[str], max_retries: int = 3) -> Dict[str, Dict[str, Any]]:
        """
        Analyzes a batch of ingredients using Gemini AI.
        
        Args:
            ingredient_names: List of ingredients to analyze
            max_retries: Maximum number of retry attempts
            
        Returns:
            Dictionary mapping ingredient names to their analysis results
        """
        if not ingredient_names:
            return {}
            
        if not self.api_available or not self.model:
            logger.warning("Gemini AI service not available for batch analysis")
            return {name: self._get_fallback_analysis(name) for name in ingredient_names}

        # Deduplicate and clean names
        unique_names = list(set([name.strip() for name in ingredient_names if name.strip()]))
        if not unique_names:
            return {}

        prompt = f"""
        Analyze the following list of food ingredients and provide a JSON response mapping each ingredient name to its analysis.
        Ingredients may contain OCR typos (e.g. "suqar", "hiqh fruct0se").
        
        Ingredients: {json.dumps(unique_names)}

        For PER INGREDIENT, provide:
        - corrected_name: The likely intended ingredient name if there are typos. If correct, use the original name.
        - category: One of "green" (healthy/unprocessed), "yellow" (moderate/processed), "red" (unhealthy/high-sugar/additives), "unknown"
        - is_sugar: boolean (true if it represents added sugar or sweetener)
        - sugar_severity: One of "none", "low", "medium", "high"
        - description: A short, health-focused description (max 1 sentence).

        Return ONLY a JSON object where keys are the specific ingredient names PROVIDED and values are the analysis objects.
        Example format:
        {{
            "original_typo_name": {{ "corrected_name": "Corrected Name", "category": "green", ... }},
            "ingredient2": {{ "corrected_name": "ingredient2", "category": "red", ... }}
        }}
        """

        for attempt in range(max_retries):
            try:
                logger.debug(f"Attempting Gemini AI batch analysis for {len(unique_names)} ingredients (attempt {attempt + 1}/{max_retries})")
                
                response = self.model.generate_content(prompt)
                
                if not response or not response.text:
                    logger.warning("Empty response from Gemini AI for batch analysis")
                    continue
                
                # Cleanup markdown code blocks
                text = response.text.replace("```json", "").replace("```", "").strip()
                
                # Parse JSON response
                results = json.loads(text)
                
                # Validate and normalize results
                normalized_results = {}
                for name in unique_names:
                    # Try to find the result using exact match or case-insensitive match
                    analysis = results.get(name)
                    if not analysis:
                        # Try case-insensitive search
                        for k, v in results.items():
                            if k.lower() == name.lower():
                                analysis = v
                                break
                    
                    if analysis:
                        # Validate fields
                        if 'corrected_name' not in analysis: analysis['corrected_name'] = name
                        if 'category' not in analysis: analysis['category'] = 'unknown'
                        if 'is_sugar' not in analysis: analysis['is_sugar'] = False
                        if 'sugar_severity' not in analysis: analysis['sugar_severity'] = 'none'
                        if 'description' not in analysis: analysis['description'] = 'Analyzed by AI'
                        
                        normalized_results[name] = analysis
                    else:
                        logger.warning(f"Missing AI result for '{name}' in batch response")
                        normalized_results[name] = self._get_fallback_analysis(name)
                
                logger.info(f"Successfully analyzed batch of {len(unique_names)} ingredients")
                return normalized_results
                
            except json.JSONDecodeError as e:
                logger.warning(f"Invalid JSON response from Gemini AI for batch (attempt {attempt + 1}): {str(e)}")
                if attempt < max_retries - 1:
                    time.sleep(1)
                continue
                
            except Exception as e:
                logger.error(f"Gemini AI error for batch (attempt {attempt + 1}): {str(e)}")
                
                if "quota" in str(e).lower() or "limit" in str(e).lower():
                    logger.error("Gemini API quota/rate limit exceeded in batch")
                    break
                elif "authentication" in str(e).lower():
                    self.api_available = False
                    break
                
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                continue
        
        logger.warning(f"All Gemini AI batch attempts failed, using fallback")
        return {name: self._get_fallback_analysis(name) for name in unique_names}

    def is_service_available(self) -> bool:
        """Check if the AI service is available and working."""
        return self.api_available and self.model is not None
