# QC1278 日志中搜到六个 stat，有几份网关报告？

[English](stat.en.md) · [六行日志](samples/stat/bodies.txt) · [在线逐行切换空格](https://qccom-lab.violetgoldfinch1.chatgpt.site/stat#split-8-report) · [下载四份日志和脚本](https://qccom-lab.violetgoldfinch1.chatgpt.site/stat.zip)

**三份。** 看前两行的字段位置。第 1 行的 `rxpk[0].stat` 是包内状态码，这版[组包函数](libraries/lora_1278/lora_rx_tx.cpp#L146-L154)把它写成 `1`。第 2 行的顶层 `stat` 对象才是[网关报告](libraries/lora_1278/lora_server.cpp#L319-L331)，里面有 `time`。要统计报告，数顶层对象。

## 用 QCCOM 复现漏掉的第 4 行

在 [bodies.txt](samples/stat/bodies.txt) 页面点 **Download raw file**。打开 [QCCOM](https://github.com/zenghi/Qccom) 的空白日志视图，选 UTF-8 文本和全部级别，清除其他筛选。按 `Ctrl+O` 打开文件一次。按 `Ctrl+F`，开启[只看匹配](https://github.com/zenghi/Qccom/blob/0bf59a7d779f88e76e70acfa3882378cd6baf49d/docs/USER_GUIDE.zh-CN.md#L330)，依次替换下表中的搜索词，保留英文双引号和空格。

另开空白会话，换用 [one-space.txt](samples/stat/one-space.txt)。它只在第 4 行的 `"stat":` 后加了一个空格。两份文件逐行解析出的 JSON 值完全相同。以下行号从原文件第一行起算，不计界面提示。

| 搜索词 | 原始六行 | 加一个空格后 |
| --- | --- | --- |
| `"stat":` | 1–6 | 1–6 |
| `"stat":1` | 1、3、5 | 1、3、5 |
| `"stat":{` | 2、4、6 | 2、6 |
| `"stat": {` | 无 | 4 |
| `"time":` | 2、4、6 | 2、4、6 |

最后一个词只在这组样例中刚好找全报告。其他日志的上行包也可能带时间。再试 [spaced.txt](samples/stat/spaced.txt)，六个冒号后都加了空格，搜 `"stat":{` 将一行也找不到。

## 命中行数、出现次数和报告数

把每次试验的两个 JSON 正文[人工合成一行](samples/stat/paired.txt)，同一行同时有 `rxpk` 和 `stat`。搜 `"stat":` 会保留 **3 行**，词出现 **6 次**，其中 **3 份**是报告。[在线对照](https://qccom-lab.violetgoldfinch1.chatgpt.site/stat#paired-0-all)。这种排版只用于检索练习，网关在本次试验中分开发送两份正文。

将 [summarize.py](samples/stat/summarize.py) 和日志下载到同一目录。用 Python 3.8 或以上版本运行，无需额外依赖。

~~~sh
python3 summarize.py bodies.txt
python3 summarize.py one-space.txt
python3 summarize.py spaced.txt
python3 summarize.py paired.txt
~~~

四次末行相同，均为 `reports=3 packets=3 packet_stat_fields=3`。脚本分别统计顶层报告、数组里的包、带状态字段的包。它按记录计数，保留重复内容。输入要求每个非空行是一个 UTF-8 JSON 对象，键名在各自对象内唯一。先去掉日志前缀和二进制包头。

## 可以借下一行的时间给包补日期吗？

[报文表](samples/stat/cases.csv)对应原始六行。A、B、C 是三次独立模拟，每次都提供一个校时输入和一个微秒计数。

| 试验 · 原始行号 | 模拟 NTP 输入（UTC） | 包内 tmst（微秒） | 报告 stat.time 原文 |
| --- | --- | ---: | --- |
| A · 1、2 | 2026-12-31 15:59:59 | 125000 | 2026-12-31 23:59:59 CET |
| B · 3、4 | 2026-12-31 16:00:00 | 125000 | 2027-01-01 00:00:00 CET |
| C · 5、6 | 2026-12-31 16:00:00 | 875000 | 2027-01-01 00:00:00 CET |

搜 `"tmst":125000` 找出第 1、3 行。A、B 的上行正文逐字节相同，报告年份却变了。再搜 `2027-01-01` 看第 4、6 行。B、C 的报告完全相同，包内计数却不同。此版上行包只写入[取自 micros() 的计数](libraries/lora_1278/lora_rx_tx.cpp#L235-L251)，没有 `time` 或 `tmms`。需要日期时，请找能独立关联到该包的 UTC 记录，另列服务器接收时间。行序不足以建立这种关联。

## 报告时间合理，能确认校时成功吗？

这版 Wi-Fi [校时函数](libraries/lora_1278/lora_server.cpp#L262-L302)按[时区常量](libraries/lora_1278/lora_server.h#L34-L44)加八小时，报告固定拼上 CET。若把 B 的后缀当作冬季 UTC+1，会算出 23:00 UTC，比模拟输入晚七小时。[协议](https://github.com/Lora-net/packet_forwarder/blob/d0226eae6e7b6bbaec6117d0d2372bf17819c438/PROTOCOL.TXT#L218)要求使用 UTC。应保留报告原文，用独立的 UTC 参考核对本机版本与校时路径。

[首次进入 Wi-Fi 分支](libraries/lora_1278/lora_server.cpp#L432-L447)时，校时返回非零才设置时钟，两条路径都会上报。另做两次独立的首报试验，固定其余字段。

- 模拟 NTP 回复给出 B 的 UTC 时间，等待共 10 毫秒。
- 模拟时钟预先设为 2026-12-31 23:59:57，NTP 无回复。等待共 3,510 毫秒，已有时钟走过三个整秒。

两份报告正文与第 4 行逐字节相同。仅凭报告无法判断这次校时是否成功，还需核对该次校时返回值或请求与回复。等待时间来自模拟的延时函数。

**实测范围。** Linux 下运行抽取的 QC1278 函数及 QCCOM 日志读取、筛选函数。原始六行来自模拟发送缓冲区，每次另有一条无 JSON 的 12 字节 PULL_DATA。坐标为固件常量，测试把 VERSION_NUM 设为 0。示例不含真实设备、定位或抓包数据。未运行完整客户端或固件，未联网发包。

[官网日志练习](https://www.zenghi.com/qccom-guides/serial/serial-log/#example) · [计数回绕](rxpk-tmst.zh-CN.md) · [核对转发计数](forwarding.zh-CN.md)
