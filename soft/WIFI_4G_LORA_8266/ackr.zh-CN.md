# QC1278 的 ackr 是 0.0，四个上行包都没收到确认吗？

简体中文 · [English](ackr.en.md) · [切换读取顺序](https://qccom-lab.violetgoldfinch1.chatgpt.site/ackr#watchdog) · [下载样本与 Python 脚本](https://qccom-lab.violetgoldfinch1.chatgpt.site/qc1278-ackr.zip)

[九行合成日志](samples/ackr/ack-window.txt)里有 4 个 `PUSH_DATA`，其中 3 个收到了匹配的 `PUSH_ACK`。**这一小段日志的上行确认率是 75%。** 在网关源码 `37874d2` 中，状态字段 `stat.ackr` 写入的是上次清零后处理的 `PULL_ACK` 次数。相同的九行日志，读取顺序不同，模拟上报值可以是 `1.0`，也可以是 `0.0`。

[报告写着 rxfw=4，怎样核实本地发送和服务器收包？](forwarding.zh-CN.md)

![四个上行包中只有 10 04 未匹配。一次 PULL_ACK 把计数加到 1。上报先读时为 1.0，看门狗先读并清零后为 0.0。](samples/ackr/ackr.svg)

## 用 QCCOM 找到缺少确认的那一条

1. 保存[原始 TXT](https://qccom-lab.violetgoldfinch1.chatgpt.site/ack-window.txt)。在新会话的日志视图中，从「更多（⋯）」选「打开日志文件…」。在「显示」中开启「发送回显」，级别选「全部」，清除其他过滤规则。关闭发送回显会隐藏四条上行请求。
2. 按 `Ctrl+F`，开启「只看匹配」，每次搜索表中一个词。按 Enter 或 Shift+Enter 前后跳转。下表用原始文件行号，界面可能另有系统提示。

| 搜索正文 | 文件行号 | 说明 |
| --- | --- | --- |
| `PUSH_DATA` | 1、3、5、7 | 上行数据报，分母为 4 |
| `PUSH_ACK` | 2、4、6 | 逐一核对两个 token 字节，本例匹配 3 个 |
| `02 10 03` | 5、6 | 请求和回复的 token 都是 `10 03` |
| `02 10 04` | 7 | 窗口内只有请求 |
| `PUSH_ACK 02 10 04` | 无 | 没有找到这个 token 的上行确认 |
| `PULL_ACK` | 9 | 回复第 8 行的 `PULL_DATA`，token 是 `20 01` |

日志从网关一侧记录，每行只列版本、两个 token 字节和类型。例如 `02 10 03 00` 与 `02 10 03 01` 的中间两字节相同。保留字节间的空格，按正文搜索，方向 `TX` 和 `RX` 会被单独解析。单搜 `_ACK` 会得到四行，其中一行属于拉取请求。这些片段仅供离线阅读，请勿作为完整数据报发送。

## 保持报文不变，只换读取时机

| 试一下 | 上行匹配率 | 收到的 PULL_ACK | 模拟 stat.ackr |
| --- | ---: | ---: | ---: |
| [原始九行，上报先读](https://qccom-lab.violetgoldfinch1.chatgpt.site/ackr#report) | 3/4 = 75% | 1 | 1.0 |
| [原始九行，看门狗先读](https://qccom-lab.violetgoldfinch1.chatgpt.site/ackr#watchdog) | 3/4 = 75% | 1 | 0.0 |
| [移除三个 PUSH_ACK](https://qccom-lab.violetgoldfinch1.chatgpt.site/ackr#no-push) | 0/4 = 0% | 1 | 1.0 |
| [四个上行都确认，移除 PULL_ACK](https://qccom-lab.violetgoldfinch1.chatgpt.site/ackr#no-pull) | 4/4 = 100% | 0 | 0.0 |

[Semtech 协议](https://github.com/Lora-net/packet_forwarder/blob/d0226eae6e7b6bbaec6117d0d2372bf17819c438/PROTOCOL.TXT#L222-L226)把 `ackr` 定义为得到确认的上行数据报百分比。这版网关的 [Wi-Fi](https://github.com/zenghi/lora_8266_4g/blob/37874d25b7f8111a4df6d1c77c55b03a340092eb/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_server.cpp#L115-L159) 和 [4G](https://github.com/zenghi/lora_8266_4g/blob/37874d25b7f8111a4df6d1c77c55b03a340092eb/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_server.cpp#L184-L220) 接收分支都会跳过 `PUSH_ACK`，收到 `PULL_ACK` 才增加计数。[状态上报](https://github.com/zenghi/lora_8266_4g/blob/37874d25b7f8111a4df6d1c77c55b03a340092eb/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_server.cpp#L308-L344)将计数写入字段后清零。[LED 看门狗](https://github.com/zenghi/lora_8266_4g/blob/37874d25b7f8111a4df6d1c77c55b03a340092eb/soft/WIFI_4G_LORA_8266/libraries/LED_LORA/led_show.cpp#L61-L98)使用的[读取函数](https://github.com/zenghi/lora_8266_4g/blob/37874d25b7f8111a4df6d1c77c55b03a340092eb/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_rx_tx.cpp#L261-L274)也会清零。

本例假定稳态、初值为零、窗口内无中途读取、两次读取之间没有新确认。[主循环](https://github.com/zenghi/lora_8266_4g/blob/37874d25b7f8111a4df6d1c77c55b03a340092eb/soft/WIFI_4G_LORA_8266/ESP-sc-gway/main/main.ino#L87-L91)先处理网络，再运行 LED 逻辑。如果收到确认的这一轮正好到上报时间，上报先读。若尚未到期，看门狗可能先取走计数，下一次上报才读到零。仅有报文日志无法判定实际的读取顺序。

## 在本地复核

解压样本包，在解压目录用 Python 3.8 或以上版本运行[示例脚本](samples/ackr/check_ackr.py)。也可从互动页展开日志，保存当前组合，替换命令中的文件名。

```sh
python3 check_ackr.py ack-window.txt
```

默认样本应显示 `3/4 (75.00%)`，缺少 `10 04`，并列出两种读取时机的结果。脚本只读本例格式的 UTF-8 文本，最多 1 MiB。每个窗口限定一台网关、一个服务端，按时间排列，上行 token 不重复。相同上行的重复确认只算一次。没有上行时显示 `n/a`。实际排查还应核对时间窗口、状态上报自身产生的上行与迟到回复。仅凭这些数字不能判断无线丢包率。

已用模拟网络和时钟隔离运行上述网关逻辑，并用 QCCOM [v1.9.7](https://github.com/zenghi/Qccom/blob/v1.9.7/src/app/logx.rs#L364-L369) 和 [be9992c](https://github.com/zenghi/Qccom/blob/be9992cb6564bcaddde295ad7d8fec94c72830f5/src/app/logx.rs#L677-L682) 的日志处理逻辑核对搜索结果。未连接设备或运行完整桌面界面。

[官网日志教程](https://www.zenghi.com/qccom-guides/serial/serial-log/) · [核对上行字节数](rxpk-size.zh-CN.md)
