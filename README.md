# AI Prompt Library

**Build, refine, and ship stronger prompts without sending your inputs anywhere.**

A curated, versioned prompt library for common AI workflows. The repository includes:

- A structured prompt catalog in JSON.
- A Python package for loading, searching, rendering, and validating prompts.
- A CLI for discovery and templating, and a portable browser workbench.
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

## Prompt Studio

Run `ai-prompts studio` and open `prompt-studio.html` in your browser. The workbench is one self-contained file: search and filter the catalog, fill inputs, see the prompt update, and copy or download it. Turn on **Add a second pass** to ask the model that eventually receives the prompt to draft, critique, and refine before delivering. The Studio itself does not run a model.

Inputs stay in the current tab, including when you switch templates. Refreshing clears them. This is not encrypted storage: copied and downloaded text behaves like any other local file, and anyone who gets an exported Studio can inspect the catalog embedded in it. The command will not overwrite any existing file.

```bash
ai-prompts --library ./my-catalog.json studio --output ./my-studio.html
ai-prompts render summarize_meeting --var audience="executives" --var-file transcript=./meeting.txt
ai-prompts validate
```

Use `--var-file` to keep long or sensitive input out of shell argument history. The bundled catalog moved inside the Python package in 0.2.0 so installed wheels work outside the source checkout.

## Prompt format

Prompts live in [`ai_prompt_library/catalog.json`](ai_prompt_library/catalog.json). Each prompt includes:

- `id`: stable snake_case identifier
- `title`: human-readable name
- `category`: workflow area
- `description`: short summary
- `tags`: searchable keywords
- `variables`: template inputs with descriptions and examples
- `template`: prompt text using plain `{variable}` placeholders; escape literal braces as `{{` and `}}`
- `best_practices`: usage guidance

## Project structure

```
ai_prompt_library/   Python package (loader, search, render, validate, CLI)
ai_prompt_library/catalog.json Prompt catalog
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
python -m build
```

Optional Chromium smoke test (requires Node and Playwright in your test environment):

```bash
ai-prompts studio --output ./prompt-studio.html
node scripts/studio-browser-smoke.cjs ./prompt-studio.html
```

See [`CONTRIBUTING.md`](CONTRIBUTING.md) for contribution standards.
