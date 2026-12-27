# Two ADDR= markers in a QC1278 log, one QCCOM match

[中文](addr-lines.zh-CN.md) · [Try different separators](https://qccom-lab.violetgoldfinch1.chatgpt.site/addr-en#lf-none) · [Offline kit](https://qccom-lab.violetgoldfinch1.chatgpt.site/addr.zip)

Check for `0A` in two places, **between the fragments** and **at the end**. For these short text samples the `ADDR=` badge counts completed matching rows. Two markers on one row count once. A pending row can already be visible before it counts.

## Try the 51-byte example

Save [check_addr.py](samples/addr-lines/check_addr.py) and [matrix.tsv](samples/addr-lines/matrix.tsv) from the [sample folder](samples/addr-lines) together. Use Python 3.9 or later with the standard library. You can also download the selected `.log` from the lab above.

```sh
python3 check_addr.py --check
python3 check_addr.py --between lf --end none --save sample.log
```

The script creates a new file and refuses to overwrite it. Both synthetic ASCII fragments are 25 bytes long, with two spaces between fields. There is a single LF between the fragments. The last byte is the digit `3` (`33` in hex). There is no final newline. Avoid resaving the file in an editor.

```text
ADDR=12a  rssi=-81  snr=4
ADDR=34b  rssi=-82  snr=3
```

Use a QCCOM build with log tags. Select plain UTF-8 text and just the literal `ADDR=` tag. Disable other filters, gap splitting and protocol framing. Exclude TX, timestamp prefixes and unrelated input. Start the first two tests with separate empty buffers. Open the file with timed replay off.

| Action | Tag count | Visible RX | Status rows | Total visible |
| --- | ---: | ---: | ---: | ---: |
| Observe live RX immediately after the 51 bytes | 1 | 2 | 0 | 2 |
| Open the same bytes in an empty buffer | 2 | 2 | 1 | 3 |
| Keep the live input from the first test and open the file once | 4 | 4 | 1 | 5 |

The file reader loads the nonempty final row as a complete record even without LF. In the third test the status message first closes the pending live row, bringing the count from 1 to 2. The two appended file rows bring it to 4. The message itself contributes no `ADDR=` match.

**Change one byte at a time.** Add a [final LF](https://qccom-lab.violetgoldfinch1.chatgpt.site/addr-en#lf-lf) and the live count rises to 2. Replace the middle LF with [CR](https://qccom-lab.violetgoldfinch1.chatgpt.site/addr-en#cr-lf) and only the final LF closes a row. The live count drops to 1. Changing the size of the input chunks alone adds no delimiters.

## Check the gateway output

- The [receive branch](libraries/lora_1278/lora_rx_tx.cpp#L286-L304) prints `ADDR=` with no leading or trailing CR or LF. The [output wrapper](libraries/qc_telnet/qc_telnet.cpp#L344-L372) passes the bytes to the serial port without adding a newline. If `receivePacket()` returns zero or less, `\nerror =` can run straight into `ADDR=`.
- Other text can intervene. A [status timestamp](libraries/lora_1278/lora_server.cpp#L323-L325) starting with the year 2026 immediately after `snr=4` can look like `snr=42026-…`. Keep the surrounding bytes. Reading all the digits as one SNR would be misleading. Tag counts cannot establish packet totals or forwarding success.

## Verification limits

The test used excerpts from QCCOM `69647acc` covering [live input](https://github.com/zenghi/Qccom/blob/69647acc855883614c46f0937712f2ecbd5d3824/src/logbuf.rs#L368-L408), [tag counts](https://github.com/zenghi/Qccom/blob/69647acc855883614c46f0937712f2ecbd5d3824/src/app/log_tags.rs#L119-L156), [file parsing](https://github.com/zenghi/Qccom/blob/69647acc855883614c46f0937712f2ecbd5d3824/src/app/logx.rs#L385-L414) and [opening a log](https://github.com/zenghi/Qccom/blob/69647acc855883614c46f0937712f2ecbd5d3824/src/app/logx.rs#L684-L774). In all eight cases without a final LF the fresh-file count exceeded the live count by one. The other eight matched. The script models only these samples. Tests used synthetic files and isolated source routines. No desktop binary or radio hardware was tested.

[Official serial log guide](https://www.zenghi.com/qccom-guides/serial/en/serial-log/#start) · [Decode uplink SNR](rxpk-snr.en.md) · [QCCOM releases](https://github.com/zenghi/Qccom/releases)

Based on QCCOM by zenghi - https://github.com/zenghi/QCCOM
