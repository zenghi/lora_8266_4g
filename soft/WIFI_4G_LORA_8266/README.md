# 说明
单通道lora 使用4G或者wifi连接loraserve 

[用 QCCOM 离线查看 QC1278 启动日志](serial-log.zh-CN.md)，区分启动串口的波特率、固件版本和产品型号。

[核对 QC1278 上行数据的字节数](rxpk-size.zh-CN.md) · [Check QC1278 uplink lengths](rxpk-size.en.md)

[用九行日志核对 QC1278 上行确认率](ackr.zh-CN.md) · [Check QC1278 uplink acknowledgments](ackr.en.md)

[用 QCCOM 核对 QC1278 接收频率与上报值](rxpk-frequency.zh-CN.md) · [Trace the QC1278 uplink frequency](rxpk-frequency.en.md)

[用 QCCOM 核对 QC1278 上行时间戳回绕](rxpk-tmst.zh-CN.md) · [Measure QC1278 uplink gaps across counter wraps](rxpk-tmst.en.md)

[用 QCCOM 筛选 QC1278 日志并换算信噪比](rxpk-snr.zh-CN.md) · [Filter QC1278 logs and decode SNR with QCCOM](rxpk-snr.en.md)

[用 QCCOM 对比实时接收与打开文件时的 ADDR= 计数](addr-lines.zh-CN.md) · [Compare live and saved QC1278 log counts](addr-lines.en.md)

# License

The source files of the gateway sketch in this repository is made available under the MIT
license. The libraries included in this repository are included for convenience only and all have their own license, 
and are not part of the ESP 1ch gateway code.