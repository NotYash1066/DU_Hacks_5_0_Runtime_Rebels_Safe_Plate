from typing import List
import re

class IngredientParser:
    def parse(self, text: str) -> List[str]:
        """
        Parses raw text into a list of normalized ingredient names.
        
        Args:
            text: The raw text string containing ingredients.
            
        Returns:
            List of individual ingredient strings.
        """
        if not text:
            return []

        # 1. Normalize delimiters: replace brackets, newlines with commas
        text = text.replace("(", ",").replace(")", ",").replace("[", ",").replace("]", ",")
        text = text.replace("\n", ",")
        
        # 2. Split by comma
        raw_ingredients = text.split(",")
        
        # 3. Clean and strip whitespace
        ingredients = []
        for raw in raw_ingredients:
            cleaned = raw.strip().lower()
            if cleaned and len(cleaned) > 1: # Ignore single characters or empty
                ingredients.append(cleaned)
                
        return ingredients
