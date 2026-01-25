import json
from typing import Dict, Any, Tuple
from app.models.schemas import Category, Ingredient, SugarSeverity

class Classifier:
    def __init__(self, db_path: str = "app/data/ingredient_database.json"):
        self.db_path = db_path
        self._load_db()

    def _load_db(self):
        try:
            with open(self.db_path, 'r') as f:
                self.db: Dict[str, Any] = json.load(f)
        except FileNotFoundError:
            self.db = {}
            print(f"Warning: Ingredient database not found at {self.db_path}")

    def classify(self, ingredient_name: str) -> Ingredient:
        """
        Classifies an ingredient based on the database.
        
        Args:
            ingredient_name: The normalized name of the ingredient.
            
        Returns:
            Ingredient object with classification details.
        """
        normalized_name = ingredient_name.lower().strip()
        
        data = self.db.get(normalized_name)
        
        if data:
            return Ingredient(
                name=normalized_name,
                confidence=1.0,
                category=Category(data.get("category", "unknown")),
                is_sugar=data.get("is_sugar", False),
                sugar_severity=SugarSeverity(data.get("sugar_severity", "none")),
                description=data.get("description", "")
            )
        else:
            # Fallback for unknown ingredients
            # Use AI to analyze
            print(f"Ingredient '{normalized_name}' not in DB. Calling AI...")
            from app.services.ai_service import AIService
            ai_service = AIService()
            ai_data = ai_service.analyze_ingredient(normalized_name)
            
            if ai_data:
                return Ingredient(
                    name=ai_data.get("corrected_name", normalized_name),
                    confidence=0.8, # AI is usually reliable but less than DB
                    category=Category(ai_data.get("category", "unknown")),
                    is_sugar=ai_data.get("is_sugar", False),
                    sugar_severity=SugarSeverity(ai_data.get("sugar_severity", "none")),
                    description=ai_data.get("description", "Analyzed by AI")
                )
            
            # If AI fails, return original Unknown
            return Ingredient(
                name=normalized_name,
                confidence=0.0,
                category=Category.UNKNOWN,
                is_sugar=False,
                sugar_severity=SugarSeverity.NONE,
                description="Unknown ingredient - check manually."
            )
    def classify_batch(self, ingredient_names: list[str]) -> list[Ingredient]:
        """
        Classifies a batch of ingredients.
        
        Args:
            ingredient_names: List of ingredient names to classify.
            
        Returns:
            List of Ingredient objects with classification details.
        """
        results = []
        unknown_ingredients = []
        
        # 1. Check local DB for all ingredients
        for name in ingredient_names:
            normalized_name = name.lower().strip()
            data = self.db.get(normalized_name)
            
            if data:
                results.append(Ingredient(
                    name=normalized_name,
                    confidence=1.0,
                    category=Category(data.get("category", "unknown")),
                    is_sugar=data.get("is_sugar", False),
                    sugar_severity=SugarSeverity(data.get("sugar_severity", "none")),
                    description=data.get("description", "")
                ))
            else:
                # Store placeholder for now, track index or just append later
                # Easier to collect unknowns, classify them, then merge
                unknown_ingredients.append(normalized_name)
                
        # 2. Batch analyze unknown ingredients using AI
        ai_results = {}
        if unknown_ingredients:
            print(f"Batch classifying {len(unknown_ingredients)} unknown ingredients using AI...")
            from app.services.ai_service import AIService
            ai_service = AIService()
            ai_data_map = ai_service.analyze_ingredients_batch(unknown_ingredients)
            ai_results = ai_data_map
            
        # 3. Construct final list
        final_results = []
        for name in ingredient_names:
            normalized_name = name.lower().strip()
            
            # Check if we already found it in DB approach (re-doing logic slightly for order preservation)
            data = self.db.get(normalized_name)
            if data:
                final_results.append(Ingredient(
                    name=normalized_name,
                    confidence=1.0,
                    category=Category(data.get("category", "unknown")),
                    is_sugar=data.get("is_sugar", False),
                    sugar_severity=SugarSeverity(data.get("sugar_severity", "none")),
                    description=data.get("description", "")
                ))
            else:
                # Use AI result
                ai_data = ai_results.get(normalized_name)
                if ai_data:
                    final_results.append(Ingredient(
                        name=ai_data.get("corrected_name", normalized_name),
                        confidence=0.8,
                        category=Category(ai_data.get("category", "unknown")),
                        is_sugar=ai_data.get("is_sugar", False),
                        sugar_severity=SugarSeverity(ai_data.get("sugar_severity", "none")),
                        description=ai_data.get("description", "Analyzed by AI")
                    ))
                else:
                    # Fallback if AI failed for this specific one
                    final_results.append(Ingredient(
                        name=normalized_name,
                        confidence=0.0,
                        category=Category.UNKNOWN,
                        is_sugar=False,
                        sugar_severity=SugarSeverity.NONE,
                        description="Unknown ingredient - check manually."
                    ))
                    
        return final_results
