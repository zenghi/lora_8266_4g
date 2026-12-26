#!/usr/bin/env python3
"""Compare matched uplink replies with a QC1278 status counter model offline.

Python 3.8+. Input is a synthetic text window for ONE gateway and ONE server.
Each line holds a timestamp, direction, type and four header bytes. Require
unique PUSH_DATA tokens and no intermediate counter reads inside the window.
This is not a packet capture reader. No device, files or network are changed.
"""

import argparse
from datetime import datetime
from pathlib import Path
import re
import sys

TYPES = {"PUSH_DATA": ("TX", 0), "PUSH_ACK": ("RX", 1),
         "PULL_DATA": ("TX", 2), "PULL_ACK": ("RX", 4)}
LINE = re.compile(r"(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\.\d{3}) +"
                  r"(TX|RX) +([A-Z_]+) +([0-9A-Fa-f]{2}(?: +[0-9A-Fa-f]{2}){3})")


def analyze(text):
    """Return one result per window. Keep the token bytes in wire order."""
    sent, matched = set(), set()
    duplicates = unrelated = pulls = events = 0
    last = None
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        prefix = "Line %d: " % number
        row = LINE.fullmatch(line.strip())
        if row is None:
            raise ValueError(prefix + "expected the four-byte example format")
        stamp, direction, kind, header = row.groups()
        when = datetime.strptime(stamp, "%Y-%m-%d %H:%M:%S.%f")
        if last is not None and when < last:
            raise ValueError(prefix + "timestamps out of order")
        last = when
        b = bytes.fromhex(header)
        if b[0] != 2 or TYPES.get(kind) != (direction, b[3]):
            raise ValueError(prefix + "wrong version, type or direction")
        events += 1
        token = b[1:3].hex(" ").upper()
        if kind == "PUSH_DATA":
            if token in sent:
                raise ValueError(prefix + "PUSH_DATA token reused, choose a shorter window")
            sent.add(token)
        elif kind == "PUSH_ACK":
            if token not in sent:
                unrelated += 1
            elif token in matched:
                duplicates += 1
            else:
                matched.add(token)
        elif kind == "PULL_ACK":
            # Mirrors the counter in revision 37874d2. No token check on this branch.
            pulls += 1
    if not events:
        raise ValueError("empty window")
    return {"sent": len(sent), "matched": len(matched), "missing": sorted(sent - matched),
            "percent": 100 * len(matched) / len(sent) if sent else None,
            "duplicates": duplicates, "unrelated": unrelated, "pulls": pulls}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, nargs="?",
                        default=Path(__file__).with_name("ack-window.txt"))
    args = parser.parse_args(argv)
    try:
        if not args.path.is_file():
            raise ValueError("expected a local text file")
        with args.path.open("rb") as f:
            data = f.read(1024 * 1024 + 1)
        if len(data) > 1024 * 1024:
            raise ValueError("window exceeds 1 MiB")
        result = analyze(data.decode("utf-8-sig"))
    except (OSError, ValueError) as err:
        print("Error:", err, file=sys.stderr)
        return 2
    pct = result["percent"]
    print("PUSH_ACK matched: {matched}/{sent}".format(**result),
          "(n/a)" if pct is None else f"({pct:.2f}%)")
    print("Missing tokens:", ", ".join(result["missing"]) or "none")
    print("Duplicate PUSH_ACK: {duplicates}, unrelated or early: {unrelated}".format(**result))
    print("PULL_ACK received: {pulls}".format(**result))
    print("QC1278 model, status reads first: stat.ackr = {pulls}.0".format(**result))
    print("QC1278 model, watchdog reads first: stat.ackr = 0.0")
    print("Assumes zero initial count, no overflow and no new ACK between reads.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
