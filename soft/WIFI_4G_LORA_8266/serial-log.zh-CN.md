# 用 QCCOM 离线查看 QC1278 网关的启动日志

翻看 [QC1278 单通道 LoRa 网关](https://github.com/zenghi/lora_8266_4g) 的启动代码，会看到两个波特率，`115200` 和 `921600`。哪一路打印版本号？从 `setup()` 的执行顺序可以确定输出端口，再用 [QCCOM](https://www.zenghi.com/) 离线区分固件版本和欢迎语里的产品型号。这个练习无需连接、重启或刷写网关。

## 哪一路打印了版本号

```mermaid
flowchart TD
    A["进入 setup()"] --> B["Serial.begin(115200)"]
    B --> C["Serial1.begin(921600)"]
    C --> D["通过 USE_SERIAL（即 Serial）打印版本号"]
    D --> E["输出 QC1278 启动信息"]
    E --> F["启动 LoRaWAN 服务"]
    F --> G["重新给 Serial 和 Serial1 赋值"]
```

[main.ino 第 15 至 35 行](https://github.com/zenghi/lora_8266_4g/blob/b5ca37ac1cd13d8c897734665f45a09bf567f034/soft/WIFI_4G_LORA_8266/ESP-sc-gway/main/main.ino#L15-L35) 将 `USE_SERIAL` 定义为 `Serial`。因此，按这份源码，启动版本号走 **115200**。写着 `Serial.begin(921600)` 的那一行是注释，实际用 921600 初始化的是 `Serial1`。启动信息输出完毕后，[第 45 至 48 行](https://github.com/zenghi/lora_8266_4g/blob/b5ca37ac1cd13d8c897734665f45a09bf567f034/soft/WIFI_4G_LORA_8266/ESP-sc-gway/main/main.ino#L45-L48) 才重新给两个串口对象赋值。定位后续日志时，应重新核对输出路径。

## 在三行模拟日志中查版本

以下是按源码构造的**模拟片段**。时间戳和编译日期仅供演示，中间省略了装饰行。版本值来自 [ota_fw.h](https://github.com/zenghi/lora_8266_4g/blob/b5ca37ac1cd13d8c897734665f45a09bf567f034/soft/WIFI_4G_LORA_8266/libraries/OTA_LORA/ota_fw.h#L23-L25)。

```text
2020-03-03 10:00:00.000 RX VERSION:QC428
2020-03-03 10:00:00.020 RX Welcome to qingchuan Mar  3 2020 gw LTS (GNU QC1278 V1.0)
2020-03-03 10:00:00.030 RX *     Qingchuan Technology Co., Ltd.
```

1. 把这三行保存为 UTF-8 文本文件 `gateway-demo.log`。打开 QCCOM 的调试页，保持串口断开，按 [`Ctrl+O`](https://github.com/zenghi/Qccom/blob/v1.9.7/docs/USER_GUIDE.zh-CN.md#L680) 选择文件。打开已有日志无需设置波特率。
2. 按 `Ctrl+F` 搜索 `VERSION:`，打开「只看匹配」。示例中的第一行会留下来。把搜索词换成 `QC1278`，就能找到第二行。
3. 清空搜索，关闭「只看匹配」。对照两行，`QC428` 是该源码设置的固件版本字符串，`QC1278 V1.0` 来自固定的欢迎语。排查版本时应记录前者。若有自己保存的启动日志，可在本机按相同步骤比对。

分享排查结果时只截取必要的版本行。原始日志可能包含 Wi-Fi 名称、密码或设备标识，分享前请删去敏感字段。

这段日志只覆盖启动信息。要确认设备是否收到 LoRa 数据或完成上报，还需要对应的接收、转发或服务端记录。

## 查阅手册与源码

- [QCCOM 使用手册](https://github.com/zenghi/Qccom/blob/v1.9.7/docs/USER_GUIDE.zh-CN.md#L90-L97) 说明了日志搜索和过滤。[日志解析器](https://github.com/zenghi/Qccom/blob/v1.9.7/src/app/logx.rs#L176-L195) 支持上述时间戳与 RX 标记。QCCOM 采用 [Apache-2.0](https://github.com/zenghi/Qccom/blob/v1.9.7/LICENSE)。
- [网关主程序](https://github.com/zenghi/lora_8266_4g/blob/master/soft/WIFI_4G_LORA_8266/ESP-sc-gway/main/main.ino) · [网关 sketch 的 MIT 许可证](https://github.com/zenghi/lora_8266_4g/blob/master/soft/WIFI_4G_LORA_8266/LICENSE)。附带的各个库遵循各自许可。
