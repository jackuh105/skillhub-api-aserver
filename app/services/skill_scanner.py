import logging
import re
from pathlib import Path

import yaml

from app.models.skill import SkillMetadata

logger = logging.getLogger(__name__)


def _parse_frontmatter(content: str) -> dict | None:
    """Extract YAML frontmatter from a SKILL.md file."""
    match = re.match(r"^---\s*\n(.*?)\n---", content, re.DOTALL)
    if not match:
        return None
    try:
        return yaml.safe_load(match.group(1))
    except yaml.YAMLError as e:
        logger.warning("Failed to parse YAML frontmatter: %s", e)
        return None


def _validate_name(name: str) -> bool:
    """Validate skill name per Agent Skills spec."""
    if not name or len(name) > 64:
        return False
    if name.startswith("-") or name.endswith("-"):
        return False
    if "--" in name:
        return False
    return bool(re.match(r"^[a-z0-9-]+$", name))


def scan_skills(skills_dir: str) -> list[SkillMetadata]:
    """Scan a directory for skill folders and return valid skill metadata."""
    root = Path(skills_dir)
    if not root.exists():
        logger.warning("Skills directory does not exist: %s", skills_dir)
        return []
    if not root.is_dir():
        logger.warning("Skills path is not a directory: %s", skills_dir)
        return []

    skills: list[SkillMetadata] = []

    for entry in sorted(root.iterdir()):
        if not entry.is_dir():
            continue

        skill_md = entry / "SKILL.md"
        folder_name = entry.name

        if not skill_md.exists():
            logger.warning("Skipping '%s': no SKILL.md found", folder_name)
            continue

        try:
            content = skill_md.read_text(encoding="utf-8")
        except OSError as e:
            logger.warning("Skipping '%s': failed to read SKILL.md: %s", folder_name, e)
            continue

        frontmatter = _parse_frontmatter(content)
        if frontmatter is None:
            logger.warning("Skipping '%s': invalid or missing YAML frontmatter", folder_name)
            continue

        if not isinstance(frontmatter, dict):
            logger.warning("Skipping '%s': frontmatter is not a mapping", folder_name)
            continue

        name = frontmatter.get("name")
        description = frontmatter.get("description")

        if not name or not description:
            logger.warning("Skipping '%s': missing required 'name' or 'description'", folder_name)
            continue

        if not _validate_name(str(name)):
            logger.warning("Skipping '%s': invalid skill name '%s'", folder_name, name)
            continue

        skill = SkillMetadata(
            name=name,
            description=description,
            license=frontmatter.get("license"),
            compatibility=frontmatter.get("compatibility"),
            metadata=frontmatter.get("metadata") or {},
            allowed_tools=frontmatter.get("allowed-tools"),
            path=str(entry.resolve()),
        )
        skills.append(skill)

    return skills
