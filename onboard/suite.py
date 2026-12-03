"""The acceptance suite: 10 scenarios per customer, written with the customer before go-live."""

from __future__ import annotations

import re

import yaml

from .paths import SCENARIOS, SLUGS


def scenarios(slug: str) -> list[dict]:
    return yaml.safe_load((SCENARIOS / f"{slug}.yml").read_text(encoding="utf-8"))


def all_scenarios() -> list[tuple[str, dict]]:
    return [(slug, s) for slug in SLUGS for s in scenarios(slug)]


def tools_from_notes(notes: str) -> list[tuple[str, list[str]]]:
    """Function names and arguments as the notes write them, e.g. book_visit(name, phone). Used by the template setup."""
    seen, out = set(), []
    for name, args in re.findall(r"\b([a-z]+(?:_[a-z]+)+)\(([^)]*)\)", notes):
        if name not in seen:
            seen.add(name)
            out.append((name, [a.strip() for a in args.split(",") if a.strip()]))
    return out
