from enum import Enum
from typing import List, Optional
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

class AnalysisRequest(BaseModel):
    image_base64: Optional[str] = None
    text: Optional[str] = None
    user_restrictions: List[str] = Field(default_factory=list)

class AnalysisResponse(BaseModel):
    ingredients: List[Ingredient]
    health_score: AnalysisScore
    sugar_count: int
    banned_ingredients: List[str] # Ingredients matching user restrictions
