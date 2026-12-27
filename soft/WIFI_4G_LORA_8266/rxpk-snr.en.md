# Does `"lsnr":-1` mean −1 dB in a QC1278 log?

[简体中文](rxpk-snr.zh-CN.md) · [Ten sample lines](samples/snr/uplinks.log) · [All 256 byte values](samples/snr/bytes.csv)

On this gateway’s external receive path, `-1` is the signed reading of register byte `FF`. The SX1278 scale gives **−0.25 dB**. To find the −1 dB example, look for `"lsnr":-4` on line 4.

## Find both records in QCCOM

1. On the [uplinks.log](samples/snr/uplinks.log) page, choose **Download raw file**. Each of the ten lines contains one synthetic JSON body with the binary header removed. No gateway or serial connection is needed.
2. In the [QCCOM](https://github.com/zenghi/Qccom) debug view, press `Ctrl+O` to open the file. Use text view and clear any tag filters and filtering rules. Press `Ctrl+F` and enable [Matches only](https://github.com/zenghi/Qccom/blob/6a801024eb5dd85915bf49ce11a085ad438db1ad/docs/USER_GUIDE.md#L330).
3. Replace the search text with each query below. Include the quotes and any trailing comma. Line numbers refer to the original file, starting at 1.

| Search text | Original lines | Matched lsnr values |
| --- | --- | --- |
| `"lsnr":-1` | 2, 8, 9, 10 | −1, −128, −10, −12 |
| `"lsnr":-1,` | 2 | −1 |
| `"lsnr":-4,` | 4 | −4 |

This is a [text search](https://github.com/zenghi/Qccom/blob/6a801024eb5dd85915bf49ce11a085ad438db1ad/src/app.rs#L1747-L1761). A comma always follows the value in this sample. If the field comes last, contains spaces or uses decimals, use the field comparison at the end of this guide.

## Recover the original byte

Open **Toolbox → Calculators → Data converter**. Choose the mode first, then replace the entire input. For a register byte, select **HEX**, enter `FF` and read the u8 and i8 rows. For a decimal value copied from the log, select **Number** and type `-1` to get `FF`. In HEX mode, `-1` gives `01` because the parser treats the minus sign as a separator. The two byte orders agree for a single byte.

![FF reads as 255 in u8 and −1 in i8. The uplink carries −1, the register scale gives −0.25 dB, and the integer RSSI adjustment is zero.](samples/snr/paths.svg)

The example holds `0x1A` at `0x40` and returns the same byte on both reads of `0x19`. The HEX column gives the simulated register input. Check u8 and i8 in QCCOM, divide i8 by four to calculate dB, then compare the two fields from the log.

| Line | 0x19 HEX | u8 | i8 | SNR (dB) | lsnr | rssi |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 00 | 0 | 0 | 0.00 | 0 | -96 |
| 2 | FF | 255 | -1 | -0.25 | -1 | -96 |
| 3 | FD | 253 | -3 | -0.75 | -3 | -96 |
| 4 | FC | 252 | -4 | -1.00 | -4 | -97 |
| 5 | F8 | 248 | -8 | -2.00 | -8 | -98 |
| 6 | 04 | 4 | 4 | 1.00 | 4 | -96 |
| 7 | 7F | 127 | 127 | 31.75 | 127 | -96 |
| 8 | 80 | 128 | -128 | -32.00 | -128 | -128 |
| 9 | F6 | 246 | -10 | -2.50 | -10 | -98 |
| 10 | F4 | 244 | -12 | -3.00 | -12 | -99 |

**Why does rssi change between lines 3 and 4?** The driver [reads 0x19 again](https://github.com/zenghi/lora_8266_4g/blob/3a8b4f2bce0927fd3caa6d622344b6327cb43c1d/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_1278.cpp#L792-L832). It adjusts RSSI only for negative values, truncating toward zero. The base is `-164 + 64 + (64 >> 4) = -96`. For FD, dividing −3 by 4 and truncating gives zero. For FC, −4 divided by 4 gives −1. The reported rssi drops from −96 to −97. Positive values add nothing. The integer adjustment loses the fractional part of the SNR reading.

## When should you divide by four?

- The [SX1276/77/78/79 datasheet, page 111](https://cdn-shop.adafruit.com/product-files/3179/sx1276_77_78_79.pdf#page=111) describes `RegPktSnrValue` in LoRa mode. Interpret the byte as an 8-bit two’s complement value, then divide by four to obtain dB.
- This QC1278 revision [reads the signal registers](https://github.com/zenghi/lora_8266_4g/blob/3a8b4f2bce0927fd3caa6d622344b6327cb43c1d/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_rx_tx.cpp#L286-L298) and takes the [external packet branch](https://github.com/zenghi/lora_8266_4g/blob/3a8b4f2bce0927fd3caa6d622344b6327cb43c1d/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_rx_tx.cpp#L119-L130). It [writes the signed code directly to lsnr](https://github.com/zenghi/lora_8266_4g/blob/3a8b4f2bce0927fd3caa6d622344b6327cb43c1d/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_rx_tx.cpp#L201-L204). The `rssi` field uses `prssi - rssicorr`. The [global object](https://github.com/zenghi/lora_8266_4g/blob/3a8b4f2bce0927fd3caa6d622344b6327cb43c1d/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_rx_tx.cpp#L527) starts with `rssicorr` set to zero and the tested path leaves it unchanged. The internal sensor branch uses fixed values, so the table does not apply to it.
- The [Packet Forwarder protocol](https://github.com/Lora-net/packet_forwarder/blob/d0226eae6e7b6bbaec6117d0d2372bf17819c438/PROTOCOL.TXT#L145) specifies dB for `lsnr`. Check the source of a device log or server export before converting. Keep readings already expressed in dB as they are. The presence of a decimal point alone cannot establish the units.

## Find −1 across different JSON layouts

Run this Python 3 snippet in the directory containing the log. Each line must contain a valid JSON object with unique keys and an array of packet objects called `rxpk`. Numeric `-1.0` also matches. The string `"-1"` is skipped. Checking a field value alone does not establish its unit.

```python
import json
from decimal import Decimal

with open("uplinks.log", encoding="utf-8-sig") as log:
    for line_no, line in enumerate(log, 1):
        for index, packet in enumerate(json.loads(line, parse_float=Decimal)["rxpk"]):
            if packet.get("lsnr") == -1:
                print(line_no, index, packet.get("tmst"))
```

The output is `2 0 2000000` for the file line, zero-based packet index and `tmst`. Paste just line 2 into the [QCCOM Lab payload checker](https://qccom-lab.violetgoldfinch1.chatgpt.site/rxpk-en). The payload `QQ==` decodes to byte `41`. Payload bytes and signal registers have separate sources.

Checks used simulated registers, the gateway packet builder and QCCOM’s [conversion](https://github.com/zenghi/Qccom/blob/6a801024eb5dd85915bf49ce11a085ad438db1ad/src/toolbox/conv.rs#L85-L104), log loading and search functions. No complete desktop app, firmware or radio hardware was tested.

[HEX and text exercise](https://www.zenghi.com/qccom-guides/serial/en/xcom/#compare) · [Check uplink timestamps](rxpk-tmst.en.md) · [Check payload size](rxpk-size.en.md)
