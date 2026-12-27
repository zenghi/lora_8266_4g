"""Explore four simulated QC1278 events. Python 3.8+, no device or network.

Supply rxnb rxok rxfw, or use --events with four letters from ABWEZHC.
The results count ordered scenarios in this model. No probabilities or
server deliveries are inferred. A separate status send follows the events.
"""
import argparse
from collections import Counter
from itertools import product

# Event -> (RX_DONE branch, nonempty payload, local UDP completion)
EVENTS = {
    "A": (1, 1, 1),  # begin, full write and end all succeeded
    "B": (1, 1, 0),  # begin failed
    "W": (1, 1, 0),  # short write
    "E": (1, 1, 0),  # end failed
    "Z": (1, 0, 0),  # zero length
    "H": (1, 0, 0),  # no ValidHeader
    "C": (0, 0, 0),  # separate CRC error branch
}


def observe(events):
    if len(events) != 4 or any(c not in EVENTS for c in events):
        raise ValueError("use four letters from ABWEZHC")
    done, nonempty, complete = map(sum, zip(*(EVENTS[c] for c in events)))
    # This revision fills rxnb and rxfw from the same counter.
    return (done, nonempty, done), complete


def possibilities(report):
    counts = Counter()
    for seq in product(EVENTS, repeat=4):
        fields, complete = observe(seq)
        if fields == report:
            counts[complete] += 1
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("counters", metavar="N", type=int, nargs="*",
                        help="rxnb rxok rxfw, in that order")
    parser.add_argument("--events", type=str.upper, help="four simulated events, e.g. ABHZ")
    args = parser.parse_args()
    if args.events is not None:
        if args.counters:
            parser.error("use --events or three counters, not both")
        try:
            report, complete = observe(args.events)
        except ValueError as exc:
            parser.error(str(exc))
        print(f"events={args.events} local_complete={complete}")
    else:
        if len(args.counters) != 3:
            parser.error("supply rxnb rxok rxfw or --events")
        report = tuple(args.counters)
    counts = possibilities(report)
    if not counts:
        parser.error("no match in this four-event model")
    print("rxnb={} rxok={} rxfw={}".format(*report))
    print("sequences={}".format(sum(counts.values())))
    for n in sorted(counts):
        print(f"local_complete={n} sequences={counts[n]}")


if __name__ == "__main__":
    main()
