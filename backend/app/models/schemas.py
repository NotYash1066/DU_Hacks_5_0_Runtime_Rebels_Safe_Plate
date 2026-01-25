from enum import Enum
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, Field

class Category(str, Enum):
    RED = "red"
    YELLOW = "yellow"
    GREEN = "green"
    UNKNOWN = "unknown"

class SugarSeverity(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    NONE = "none"

# Database schema model for ingredient entries
class IngredientEntry(BaseModel):
    name: str
    aliases: List[str]
    category: str  # 'red' | 'yellow' | 'green'
    e_number: Optional[str]
    purpose: str
    health_impact: str
    explanation: str
    is_sugar: bool = False
    sugar_severity: Optional[str] = None

# Analysis result model for individual ingredients
class IngredientAnalysis(BaseModel):
    name: str
    category: str  # 'red' | 'yellow' | 'green'
    explanation: str
    purpose: str
    health_impact: str
    confidence: float
    source: str  # 'database' | 'gemini'

# Sugar analysis results
class SugarAnalysis(BaseModel):
    sugar_sources: List[str]
    sugar_count: int
    severity: str  # 'low' | 'moderate' | 'high'
    warning_message: Optional[str] = None

# Allergen analysis results
class AllergenAnalysis(BaseModel):
    violations: List[str]
    warnings: List[str]
    is_compatible: bool

# Health score with explanation
class HealthScore(BaseModel):
    score: int = Field(..., ge=0, le=100)
    explanation: str

# User preferences for dietary restrictions
class UserPreferences(BaseModel):
    allergies: List[str] = Field(default_factory=list)
    dietary_restrictions: List[str] = Field(default_factory=list)

# Complete product analysis result
class ProductAnalysis(BaseModel):
    id: str
    timestamp: datetime
    ingredients: List[IngredientAnalysis]
    sugar_analysis: SugarAnalysis
    allergen_analysis: AllergenAnalysis
    health_score: HealthScore
    source: str  # 'ocr' | 'manual'

# API request models
class AnalysisRequest(BaseModel):
    ingredients: Optional[List[str]] = None
    image_base64: Optional[str] = None
    text: Optional[str] = None
    user_preferences: Optional[UserPreferences] = None
    user_restrictions: List[str] = Field(default_factory=list)

class OCRRequest(BaseModel):
    image_base64: str

class OCRResponse(BaseModel):
    extracted_text: str
    confidence: float
    ingredients: List[str]

# Legacy models for backward compatibility
class Ingredient(BaseModel):
    name: str
    confidence: float
    category: Category
    is_sugar: bool = False
    sugar_severity: SugarSeverity = SugarSeverity.NONE
    description: str = ""
    explanation: Optional[str] = None # For AI fallback

class AnalysisScore(BaseModel):
    score: int = Field(..., ge=0, le=100)
    explanation: str

class AnalysisResponse(BaseModel):
    ingredients: List[Ingredient]
    health_score: AnalysisScore
    sugar_count: int
    banned_ingredients: List[str] # Ingredients matching user restrictions
