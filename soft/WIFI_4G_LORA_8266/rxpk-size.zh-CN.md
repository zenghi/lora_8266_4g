# QC1278 网关上报了 8 个字符，为什么 size 只有 4？

简体中文 · [English](rxpk-size.en.md) · [在线核对](https://qccom-lab.violetgoldfinch1.chatgpt.site/rxpk) · [下载三条合成样本](https://qccom-lab.violetgoldfinch1.chatgpt.site/rxpk.json)

`rxpk[0].size` 记录网关交给编码器的字节数。`rxpk[0].data` 是这些字节的 Base64 文本。下面只摘取 JSON 中的两个字段，省略了[前面的 12 字节二进制头](https://github.com/zenghi/lora_8266_4g/blob/ed14cb1bd72d613e475a70c3c29eb716034ba4be/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_rx_tx.cpp#L138-L153)和其他元数据。`AAECAw==` 恰好还原为 4 字节，开头的 `00` 也要算进去。

```json
{"rxpk":[{"size":4,"data":"AAECAw=="}]}
```

![同为 8 个 Base64 字符，末尾有两个、一个、零个等号时，分别解出 4、5、6 个字节。](rxpk-size.svg)

| `data` | HEX | `size` |
| --- | --- | ---: |
| `AAECAw==` | `00 01 02 03` | 4 |
| `AAECAwQ=` | `00 01 02 03 04` | 5 |
| `AAECAwQF` | `00 01 02 03 04 05` | 6 |

[网关打包函数](https://github.com/zenghi/lora_8266_4g/blob/ed14cb1bd72d613e475a70c3c29eb716034ba4be/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_rx_tx.cpp#L201-L214)用同一个 `messageLength` 填写 `size` 并限定编码长度。[编码器](https://github.com/zenghi/lora_8266_4g/blob/ed14cb1bd72d613e475a70c3c29eb716034ba4be/soft/WIFI_4G_LORA_8266/libraries/gBase64/gBase64.cpp#L13-L49)每 3 字节输出 4 个字符。对这里的标准 Base64，字符数除以 4，再乘 3，减去末尾等号数，就得到原始字节数。第一行是 `8 ÷ 4 × 3 − 2 = 4`。

## 在 QCCOM 里复核

1. 按 `Ctrl+Shift+B` 打开[工具箱](https://github.com/zenghi/Qccom/blob/bee8f86a5242a844a7f24499effbebb0876124b0/docs/USER_GUIDE.zh-CN.md?plain=1#L448-L469)，在「计算」中选「数据转换」。选择 **Base64** 输入，全选并粘贴 `AAECAw==`。保留等号，去掉引号。网页接受 JSON，桌面工具这里只填 `data` 的值。
2. 对照 HEX 行和下方的字节数。选择 **HEX** 后，[输入框会自动转换已有内容](https://github.com/zenghi/Qccom/blob/bee8f86a5242a844a7f24499effbebb0876124b0/src/app/toolbox.rs#L850-L930)。检查 Base64 输出是否还原为原文。无需连接网关或发送数据。
3. 再做一次[文字与 HEX 对照](https://www.zenghi.com/qccom-guides/serial/xcom/)。关闭 GBK，先在 **HEX** 模式输入 `A5 00 5A`，得到 3 字节和 `pQBa`。切换到 **文字** 后，重新全选并粘贴同样的 `A5 00 5A`，保留两个半角空格，不加换行。这次得到 8 字节和 `QTUgMDAgNUE=`。

## 长度一致，原包就完整吗？

在[在线实验](https://qccom-lab.violetgoldfinch1.chatgpt.site/rxpk)中依次试「长度不符」和「64 / 65 B」。

- **长度不符。** `size=5` 配上 `AAECAw==`，实际只有 4 字节。先核对字段是否来自同一条记录，复制时是否丢了字符。QCCOM 的[解码函数](https://github.com/zenghi/Qccom/blob/bee8f86a5242a844a7f24499effbebb0876124b0/src/toolbox/conv.rs#L113-L151)遇到首个 `=` 就停止。网页还会重新编码并比对原文，拒绝多余字符或缺少必要填充的输入。
- **同长、内容不同。** 将第一条的 `data` 换成 `AAECBA==`。长度仍为 4，最后一个字节却从 `03` 变为 `04`。需要对照具体字节。
- **只读到前 64 字节。** 这版网关的 [receivePkt](https://github.com/zenghi/lora_8266_4g/blob/ed14cb1bd72d613e475a70c3c29eb716034ba4be/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_1278.cpp#L653-L683) 使用 [PAYLOAD_LENGTH = 64](https://github.com/zenghi/lora_8266_4g/blob/ed14cb1bd72d613e475a70c3c29eb716034ba4be/soft/WIFI_4G_LORA_8266/libraries/lora_1278/SX1278_REG.h#L23-L24)。当接收计数大于 64 时，代码打印 `over data`，只读取 64 字节。[读出的长度](https://github.com/zenghi/lora_8266_4g/blob/ed14cb1bd72d613e475a70c3c29eb716034ba4be/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_rx_tx.cpp#L289-L298)传给打包函数。模拟计数 64 和 65 且前 64 字节相同时，两条记录的 `size` 都是 64，`data` 都是相同的 88 个字符。若预期更长，先核对固件版本和接收日志。此限制仅针对上述接收路径。

本例在电脑上用模拟寄存器和 FIFO 运行网关接收、打包函数，并用 QCCOM [v1.9.7](https://github.com/zenghi/Qccom/blob/bee8f86a5242a844a7f24499effbebb0876124b0/src/toolbox/conv.rs) 和 [6f5444b](https://github.com/zenghi/Qccom/blob/6f5444bdfcbee8bfb3db2e705c2c229cb6efd284/src/toolbox/conv.rs) 的转换函数交叉验证。样本只展示两个字段，不代表真实 LoRaWAN 帧。未连接实板、运行桌面界面或测试网络送达。

[查看 QC1278 启动日志](serial-log.zh-CN.md) · [QCCOM 官网](https://www.zenghi.com/)
