import argparse
import json
from typing import Any, Dict, List

from .extraction import extract_fields, load_document
from .routing import analyze_claim


def process_file(path: str) -> Dict[str, Any]:
    text = load_document(path)
    extracted = extract_fields(text)
    analysis = analyze_claim(extracted)
    analysis["sourceFile"] = path
    return analysis


def main(argv: List[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Autonomous Insurance Claims Processing Agent",
    )
    parser.add_argument(
        "files",
        nargs="+",
        help="Paths to FNOL documents (PDF/TXT)",
    )
    parser.add_argument(
        "--pretty",
        action="store_true",
        help="Pretty-print JSON output",
    )
    args = parser.parse_args(argv)

    results = [process_file(path) for path in args.files]

    if len(results) == 1:
        obj: Any = results[0]
    else:
        obj = results

    if args.pretty:
        print(json.dumps(obj, indent=2))
    else:
        print(json.dumps(obj))


if __name__ == "__main__":
    main()

