# QC1278 日志里的 `"lsnr":-1` 是 −1 dB 吗？

[English](rxpk-snr.en.md) · [十行模拟日志](samples/snr/uplinks.log) · [256 种字节对照表](samples/snr/bytes.csv)

在这版网关的外部收包路径中，`-1` 是寄存器字节 `FF` 的有符号读数。按 SX1278 的刻度，它对应 **−0.25 dB**。要找到 −1 dB 的例子，请看第 4 行的 `"lsnr":-4`。

## 在 QCCOM 里找到这两行

1. 在 [uplinks.log](samples/snr/uplinks.log) 页面点 **Download raw file**。十行都是合成的 JSON 正文，每行一包，已去掉二进制头。无需串口或网关。
2. 打开 [QCCOM](https://github.com/zenghi/Qccom) 的调试页，用 `Ctrl+O` 打开文件，选择文本视图，清除已有的标签和过滤规则。按 `Ctrl+F`，开启[只看匹配](https://github.com/zenghi/Qccom/blob/6a801024eb5dd85915bf49ce11a085ad438db1ad/docs/USER_GUIDE.zh-CN.md#L330)。
3. 依次替换搜索词。双引号和末尾的英文逗号都是搜索内容。行号按原文件从 1 开始计。

| 搜索词 | 原文件行号 | 匹配到的 lsnr |
| --- | --- | --- |
| `"lsnr":-1` | 2、8、9、10 | −1、−128、−10、−12 |
| `"lsnr":-1,` | 2 | −1 |
| `"lsnr":-4,` | 4 | −4 |

这里用的是[文本搜索](https://github.com/zenghi/Qccom/blob/6a801024eb5dd85915bf49ce11a085ad438db1ad/src/app.rs#L1747-L1761)。本例中 `lsnr` 后面总有逗号。若数值后紧跟右花括号，或存在空格、小数，按文末的方法读取字段。

## 把读数还原成一个字节

打开 **工具箱 → 计算 → 数据转换**。先选输入方式，再替换整个输入框。手上有原始字节就选 **HEX** 输入 `FF`，查看 u8 和 i8 两行。手上只有日志里的十进制数就选 **数字** 输入 `-1`，会看到 `FF`。若在 HEX 模式输入 `-1`，减号被当作分隔符，结果是 `01`。单字节的大小端结果相同。

![同一个 FF 按 u8 读取为 255，按 i8 读取为 −1。上行写 −1，芯片刻度换算为 −0.25 dB，RSSI 的整数修正为 0。](samples/snr/paths.svg)

下表固定 `0x1A = 0x40`，并让驱动两次读取 `0x19` 时取得相同的值。HEX 列是模拟寄存器输入。QCCOM 可核对 u8 和 i8，dB 列用 i8 除以 4，最后两列直接取自日志。

| 行 | 0x19 HEX | u8 | i8 | SNR（dB） | lsnr | rssi |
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

**为什么第 3 行和第 4 行的 rssi 不同？** 这版驱动[再次读取 0x19](https://github.com/zenghi/lora_8266_4g/blob/3a8b4f2bce0927fd3caa6d622344b6327cb43c1d/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_1278.cpp#L792-L832)，只对负值做向零取整的修正。基数为 `-164 + 64 + (64 >> 4) = -96`。FD 的 −3 除以 4 后向零取整为 0，FC 的 −4 得到 −1，所以上报的 rssi 从 −96 变成 −97。正值不会提高它。这里的整数修正不能替代 SNR 的小数读数。

## 什么时候可以除以 4？

- [SX1276/77/78/79 数据手册第 111 页](https://cdn-shop.adafruit.com/product-files/3179/sx1276_77_78_79.pdf#page=111)给出 LoRa 模式的 `RegPktSnrValue`，将 8 位补码解释成有符号数后除以 4，单位为 dB。
- 这份 QC1278 代码先[读取信号参数](https://github.com/zenghi/lora_8266_4g/blob/3a8b4f2bce0927fd3caa6d622344b6327cb43c1d/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_rx_tx.cpp#L286-L298)，在[外部收包路径](https://github.com/zenghi/lora_8266_4g/blob/3a8b4f2bce0927fd3caa6d622344b6327cb43c1d/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_rx_tx.cpp#L119-L130)把有符号原始码[直接写入 lsnr](https://github.com/zenghi/lora_8266_4g/blob/3a8b4f2bce0927fd3caa6d622344b6327cb43c1d/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_rx_tx.cpp#L201-L204)。`rssi` 写入的是 `prssi - rssicorr`。本例使用[全局对象](https://github.com/zenghi/lora_8266_4g/blob/3a8b4f2bce0927fd3caa6d622344b6327cb43c1d/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_rx_tx.cpp#L527)，其中 `rssicorr` 初值为 0，测试路径未改动它。内置传感器分支使用固定值，不适用本表。
- [Packet Forwarder 协议](https://github.com/Lora-net/packet_forwarder/blob/d0226eae6e7b6bbaec6117d0d2372bf17819c438/PROTOCOL.TXT#L145)定义的 `lsnr` 单位已经是 dB。处理其他设备或服务器导出的数据时先确认来源，已换算的读数直接使用。单看整数或小数的写法无法判断单位。

## 换一种 JSON 排版也能找到 −1

在日志目录用 Python 3 运行下面的片段。输入要求为每行一个有效 JSON 对象，`rxpk` 是对象数组，字段名不重复。它查找数值等于 −1 的条目，也能匹配 `-1.0`，会跳过字符串 `"-1"`。数值筛选本身不判断单位。

```python
import json
from decimal import Decimal

with open("uplinks.log", encoding="utf-8-sig") as log:
    for line_no, line in enumerate(log, 1):
        for index, packet in enumerate(json.loads(line, parse_float=Decimal)["rxpk"]):
            if packet.get("lsnr") == -1:
                print(line_no, index, packet.get("tmst"))
```

本例输出 `2 0 2000000`，依次为文件行号、从 0 开始的包序号、`tmst`。把第 2 行单独粘贴到 [QCCOM Lab 载荷核对](https://qccom-lab.violetgoldfinch1.chatgpt.site/rxpk)，`QQ==` 解出字节 `41`。载荷与信号寄存器是两个独立的数据来源。

验证使用模拟寄存器、网关打包函数和 QCCOM 的[转换](https://github.com/zenghi/Qccom/blob/6a801024eb5dd85915bf49ce11a085ad438db1ad/src/toolbox/conv.rs#L85-L104)、日志读取及搜索函数。未运行完整客户端或固件，未测射频硬件。

[官网 HEX 与原文练习](https://www.zenghi.com/qccom-guides/serial/xcom/#compare) · [核对上行时间戳](rxpk-tmst.zh-CN.md) · [核对载荷长度](rxpk-size.zh-CN.md)
