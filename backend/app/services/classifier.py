import json
from typing import Any, Dict, List

from app.models.schemas import Category, Ingredient, SugarSeverity
from app.services.ai_service import AIService


class Classifier:
    def __init__(self, db_path: str = "app/data/ingredient_database.json"):
        self.db_path = db_path
        self.ai_service = AIService()
        self._load_db()

    def _load_db(self):
        try:
            with open(self.db_path, "r", encoding="utf-8") as handle:
                raw_db: Dict[str, Any] = json.load(handle)
        except FileNotFoundError:
            raw_db = {}

        self.db = {}
        self.alias_lookup = {}

        for canonical_name, data in raw_db.items():
            normalized_name = canonical_name.lower().strip()
            self.db[normalized_name] = data
            self.alias_lookup[normalized_name] = normalized_name
            for alias in data.get("aliases", []):
                self.alias_lookup[alias.lower().strip()] = normalized_name

    def _build_ingredient(self, name: str, data: Dict[str, Any], confidence: float, source: str) -> Ingredient:
        return Ingredient(
            name=name,
            confidence=confidence,
            category=Category(data.get("category", "unknown")),
            description=data.get("description") or data.get("explanation", ""),
            is_sugar=data.get("is_sugar", False),
            sugar_severity=SugarSeverity(data.get("sugar_severity", "none")),
            source=source,
        )

    def _lookup_db_data(self, ingredient_name: str):
        normalized_name = ingredient_name.lower().strip()
        canonical_name = self.alias_lookup.get(normalized_name, normalized_name)
        return canonical_name, self.db.get(canonical_name)

    def classify(self, ingredient_name: str) -> Ingredient:
        canonical_name, data = self._lookup_db_data(ingredient_name)
        if data:
            return self._build_ingredient(canonical_name, data, 1.0, "database")

        ai_data = self.ai_service.analyze_ingredient(ingredient_name.lower().strip())
        corrected_name = ai_data.get("corrected_name", ingredient_name.lower().strip())
        corrected_canonical_name, corrected_db_data = self._lookup_db_data(corrected_name)
        if corrected_db_data:
            return self._build_ingredient(corrected_canonical_name, corrected_db_data, 0.95, "database")

        return Ingredient(
            name=corrected_name,
            confidence=0.8 if ai_data.get("source") == "gemini" else 0.45,
            category=Category(ai_data.get("category", "unknown")),
            description=ai_data.get("description", "Unknown ingredient - check manually."),
            is_sugar=ai_data.get("is_sugar", False),
            sugar_severity=SugarSeverity(ai_data.get("sugar_severity", "none")),
            source=ai_data.get("source", "heuristic"),
        )

    def classify_batch(self, ingredient_names: List[str]) -> List[Ingredient]:
        if not ingredient_names:
            return []

        db_hits = {}
        unresolved = []

        for name in ingredient_names:
            canonical_name, data = self._lookup_db_data(name)
            if data:
                db_hits[name.lower().strip()] = self._build_ingredient(canonical_name, data, 1.0, "database")
            else:
                unresolved.append(name.lower().strip())

        ai_results = self.ai_service.analyze_ingredients_batch(unresolved)

        final_results = []
        for raw_name in ingredient_names:
            normalized_name = raw_name.lower().strip()
            db_hit = db_hits.get(normalized_name)
            if db_hit:
                final_results.append(db_hit)
                continue

            ai_data = ai_results.get(normalized_name, {})
            corrected_name = ai_data.get("corrected_name", normalized_name)
            corrected_canonical_name, corrected_db_data = self._lookup_db_data(corrected_name)
            if corrected_db_data:
                final_results.append(self._build_ingredient(corrected_canonical_name, corrected_db_data, 0.95, "database"))
                continue

            final_results.append(
                Ingredient(
                    name=corrected_name,
                    confidence=0.8 if ai_data.get("source") == "gemini" else 0.45,
                    category=Category(ai_data.get("category", "unknown")),
                    description=ai_data.get("description", "Unknown ingredient - check manually."),
                    is_sugar=ai_data.get("is_sugar", False),
                    sugar_severity=SugarSeverity(ai_data.get("sugar_severity", "none")),
                    source=ai_data.get("source", "heuristic"),
                )
            )

        return final_results
