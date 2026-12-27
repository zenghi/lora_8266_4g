# Six hits for stat in a QC1278 log. How many gateway reports?

[简体中文](stat.zh-CN.md) · [Six-line log](samples/stat/bodies.txt) · [Try changing the spacing](https://qccom-lab.violetgoldfinch1.chatgpt.site/stat-en#split-8-report) · [Download four logs and a counter](https://qccom-lab.violetgoldfinch1.chatgpt.site/stat.zip)

**Three.** Compare the first two lines. On line 1, `rxpk[0].stat` is a packet status code. This [packet builder](libraries/lora_1278/lora_rx_tx.cpp#L146-L154) writes a literal `1`. On line 2, the top-level `stat` object is a [gateway report](libraries/lora_1278/lora_server.cpp#L319-L331) with a `time` field. Count those top-level objects to count reports.

## Why does line 4 disappear?

On [bodies.txt](samples/stat/bodies.txt), choose **Download raw file**. In a fresh [QCCOM](https://github.com/zenghi/Qccom) Log view, select UTF-8 text and all levels, then clear any other filters. Press `Ctrl+O` to open the file once. Press `Ctrl+F`, turn on [Matches only](https://github.com/zenghi/Qccom/blob/0bf59a7d779f88e76e70acfa3882378cd6baf49d/docs/USER_GUIDE.md#L330) and try each query below. Include the straight quotes and spaces.

Repeat in a fresh session with [one-space.txt](samples/stat/one-space.txt). It adds one space after `"stat":` on line 4. Both files parse to the same JSON values on every line. Numbers below refer to the source file, excluding messages added by the app.

| Query | Original | One space added |
| --- | --- | --- |
| `"stat":` | 1–6 | 1–6 |
| `"stat":1` | 1, 3, 5 | 1, 3, 5 |
| `"stat":{` | 2, 4, 6 | 2, 6 |
| `"stat": {` | None | 4 |
| `"time":` | 2, 4, 6 | 2, 4, 6 |

The last query happens to find every report here. Other logs may include timestamps on uplinks too. In [spaced.txt](samples/stat/spaced.txt) all six keys have a space after the colon. The query `"stat":{` finds no lines.

## Count lines, occurrences and reports separately

In [paired.txt](samples/stat/paired.txt) each trial's two bodies are combined into one object containing both `rxpk` and `stat`. Searching for `"stat":` leaves **three lines**, with **six occurrences** and **three reports**. [Compare them online](https://qccom-lab.violetgoldfinch1.chatgpt.site/stat-en#paired-0-all). This layout is a teaching example. The gateway sent the bodies separately in the simulation.

Save [summarize.py](samples/stat/summarize.py) alongside the logs and run these commands with Python 3.8 or later. No extra packages are needed.

~~~sh
python3 summarize.py bodies.txt
python3 summarize.py one-space.txt
python3 summarize.py spaced.txt
python3 summarize.py paired.txt
~~~

Each ends with `reports=3 packets=3 packet_stat_fields=3`. The script counts top-level reports, entries in the packet array and packets with a status field. It keeps duplicate records. Supply one UTF-8 JSON object per nonblank line with unique keys in each object. Strip any log prefixes and binary headers first.

## Does the next report give the packet a date?

The [packet index](samples/stat/cases.csv) refers to the original six lines. Each independent trial supplies both a clock input and a counter value.

| Trial and lines | Simulated NTP input in UTC | Packet tmst (µs) | Report stat.time as written |
| --- | --- | ---: | --- |
| A · 1, 2 | 2026-12-31 15:59:59 | 125000 | 2026-12-31 23:59:59 CET |
| B · 3, 4 | 2026-12-31 16:00:00 | 125000 | 2027-01-01 00:00:00 CET |
| C · 5, 6 | 2026-12-31 16:00:00 | 875000 | 2027-01-01 00:00:00 CET |

Search for `"tmst":125000` on lines 1 and 3. A and B have byte-identical uplink bodies even though the report year changes. Now search for `2027-01-01` on lines 4 and 6. B and C have identical reports despite different counters. This revision [samples micros()](libraries/lora_1278/lora_rx_tx.cpp#L235-L251) and omits both `time` and `tmms` from the uplink. Look for an independent UTC record tied to that packet. Keep server receipt time separate. Line order alone cannot establish a link.

## Does a plausible date prove that sync succeeded?

This Wi-Fi [sync function](libraries/lora_1278/lora_server.cpp#L262-L302) adds eight hours using a [fixed offset](libraries/lora_1278/lora_server.h#L34-L44). The formatter always appends CET. Reading B as winter UTC+1 gives 23:00 UTC, seven hours later than the input. The [protocol](https://github.com/Lora-net/packet_forwarder/blob/d0226eae6e7b6bbaec6117d0d2372bf17819c438/PROTOCOL.TXT#L218) specifies UTC. Keep the raw text and check this firmware and sync path against a trusted UTC reference.

On [first entry to the Wi-Fi branch](libraries/lora_1278/lora_server.cpp#L432-L447), only a nonzero result sets the clock. Both paths generate a report. Two separate first-report tests kept all other fields fixed.

- A simulated NTP reply supplied the UTC input from B. Delays totaled 10 ms.
- With the clock preset to 2026-12-31 23:59:57, NTP never replied. The clock advanced three whole seconds during 3,510 ms of simulated delays.

Both report bodies matched line 4 byte for byte. To confirm a sync, check the return value or corresponding request and reply. The delays describe the test harness.

**Scope.** Tests ran selected QC1278 functions and QCCOM log parsing and filtering functions on Linux. The original six lines came from simulated send buffers. Each trial also wrote a 12-byte PULL_DATA with no JSON. Coordinates are firmware constants and VERSION_NUM was stubbed to zero. No live traffic, hardware, full firmware or desktop client was involved.

[Official log exercise](https://www.zenghi.com/qccom-guides/serial/en/serial-log/#example) · [Counter wrap](rxpk-tmst.en.md) · [Forwarding counts](forwarding.en.md)
