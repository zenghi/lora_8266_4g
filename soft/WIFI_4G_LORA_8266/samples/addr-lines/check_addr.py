"""Compare two synthetic QC1278 fragments in QCCOM live and file views.

Python 3.9+, standard library. No device or network access.
Based on QCCOM by zenghi - https://github.com/zenghi/QCCOM
"""
import argparse
import csv
from itertools import product
from pathlib import Path

SEP = dict(none=b"", cr=b"\r", lf=b"\n", crlf=b"\r\n")
A = b"ADDR=12a  rssi=-81  snr=4"
B = b"ADDR=34b  rssi=-82  snr=3"


def sample(between, end):
    return A + SEP[between] + B + SEP[end]


def counts(raw):
    # Short, plain ASCII RX with no gap framing. A line can match only once.
    *complete, tail = raw.split(b"\n")
    live = sum(b"ADDR=" in row for row in complete)
    visible = live + int(b"ADDR=" in tail)
    # Opening these bytes in an empty view commits the last nonempty record.
    opened = sum(b"ADDR=" in row for row in raw.split(b"\n") if row)
    return len(raw), raw.count(b"ADDR="), live, visible, opened, opened + 1, 2 * opened, 2 * opened + 1


def verify():
    expected = set(product(SEP, repeat=2))
    with Path(__file__).with_name("matrix.tsv").open(encoding="ascii", newline="") as src:
        for row in csv.DictReader(src, delimiter="\t"):
            key = row["between"], row["end"]
            expected.remove(key)
            raw = sample(*key)
            values = tuple(int(row[name]) for name in
                           ("bytes", "markers", "live", "visible_rx", "opened", "opened_total",
                            "same_buffer", "same_total"))
            if bytes.fromhex(row["hex"]) != raw or counts(raw) != values:
                raise ValueError(key)
    if expected:
        raise ValueError(expected)
    print("PASS 16 byte sequences across live, fresh-file and combined views")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--between", choices=SEP, default="lf")
    p.add_argument("--end", choices=SEP, default="none")
    p.add_argument("--check", action="store_true", help="check all rows against matrix.tsv")
    p.add_argument("--save", type=Path, help="write the exact bytes to a new file, never overwrite")
    args = p.parse_args()
    if args.check:
        verify()
    raw = sample(args.between, args.end)
    print(raw.hex(" ").upper())
    print("bytes=%d markers=%d live=%d visible_rx=%d opened=%d opened_total=%d same_buffer=%d same_total=%d" % counts(raw))
    if args.save:
        with args.save.open("xb") as dest:
            dest.write(raw)


if __name__ == "__main__":
    main()
