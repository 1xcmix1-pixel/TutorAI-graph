from __future__ import annotations

import argparse
import json
import sys

from .core import DEFAULT_MODEL_NAME, GraphGenerationError, get_graph


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="semantica-graph",
        description="Generate a knowledge graph JSON + HTML visualization from a PDF.",
    )
    parser.add_argument(
        "input_pdf",
        help="Path to the input PDF file.",
    )
    parser.add_argument(
        "output_dir",
        help="Directory where graph JSON and visualization HTML will be saved.",
    )
    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL_NAME,
        help=f"OpenRouter model name (default: {DEFAULT_MODEL_NAME}).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        graph = get_graph(
            model_name=args.model,
            input_pdf_file_location=args.input_pdf,
            output_save_location=args.output_dir,
        )
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(graph, ensure_ascii=False, indent=2))
    print("Graph generation completed successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
