"""Inspect UTF-8 JSON bodies, one object per line, offline. No binary headers."""
import argparse
import json
from pathlib import Path

def inspect(path):
    reports = packets = flags = 0
    with path.open(encoding="utf-8-sig") as stream:
        for number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                body = json.loads(line)
            except json.JSONDecodeError as err:
                raise ValueError(f"line {number}: {err.msg}") from err
            if not isinstance(body, dict):
                raise ValueError(f"line {number}: expected a JSON object")
            if "stat" in body:
                report = body["stat"]
                if not isinstance(report, dict):
                    raise ValueError(f"line {number}: stat must be an object")
                reports += 1
                print(f"{number} stat.time={report.get('time', '-')!r}")
            items = body.get("rxpk", [])
            if not isinstance(items, list) or not all(isinstance(x, dict) for x in items):
                raise ValueError(f"line {number}: rxpk must be an array of objects")
            for i, item in enumerate(items):
                packets += 1
                flags += "stat" in item
                print(f"{number} rxpk[{i}] stat={item.get('stat','-')!r} tmst={item.get('tmst','-')!r}")
    print(f"reports={reports} packets={packets} packet_stat_fields={flags}")
    return reports, packets, flags

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    try:
        inspect(parser.parse_args().file)
    except (ValueError, OSError) as err:
        parser.error(str(err))
