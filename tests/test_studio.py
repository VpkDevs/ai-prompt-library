"""CLI and workbench regression tests; no network calls."""

from dataclasses import replace
import json
import os
from pathlib import Path
import re
import subprocess
import sys

import pytest

from ai_prompt_library import PromptLibrary
from ai_prompt_library.studio_export import export_studio, studio_html


def cli(*arguments, cwd=None):
    root = Path(__file__).resolve().parents[1]
    return subprocess.run(
        [sys.executable, "-m", "ai_prompt_library", *map(str, arguments)],
        cwd=cwd, env={**os.environ, "PYTHONPATH": str(root)},
        capture_output=True, text=True, check=False,
    )


def test_ships_seven_valid_distinct_prompts():
    library = PromptLibrary.load()
    assert len(library.all()) == 7
    assert library.validate() == []
    assert library.get("prompt_second_pass").render(brief="Build a useful app").count("Build a useful app") == 1


def test_template_grammar_escapes_literals_but_does_not_parse_values():
    prompt = replace(PromptLibrary.load().get("prompt_second_pass"), template="{{braces}}\n{brief}\n{constraints}")
    assert prompt.render(brief="literal {constraints}") == "{braces}\nliteral {constraints}\n"
    with pytest.raises(ValueError, match="Unknown template values"):
        prompt.render(brief="useful content", wrong="value")
    with pytest.raises(ValueError, match="Missing template values"):
        prompt.render(brief=" \n")


@pytest.mark.parametrize("template", ["{brief.value}", "{brief[0]}", "{brief!r}", "{brief:{constraints}}", "{"])
def test_malformed_templates_have_useful_validation(template):
    prompt = replace(PromptLibrary.load().get("prompt_second_pass"), template=template)
    library = PromptLibrary([prompt])
    assert "prompt[0]" in library.validate()[0]
    with pytest.raises(ValueError, match="invalid catalog"):
        studio_html(library)


def test_studio_catalog_data_cannot_close_html_script_element():
    prompt = replace(PromptLibrary.load().get("prompt_second_pass"), title="literal </script><p>catalog text</p>")
    output = studio_html(PromptLibrary([prompt]))
    data = re.search(r'id="catalog-json" type="application/json">(.*?)</script>', output, re.S)
    assert data and "</script><p>catalog text</p>" not in data.group(1)
    assert json.loads(data.group(1))[0]["title"] == prompt.title
    assert "default-src 'none'" in output


def test_cli_creates_self_contained_studio_and_never_overwrites(tmp_path):
    target = tmp_path / "studio.html"
    result = cli("studio", "--output", target, cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    before = target.read_bytes()
    assert b"OFFLINE WORKSPACE" in before and b"function preview()" in before
    assert cli("studio", "--output", target, cwd=tmp_path).returncode == 2
    assert target.read_bytes() == before
    assert list(tmp_path.iterdir()) == [target]


def test_invalid_custom_catalog_returns_error_without_creating_artifact(tmp_path):
    target = tmp_path / "studio.html"
    bad = tmp_path / "catalog.json"
    bad.write_text('{"id":"not_an_array"}', encoding="utf-8")
    result = cli("--library", bad, "studio", "--output", target)
    assert result.returncode == 2 and "JSON array" in result.stderr
    assert not target.exists()


def test_render_from_file_and_safe_cli_errors(tmp_path):
    source = tmp_path / "notes with spaces.txt"
    source.write_text("A = 2\nSecond line: café", encoding="utf-8")
    args = ("render", "summarize_meeting", "--var", "audience=team", "--var-file", f"transcript={source}")
    success = cli(*args)
    assert success.returncode == 0 and source.read_text(encoding="utf-8") in success.stdout
    failure = cli(*args, "--var", "transcript=alternate")
    assert failure.returncode == 2 and "Duplicate template input: transcript" in failure.stderr
    assert "Traceback" not in failure.stderr
