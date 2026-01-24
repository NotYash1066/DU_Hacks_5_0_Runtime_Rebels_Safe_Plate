from app.models.schemas import SugarSeverity

class SugarDetector:
    def __init__(self):
        # Common sugar keywords/suffixes
        self.sugar_keywords = [
            "sugar", "syrup", "nectar", "sweetener", "cane", "juice", 
            "dextrose", "fructose", "glucose", "maltose", "sucrose", 
            "saccharin", "aspartame", "xylitol", "sorbitol", "mannitol",
            "maltodextrin", "corn syrup", "molasses", "honey", "agave",
            "caramel"
        ]

    def is_sugar(self, ingredient_name: str) -> bool:
        """
        Heuristic check if an ingredient name sounds like sugar.
        Useful for unknown ingredients.
        """
        normalized = ingredient_name.lower()
        for keyword in self.sugar_keywords:
            if keyword in normalized:
                return True
        return False

    def get_severity(self, ingredient_name: str, is_known_sugar: bool) -> SugarSeverity:
        """
        Determines severity based on name or known status.
        """
        if not is_known_sugar and not self.is_sugar(ingredient_name):
            return SugarSeverity.NONE
            
        normalized = ingredient_name.lower()
        
        # High severity sugars
        high_risk = ["corn syrup", "fructose", "dextrose", "glucose", "maltose", "sucrose", "sugar"]
        for h in high_risk:
            if h in normalized:
                return SugarSeverity.HIGH
                
        # Medium severity
        medium_risk = ["honey", "agave", "maple", "nectar", "juice"]
        for m in medium_risk:
            if m in normalized:
                return SugarSeverity.MEDIUM
        
        # Low severity (usually artificial or sugar alcohols)
        low_risk = ["aspartame", "xylitol", "sorbitol", "saccharin", "stevia", "monk fruit"]
        for l in low_risk:
            if l in normalized:
                return SugarSeverity.LOW
                
        # Default for generic "sugar" word match
        return SugarSeverity.HIGH
