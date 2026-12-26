# Why does QC1278 report size 4 for eight Base64 characters?

[简体中文](rxpk-size.zh-CN.md) · English · [Try the checker](https://qccom-lab.violetgoldfinch1.chatgpt.site/rxpk-en) · [Download three synthetic records](https://qccom-lab.violetgoldfinch1.chatgpt.site/rxpk.json)

`rxpk[0].size` counts the bytes the gateway passes to its encoder. `rxpk[0].data` holds their Base64 representation. The excerpt omits the [12-byte binary header](https://github.com/zenghi/lora_8266_4g/blob/ed14cb1bd72d613e475a70c3c29eb716034ba4be/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_rx_tx.cpp#L138-L153) and other fields. Here, `AAECAw==` decodes to exactly four bytes, including the leading `00`.

```json
{"rxpk":[{"size":4,"data":"AAECAw=="}]}
```

![Three eight-character Base64 strings with two, one or zero padding characters produce four, five or six bytes.](rxpk-size.svg)

| `data` | HEX | `size` |
| --- | --- | ---: |
| `AAECAw==` | `00 01 02 03` | 4 |
| `AAECAwQ=` | `00 01 02 03 04` | 5 |
| `AAECAwQF` | `00 01 02 03 04 05` | 6 |

[The gateway](https://github.com/zenghi/lora_8266_4g/blob/ed14cb1bd72d613e475a70c3c29eb716034ba4be/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_rx_tx.cpp#L201-L214) uses the same `messageLength` for the `size` field and the encoder input. [The encoder](https://github.com/zenghi/lora_8266_4g/blob/ed14cb1bd72d613e475a70c3c29eb716034ba4be/soft/WIFI_4G_LORA_8266/libraries/gBase64/gBase64.cpp#L13-L49) turns each three-byte group into four characters. For this standard Base64 format, divide the character count by four, multiply by three and subtract the number of trailing equals signs. The first row gives `8 ÷ 4 × 3 − 2 = 4`.

## Reproduce the result in QCCOM

1. Press `Ctrl+Shift+B` to open the [Toolbox](https://github.com/zenghi/Qccom/blob/bee8f86a5242a844a7f24499effbebb0876124b0/docs/USER_GUIDE.md?plain=1#L442-L463). Under **Calculators**, open **Data converter**. Select **Base64** and replace the input with `AAECAw==`. Keep the padding and omit the quotes. The web checker takes JSON. The desktop converter takes just the value of `data`.
2. Compare the HEX row and the byte count with the table. Select **HEX**. [QCCOM converts the current input](https://github.com/zenghi/Qccom/blob/bee8f86a5242a844a7f24499effbebb0876124b0/src/app/toolbox.rs#L850-L930) when you switch modes. Check that the Base64 output matches the original. No gateway or transmission is required.
3. Try [hex versus text](https://www.zenghi.com/qccom-guides/serial/en/xcom/). With GBK off, select **HEX** and paste `A5 00 5A` to get three bytes and `pQBa`. Switch to **Text** and replace the converted input with the literal string `A5 00 5A` again. Keep both spaces and omit the newline. You now have eight bytes and `QTUgMDAgNUE=`.

## Can matching lengths hide missing bytes?

Open the [checker](https://qccom-lab.violetgoldfinch1.chatgpt.site/rxpk-en) and try **Mismatch** and **64 / 65 B**.

- **Wrong length.** Pair `size=5` with `AAECAw==`. Only four bytes decode. First check that both fields came from the same record and that the copy is complete. QCCOM’s [decoder](https://github.com/zenghi/Qccom/blob/bee8f86a5242a844a7f24499effbebb0876124b0/src/toolbox/conv.rs#L113-L151) stops at the first `=`. The web exercise also re-encodes the result and checks it against the input, rejecting extra characters and missing required padding.
- **Same length, different bytes.** Change the first record’s `data` to `AAECBA==`. The length is still four, but the last byte changes from `03` to `04`. Compare the bytes themselves.
- **Only the first 64 bytes were read.** In this revision [receivePkt](https://github.com/zenghi/lora_8266_4g/blob/ed14cb1bd72d613e475a70c3c29eb716034ba4be/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_1278.cpp#L653-L683) uses [PAYLOAD_LENGTH = 64](https://github.com/zenghi/lora_8266_4g/blob/ed14cb1bd72d613e475a70c3c29eb716034ba4be/soft/WIFI_4G_LORA_8266/libraries/lora_1278/SX1278_REG.h#L23-L24). When the receive count exceeds 64, it prints `over data` and reads only 64 bytes. [That count](https://github.com/zenghi/lora_8266_4g/blob/ed14cb1bd72d613e475a70c3c29eb716034ba4be/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_rx_tx.cpp#L289-L298) goes to the packet builder. Simulated counts of 64 and 65 with identical first 64 bytes both give `size=64` and the same 88-character `data`. If you expected more, check the firmware revision and receive log. This limit is specific to the receive path shown here.

We ran the gateway receive and packet-building functions with simulated registers and FIFO, then checked the results with conversion functions from QCCOM [v1.9.7](https://github.com/zenghi/Qccom/blob/bee8f86a5242a844a7f24499effbebb0876124b0/src/toolbox/conv.rs) and [6f5444b](https://github.com/zenghi/Qccom/blob/6f5444bdfcbee8bfb3db2e705c2c229cb6efd284/src/toolbox/conv.rs). These synthetic excerpts show just two fields. We did not test real LoRaWAN frames, hardware, the desktop UI or network delivery.

[QC1278 boot log (Chinese)](serial-log.zh-CN.md) · [QCCOM website](https://www.zenghi.com/en/)
