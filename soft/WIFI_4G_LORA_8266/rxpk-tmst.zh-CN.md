# QC1278 的 tmst 从 4294967040 变成 744，过了 1 毫秒还是 71 分多钟？

[English](rxpk-tmst.en.md) · [两条记录](samples/tmst/short.jsonl) · [三条记录](samples/tmst/long.jsonl) · [离线核算脚本](samples/tmst/check_tmst.py)

**只看首尾，无法确定。** 下面是两份独立的模拟上行日志。只列出 `rxpk[0].tmst`，单位为微秒。每份日志都来自同一台连续运行的网关，记录顺序已经确认。另有独立记录证明，**每一步**最多相隔 36 分钟。这个上限是练习条件。短例只保留计数值，用于演示跨零的一步。

| 日志 | 按取样顺序读取的 tmst | 各步间隔（微秒） | 总间隔 |
| --- | --- | --- | --- |
| short | 4294967040 → 744 | 1000 | 1 毫秒 |
| long | 4294967040 → 2147483648 → 744 | 2147483904 + 2147484392 | 71 分 34.968296 秒 |

![短记录跨零一次，长记录分两步跨零两次。把长记录的总数按小端写成八字节，前四字节只能读到 1000。](samples/tmst/intervals.svg)

## 逐步取余，保留完整的和

这个 32 位无符号计数器从 4294967295 再走一步就回到 0。一个周期是 4294967296 微秒，约 71 分 35 秒。短记录先走 256 步到零，再走 744 步。

长记录的两段都在 36 分钟以内。先对每一段取余，再用能容纳总和的整数相加。用 Python 可以直接这样算。

```python
ticks = [4294967040, 2147483648, 744]
period = 1 << 32
gaps = [(b - a) % period for a, b in zip(ticks, ticks[1:])]
print(gaps, sum(gaps))  # [2147483904, 2147484392] 4294968296
```

若丢掉中间记录，36 分钟的保证就未必适用于剩下的两条。在这份长记录中，直接对首尾取余会少算整整一个周期。假如只知道首尾相隔不超过 72 分钟，两种答案都成立。若另有记录把间隔限定在 70 到 72 分钟，就只剩长记录的答案。

**即使算出的差很小，也无法由此证明设备没重启、日志没乱序或中间没丢包。** 先用独立的时间记录和网关标识核实条件。若做不到，只能报告模一个周期的差值。

## 在 QCCOM 中核对多出来的那一圈

打开 [QCCOM](https://github.com/zenghi/Qccom) 的 **工具箱 → 计算 → 数据转换**。每次先选输入方式，再替换整个输入框。切换方式时工具会尝试转换已有内容。看「按数值解释」表的**小端**列，无须接设备或发送数据。

| 输入方式 | 输入 | HEX 字节 | u32 小端 | u64 小端 |
| --- | --- | --- | ---: | ---: |
| 数字 | `4294967040` | `00 FF FF FF` | 4294967040 | 无此行 |
| 数字 | `744` | `E8 02` | 无此行 | 无此行 |
| HEX | `E8 02 00 00` | `E8 02 00 00` | 744 | 无此行 |
| 数字 | `4294968296` | `E8 03 00 00 01` | 1000 | 无此行 |
| HEX | `E8 03 00 00 01 00 00 00` | `E8 03 00 00 01 00 00 00` | 1000 | 4294968296 |

最后两行输入的是**累计间隔**，超过了单个 `tmst` 的范围。[数字模式](https://github.com/zenghi/Qccom/blob/6a801024eb5dd85915bf49ce11a085ad438db1ad/src/toolbox/conv.rs#L21-L42)会省去正整数高位多余的零。[数值表](https://github.com/zenghi/Qccom/blob/6a801024eb5dd85915bf49ce11a085ad438db1ad/src/toolbox/conv.rs#L181-L223)从第一个字节开始读。u32 只取前四个字节，所以看不到第五个字节的 `01`。在小端序列右侧补三个 `00`，就能用 u64 读到完整总数。网关上报的 JSON 用十进制数字表示 `tmst`，表中的字节用于本地核对。

## 用自己的日志复查

用 GitHub 的 **Download raw file** 保存页首的两个 JSONL 文件和脚本，放在同一目录，用 Python 3.9 或以上版本运行。脚本只读本地文件，按给定的**相邻间隔上限**独立检查每份日志。36 分钟等于 2160000000 微秒。

```sh
python3 check_tmst.py --max-gap-us 2160000000 short.jsonl long.jsonl
```

```text
short.jsonl steps=1 wraps=1 total_us=1000
long.jsonl steps=2 wraps=2 total_us=4294968296
```

把上限改为 `5000000`（5 秒），长记录的第一步就会报错。换用自己的数据时，每个文件只放一个网关、一次连续运行的有序记录。每行一个 JSON 对象，`rxpk` 数组中恰有一个对象，`tmst` 必须是 0 到 4294967295 的整数。先去掉二进制包头和日志前缀，空行也会报错。脚本要求上限小于一个周期，不能从日志中自动确认这个上限。

还可以将 long.jsonl 的**单独一行**粘贴到 [QCCOM Lab 长度检查](https://qccom-lab.violetgoldfinch1.chatgpt.site/rxpk)。`QQ==` 解出 `41`，与 `size=1` 一致。short.jsonl 省略了这两个字段。该页只核对载荷，时间差由上面的脚本计算。

## 这段时间从哪里来？

该版 QC1278 先[读取载荷和接收参数](https://github.com/zenghi/lora_8266_4g/blob/074ce273f424ee87fd10890f7b6f838ebd594768/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_rx_tx.cpp#L286-L298)，再在 [receivePacket](https://github.com/zenghi/lora_8266_4g/blob/074ce273f424ee87fd10890f7b6f838ebd594768/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_rx_tx.cpp#L235-L251) 读取 `micros()` 并转为 `uint32_t`。[buildPacket](https://github.com/zenghi/lora_8266_4g/blob/074ce273f424ee87fd10890f7b6f838ebd594768/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_rx_tx.cpp#L146-L154) 在 12 字节二进制头之后写入 JSON，随后才请求发送。

这里计算的是两次软件取样之间的计数差。无法据此推算 UTC、空中包间隔或网络延迟。1 毫秒是刻意选取的算术例子。验证在 Linux 上使用了模拟时钟、网关打包函数和 QCCOM 数值转换函数，未运行完整固件、桌面客户端或射频硬件。

[六处 stat，三份报告。能用报告时间给上行包补日期吗？](stat.zh-CN.md)

[官网 HEX 与文本练习](https://www.zenghi.com/qccom-guides/serial/xcom/#example) · [对照频率字的大端补零](rxpk-frequency.zh-CN.md) · [上行确认率](ackr.zh-CN.md)
