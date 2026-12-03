"""Create a self-contained, offline prompt workbench."""

from dataclasses import asdict
from importlib.resources import files
import json
import os
from pathlib import Path
import tempfile

from .library import PromptLibrary


def studio_html(library: PromptLibrary) -> str:
    errors = library.validate()
    if errors:
        raise ValueError("Cannot export an invalid catalog:\n" + "\n".join(errors))
    assets = files("ai_prompt_library").joinpath("studio")
    catalog = [{**asdict(prompt), "parts": prompt.parts()} for prompt in library.all()]
    # An HTML script data block must not contain any literal closing tag.
    payload = json.dumps(catalog, ensure_ascii=True).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    markers = {
        "<!-- STUDIO_CSS -->": assets.joinpath("style.css").read_text(encoding="utf-8"),
        "<!-- STUDIO_JS -->": assets.joinpath("app.js").read_text(encoding="utf-8"),
        "<!-- STUDIO_DATA -->": payload,
    }
    document = assets.joinpath("index.html").read_text(encoding="utf-8")
    for marker, value in markers.items():
        document = document.replace(marker, value, 1)
    return document


def export_studio(library: PromptLibrary, destination: Path) -> None:
    """Write only a new export. A typo must never replace the user's files."""
    content = studio_html(library)
    descriptor, name = tempfile.mkstemp(prefix=".prompt-studio-", suffix=".tmp", dir=destination.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as output:
            output.write(content)
        os.link(name, destination)  # Publish the complete file without overwriting an existing one.
    finally:
        os.unlink(name)
