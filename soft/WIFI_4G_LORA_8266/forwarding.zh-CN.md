# QC1278 报告 rxfw=4，服务器收到了几包？

[English](forwarding.en.md) · [15 行模拟日志](samples/forwarding/windows.txt) · [四事件组合表](samples/forwarding/outcomes.csv) · [离线枚举脚本](samples/forwarding/counts.py)

**仅看这三个计数无法确定。** 这版网关在 Wi-Fi 上连续四次调用本地 UDP 接口成功，或四次都在开始组包时失败，随后生成的状态里都有 `rxnb=4 rxok=4 rxfw=4`。用下面的日志就能找到两者的差别，无需接设备。

![两个窗口的 rxnb、rxok、rxfw 均为 4。AAAA 的四次本地 UDP 调用都成功，BBBB 的四次调用在写入前失败。](samples/forwarding/windows.svg)

## 在 QCCOM 中对照三个窗口

1. 在 [windows.txt](samples/forwarding/windows.txt) 页面点 **Download raw file**。打开 [QCCOM](https://github.com/zenghi/Qccom) 的空白调试会话，切到日志文本视图，选 UTF-8 和全部级别，清除其他过滤规则。
2. 按 `Ctrl+O` 打开文件一次。按 `Ctrl+F`，开启[只看匹配](https://github.com/zenghi/Qccom/blob/6a801024eb5dd85915bf49ce11a085ad438db1ad/docs/USER_GUIDE.zh-CN.md#L330)，依次换用下列搜索词。行号从原文件的第一行起算。
3. 关闭「只看匹配」，把每组末尾的统计行和前面四个事件放在一起读。

| 搜索词 | 文件行号 | 可以确认什么 |
| --- | --- | --- |
| `rxfw=4` | 5、10、15 | 三个窗口都报 4 |
| `rxok=4` | 5、10 | 前两组都读到四份非空载荷 |
| `SEND error!!!` | 6、7、8、9、12 | 第二组报错四次，第三组一次 |
| `NULL` | 13、14 | 分别缺少有效头标志、读到零长度 |
| `local_complete` | 1、2、3、4、11 | 开始组包、完整写入、结束组包均在本地返回成功 |

日志是教学摘要。每组以清零后的计数开始，模拟四个接收事件，随后单独模拟一次成功的状态发送调用。`window`、`event`、`code`、`local_complete` 是练习标注。报错片段按事件归并，统计行从网络状态 JSON 摘出。设备并不会按这套格式逐行打印，实际窗口也没有固定的事件数。

## 第三组为什么是 4、2、4？

| 行 | 事件 | rxnb 增量 | rxok 增量 | rxfw 增量 | 本地 UDP 完成 |
| --- | --- | ---: | ---: | ---: | ---: |
| 11 | A · 本地完成 | 1 | 1 | 1 | 1 |
| 12 | B · beginPacket 失败 | 1 | 1 | 1 | 0 |
| 13 | H · 缺少 ValidHeader | 1 | 0 | 1 | 0 |
| 14 | Z · 长度为零 | 1 | 0 | 1 | 0 |
| 15 | 合计 | 4 | 2 | 4 | 1 |

[接收分支](https://github.com/zenghi/lora_8266_4g/blob/c007c7dc0683a6faba56bd9ede6998f43c671743/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_rx_tx.cpp#L286-L309)进入 `LORA_RX_DONE` 就增加 `cp_nb_rx_rcv`，随后才[读载荷](https://github.com/zenghi/lora_8266_4g/blob/c007c7dc0683a6faba56bd9ede6998f43c671743/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_1278.cpp#L653-L681)。读取返回 0 会提前退出。读到非空载荷时，即使[发送报错](https://github.com/zenghi/lora_8266_4g/blob/c007c7dc0683a6faba56bd9ede6998f43c671743/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_rx_tx.cpp#L243-L251)，仍会继续增加 `cp_nb_rx_ok`。[状态上报](https://github.com/zenghi/lora_8266_4g/blob/c007c7dc0683a6faba56bd9ede6998f43c671743/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_server.cpp#L329-L343)把同一个 `cp_nb_rx_rcv` 填入 `rxnb` 和 `rxfw`。所以这里有两次数据发送尝试，仅一次本地完成。

## 同一个报告能对应多少种情况？

把上表的四种事件加上 W（写入长度不足）、E（结束组包失败）和 C（[单独的 CRC 错误分支](https://github.com/zenghi/lora_8266_4g/blob/c007c7dc0683a6faba56bd9ede6998f43c671743/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_1278.cpp#L759-L769)）。W 和 E 的三个计数增量与 B 相同，C 的三个增量都是 0。[短写后代码仍会调用 endPacket](https://github.com/zenghi/lora_8266_4g/blob/c007c7dc0683a6faba56bd9ede6998f43c671743/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_server.cpp#L49-L68)，因此看到报错也不能断定没有发出任何字节。

下载 [counts.py](samples/forwarding/counts.py)，在所在目录用 Python 3.8 或以上版本运行。第一条按报告查所有可能，第二条给出已知事件的本地完成数，再查相同报告的其他组合。

```sh
python3 counts.py 4 4 4
python3 counts.py --events ABHZ
```

| 报告 rxnb / rxok / rxfw | 组合数 | 本地完成 0 次 | 1 次 | 2 次 | 3 次 | 4 次 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 4 / 4 / 4 | 256 | 81 | 108 | 54 | 12 | 1 |
| 4 / 2 / 4 | 384 | 216 | 144 | 24 | 0 | 0 |

[完整表](samples/forwarding/outcomes.csv)覆盖七种事件组成的全部 2,401 个有序四事件序列，共 15 种报告。`complete_0` 到 `complete_4` 统计对应的序列数。事件没有分配概率，不能用 81 除以 256 估计现场失败率。

## 没有 SEND error!!! 就能放心吗？

再看一个**独立的蜂窝网络模拟**。非 MiFi 模式、无 Wi-Fi、服务器端口 1700，蜂窝模块还在初始化。四份非空载荷到达时，[模块发送函数](https://github.com/zenghi/lora_8266_4g/blob/c007c7dc0683a6faba56bd9ede6998f43c671743/soft/WIFI_4G_LORA_8266/libraries/AT_4G/AT_4G.cpp#L309-L332)都在写串口前返回失败。[网关调用方](https://github.com/zenghi/lora_8266_4g/blob/c007c7dc0683a6faba56bd9ede6998f43c671743/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_server.cpp#L38-L46)忽略返回值并返回 1，所以数据路径没有打印 `SEND error!!!`。[先处理接收，再推进蜂窝连接](https://github.com/zenghi/lora_8266_4g/blob/c007c7dc0683a6faba56bd9ede6998f43c671743/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_server.cpp#L381-L399)。模拟第四次接收后连接就绪，首份状态报告仍是 4、4、4。这个例子不计入上面的 Wi-Fi 表。

在另一份[三行对照日志](samples/forwarding/probes.log)中，数据尝试结束后，三个场景都使用可用的 Wi-Fi 发送状态。搜 `send_error=0`，AAAA 和 IIII 都匹配。只有 AAAA 的 `wifi_complete=4`。IIII 代表四次调用仍在初始化的模块，数据写入次数为 0。这些标注来自测试观察。

## 回到真实日志

- [协议](https://github.com/Lora-net/packet_forwarder/blob/d0226eae6e7b6bbaec6117d0d2372bf17819c438/PROTOCOL.TXT#L222-L225)把 `rxfw` 定义为转发包数，其他网关需核对自己的实现。此版本在调用发送前就清零计数。状态报告丢失时，即使下一份全为 0，也应把缺失时段标成未知。
- 按网关标识和校正后的时间范围查服务器入口日志。检查 `rxpk` 里的数据记录，用业务序号核对重发与缺号。[状态报告本身也用 PUSH_DATA](https://github.com/zenghi/lora_8266_4g/blob/c007c7dc0683a6faba56bd9ede6998f43c671743/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_server.cpp#L319-L331)，只含 `stat` 的报文要单独统计。
- 要核对传输确认，另用[九行确认率练习](ackr.zh-CN.md)或 [QCCOM Lab](https://qccom-lab.violetgoldfinch1.chatgpt.site/ackr#report) 配对请求与回复。匹配到回复仍需结合服务端日志判断业务处理结果。

本例隔离运行网关接收、发送和统计函数，以及 QCCOM 的日志解析和搜索函数。外设、时钟和网络调用均为模拟，未运行完整客户端或固件，未测试真实链路。

[官网日志练习](https://www.zenghi.com/qccom-guides/serial/serial-log/#example) · [筛选信噪比](rxpk-snr.zh-CN.md)
