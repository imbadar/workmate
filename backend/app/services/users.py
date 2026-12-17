def clean_skills(skills: list[str]) -> list[str]:
    """Trim skills and drop repeats, ignoring letter case ("React" and "react" are one skill)."""
    unique: dict[str, str] = {}
    for skill in skills:
        if skill.strip():
            unique.setdefault(skill.strip().lower(), skill.strip())
    return list(unique.values())
