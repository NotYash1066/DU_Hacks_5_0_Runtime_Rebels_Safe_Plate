from datetime import datetime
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


class InputMode(str, Enum):
    TEXT = "text"
    INGREDIENTS = "ingredients"
    IMAGE = "image"


class AnalysisSource(str, Enum):
    MANUAL = "manual"
    MODEL = "model"
    MODEL_GEMINI = "model+gemini"
    OCR = "ocr"
    OCR_GEMINI = "ocr+gemini"


class IngredientEntry(BaseModel):
    name: str
    aliases: List[str] = Field(default_factory=list)
    category: Category = Category.UNKNOWN
    e_number: Optional[str] = None
    purpose: str = ""
    health_impact: str = ""
    explanation: str = ""
    is_sugar: bool = False
    sugar_severity: SugarSeverity = SugarSeverity.NONE


class UserPreferences(BaseModel):
    allergies: List[str] = Field(default_factory=list)
    dietary_restrictions: List[str] = Field(default_factory=list)


class Ingredient(BaseModel):
    name: str
    confidence: float = 0.0
    category: Category = Category.UNKNOWN
    description: str = ""
    is_sugar: bool = False
    sugar_severity: SugarSeverity = SugarSeverity.NONE
    source: str = "database"


class AnalysisScore(BaseModel):
    score: int = Field(..., ge=0, le=100)
    explanation: str


class AnalysisRequest(BaseModel):
    text: Optional[str] = None
    ingredients: Optional[List[str]] = None
    image_base64: Optional[str] = None
    user_preferences: Optional[UserPreferences] = None


class OCRRequest(BaseModel):
    image_base64: str


class OCRResponse(BaseModel):
    extracted_text: str
    confidence: float
    ingredients: List[str] = Field(default_factory=list)
    extraction_source: str = "ocr"
    warnings: List[str] = Field(default_factory=list)


class AnalysisResponse(BaseModel):
    id: str
    timestamp: datetime
    input_mode: InputMode
    analysis_source: str
    ingredients: List[Ingredient] = Field(default_factory=list)
    health_score: AnalysisScore
    sugar_count: int = 0
    banned_ingredients: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


class HealthCheckService(BaseModel):
    available: bool
    detail: str


class HealthCheckResponse(BaseModel):
    message: str
    status: str
    version: str
    services: dict[str, HealthCheckService]
