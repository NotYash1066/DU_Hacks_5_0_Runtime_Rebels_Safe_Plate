import json
from pathlib import Path

from app.models.schemas import SugarSeverity


class SugarDetector:
    def __init__(self, aliases_path: str = "app/data/sugar_aliases.json"):
        self.aliases_path = Path(aliases_path)
        self.aliases = self._load_aliases()
        self.sugar_keywords = sorted(
            {
                keyword
                for severity_keywords in self.aliases.values()
                for keyword in severity_keywords
            }
        )

    def _load_aliases(self):
        with self.aliases_path.open("r", encoding="utf-8") as handle:
            return json.load(handle)

    def is_sugar(self, ingredient_name: str) -> bool:
        normalized = ingredient_name.lower()
        return any(keyword in normalized for keyword in self.sugar_keywords)

    def get_severity(self, ingredient_name: str, is_known_sugar: bool) -> SugarSeverity:
        normalized = ingredient_name.lower()

        if not is_known_sugar and not self.is_sugar(normalized):
            return SugarSeverity.NONE

        if any(keyword in normalized for keyword in self.aliases.get("high", [])):
            return SugarSeverity.HIGH

        if any(keyword in normalized for keyword in self.aliases.get("medium", [])):
            return SugarSeverity.MEDIUM

        if any(keyword in normalized for keyword in self.aliases.get("low", [])):
            return SugarSeverity.LOW

        return SugarSeverity.HIGH
