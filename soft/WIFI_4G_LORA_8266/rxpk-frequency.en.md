# Where does the QC1278 uplink get 478.100000 MHz?

[简体中文](rxpk-frequency.zh-CN.md) · [Change the sample input](https://qccom-lab.violetgoldfinch1.chatgpt.site/freq-en#478125000) · [Download the offline kit](https://qccom-lab.violetgoldfinch1.chatgpt.site/qc1278-freq.zip)

In gateway revision [72806bd](https://github.com/zenghi/lora_8266_4g/commit/72806bd74fed8d6a698d92259eefb73fd653e1b4), the receive driver computes a frequency word from the configuration. The packet builder writes `rxpk[].freq` from a constant. **An uplink reporting 478.100000 MHz cannot confirm the receiver setting or the physical frequency.** The default receive setting happens to be 478100000 Hz, so testing only the default hides the difference.

![An input of 478125000 Hz gives FRF bytes 77 88 00. A separate constant produces the reported 478.100000 MHz.](samples/freq/paths.svg)

## Check the three bytes in QCCOM

Try a synthetic input of `478125000` Hz. With the nominal 32 MHz clock, the driver computes the frequency word FRF as `floor(478125000 × 524288 / 32000000)`. The result is `7833600`. In register order 0x06, 0x07 and 0x08, the bytes are `77 88 00`.

1. Open **Toolbox** and select **Data converter** under **Calculators**.
2. Choose **HEX** for **Input** and replace the existing text with `00 77 88 00`. The leading `00` pads the value to 32 bits for display. With just three bytes, the table omits the u32 row.
3. In **As numbers (from the first byte)**, find **u32**. Read `7833600` in the rightmost **Big-endian** column. If you see `8943360`, you are reading the little-endian column. No device or transmission is required.

Convert back using `7833600 × 32000000 / 524288 = 478125000` Hz. The word represents the input exactly, yet the reported value is **25000 Hz lower**. That rules out register rounding in this case. To tell a constant from truncation to 0.1 MHz, try a second pair of inputs.

## Two boundaries, one hertz apart in each pair

| Input Hz | FRF bytes, high to low | If the input were truncated to 0.1 MHz | Packet builder output MHz |
| ---: | --- | ---: | ---: |
| [478125061](https://qccom-lab.violetgoldfinch1.chatgpt.site/freq-en#478125061) | 77 88 00 | 478.100000 | 478.100000 |
| [478125062](https://qccom-lab.violetgoldfinch1.chatgpt.site/freq-en#478125062) | 77 88 01 | 478.100000 | 478.100000 |
| [478199999](https://qccom-lab.violetgoldfinch1.chatgpt.site/freq-en#478199999) | 77 8C CC | 478.100000 | 478.100000 |
| [478200000](https://qccom-lab.violetgoldfinch1.chatgpt.site/freq-en#478200000) | 77 8C CC | 478.200000 | 478.100000 |

- **The first pair crosses an FRF step.** Each step is 61.03515625 Hz. All 62 integer inputs from 478125000 through 478125061 map to the same word. One more hertz changes the low byte from 00 to 01.
- **The second pair crosses a 0.1 MHz boundary.** The register bytes stay the same. Truncating the input would change the reported value. The literal in the actual call stays fixed. The third column is hypothetical.

## Follow the values in the source

- The receiver reads [MYFREQ](https://github.com/zenghi/lora_8266_4g/blob/72806bd74fed8d6a698d92259eefb73fd653e1b4/soft/WIFI_4G_LORA_8266/libraries/wps_www_server/wps_www_server.cpp#L108-L119) into `lora_freq`. [Service startup](https://github.com/zenghi/lora_8266_4g/blob/72806bd74fed8d6a698d92259eefb73fd653e1b4/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_server.cpp#L482-L492) calls [begin with arguments](https://github.com/zenghi/lora_8266_4g/blob/72806bd74fed8d6a698d92259eefb73fd653e1b4/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_1278.cpp#L547-L584), replacing the initial member value. [setFreq](https://github.com/zenghi/lora_8266_4g/blob/72806bd74fed8d6a698d92259eefb73fd653e1b4/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_1278.cpp#L96-L102) widens the input to 64 bits before shifting left by 19 bits.
- [Line 155 of the packet builder](https://github.com/zenghi/lora_8266_4g/blob/72806bd74fed8d6a698d92259eefb73fd653e1b4/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_rx_tx.cpp#L148-L158) passes `478100000 / 100000`, which yields 4781. [get_freq](https://github.com/zenghi/lora_8266_4g/blob/72806bd74fed8d6a698d92259eefb73fd653e1b4/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_rx_tx.cpp#L71-L95) writes one fractional digit and appends five zeros. A JSON viewer may display the same number as 478.1.
- The [protocol](https://github.com/Lora-net/packet_forwarder/blob/d0226eae6e7b6bbaec6117d0d2372bf17819c438/PROTOCOL.TXT#L132-L138) defines `freq` as the receive center frequency in MHz. Check the firmware revision and field assignment on your own gateway. This walkthrough covers the uplink path in this snapshot only.

## Reproduce offline

Save [qc1278_frequency.py](samples/freq/qc1278_frequency.py) and run it with Python 3.9 or later. The first command prints nine examples and checks the word boundaries over 400,001 integer inputs. The second creates a new CSV for comparison with the [reference table](samples/freq/comparison.csv). If you have a local checkout, replace the path in the last command with its root to check specific lines in eight source files.

```sh
python3 qc1278_frequency.py
python3 qc1278_frequency.py --csv my-comparison.csv
python3 qc1278_frequency.py --source-root ./lora_8266_4g
```

Checks used gateway source extracts, simulated register writes and QCCOM numeric conversion code. No complete firmware, desktop application or RF measurement was involved. These inputs are for offline analysis only.

[QCCOM website](https://www.zenghi.com/en/) · [Check uplink lengths](rxpk-size.en.md) · [Check acknowledgments](ackr.en.md)
