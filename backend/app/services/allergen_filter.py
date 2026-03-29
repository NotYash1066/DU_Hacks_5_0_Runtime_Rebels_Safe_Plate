import json
from pathlib import Path
from typing import List

from app.models.schemas import Ingredient


class AllergenFilter:
    def __init__(self, rules_path: str = "app/data/allergen_rules.json"):
        self.rules_path = Path(rules_path)
        self.restriction_map = self._load_rules()

    def _load_rules(self):
        with self.rules_path.open("r", encoding="utf-8") as handle:
            return json.load(handle)

    def find_violations(self, ingredients: List[Ingredient], user_restrictions: List[str]) -> List[str]:
        violations = set()

        for restriction in user_restrictions:
            restriction_key = restriction.lower().strip()
            forbidden_keywords = self.restriction_map.get(restriction_key, [])

            for ingredient in ingredients:
                ing_name = ingredient.name.lower()
                for keyword in forbidden_keywords:
                    if keyword not in ing_name:
                        continue

                    if keyword == "milk" and "coconut milk" in ing_name:
                        continue

                    if keyword == "butter" and "peanut butter" in ing_name:
                        continue

                    violations.add(ingredient.name)
                    break

        return sorted(violations)
