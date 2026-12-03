"""Workspace skills loaded from ``resources/skills/**/SKILL.md``.

A skill is a small markdown instruction file with a YAML-like frontmatter. The
loader deliberately uses a minimal parser so skills stay dependency-free and
can be injected into system prompts without any network access.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Iterable

_SKILLS_ROOT = Path(__file__).resolve().parents[3] / "resources" / "skills"


@dataclass(frozen=True)
class Skill:
    name: str
    description: str
    body: str
    path: Path


def _parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text.strip()
    for index in range(1, len(lines)):
        if lines[index].strip() != "---":
            continue
        metadata: dict[str, str] = {}
        for line in lines[1:index]:
            if ":" not in line:
                continue
            key, value = line.split(":", maxsplit=1)
            metadata[key.strip()] = value.strip().strip("\"'")
        return metadata, "\n".join(lines[index + 1 :]).strip()
    return {}, text.strip()


@lru_cache(maxsize=8)
def load_skills(root: Path | None = None) -> dict[str, Skill]:
    """Load and cache every skill, keyed by its declared name."""

    base = root or _SKILLS_ROOT
    skills: dict[str, Skill] = {}
    if not base.is_dir():
        return skills
    for path in sorted(base.rglob("SKILL.md")):
        metadata, body = _parse_frontmatter(path.read_text(encoding="utf-8"))
        name = metadata.get("name") or path.parent.name
        skills[name] = Skill(
            name=name,
            description=metadata.get("description", ""),
            body=body,
            path=path,
        )
    return skills


def skills_for(names: Iterable[str] | None = None) -> list[Skill]:
    """Resolve skill names in order; unknown names are ignored safely."""

    skills = load_skills()
    if names is None:
        return [skills[name] for name in sorted(skills)]
    if isinstance(names, str):
        names = [names]
    lookup = {name.casefold(): skill for name, skill in skills.items()}
    selected: list[Skill] = []
    for name in names:
        skill = lookup.get(name.strip().casefold())
        if skill is not None and skill not in selected:
            selected.append(skill)
    return selected


def render_skills(names: Iterable[str] | None = None) -> str:
    """Render selected skills as a markdown section for a system prompt."""

    selected = skills_for(names)
    if not selected:
        return ""
    sections = [
        "## Compétences disponibles\n\n"
        "Applique-les uniquement lorsque la demande correspond à leur objectif."
    ]
    for skill in selected:
        block = f"### {skill.name}"
        if skill.description:
            block += f"\n{skill.description}"
        if skill.body:
            block += f"\n\n{skill.body}"
        sections.append(block)
    return "\n\n".join(sections)


__all__ = ["Skill", "load_skills", "render_skills", "skills_for"]
