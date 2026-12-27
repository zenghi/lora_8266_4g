"""Read one ordered QC1278 uplink per JSON line. Python 3.9+, offline.

Use one gateway and one continuous clock per input file. Verify the order and
a bound on every adjacent gap independently. A small residue cannot establish
these assumptions or reveal a restart or an unobserved full counter period.
"""
import argparse
import json
from pathlib import Path

PERIOD = 1 << 32


def unique_object(items):
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError("duplicate JSON key")
    return obj


def reject_constant(_):
    raise ValueError("non-standard JSON constant")


def read_tmst(line):
    obj = json.loads(line, object_pairs_hook=unique_object, parse_constant=reject_constant)
    packets = obj.get("rxpk") if isinstance(obj, dict) else None
    if not isinstance(packets, list) or len(packets) != 1 or not isinstance(packets[0], dict):
        raise ValueError("expected exactly one rxpk object")
    value = packets[0].get("tmst")
    if type(value) is not int or not 0 <= value < PERIOD:
        raise ValueError("tmst must be an unsigned 32-bit JSON integer")
    return value


def measure(lines, bound):
    if type(bound) is not int or not 0 <= bound < PERIOD:
        raise ValueError("max gap must be between 0 and 4294967295 us")
    previous = None
    total = crossings = steps = 0
    for n, line in enumerate(lines, 1):
        try:
            current = read_tmst(line)
        except ValueError as err:
            raise ValueError(f"line {n}: {err}") from err
        if previous is not None:
            gap = (current - previous) % PERIOD
            if gap > bound:
                raise ValueError(f"lines {n-1}-{n}: {gap} us exceeds {bound} us")
            crossings += int(current < previous)
            steps += 1
            total += gap  # Keep the full sum, including complete periods.
        previous = current
    if not steps:
        raise ValueError("need at least two records")
    return steps, crossings, total


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-gap-us", required=True, type=int, help="inclusive per-step limit in microseconds")
    parser.add_argument("logs", type=Path, nargs="+", help="one JSONL file per trace")
    args = parser.parse_args()
    for path in args.logs:
        try:
            with path.open("r", encoding="utf-8-sig") as lines:
                steps, crossings, total = measure(lines, args.max_gap_us)
        except (OSError, ValueError, RecursionError) as err:
            parser.error(f"{path.name}: {err}")
        print(f"{path.name} steps={steps} wraps={crossings} total_us={total}")


if __name__ == "__main__":
    main()
