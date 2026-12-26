"""Offline QC1278 frequency comparison. No network, device or firmware execution."""
import argparse
import csv
import re
from decimal import Decimal
from pathlib import Path

CLOCK_HZ = 32_000_000
SCALE = 1 << 19
DEFAULT_RX_HZ = 478_100_000
REPORT_HZ = 478_100_000  # Independent literal in the upstream packet builder.
# Independently specified reference bytes, ordered MSB, MID, LSB.
VECTORS = (
    (DEFAULT_RX_HZ, "77 86 66"),
    (477_900_000, "77 79 99"),
    (478_125_000, "77 88 00"),
    (478_125_001, "77 88 00"),
    (478_125_061, "77 88 00"),
    (478_125_062, "77 88 01"),
    (478_199_999, "77 8C CC"),
    (478_200_000, "77 8C CC"),
    (478_300_000, "77 93 33"),
)


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def inspect_source(root):
    """Check selected source landmarks in a local snapshot, never run that code."""
    base = root / "soft" / "WIFI_4G_LORA_8266"
    libs = base / "libraries"
    radio = libs / "lora_1278"
    config = libs / "wps_www_server"

    def compact(path):
        # This is a snapshot check, not a C++ parser or a check of the built firmware.
        lines = path.read_text(encoding="utf-8-sig").splitlines()
        return "".join("".join(line.split("//", 1)[0].split()) for line in lines)

    startup = compact(base / "ESP-sc-gway" / "main" / "main.ino")
    settings = compact(config / "wps_www_server.cpp")
    defaults = compact(config / "wps_www_server.h")
    server = compact(radio / "lora_server.cpp")
    chip = compact(radio / "lora_1278.cpp")
    header = compact(radio / "lora_1278.h")
    check("uint32_tnet_freqs=477900000;" in header, "driver member initializer")
    report = compact(radio / "lora_rx_tx.cpp")
    registers = compact(radio / "SX1278_REG.h")
    check(0 <= startup.find("wps.read_gw()") < startup.find("lorawan.start()"), "startup order")
    check(f"intlora_freq={DEFAULT_RX_HZ};" in defaults, "snapshot RX default")
    check(re.search(r'"MYFREQ".{0,110}lora_freq=\(int\)val\.toInt\(\)', settings), "MYFREQ")
    check("lora.begin(wps.gw.lora_freq,wps.gw.lora_sf)" in server, "RX argument")
    check(0 <= chip.find("net_freqs=freqs;") < chip.rfind("setFreq(net_freqs);"), "driver path")
    check("((uint64_t)freq<<19)/32000000" in chip, "FRF expression")
    for reg, addr in zip(("MSB", "MID", "LSB"), ("06", "07", "08")):
        check("REG_FRF_" + reg + "0x" + addr in registers, "register " + reg)
    match = re.search(r"get_freq\(\(longunsignedint\)(\d+)/(\d+),cfreq\)", report)
    check(match and tuple(map(int, match.groups())) == (REPORT_HZ, 100_000), "report source")
    formatter = report.split("::get_freq(", 1)[-1].split("}", 1)[0]
    check(formatter.count("*val='0'") == 5 and "*val='.'" in formatter, "report decimal places")
    check(r'\"freq\":%s' in report and ",0,0,cfreq)" in report, "JSON field")
    print("Selected source landmarks match the reference snapshot.")


def interval(word):
    # First integer Hz producing this word and last one before the next word.
    first = (word * CLOCK_HZ + SCALE - 1) // SCALE
    last = ((word + 1) * CLOCK_HZ - 1) // SCALE
    return first, last



def comparison():
    # The formatter receives a fixed count of tenths of a MHz.
    report_mhz = Decimal(REPORT_HZ // 100_000) / 10
    rows = []
    for hz, expected in VECTORS:
        word = hz * SCALE // CLOCK_HZ
        raw = word.to_bytes(3, "big")
        check(raw == bytes.fromhex(expected), "FRF register bytes")
        check(int.from_bytes(b"\x00" + raw, "big") == word, "zero-extended u32")
        implied = Decimal(word * CLOCK_HZ) / SCALE
        error = implied - hz
        check(-Decimal(CLOCK_HZ) / SCALE < error <= 0, "FRF quantization")
        first, last = interval(word)
        padded = bytes(1) + raw
        # Comparison only. This alternative would truncate the input to 100 kHz.
        from_input = Decimal(hz // 100_000) / 10
        rows.append((hz, raw.hex(" ").upper(), word, f"{implied:.8f}", f"{error:.8f}",
                     first, last, padded.hex(" ").upper(), int.from_bytes(padded, "little"),
                     f"{from_input:.6f}", f"{report_mhz:.6f}", REPORT_HZ - hz))
    check(rows[2][-1] == -25_000 and Decimal(rows[2][4]) == 0, "exact-word counterexample")
    check(rows[4][2] + 1 == rows[5][2], "61 to 62 Hz transition")
    check(rows[6][2] == rows[7][2] and rows[6][-3] != rows[7][-3], "100 kHz boundary")
    check(rows[7][-2] == rows[6][-2] == "478.100000", "fixed report")
    return rows


def sweep():
    # Check every integer hertz in the illustrative interval, without I/O.
    words = set()
    for hz in range(477_900_000, 478_300_001):
        word = hz * SCALE // CLOCK_HZ
        check(word * CLOCK_HZ <= hz * SCALE < (word + 1) * CLOCK_HZ, "one-step bound")
        first, last = interval(word)
        check(first <= hz <= last and last - first in (60, 61), "integer interval")
        words.add(word)
    check(len(words) == 6555, "distinct FRF words")
    return len(words)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, help="Optional local lora_8266_4g root")
    parser.add_argument("--csv", type=Path, help="Create a new output file")
    args = parser.parse_args()
    try:
        if args.source_root:
            inspect_source(args.source_root)
        columns = ("config_hz", "frf_msb_mid_lsb", "frf_u32", "implied_hz",
                   "implied_minus_config_hz", "first_hz", "last_hz", "qccom_hex",
                   "u32_little_endian", "hypothetical_truncated_mhz", "rxpk_freq_mhz",
                   "reported_minus_config_hz")
        rows = comparison()
        print(" | ".join(columns))
        for row in rows:
            print(" | ".join(map(str, row)))
        print(f"400001 integer inputs, {sweep()} distinct FRF words, one fixed report field.")
        if args.csv:
            with args.csv.open("x", newline="", encoding="utf-8") as out:
                writer = csv.writer(out, lineterminator="\n")
                writer.writerow(columns)
                writer.writerows(rows)
    except (ValueError, OSError) as error:
        parser.error(str(error))
