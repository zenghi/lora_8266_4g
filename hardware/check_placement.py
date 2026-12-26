"""Compare four top-side LED placements. No network access or file changes."""
import argparse
import csv
from decimal import Decimal, InvalidOperation
from zipfile import BadZipFile, ZipFile

# Rotation in degrees, then Pad minus Center in micrometres.
EXAMPLE = {
    "D2": (360, -762, 0),
    "D3": (360, -762, 0),
    "D4": (270, 0, 762),
    "D5": (0, -762, 0),
}


def delta(row, axis):
    pad = Decimal(row[f"Pad-{axis}(mm)"].removesuffix("mm"))
    center = Decimal(row[f"Center-{axis}(mm)"].removesuffix("mm"))
    um = (pad - center) * 1000
    if not um.is_finite() or um != um.to_integral_value():
        raise ValueError("This example expects whole micrometres after subtraction.")
    return int(um)


def read_board(path):
    with ZipFile(path) as archive:
        with archive.open("Pick Place for SX1278.csv") as table:
            text = table.read(1_000_001)
    if len(text) > 1_000_000:
        raise ValueError("Unexpected size for this placement table.")
    lines = text.decode("gb18030").splitlines()
    start = next((i for i, line in enumerate(lines) if line.startswith('"Designator",')), None)
    if start is None:
        raise ValueError("Missing CSV header.")
    rows = {}
    for row in csv.DictReader(lines[start:]):
        name = row["Designator"]
        if name not in EXAMPLE:
            continue
        if name in rows:
            raise ValueError(f"Duplicate designator {name}.")
        if (row["Layer"], row["Footprint"]) != ("TopLayer", "LED_0603_GREEN"):
            raise ValueError(f"Unexpected layer or footprint for {name}.")
        rows[name] = (int(row["Rotation"]), delta(row, "X"), delta(row, "Y"))
    missing = EXAMPLE.keys() - rows.keys()
    if missing:
        raise ValueError("Missing " + ", ".join(sorted(missing)))
    return rows


def local_vector(angle, x, y):
    """Undo each 90-degree turn by rotating the vector clockwise."""
    if angle % 90:
        raise ValueError("Only multiples of 90 degrees are supported.")
    for _ in range((angle % 360) // 90):
        x, y = y, -x
    return x, y


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip", help="Read the local board ZIP instead of the built-in example.")
    args = parser.parse_args()
    try:
        rows = read_board(args.zip) if args.zip else EXAMPLE
        reference = local_vector(*rows["D5"])
        if reference == (0, 0):
            raise ValueError("D5 has no directional offset.")
        print("Source:", "local ZIP" if args.zip else "built-in example")
        print("Part   deg   Pad-Center (um)   Local (um)       vs D5")
        different = []
        for name in sorted(rows):
            angle, x, y = rows[name]
            local = local_vector(angle, x, y)
            if local != reference:
                different.append(name)
            status = "match" if local == reference else "DIFF"
            print(f"{name:<6}{angle:>4}   {str((x, y)):<18}{str(local):<17}{status}")
    except (OSError, BadZipFile, KeyError, ValueError, InvalidOperation, csv.Error) as err:
        parser.error(str(err))
    if different:
        raise SystemExit("Check geometry against D5: " + ", ".join(different))
    # A counterexample in memory only. The real board record says 270 degrees.
    trial = local_vector(90, *EXAMPLE["D4"][1:])
    print(f"SIMULATED D4 at 90 deg, same example coordinates: {trial} um (DIFF)")
    print("This checks relative geometry only. Verify LED polarity separately.")


if __name__ == "__main__":
    main()
