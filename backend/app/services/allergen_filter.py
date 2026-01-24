from typing import List, Set
from app.models.schemas import Ingredient

class AllergenFilter:
    def __init__(self):
        # Map restrictions to associated keywords/ingredients
        self.restriction_map = {
            "vegan": ["milk", "egg", "honey", "beef", "chicken", "pork", "fish", "gelatin", "whey", "casein", "lactose"],
            "vegetarian": ["beef", "chicken", "pork", "fish", "gelatin"],
            "gluten-free": ["wheat", "barley", "rye", "malt", "flour", "pasta", "bread"],
            "peanut-free": ["peanut", "nut"],
            "dairy-free": ["milk", "cheese", "yogurt", "butter", "cream", "whey", "casein", "lactose"],
            "soy-free": ["soy", "tofu", "tempeh", "edamame"],
             "sugar-free": ["sugar", "syrup", "corn syrup", "fructose", "glucose", "sucrose", "dextrose", "honey", "agave", "nectar", "cane juice", "maltose", "molasses", "caramel", "fruit juice concentrate"]
        }

    def find_violations(self, ingredients: List[Ingredient], user_restrictions: List[str]) -> List[str]:
        """
        Identifies ingredients that violate the user's dietary restrictions.
        
        Args:
            ingredients: List of classified ingredients.
            user_restrictions: List of restriction strings (e.g., ["vegan", "gluten-free"]).
            
        Returns:
            List of ingredient names that violate the restrictions.
        """
        violations = set()
        
        for restriction in user_restrictions:
            restriction_key = restriction.lower().strip()
            forbidden_keywords = self.restriction_map.get(restriction_key, [])
            
            for ingredient in ingredients:
                ing_name = ingredient.name.lower()
                for keyword in forbidden_keywords:
                    # Simple substring match for now. 
                    # "peanut" in "peanut butter" -> True
                    # "milk" in "coconut milk" -> False positive possible, but strictly safer for now.
                    # Improvement: Exact word checking or robust exclusion list.
                    if keyword in ing_name:
                         # Exception for coconut milk if vegan? No, coconut milk is vegan. 
                         # But "milk" keyword catches it. 
                         # Hardcoding common false positive exceptions for demo:
                         if keyword == "milk" and "coconut" in ing_name:
                             continue
                         if keyword == "butter" and "peanut" in ing_name:
                             continue
                         
                         violations.add(ingredient.name)
                         break
                         
        return list(violations)
