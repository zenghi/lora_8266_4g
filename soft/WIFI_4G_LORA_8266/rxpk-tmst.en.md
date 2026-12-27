# The QC1278 timestamp went from 4294967040 to 744. Was that 1 ms or over 71 minutes?

[简体中文](rxpk-tmst.zh-CN.md) · [Two readings](samples/tmst/short.jsonl) · [Three readings](samples/tmst/long.jsonl) · [Offline checker](samples/tmst/check_tmst.py)

**The endpoints alone cannot tell you.** Here are two independent synthetic uplink traces. The table shows `rxpk[0].tmst` in microseconds. For each trace, assume one continuously running gateway, known sample order and independent evidence that **each adjacent gap** is at most 36 minutes. This limit is an exercise assumption. The short example keeps just the counter values to illustrate a step through zero.

| Trace | Readings in sample order | Gaps in microseconds | Elapsed time |
| --- | --- | --- | --- |
| short | 4294967040 → 744 | 1000 | 1 ms |
| long | 4294967040 → 2147483648 → 744 | 2147483904 + 2147484392 | 71 min 34.968296 s |

![One step crosses zero once. Two steps cross it twice. Reading only the first four little-endian bytes of the long total gives 1000.](samples/tmst/intervals.svg)

## Reduce each step and keep the full sum

The unsigned 32-bit counter takes one step to get from 4294967295 to zero. Its period is 4294967296 microseconds, about 71 minutes 35 seconds. In the short trace it takes 256 steps to reach zero and another 744 to reach the second reading.

Both gaps in the long trace fit within 36 minutes. Take the remainder for each gap, then add the gaps using an integer wide enough to hold the sum. In Python, use the following calculation.

```python
ticks = [4294967040, 2147483648, 744]
period = 1 << 32
gaps = [(b - a) % period for a, b in zip(ticks, ticks[1:])]
print(gaps, sum(gaps))  # [2147483904, 2147484392] 4294968296
```

Drop the middle reading and the 36-minute guarantee may no longer apply to the remaining pair. Taking only the endpoint remainder loses a whole period in this trace. If the only time constraint is an upper bound of 72 minutes, both answers fit. An independent record placing the interval between 70 and 72 minutes leaves only the longer answer.

**A small remainder cannot rule out a restart, a gap in the log or a delivery out of order.** Check gateway identity and independent timing records first. Without those checks, report only the difference modulo one period.

## Find the extra period in QCCOM

In [QCCOM](https://github.com/zenghi/Qccom), open **Toolbox → Calculators → Data converter**. Choose the input mode first, then replace the whole field. Switching modes can convert the previous contents. Read the **Little-endian** column. No hardware or transmission is needed.

| Mode | Input | HEX bytes | u32 little-endian | u64 little-endian |
| --- | --- | --- | ---: | ---: |
| Number | `4294967040` | `00 FF FF FF` | 4294967040 | No row |
| Number | `744` | `E8 02` | No row | No row |
| HEX | `E8 02 00 00` | `E8 02 00 00` | 744 | No row |
| Number | `4294968296` | `E8 03 00 00 01` | 1000 | No row |
| HEX | `E8 03 00 00 01 00 00 00` | `E8 03 00 00 01 00 00 00` | 1000 | 4294968296 |

The last two inputs represent the **accumulated interval**. It exceeds the range of a single `tmst`. [Number mode](https://github.com/zenghi/Qccom/blob/6a801024eb5dd85915bf49ce11a085ad438db1ad/src/toolbox/conv.rs#L21-L42) omits redundant high zero bytes for positive integers. The [numeric table](https://github.com/zenghi/Qccom/blob/6a801024eb5dd85915bf49ce11a085ad438db1ad/src/toolbox/conv.rs#L181-L223) starts at the first byte. The u32 row reads four bytes, missing the fifth byte, `01`. Append three zero bytes on the right in HEX mode to read the full value as u64. The gateway writes decimal digits in JSON. The byte sequences above are for inspection in the converter.

## Check a log offline

Use **Download raw file** on GitHub to save both JSONL files and the script linked above in one directory. Run with Python 3.9 or later. The script reads local files only and checks each trace independently. The **per-step maximum** of 36 minutes equals 2160000000 microseconds.

```sh
python3 check_tmst.py --max-gap-us 2160000000 short.jsonl long.jsonl
```

```text
short.jsonl steps=1 wraps=1 total_us=1000
long.jsonl steps=2 wraps=2 total_us=4294968296
```

Try `5000000` (5 seconds) as the limit. The first step of the long trace fails. For your own captures, keep one gateway and one uninterrupted run per file, in verified order. Use one JSON object per line with exactly one object in the `rxpk` array. Its `tmst` must be an integer from 0 through 4294967295. Remove binary headers and log prefixes. Blank lines also fail. The limit must be shorter than one period. The checker cannot establish that limit from the input.

Paste **one line** of long.jsonl into the [QCCOM Lab length checker](https://qccom-lab.violetgoldfinch1.chatgpt.site/rxpk-en). The Base64 text `QQ==` decodes to `41` in HEX, matching `size=1`. The short trace omits those fields. The lab checks payload lengths. Use the script for timing.

## What does the interval measure?

This QC1278 revision [reads the payload and radio parameters](https://github.com/zenghi/lora_8266_4g/blob/074ce273f424ee87fd10890f7b6f838ebd594768/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_rx_tx.cpp#L286-L298) before [receivePacket](https://github.com/zenghi/lora_8266_4g/blob/074ce273f424ee87fd10890f7b6f838ebd594768/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_rx_tx.cpp#L235-L251) samples `micros()` and casts it to `uint32_t`. [buildPacket](https://github.com/zenghi/lora_8266_4g/blob/074ce273f424ee87fd10890f7b6f838ebd594768/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_rx_tx.cpp#L146-L154) writes JSON after a 12-byte binary header. The send request follows.

The result measures the counter change between software samples. It cannot establish UTC, the spacing of packets on air or network latency. The 1 ms gap is a synthetic arithmetic example. Checks used a simulated clock, gateway packet construction and QCCOM conversion functions on Linux. They did not involve complete firmware, the desktop client or radio hardware.

[Six hits for stat, three reports. Can a report date an uplink?](stat.en.md)

[HEX and text exercise](https://www.zenghi.com/qccom-guides/serial/en/xcom/#example) · [Big-endian padding for a frequency word](rxpk-frequency.en.md) · [Uplink acknowledgments](ackr.en.md)
