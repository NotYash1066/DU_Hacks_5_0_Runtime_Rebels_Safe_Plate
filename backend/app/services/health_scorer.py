from typing import List
from app.models.schemas import Ingredient, Category, SugarSeverity, AnalysisScore

class HealthScorer:
    def calculate_score(self, ingredients: List[Ingredient]) -> AnalysisScore:
        """
        Calculates a health score from 0 to 100.
        
        Rules:
        - Start at 100.
        - Red ingredient: -12
        - Yellow ingredient: -4
        - Unknown: -2 (Risk penalty)
        - Sugar severity penalties are integrated into category penalties:
          * High Sugar: Already counted in Red/Yellow category
          * Medium Sugar: Only -2 additional if not already Red/Yellow
          * Low Sugar: No additional penalty
        - Maximum deduction per ingredient: 15 points
        """
        score = 100
        reasons = []
        
        if not ingredients:
            return AnalysisScore(score=0, explanation="No ingredients found to analyze.")

        for ing in ingredients:
            ingredient_deduction = 0
            ingredient_reasons = []
            
            # Category-based penalties
            if ing.category == Category.RED:
                deduction = 12
                ingredient_deduction += deduction
                ingredient_reasons.append(f"-12 for Red ingredient: {ing.name}")
            elif ing.category == Category.YELLOW:
                deduction = 4
                ingredient_deduction += deduction
                ingredient_reasons.append(f"-4 for Yellow ingredient: {ing.name}")
            elif ing.category == Category.UNKNOWN:
                deduction = 2
                ingredient_deduction += deduction
                ingredient_reasons.append(f"-2 for Unknown ingredient: {ing.name}")
                
            # Additional sugar penalty (only for significant cases, and not double-counting)
            # If it's already Red/Yellow, sugar is likely already factored in
            if ing.is_sugar and ing.sugar_severity == SugarSeverity.HIGH:
                # High sugar gets additional penalty only if not already Red
                if ing.category != Category.RED:
                    deduction = 3
                    ingredient_deduction += deduction
                    ingredient_reasons.append(f"-3 for High Sugar: {ing.name}")
            elif ing.is_sugar and ing.sugar_severity == SugarSeverity.MEDIUM:
                # Medium sugar gets small additional penalty only if category is Green or Unknown
                if ing.category == Category.GREEN or ing.category == Category.UNKNOWN:
                    deduction = 2
                    ingredient_deduction += deduction
                    ingredient_reasons.append(f"-2 for Medium Sugar: {ing.name}")
            
            # Cap deduction per ingredient to prevent excessive penalties
            ingredient_deduction = min(ingredient_deduction, 15)
            
            score -= ingredient_deduction
            reasons.extend(ingredient_reasons)

        # Clamp score between 0 and 100
        score = max(0, min(100, score))
        
        # Generate explanation
        if score == 100:
            explanation = "Perfect score! No risky ingredients found."
        elif score >= 80:
            explanation = "Excellent! Mostly healthy ingredients with minimal concerns."
        elif score >= 60:
            explanation = "Good choice! Generally healthy with some moderate concerns."
        elif score >= 40:
            explanation = "Moderate. Contains some unhealthy items but still consumable in moderation."
        elif score >= 20:
            explanation = "Poor. Contains multiple high-risk ingredients. Consume with caution."
        else:
            explanation = "Very poor. Contains many high-risk ingredients. Not recommended for regular consumption."
            
        if reasons:
            explanation += "\nDetails:\n" + "\n".join(reasons)
            
        return AnalysisScore(score=score, explanation=explanation)
