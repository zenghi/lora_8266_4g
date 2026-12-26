# QC1278 上行包里的 478.100000 MHz 从哪里来？

[English](rxpk-frequency.en.md) · [切换接收配置](https://qccom-lab.violetgoldfinch1.chatgpt.site/freq#478125000) · [离线脚本和参考表](https://qccom-lab.violetgoldfinch1.chatgpt.site/qc1278-freq.zip)

在网关源码 [72806bd](https://github.com/zenghi/lora_8266_4g/commit/72806bd74fed8d6a698d92259eefb73fd653e1b4) 中，接收驱动按配置计算频率字，打包函数却用固定常数写入 `rxpk[].freq`。**仅凭上行包中的 478.100000 MHz，无法确认接收配置或实物工作频率。** 默认接收配置恰好也是 478100000 Hz，很容易漏掉这个区别。

![用 478125000 Hz 计算得到 FRF 77 88 00。另一条路径用固定常数生成 478.100000 MHz。](samples/freq/paths.svg)

## 在 QCCOM 中核对三个字节

用自拟输入 `478125000` Hz。按驱动的标称 32 MHz 时钟计算，频率字 FRF 等于 `floor(478125000 × 524288 / 32000000)`，结果为 `7833600`。寄存器 0x06、0x07、0x08 依次写入 `77 88 00`。

1. 打开 **工具箱**，在 **计算** 分组选择 **数据转换**。
2. 输入格式选 **HEX**，替换原内容，填入 `00 77 88 00`。开头的 `00` 是给 32 位显示补的零。只有原来的三个字节时，数值表不会列出 u32。
3. 在 **按数值解释（从第一个字节开始）** 里查看 **u32**。右侧大端列应为 `7833600`。如果读到 `8943360`，那是小端列。只读表格，无需连接设备或发送数据。

反算 `7833600 × 32000000 / 524288 = 478125000` Hz。这一例没有取整误差，上报值却比输入低 **25000 Hz**。这能排除寄存器取整的影响。要分辨上报值是固定的，还是仅把输入截断到 0.1 MHz，还要再试一组。

## 只改 1 Hz，观察两种边界

| 模拟输入 Hz | FRF 高、中、低字节 | 假如把输入截断到 0.1 MHz | 该版打包代码输出 MHz |
| ---: | --- | ---: | ---: |
| [478125061](https://qccom-lab.violetgoldfinch1.chatgpt.site/freq#478125061) | 77 88 00 | 478.100000 | 478.100000 |
| [478125062](https://qccom-lab.violetgoldfinch1.chatgpt.site/freq#478125062) | 77 88 01 | 478.100000 | 478.100000 |
| [478199999](https://qccom-lab.violetgoldfinch1.chatgpt.site/freq#478199999) | 77 8C CC | 478.100000 | 478.100000 |
| [478200000](https://qccom-lab.violetgoldfinch1.chatgpt.site/freq#478200000) | 77 8C CC | 478.200000 | 478.100000 |

- **前两行跨过寄存器台阶。** 每步为 61.03515625 Hz。478125000 至 478125061 共 62 个整数输入都得到同一频率字。再加 1 Hz，低字节才从 00 变成 01。
- **后两行跨过 0.1 MHz。** 寄存器字节没变。假如上报取自输入并做整数截断，结果就会改变。实际打包调用传入的常数没有变。第三列只用于比较。

## 顺着源码找取值位置

- 接收路径从 [MYFREQ](https://github.com/zenghi/lora_8266_4g/blob/72806bd74fed8d6a698d92259eefb73fd653e1b4/soft/WIFI_4G_LORA_8266/libraries/wps_www_server/wps_www_server.cpp#L108-L119) 读入 `lora_freq`。[启动服务](https://github.com/zenghi/lora_8266_4g/blob/72806bd74fed8d6a698d92259eefb73fd653e1b4/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_server.cpp#L482-L492)调用[带参数的 begin](https://github.com/zenghi/lora_8266_4g/blob/72806bd74fed8d6a698d92259eefb73fd653e1b4/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_1278.cpp#L547-L584)，覆盖成员初值。[setFreq](https://github.com/zenghi/lora_8266_4g/blob/72806bd74fed8d6a698d92259eefb73fd653e1b4/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_1278.cpp#L96-L102) 先转为 64 位再左移 19 位。手算时也要留足位宽。
- [上行打包第 155 行](https://github.com/zenghi/lora_8266_4g/blob/72806bd74fed8d6a698d92259eefb73fd653e1b4/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_rx_tx.cpp#L148-L158)传入 `478100000 / 100000`，结果是 4781。[get_freq](https://github.com/zenghi/lora_8266_4g/blob/72806bd74fed8d6a698d92259eefb73fd653e1b4/soft/WIFI_4G_LORA_8266/libraries/lora_1278/lora_rx_tx.cpp#L71-L95) 写出一位小数，再补五个零。JSON 解析器可能把这个数字显示成 478.1，数值相同。
- [协议说明](https://github.com/Lora-net/packet_forwarder/blob/d0226eae6e7b6bbaec6117d0d2372bf17819c438/PROTOCOL.TXT#L132-L138)把 `freq` 定义为接收中心频率，单位 MHz。排查自己的网关时，应先确认正在运行的固件版本和该字段的赋值位置。这里仅讨论这个源码快照的上行路径。

## 离线复算

保存 [qc1278_frequency.py](samples/freq/qc1278_frequency.py)，用 Python 3.9 或更高版本运行。第一条命令显示九组样本，遍历 400001 个整数输入并检查频率字边界。第二条新建 CSV，可与[参考表](samples/freq/comparison.csv)比较。已有仓库副本时，可把第三条命令的路径替换为仓库根目录，核对八份源码里的相关片段。

```sh
python3 qc1278_frequency.py
python3 qc1278_frequency.py --csv my-comparison.csv
python3 qc1278_frequency.py --source-root ./lora_8266_4g
```

样本仅用于离线计算。验证使用了网关源码片段、模拟寄存器写入和 QCCOM 数值转换代码，未运行完整固件或桌面程序，也未测量射频信号。示例值不用于配置设备。

[QCCOM 官网](https://www.zenghi.com/) · [核对上行字节数](rxpk-size.zh-CN.md) · [核对确认率](ackr.zh-CN.md)
