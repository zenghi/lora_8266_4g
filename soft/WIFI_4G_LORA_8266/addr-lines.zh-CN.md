# QC1278 日志中有两处 ADDR=，为什么 QCCOM 只计一次？

[English](addr-lines.en.md) · [切换分隔符](https://qccom-lab.violetgoldfinch1.chatgpt.site/addr#lf-none) · [离线包](https://qccom-lab.violetgoldfinch1.chatgpt.site/addr.zip)

先看原始字节里 **两段之间** 和 **第二段末尾** 有没有 `0A`。在下面的短文本实验里，`ADDR=` 标签统计已经结束的匹配行。同一行出现两次只计一次。没收完的末行可以看见，却还没计入。

## 复现一次 51 字节的比较

在[样例目录](samples/addr-lines)下载 [check_addr.py](samples/addr-lines/check_addr.py) 和 [matrix.tsv](samples/addr-lines/matrix.tsv)，放在同一个目录。使用 Python 3.9 或更新版，仅需标准库。也可以从上方实验页下载当前的 `.log`。

```sh
python3 check_addr.py --check
python3 check_addr.py --between lf --end none --save sample.log
```

脚本创建新文件，不覆盖已有文件。两段模拟 ASCII 文本各 25 字节，字段之间各有两个空格。两段中间只有一个 LF，文件最后一个字节是数字 `3`（`33`），末尾没有换行。不要用编辑器重新保存。

```text
ADDR=12a  rssi=-81  snr=4
ADDR=34b  rssi=-82  snr=3
```

使用带日志标签的 QCCOM。选择普通 UTF-8 文本，只选字面关键字 `ADDR=`，关闭其他筛选、帧间隔分行与协议分帧。排除 TX、时间戳前缀和其他输入。比较前两种情况时，分别从空缓冲区开始。用打开日志的方式读取文件，避免启动定时回放。

| 操作 | 标签计数 | 可见 RX | 系统提示 | 可见总行数 |
| --- | ---: | ---: | ---: | ---: |
| 实时收到 51 字节后立即观察 | 1 | 2 | 0 | 2 |
| 在空缓冲区打开同样的文件 | 2 | 2 | 1 | 3 |
| 保留第一种情况的内容，再打开该文件一次 | 4 | 4 | 1 | 5 |

打开文件时，读取器把没有 LF 的非空末行也作为完整记录载入。第三种情况中，系统提示先结束旧的实时末行，计数从 1 变为 2。接着追加文件里的两行，计数才到 4。提示本身不计入 `ADDR=`。

**再试两次。** 把末尾改为 [LF](https://qccom-lab.violetgoldfinch1.chatgpt.site/addr#lf-lf)，实时计数变为 2。再把两段之间的 LF 换成 [CR](https://qccom-lab.violetgoldfinch1.chatgpt.site/addr#cr-lf)，只有末尾的 LF 结束一行，实时计数回到 1。只改变接收分块不会插入这些字节。

## 回到网关代码

- [接收分支](libraries/lora_1278/lora_rx_tx.cpp#L286-L304)打印 `ADDR=` 的格式串首尾都没有 CR 或 LF。[输出封装](libraries/qc_telnet/qc_telnet.cpp#L344-L372)把字节写到串口，没有补换行。`receivePacket()` 返回非正值时，前面的 `\nerror =` 可与 `ADDR=` 连在一起。
- 其他输出也可能插入。[状态时间](libraries/lora_1278/lora_server.cpp#L323-L325)紧接 `snr=4` 时，如果年份为 2026，看到的开头可能是 `snr=42026-…`。保留原始字节和上下文，不能把全部连续数字直接当成信噪比，更不能用标签数推断收包量或转发成功率。

## 验证范围

对照了 QCCOM `69647acc` 的[实时分行](https://github.com/zenghi/Qccom/blob/69647acc855883614c46f0937712f2ecbd5d3824/src/logbuf.rs#L368-L408)、[标签计数](https://github.com/zenghi/Qccom/blob/69647acc855883614c46f0937712f2ecbd5d3824/src/app/log_tags.rs#L119-L156)、[文件解析](https://github.com/zenghi/Qccom/blob/69647acc855883614c46f0937712f2ecbd5d3824/src/app/logx.rs#L385-L414)与[打开日志](https://github.com/zenghi/Qccom/blob/69647acc855883614c46f0937712f2ecbd5d3824/src/app/logx.rs#L684-L774)源码片段。16 组中有 8 组末尾无 LF，在空缓冲区打开比实时计数多 1。其余 8 组相同。脚本只模拟这些输入。验证使用合成文件与隔离的源码测试，未运行桌面安装包或连接无线硬件。

[官网串口日志指南](https://www.zenghi.com/qccom-guides/serial/serial-log/#start) · [核对上行信噪比](rxpk-snr.zh-CN.md) · [QCCOM 版本说明](https://github.com/zenghi/Qccom/releases)

基于 zenghi 的 QCCOM 开发 - https://github.com/zenghi/QCCOM
