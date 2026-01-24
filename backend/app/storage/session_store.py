from collections import deque
from typing import List
from app.models.schemas import AnalysisResponse

class SessionStore:
    def __init__(self, max_history: int = 10):
        self.history = deque(maxlen=max_history)

    def add_scan(self, scan_result: AnalysisResponse):
        """Adds a scan to the history."""
        self.history.appendleft(scan_result)

    def get_history(self) -> List[AnalysisResponse]:
        """Returns the recent history."""
        return list(self.history)
