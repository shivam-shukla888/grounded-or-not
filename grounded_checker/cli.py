"""Command-line interface."""
import argparse
import json
from pathlib import Path

from grounded_checker.checker import check_answer


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Check whether answer claims are grounded in a reference document."
    )
    parser.add_argument("--reference", required=True, help="Path to the reference text file")
    parser.add_argument("--answer", required=True, help="Path to the AI answer text file")
    parser.add_argument(
        "--required-fact", action="append", default=[],
        help="A fact that should appear in the answer; can be repeated."
    )
    args = parser.parse_args()

    reference = Path(args.reference).read_text(encoding="utf-8")
    answer = Path(args.answer).read_text(encoding="utf-8")
    print(json.dumps(check_answer(reference, answer, args.required_fact), indent=2))


if __name__ == "__main__":
    main()
