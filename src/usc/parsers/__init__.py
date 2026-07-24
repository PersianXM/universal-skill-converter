"""Parser package."""

from usc.discovery import detect_skill
from usc.models.usir import SkillPlatform, SkillUSIR
from usc.parsers.base import parse_skill


def load_skill(path: str, platform: SkillPlatform | str | None = None) -> SkillUSIR:
    """Detect (unless overridden) and parse a skill into USIR."""
    if isinstance(platform, str):
        platform = SkillPlatform(platform.lower())
    if platform is None or platform == SkillPlatform.UNKNOWN:
        detection = detect_skill(path)
        platform = detection.platform
        root = detection.skill_root
    else:
        from pathlib import Path

        root = Path(path)
        detection = detect_skill(path)
        if detection.platform == platform and detection.skill_root:
            root = detection.skill_root
    return parse_skill(root, platform)


__all__ = ["load_skill", "parse_skill"]
