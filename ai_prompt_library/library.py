"""Prompt catalog loading, search, rendering, and validation."""

from __future__ import annotations

from dataclasses import dataclass
import json
from importlib.resources import files
from pathlib import Path
import re
from string import Formatter
from typing import Iterable

_ID_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")


@dataclass(frozen=True)
class PromptVariable:
    """A variable accepted by a prompt template."""

    name: str
    description: str
    example: str = ""
    required: bool = True


@dataclass(frozen=True)
class Prompt:
    """A single prompt entry in the catalog."""

    id: str
    title: str
    category: str
    description: str
    tags: tuple[str, ...]
    variables: tuple[PromptVariable, ...]
    template: str
    best_practices: tuple[str, ...]

    @property
    def variable_names(self) -> set[str]:
        return {variable.name for variable in self.variables}

    @property
    def template_fields(self) -> set[str]:
        return {field for _, field in self.parts() if field is not None}

    def parts(self) -> tuple[tuple[str, str | None], ...]:
        """Compile literals and plain named variables; never traverse attributes."""
        parts = []
        for literal, field, spec, conversion in Formatter().parse(self.template):
            if field is not None and (not _ID_PATTERN.fullmatch(field) or spec or conversion):
                raise ValueError("Only plain named fields such as {topic} are supported")
            parts.append((literal, field))
        return tuple(parts)

    def render(self, **values: str) -> str:
        """Render the prompt template with supplied values."""
        parts = self.parts()
        fields = {field for _, field in parts if field is not None}
        missing = sorted({
            variable.name for variable in self.variables
            if variable.required and variable.name in fields and not values.get(variable.name, "").strip()
        } | (fields - self.variable_names))
        if missing:
            raise ValueError(f"Missing template values for: {', '.join(missing)}")
        unknown = sorted(values.keys() - fields)
        if unknown:
            raise ValueError(f"Unknown template values: {', '.join(unknown)}")
        return "".join(literal + (values.get(field, "") if field is not None else "") for literal, field in parts)


class PromptLibrary:
    """In-memory prompt catalog with validation and search helpers."""

    def __init__(self, prompts: Iterable[Prompt]):
        self._prompts = tuple(prompts)
        self._by_id = {prompt.id: prompt for prompt in self._prompts}
        if len(self._by_id) != len(self._prompts):
            raise ValueError("Prompt ids must be unique")

    @classmethod
    def load(cls, path: str | Path | None = None) -> "PromptLibrary":
        source = Path(path) if path is not None else files("ai_prompt_library").joinpath("catalog.json")
        with source.open(encoding="utf-8") as prompt_file:
            raw_prompts = json.load(prompt_file)
        if not isinstance(raw_prompts, list):
            raise ValueError("Catalog must be a JSON array")
        parsed_prompts = []
        for index, item in enumerate(raw_prompts):
            try:
                parsed_prompts.append(_parse_prompt(item))
            except (TypeError, ValueError, KeyError) as exc:
                raise ValueError(f"Invalid catalog entry at index {index}: {exc}") from exc
        return cls(parsed_prompts)

    def all(self) -> tuple[Prompt, ...]:
        return self._prompts

    def get(self, prompt_id: str) -> Prompt:
        try:
            return self._by_id[prompt_id]
        except KeyError as exc:
            raise KeyError(f"Unknown prompt id: {prompt_id}") from exc

    def search(self, query: str) -> tuple[Prompt, ...]:
        normalized = query.casefold().strip()
        if not normalized:
            return self.all()
        return tuple(
            prompt
            for prompt in self._prompts
            if normalized in _search_blob(prompt)
        )

    def validate(self) -> list[str]:
        errors: list[str] = []
        seen_ids: set[str] = set()
        for index, prompt in enumerate(self._prompts):
            location = f"prompt[{index}] ({prompt.id})"
            if not _ID_PATTERN.match(prompt.id):
                errors.append(f"{location}: id must be snake_case and start with a letter")
            if prompt.id in seen_ids:
                errors.append(f"{location}: duplicate id")
            seen_ids.add(prompt.id)
            if not prompt.title.strip():
                errors.append(f"{location}: title is required")
            if not prompt.template.strip():
                errors.append(f"{location}: template is required")
            if len(prompt.variable_names) != len(prompt.variables):
                errors.append(f"{location}: duplicate variable name")
            try:
                fields = prompt.template_fields
            except ValueError as exc:
                errors.append(f"{location}: {exc}")
                continue
            undefined_fields = fields - prompt.variable_names
            unused_variables = prompt.variable_names - fields
            if undefined_fields:
                errors.append(f"{location}: template fields are not declared: {sorted(undefined_fields)}")
            if unused_variables:
                errors.append(f"{location}: variables are not used by template: {sorted(unused_variables)}")
        return errors


def _parse_prompt(raw: dict) -> Prompt:
    if not isinstance(raw, dict):
        raise ValueError("expected an object")
    for field in ("id", "title", "category", "description", "template"):
        if not isinstance(raw.get(field), str):
            raise ValueError(f"{field} must be text")
    for field in ("tags", "best_practices"):
        value = raw.get(field, [])
        if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
            raise ValueError(f"{field} must be an array of strings")
    if not isinstance(raw.get("variables", []), list):
        raise ValueError("variables must be an array")
    variables = tuple(PromptVariable(**variable) for variable in raw.get("variables", []))
    for variable in variables:
        if (not isinstance(variable.name, str) or not _ID_PATTERN.fullmatch(variable.name)
            or not isinstance(variable.description, str) or not isinstance(variable.example, str)
            or not isinstance(variable.required, bool)):
            raise ValueError("variable names must be snake_case; descriptions and examples must be text; required must be true or false")
    return Prompt(
        id=raw["id"],
        title=raw["title"],
        category=raw["category"],
        description=raw["description"],
        tags=tuple(raw.get("tags", [])),
        variables=variables,
        template=raw["template"],
        best_practices=tuple(raw.get("best_practices", [])),
    )


def _search_blob(prompt: Prompt) -> str:
    return " ".join(
        [prompt.id, prompt.title, prompt.category, prompt.description, *prompt.tags]
    ).casefold()
