# Does ackr = 0.0 mean none of the four QC1278 uplinks got a reply?

[简体中文](ackr.zh-CN.md) · English · [Change the read order](https://qccom-lab.violetgoldfinch1.chatgpt.site/ackr-en#watchdog) · [Get the sample and Python script](https://qccom-lab.violetgoldfinch1.chatgpt.site/qc1278-ackr.zip)

The [nine-line synthetic log](samples/ackr/ack-window.txt) contains four `PUSH_DATA` datagrams. Three have a matching `PUSH_ACK`. **The uplink acknowledgment rate in this window is 75%.** In gateway revision `37874d2`, the value written to `stat.ackr` counts `PULL_ACK` messages processed since the last reset. The same nine lines can yield either `1.0` or `0.0` in the model, depending on which reader runs first.

[When rxfw is 4, how many packets reached the server?](forwarding.en.md)

![Three of four uplinks match. One PULL_ACK increments the counter. The report sees 1.0 if it reads first or 0.0 if the watchdog clears the counter first.](samples/ackr/ackr.svg)

## Find the missing reply in QCCOM

1. Save the [original TXT file](https://qccom-lab.violetgoldfinch1.chatgpt.site/ack-window.txt). In a new session’s **Log** view, choose **More (⋯)** and **Open log file…**. In **Display**, enable **Echo TX**, set the level to **All** and clear other filters. Turning off Echo TX hides the four uplink requests.
2. Press `Ctrl+F`, enable **Matches only** and search for one term at a time. Use Enter or Shift+Enter to jump between results. The numbers below refer to lines in the file. The view may include a system message as well.

| Search text | Lines | Interpretation |
| --- | --- | --- |
| `PUSH_DATA` | 1, 3, 5, 7 | Four uplink datagrams form the denominator |
| `PUSH_ACK` | 2, 4, 6 | Check both token bytes. Three distinct replies match here |
| `02 10 03` | 5, 6 | Request and reply both carry token `10 03` |
| `02 10 04` | 7 | Only the request appears in this window |
| `PUSH_ACK 02 10 04` | None | No uplink acknowledgment with this token |
| `PULL_ACK` | 9 | Answers the `PULL_DATA` on line 8 with token `20 01` |

Each line shows the gateway direction and only the version, two token bytes and type. For example, `02 10 03 00` and `02 10 03 01` share the two middle bytes. Preserve the spaces when searching. QCCOM separates `TX` and `RX` from the message text. Searching for `_ACK` returns four lines, including the pull reply. These excerpts are for offline inspection only. Do not send them as datagrams.

## Keep the packets and change the timing

| Try a scenario | Matched uplinks | PULL_ACK received | Modeled stat.ackr |
| --- | ---: | ---: | ---: |
| [Original log, status reads first](https://qccom-lab.violetgoldfinch1.chatgpt.site/ackr-en#report) | 3/4 = 75% | 1 | 1.0 |
| [Original log, watchdog reads first](https://qccom-lab.violetgoldfinch1.chatgpt.site/ackr-en#watchdog) | 3/4 = 75% | 1 | 0.0 |
| [Remove all three PUSH_ACK replies](https://qccom-lab.violetgoldfinch1.chatgpt.site/ackr-en#no-push) | 0/4 = 0% | 1 | 1.0 |
| [Acknowledge all four pushes and remove PULL_ACK](https://qccom-lab.violetgoldfinch1.chatgpt.site/ackr-en#no-pull) | 4/4 = 100% | 0 | 0.0 |

The [Semtech protocol](https://github.com/Lora-net/packet_forwarder/blob/d0226eae6e7b6bbaec6117d0d2372bf17819c438/PROTOCOL.TXT#L222-L226) defines `ackr` as the percentage of upstream datagrams acknowledged. In this revision, both the [Wi-Fi](https://github.com/zenghi/lora_8266_4g/blob/37874d25b7f8111a4df6d1c77c55b03a340092eb/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_server.cpp#L115-L159) and [4G](https://github.com/zenghi/lora_8266_4g/blob/37874d25b7f8111a4df6d1c77c55b03a340092eb/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_server.cpp#L184-L220) receive paths skip `PUSH_ACK` and increment the counter on `PULL_ACK`. The [status report](https://github.com/zenghi/lora_8266_4g/blob/37874d25b7f8111a4df6d1c77c55b03a340092eb/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_server.cpp#L308-L344) writes the count and clears it. The [LED watchdog](https://github.com/zenghi/lora_8266_4g/blob/37874d25b7f8111a4df6d1c77c55b03a340092eb/soft/WIFI_4G_LORA_8266/libraries/LED_LORA/led_show.cpp#L61-L98) uses a [getter](https://github.com/zenghi/lora_8266_4g/blob/37874d25b7f8111a4df6d1c77c55b03a340092eb/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_rx_tx.cpp#L261-L274) that clears it too.

Assume a steady connection, a zero initial count, no reads during the window and no further acknowledgments between reads. The [main loop](https://github.com/zenghi/lora_8266_4g/blob/37874d25b7f8111a4df6d1c77c55b03a340092eb/soft/WIFI_4G_LORA_8266/ESP-sc-gway/main/main.ino#L87-L91) processes network events before running the LED logic. If the report is due on the iteration that receives the acknowledgment, the report reads first. Otherwise the watchdog can read and clear the count before a later report. Packet lines alone cannot establish the actual read order.

## Reproduce it locally

Extract the archive and run the [sample script](samples/ackr/check_ackr.py) from its directory with Python 3.8 or later. You can also expand the interactive log, save the current selection and substitute that filename below.

```sh
python3 check_ackr.py ack-window.txt
```

Expect `3/4 (75.00%)`, missing token `10 04` and both timing outcomes. The script reads up to 1 MiB of UTF-8 text in the example format. Use one gateway and one server per window, chronological order and unique uplink tokens. Duplicate replies count once per uplink. A window without uplinks yields `n/a`. In real traces, check window boundaries, status reports sent as uplinks and late replies. The figures alone cannot establish radio packet loss.

We ran the relevant gateway logic with simulated networking and clocks and checked log searches with QCCOM [v1.9.7](https://github.com/zenghi/Qccom/blob/v1.9.7/src/app/logx.rs#L364-L369) and [be9992c](https://github.com/zenghi/Qccom/blob/be9992cb6564bcaddde295ad7d8fec94c72830f5/src/app/logx.rs#L677-L682). We did not connect hardware or run the full desktop UI.

[QCCOM log guide](https://www.zenghi.com/qccom-guides/serial/en/serial-log/) · [Check uplink payload length](rxpk-size.en.md)
