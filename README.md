# lora_8266_4g
单通道wifi 4g lora网关

[用 QCCOM 离线查看 QC1278 启动日志](soft/WIFI_4G_LORA_8266/serial-log.zh-CN.md)，区分启动串口的波特率、固件版本和产品型号。

[核对 QC1278 上行数据的字节数](soft/WIFI_4G_LORA_8266/rxpk-size.zh-CN.md) · [Check QC1278 uplink lengths](soft/WIFI_4G_LORA_8266/rxpk-size.en.md)

[用九行日志核对 QC1278 上行确认率](soft/WIFI_4G_LORA_8266/ackr.zh-CN.md) · [Check QC1278 uplink acknowledgments](soft/WIFI_4G_LORA_8266/ackr.en.md)

[核对底板 LED 贴片表的旋转角与焊盘坐标](hardware/led-placement.md) · [Check LED placement angles](hardware/led-placement.md#english-summary)

[用 QCCOM 核对 QC1278 接收频率与上报值](soft/WIFI_4G_LORA_8266/rxpk-frequency.zh-CN.md) · [Trace the QC1278 uplink frequency](soft/WIFI_4G_LORA_8266/rxpk-frequency.en.md)

[用 QCCOM 核对 QC1278 上行时间戳回绕](soft/WIFI_4G_LORA_8266/rxpk-tmst.zh-CN.md) · [Measure QC1278 uplink gaps across counter wraps](soft/WIFI_4G_LORA_8266/rxpk-tmst.en.md)

[用 QCCOM 筛选 QC1278 日志并换算信噪比](soft/WIFI_4G_LORA_8266/rxpk-snr.zh-CN.md) · [Filter QC1278 logs and decode SNR with QCCOM](soft/WIFI_4G_LORA_8266/rxpk-snr.en.md)

# License
The source files of the gateway sketch in this repository is made available under the MIT
license. The libraries included in this repository are included for convenience only and all have their own license, 
and are not part of the ESP 1ch gateway code.
