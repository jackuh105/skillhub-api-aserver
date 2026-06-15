import logging
from threading import Lock

from app.models.skill import SkillMetadata
from app.services.skill_scanner import scan_skills

logger = logging.getLogger(__name__)


class SkillManager:
    def __init__(self, skills_dir: str) -> None:
        self._skills_dir = skills_dir
        self._skills: list[SkillMetadata] = []
        self._skills_by_name: dict[str, SkillMetadata] = {}
        self._lock = Lock()

    def load(self) -> int:
        """Scan skills directory and update the in-memory cache.
        Returns the number of valid skills found.
        """
        with self._lock:
            skills = scan_skills(self._skills_dir)
            self._skills = skills
            self._skills_by_name = {s.name: s for s in skills}
            logger.info("Loaded %d skills from '%s'", len(skills), self._skills_dir)
            return len(skills)

    def get_all_skills(self) -> list[SkillMetadata]:
        with self._lock:
            return list(self._skills)

    def get_skill_by_name(self, name: str) -> SkillMetadata | None:
        with self._lock:
            return self._skills_by_name.get(name)
