"""Replay the executable examples in the fictional verification collection."""

import argparse
import json
from decimal import Decimal, InvalidOperation
from math import isfinite
from pathlib import Path

if __package__:
    from .verification_checks import CHECKS
    from .verification_checks.core import is_json_value, json_equal
else:
    from verification_checks import CHECKS
    from verification_checks.core import is_json_value, json_equal

STATUSES = {"case": "review", "control": "match", "hold": "hold"}


def strict_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate object field")
    return result


def reject_constant(value):
    raise ValueError(f"Invalid JSON number {value}")


def finite_float(value):
    number = float(value)
    if not isfinite(number):
        reject_constant(value)
    # The arithmetic checks read the shortest round-trip decimal spelling.
    # Reject a token if converting it would change that decimal value.
    try:
        if Decimal(value) != Decimal(str(number)):
            raise ValueError("JSON decimal loses precision")
    except InvalidOperation:
        raise ValueError("Unsupported JSON exponent") from None
    return number


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=strict_object,
                      parse_float=finite_float, parse_constant=reject_constant)


def evaluate(workflow, inputs):
    try:
        if type(inputs) is not dict or not is_json_value(inputs):
            raise ValueError("Expected finite JSON fixture object")
        result = CHECKS[workflow](inputs)
        if (type(result) is not dict or not is_json_value(result)
                or result.get("status") not in STATUSES.values()):
            raise ValueError("Expected finite JSON result object")
        # Check for native serialization limits, including oversized computed integers.
        json.dumps(result, allow_nan=False)
        return result
    except (KeyError, ValueError, TypeError, IndexError, ArithmeticError, RecursionError):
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
                if actual.get("status") != STATUSES[name] or not json_equal(actual, keys[workflow][name]):
                    raise ValueError(f"Mismatch for {workflow}/{name}")
    except (OSError, ValueError, TypeError, AttributeError, RecursionError) as error:
        parser.exit(1, f"{error}\n")
    print(f"Matched {len(results)} executable exercises and {3 * len(results)} fictional outcomes.")


if __name__ == "__main__":
    main()
