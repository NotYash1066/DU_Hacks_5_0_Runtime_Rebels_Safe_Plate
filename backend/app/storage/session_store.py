from __future__ import annotations

import os
import sys
from typing import List

from app.db.models import Profile, Scan
from app.db.session import SessionLocal, initialize_database
from app.models.schemas import AnalysisResponse, UserPreferences


def _model_dump(model):
    if hasattr(model, "model_dump"):
        return model.model_dump(mode="json")
    return model.dict()


class SessionStore:
    def __init__(self, profile_slug: str = "local-default"):
        self.profile_slug = profile_slug
        self.testing = bool(os.getenv("PYTEST_CURRENT_TEST")) or os.getenv("SAFE_PLATE_TESTING") == "1" or "pytest" in sys.modules
        self._memory_history: List[AnalysisResponse] = []
        initialize_database()

    def _get_profile(self, session) -> Profile:
        profile = session.query(Profile).filter(Profile.slug == self.profile_slug).one()
        return profile

    def add_scan(self, scan_result: AnalysisResponse, raw_input: str | None = None):
        if self.testing:
            self._memory_history.insert(0, scan_result)
            self._memory_history = self._memory_history[:10]
            return

        with SessionLocal() as session:
            profile = self._get_profile(session)
            payload = _model_dump(scan_result)
            record = Scan(
                id=scan_result.id,
                profile_id=profile.id,
                input_mode=scan_result.input_mode,
                analysis_source=scan_result.analysis_source,
                health_score=scan_result.health_score.score,
                raw_payload=payload,
                warnings=list(scan_result.warnings),
                raw_input=raw_input,
            )
            session.merge(record)
            session.commit()

    def get_history(self) -> List[AnalysisResponse]:
        if self.testing:
            return list(self._memory_history)

        with SessionLocal() as session:
            profile = self._get_profile(session)
            rows = (
                session.query(Scan)
                .filter(Scan.profile_id == profile.id)
                .order_by(Scan.created_at.desc())
                .limit(10)
                .all()
            )
            return [AnalysisResponse(**row.raw_payload) for row in rows]

    def get_preferences(self) -> UserPreferences:
        with SessionLocal() as session:
            profile = self._get_profile(session)
            preference = profile.preference
            return UserPreferences(
                allergies=list(preference.allergies or []),
                dietary_restrictions=list(preference.dietary_restrictions or []),
            )

    def update_preferences(self, preferences: UserPreferences) -> UserPreferences:
        with SessionLocal() as session:
            profile = self._get_profile(session)
            preference = profile.preference
            preference.allergies = list(preferences.allergies)
            preference.dietary_restrictions = list(preferences.dietary_restrictions)
            session.add(preference)
            session.commit()
            session.refresh(preference)
            return UserPreferences(
                allergies=list(preference.allergies or []),
                dietary_restrictions=list(preference.dietary_restrictions or []),
            )
