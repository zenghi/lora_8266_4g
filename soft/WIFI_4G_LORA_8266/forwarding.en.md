# QC1278 reports rxfw=4. How many packets reached the server?

[简体中文](forwarding.zh-CN.md) · [15 synthetic log lines](samples/forwarding/windows.txt) · [Four-event combinations](samples/forwarding/outcomes.csv) · [Offline script](samples/forwarding/counts.py)

**The three counters alone cannot tell you.** On this QC1278 revision, four successful local Wi-Fi UDP calls and four failures at the start of packet assembly both lead to `rxnb=4 rxok=4 rxfw=4`. Find the difference in the sample log without connecting a device.

![Both windows report 4 for rxnb, rxok and rxfw. All four local UDP calls succeed in AAAA. In BBBB they all fail before writing data.](samples/forwarding/windows.svg)

## Compare three windows in QCCOM

1. Select **Download raw file** on the [windows.txt](samples/forwarding/windows.txt) page. Start an empty debugging session in [QCCOM](https://github.com/zenghi/Qccom). Use the text log view, UTF-8 and all levels. Clear other filters.
2. Press `Ctrl+O` to open the file once. Press `Ctrl+F`, enable [Matches only](https://github.com/zenghi/Qccom/blob/6a801024eb5dd85915bf49ce11a085ad438db1ad/docs/USER_GUIDE.md#L330) and try each search below. Line numbers start at 1 in the original file.
3. Turn off Matches only and read each summary line with the four events above it.

| Search text | File lines | Observation |
| --- | --- | --- |
| `rxfw=4` | 5, 10, 15 | All three windows report four |
| `rxok=4` | 5, 10 | The first two windows each had four nonempty payloads |
| `SEND error!!!` | 6, 7, 8, 9, 12 | Four errors in window 2, one in window 3 |
| `NULL` | 13, 14 | Missing valid header flag, then zero length |
| `local_complete` | 1, 2, 3, 4, 11 | Local begin, full write and end all succeeded |

This is a teaching log. Each window starts with cleared counters, runs four simulated receive events and ends with a separate successful call to send the status. We added `window`, `event`, `code` and `local_complete` as labels, grouped error fragments by event and extracted the counters from the network status JSON. Actual device output uses a different format and real windows can contain any number of events.

## Why does the third window report 4, 2, 4?

| Line | Event | Δ rxnb | Δ rxok | Δ rxfw | Local UDP completions |
| --- | --- | ---: | ---: | ---: | ---: |
| 11 | A · Local completion | 1 | 1 | 1 | 1 |
| 12 | B · beginPacket failed | 1 | 1 | 1 | 0 |
| 13 | H · Missing ValidHeader | 1 | 0 | 1 | 0 |
| 14 | Z · Zero length | 1 | 0 | 1 | 0 |
| 15 | Total | 4 | 2 | 4 | 1 |

The [receive branch](https://github.com/zenghi/lora_8266_4g/blob/c007c7dc0683a6faba56bd9ede6998f43c671743/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_rx_tx.cpp#L286-L309) increments `cp_nb_rx_rcv` on entry to `LORA_RX_DONE`, before [reading the payload](https://github.com/zenghi/lora_8266_4g/blob/c007c7dc0683a6faba56bd9ede6998f43c671743/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_1278.cpp#L653-L681). A zero return exits early. With a nonempty payload, execution reaches the increment of `cp_nb_rx_ok` even when [sending fails](https://github.com/zenghi/lora_8266_4g/blob/c007c7dc0683a6faba56bd9ede6998f43c671743/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_rx_tx.cpp#L243-L251). The [status builder](https://github.com/zenghi/lora_8266_4g/blob/c007c7dc0683a6faba56bd9ede6998f43c671743/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_server.cpp#L329-L343) fills both `rxnb` and `rxfw` from `cp_nb_rx_rcv`. Here the gateway attempted two data sends and completed one locally.

## How many scenarios produce the same report?

Add three events to the four above. W is a short write, E is a failed end call and C takes the [separate CRC error branch](https://github.com/zenghi/lora_8266_4g/blob/c007c7dc0683a6faba56bd9ede6998f43c671743/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_1278.cpp#L759-L769). W and E increment the same three counters as B. C increments none. The code [still calls endPacket after a short write](https://github.com/zenghi/lora_8266_4g/blob/c007c7dc0683a6faba56bd9ede6998f43c671743/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_server.cpp#L49-L68), so an error alone cannot establish that zero bytes went out.

Save [counts.py](samples/forwarding/counts.py) and run these commands in its directory with Python 3.8 or later. The first lists possible outcomes for a report. The second also gives the local completion count for a known sequence.

```sh
python3 counts.py 4 4 4
python3 counts.py --events ABHZ
```

| Report rxnb / rxok / rxfw | Sequences | 0 local completions | 1 | 2 | 3 | 4 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 4 / 4 / 4 | 256 | 81 | 108 | 54 | 12 | 1 |
| 4 / 2 / 4 | 384 | 216 | 144 | 24 | 0 | 0 |

The [full table](samples/forwarding/outcomes.csv) covers all 2,401 ordered sequences of four events drawn from seven options. They produce 15 distinct triples. Columns `complete_0` through `complete_4` count sequences. We assigned no probabilities to the events. Dividing 81 by 256 would give no reliable estimate of the field failure rate.

## Can you trust a log with no SEND error!!! lines?

Consider a **separate cellular simulation** in non-MiFi mode with Wi-Fi unavailable, server port 1700 and modem initialization still in progress. For four nonempty payloads, the [modem function](https://github.com/zenghi/lora_8266_4g/blob/c007c7dc0683a6faba56bd9ede6998f43c671743/soft/WIFI_4G_LORA_8266/libraries/AT_4G/AT_4G.cpp#L309-L332) returns failure before writing to the serial port. The [caller](https://github.com/zenghi/lora_8266_4g/blob/c007c7dc0683a6faba56bd9ede6998f43c671743/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_server.cpp#L38-L46) ignores that return value and returns 1. No `SEND error!!!` appears on the data path. The [receive step precedes the connection update](https://github.com/zenghi/lora_8266_4g/blob/c007c7dc0683a6faba56bd9ede6998f43c671743/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_server.cpp#L381-L399). When the mock connection becomes ready just after the fourth receive step, the first status still reports 4, 4, 4. This case is outside the Wi-Fi table.

In a separate [three-line comparison](samples/forwarding/probes.log), all status calls use working Wi-Fi after the data attempts. Search `send_error=0`. Both AAAA and IIII match. Only AAAA has `wifi_complete=4`. In IIII the initializing modem gets four data calls and makes zero payload writes. The example adds these labels to show what the test observed.

## Check a real capture

- The [protocol](https://github.com/Lora-net/packet_forwarder/blob/d0226eae6e7b6bbaec6117d0d2372bf17819c438/PROTOCOL.TXT#L222-L225) defines `rxfw` as packets forwarded. Check the implementation on other gateways. This revision clears the counters before sending the report. Treat a missing interval as unknown even if the next report contains zeros.
- Match the gateway ID and corrected time range to server ingress logs. Look for data records in `rxpk`. Check application sequence numbers for retries and gaps. [Status reports also use PUSH_DATA](https://github.com/zenghi/lora_8266_4g/blob/c007c7dc0683a6faba56bd9ede6998f43c671743/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_server.cpp#L319-L331). Count messages containing only `stat` separately.
- For transport acknowledgments, pair requests with replies in the [nine-line exercise](ackr.en.md) or [QCCOM Lab](https://qccom-lab.violetgoldfinch1.chatgpt.site/ackr-en#report). Check server logs separately to confirm application processing.

Checks ran the gateway receive, send and status functions and QCCOM’s log parser and search functions in isolation. Peripherals, time and network I/O were simulated. No full desktop app, firmware or live connection was tested.

[Official log exercise](https://www.zenghi.com/qccom-guides/serial/en/serial-log/#example) · [Filter SNR records](rxpk-snr.en.md)
