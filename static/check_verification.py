"""Replay the executable examples in the fictional verification collection."""

import argparse
import json
from pathlib import Path

if __package__:
    from .verification_checks import CHECKS
else:
    from verification_checks import CHECKS

STATUSES = {"case": "review", "control": "match", "hold": "hold"}


def strict_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate object field")
    return result


def reject_constant(value):
    raise ValueError(f"Invalid JSON number {value}")


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=strict_object, parse_constant=reject_constant)


def evaluate(workflow, inputs):
    try:
        if type(inputs) is not dict:
            raise ValueError("Expected fixture object")
        return CHECKS[workflow](inputs)
    except (KeyError, ValueError, TypeError, IndexError, ArithmeticError):
        return {"status": "hold"}


def replay(fixtures):
    if not isinstance(fixtures, dict) or fixtures.keys() != CHECKS.keys():
        raise ValueError("Unexpected executable workflow roster")
    results = {}
    for workflow, variants in fixtures.items():
        if not isinstance(variants, dict) or variants.keys() != STATUSES.keys():
            raise ValueError(f"Unexpected variants for {workflow}")
        results[workflow] = {name: evaluate(workflow, variants[name]) for name in STATUSES}
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--show", action="store_true", help="Show evaluations without reading keys")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    try:
        fixtures = read(root / "verification" / "inputs.json")
        results = replay(fixtures)
        if args.show:
            print(json.dumps(results, indent=2, sort_keys=True, allow_nan=False))
            return
        keys = read(root / "answers" / "verification.json")
        if results.keys() != keys.keys():
            raise ValueError("Exercise inputs and expected results differ")
        for workflow, cases in results.items():
            if not isinstance(keys[workflow], dict) or cases.keys() != keys[workflow].keys():
                raise ValueError(f"Unexpected answer variants for {workflow}")
            for name, actual in cases.items():
                if actual.get("status") != STATUSES[name] or actual != keys[workflow].get(name):
                    raise ValueError(f"Mismatch for {workflow}/{name}")
    except (OSError, ValueError, TypeError, AttributeError) as error:
        parser.exit(1, f"{error}\n")
    print(f"Matched {len(results)} executable exercises and {3 * len(results)} fictional outcomes.")


if __name__ == "__main__":
    main()
