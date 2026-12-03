"""Command line interface for the prompt library."""

from __future__ import annotations

import argparse
from dataclasses import asdict
import json
from pathlib import Path
from typing import Sequence

from .library import PromptLibrary
from .studio_export import export_studio


def _parse_assignment(raw: str) -> tuple[str, str]:
    key, delimiter, value = raw.partition("=")
    if not delimiter or not key:
        raise argparse.ArgumentTypeError("Use nonempty key=value syntax")
    return key, value


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Browse and render AI prompts.")
    parser.add_argument("--library", type=Path, help="Path to a custom JSON catalog.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("list", help="List prompt IDs and titles.")
    subparsers.add_parser("validate", help="Check the selected catalog for template errors.")

    search = subparsers.add_parser("search", help="Search prompts.")
    search.add_argument("query")
    show = subparsers.add_parser("show", help="Show one prompt as JSON.")
    show.add_argument("prompt_id")
    render = subparsers.add_parser("render", help="Render a prompt template.")
    render.add_argument("prompt_id")
    render.add_argument("--var", action="append", type=_parse_assignment, default=[], help="Template value as key=value.")
    render.add_argument("--var-file", action="append", type=_parse_assignment, default=[], help="Read a UTF-8 value from key=path.")
    studio = subparsers.add_parser("studio", help="Export an offline browser workbench.")
    studio.add_argument("--output", type=Path, default=Path("prompt-studio.html"), help="New HTML output file.")

    args = parser.parse_args(argv)
    try:
        library = PromptLibrary.load(args.library)
        if args.command in ("list", "search"):
            found = library.all() if args.command == "list" else library.search(args.query)
            for item in found:
                print(f"{item.id}\t{item.title}")
        elif args.command == "show":
            print(json.dumps(asdict(library.get(args.prompt_id)), ensure_ascii=False, indent=2))
        elif args.command == "validate":
            errors = library.validate()
            if errors:
                parser.exit(1, "\n".join(errors) + "\n")
            print("Prompt library is valid.")
        elif args.command == "render":
            values = {}
            for key, raw in args.var + args.var_file:
                if key in values:
                    raise ValueError(f"Duplicate template input: {key}")
                values[key] = raw
            for key, filename in args.var_file:
                values[key] = Path(filename).read_text(encoding="utf-8")
            print(library.get(args.prompt_id).render(**values))
        elif args.command == "studio":
            export_studio(library, args.output)
            print(f"Exported {args.output}. Open it in a browser; no server is needed.")
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
