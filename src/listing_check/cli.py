"""listing-check advert.txt [--ai]   or   listing-check --evaluate data/examples.json [--ai]"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .graph import DEFAULT_WORKERS, check


def evaluate(path: Path, workers: dict) -> dict:
    """Compare what the agents report with the answers a person wrote down."""
    right = extra = missed = 0
    for case in json.loads(path.read_text()):
        got = {f.code for f in check(case["advert"], workers)["findings"]}
        want = set(case["expected"])
        right, extra, missed = right + len(got & want), extra + len(got - want), missed + len(want - got)
        if got != want:
            print(f"{case['id']}: wrongly reported {sorted(got - want)}, missed {sorted(want - got)}")
    return {
        "precision": round(right / (right + extra), 3) if right + extra else None,
        "recall": round(right / (right + missed), 3) if right + missed else None,
        "wrongly_reported": extra,
        "missed": missed,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("advert", nargs="?", type=Path)
    parser.add_argument("--evaluate", type=Path)
    parser.add_argument("--ai", action="store_true", help="use Claude for the wording check")
    args = parser.parse_args()
    workers = dict(DEFAULT_WORKERS)
    if args.ai:
        from .ai import ai_wording

        workers["wording"] = ai_wording
    if args.evaluate:
        print(json.dumps(evaluate(args.evaluate, workers), indent=2))
        return
    if not args.advert:
        parser.error("give an advert file or --evaluate")
    report = check(args.advert.read_text(), workers)
    print(f"Result: {report['verdict']}")
    for f in report["findings"]:
        print(f"- [{f.worker}] {f.message}" + (f' "{f.quote}"' if f.quote else ""))
    for name in report["not_checked"]:
        print(f"- NOT CHECKED: {name}")
    for f in report["rejected"]:
        print(f'- Ignored, quote not in advert: "{f.quote}"')


if __name__ == "__main__":
    main()
