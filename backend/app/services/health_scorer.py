from typing import List
from app.models.schemas import Ingredient, Category, SugarSeverity, AnalysisScore

class HealthScorer:
    def calculate_score(self, ingredients: List[Ingredient]) -> AnalysisScore:
        """
        Calculates a health score from 0 to 100.
        
        Rules:
        - Start at 100.
        - Red ingredient: -15
        - Yellow ingredient: -5
        - Unknown: -2 (Risk penalty)
        - High Sugar Severity: -10 (Additional to category penalty if Red/Yellow)
        - Medium Sugar Severity: -5
        """
        score = 100
        reasons = []
        
        if not ingredients:
            return AnalysisScore(score=0, explanation="No ingredients found to analyze.")

        for ing in ingredients:
            if ing.category == Category.RED:
                deduction = 15
                score -= deduction
                reasons.append(f"-15 for Red ingredient: {ing.name}")
            elif ing.category == Category.YELLOW:
                deduction = 5
                score -= deduction
                reasons.append(f"-5 for Yellow ingredient: {ing.name}")
            elif ing.category == Category.UNKNOWN:
                deduction = 2
                score -= deduction
                reasons.append(f"-2 for Unknown ingredient: {ing.name}")
                
            # Additional sugar penalty
            if ing.sugar_severity == SugarSeverity.HIGH:
                deduction = 10
                score -= deduction
                reasons.append(f"-10 for High Sugar: {ing.name}")
            elif ing.sugar_severity == SugarSeverity.MEDIUM:
                deduction = 5
                score -= deduction
                reasons.append(f"-5 for Medium Sugar: {ing.name}")

        # Clamp score between 0 and 100
        score = max(0, min(100, score))
        
        if score == 100:
            explanation = "Perfect score! No risky ingredients found."
        elif score >= 80:
            explanation = "Good choice! Mostly healthy ingredients."
        elif score >= 50:
             explanation = "Moderate. Consumable but contains some unhealthy items."
        else:
            explanation = "Unhealthy. Contains multiple high-risk ingredients."
            
        if reasons:
            explanation += "\nDetails:\n" + "\n".join(reasons)
            
        return AnalysisScore(score=score, explanation=explanation)
