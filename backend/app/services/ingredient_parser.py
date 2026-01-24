from typing import List
import re

class IngredientParser:
    def parse(self, text: str) -> List[str]:
        """
        Parses raw text into a list of normalized ingredient names.
        Handles common formatting variations including:
        - Comma-separated lists
        - Semicolon-separated lists
        - Line break separated lists
        - Mixed delimiters
        - Parentheses and brackets
        - Various whitespace patterns
        
        Args:
            text: The raw text string containing ingredients.
            
        Returns:
            List of individual ingredient strings, normalized and cleaned.
        """
        if not text or not text.strip():
            return []

        # 1. Normalize the text - handle various line endings and whitespace
        text = text.replace('\r\n', '\n').replace('\r', '\n')
        
        # 2. Handle common prefixes that might appear before ingredient lists
        # Remove common prefixes like "Ingredients:", "Contains:", etc.
        # Handle case where prefix might be on its own line
        text = re.sub(r'^\s*(ingredients?|contains?|made with|composition)\s*:?\s*', '', text, flags=re.IGNORECASE | re.MULTILINE)
        
        # 3. Normalize delimiters - convert various separators to commas
        # Handle semicolons as delimiters first
        text = text.replace(";", ",")
        
        # Handle line breaks as delimiters
        text = text.replace("\n", ",")
        
        # Handle multiple spaces that might indicate separation
        text = re.sub(r'\s{2,}', ',', text)
        
        # Handle "and" as a delimiter in some cases
        text = re.sub(r'\s+and\s+', ',', text, flags=re.IGNORECASE)
        
        # 4. Split by comma first, then handle parentheses within each ingredient
        raw_ingredients = text.split(",")
        
        ingredients = []
        for raw in raw_ingredients:
            cleaned = self._clean_ingredient(raw)
            if cleaned:
                ingredients.append(cleaned)
                
        return ingredients
    
    def _clean_ingredient(self, ingredient: str) -> str:
        """
        Clean and normalize a single ingredient string.
        
        Args:
            ingredient: Raw ingredient string
            
        Returns:
            Cleaned ingredient string or empty string if invalid
        """
        if not ingredient:
            return ""
            
        # Strip whitespace
        ingredient = ingredient.strip()
        
        # Remove percentage indicators and measurements but keep the main ingredient
        ingredient = re.sub(r'\s*\(\d+(\.\d+)?%?\)$', '', ingredient)
        ingredient = re.sub(r'\s*\d+(\.\d+)?%?\s*$', '', ingredient)
        
        # Remove asterisks and other common symbols
        ingredient = re.sub(r'[*†‡§¶#]', '', ingredient)
        
        # Handle parentheses - keep descriptive content but remove empty ones
        # Remove empty parentheses
        ingredient = re.sub(r'\s*\(\s*\)', '', ingredient)
        ingredient = re.sub(r'\s*\[\s*\]', '', ingredient)
        
        # For parentheses with content, keep it as part of the ingredient name
        # This preserves things like "sugar (brown)" or "salt (sea salt)"
        
        # Normalize case - convert to lowercase for consistency
        ingredient = ingredient.lower().strip()
        
        # Remove leading/trailing punctuation
        ingredient = ingredient.strip('.,;:-')
        
        # Final cleanup - remove extra whitespace
        ingredient = re.sub(r'\s+', ' ', ingredient).strip()
        
        # Ignore very short ingredients (likely parsing artifacts) or empty strings
        if len(ingredient) <= 1:
            return ""
            
        # Ignore common non-ingredient text that might slip through
        ignore_patterns = [
            r'^(may contain|contains|made in|manufactured|produced)',
            r'^(allergen|warning|note|info)',
            r'^\d+$',  # Pure numbers
            r'^[^\w\s()]+$',  # Only punctuation (but allow parentheses)
        ]
        
        for pattern in ignore_patterns:
            if re.match(pattern, ingredient, re.IGNORECASE):
                return ""
        
        return ingredient
