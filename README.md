# AI Prompt Library

A curated, versioned prompt library for common AI workflows. The repository includes:

- A structured prompt catalog in JSON.
- A Python package for loading, searching, rendering, and validating prompts.
- A small CLI for discovery and templating.
- Tests and contributor documentation to keep prompts high quality.

## Install

```bash
git clone https://github.com/VpkDevs/prompt-library.git
cd prompt-library
pip install .          # installs the `ai-prompts` command (Python 3.10+)
```

## Quick start

```bash
ai-prompts list                      # after install
python -m ai_prompt_library list
python -m ai_prompt_library show summarize_meeting
python -m ai_prompt_library render summarize_meeting --var audience="executives" --var transcript="..."
```

## Prompt format

Prompts live in [`prompts/library.json`](prompts/library.json). Each prompt includes:

- `id`: stable snake_case identifier
- `title`: human-readable name
- `category`: workflow area
- `description`: short summary
- `tags`: searchable keywords
- `variables`: template inputs with descriptions and examples
- `template`: prompt text using `{variable}` placeholders
- `best_practices`: usage guidance

## Project structure

```
ai_prompt_library/   Python package (loader, search, render, validate, CLI)
prompts/library.json Prompt catalog
scripts/             Validation helpers
tests/               pytest suite
docs/                Extra documentation
```

## Roadmap

- More prompt categories and per-prompt versioning
- Export to other formats (Markdown, CSV)
- Publish to PyPI

## License

MIT, see [`LICENSE`](LICENSE).

## Development

```bash
python -m pytest
python scripts/validate_prompts.py
```

See [`CONTRIBUTING.md`](CONTRIBUTING.md) for contribution standards.
