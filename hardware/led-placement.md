# 贴片表里 LED 的 360° 和 0°，方向一样吗？

底板的 D2 标为 360°，D5 标为 0°。两者相差整整一圈，方向相同。D4 标为 270°，焊盘也跟着转了。把各颗 LED 放回各自封装的坐标系，就能检查角度与焊盘位置是否一致。

## 用 D4 手算一次

打开[底板贴片资料](https://github.com/zenghi/lora_8266_4g/blob/e2a652ad143f3dcbc0e053f00771ee4f3165b8f0/hardware/4g%E5%BA%95%E6%9D%BF%E8%B4%B4%E7%89%87%E8%B5%84%E6%96%99.zip)里的 `Pick Place for SX1278.csv`。表头在第 13 行，D2 至 D5 在第 34–37 行，均为顶层的 `LED_0603_GREEN`。

1. 分别用 `Pad-X`、`Pad-Y` 减去对应的 `Center-X`、`Center-Y`。D4 的 X 差为 0，Y 差为 `46.0756 − 45.3136 = 0.7620` mm，向量朝上。
2. 取 X 向右、Y 向上，逆时针为正。要撤销表里的 270°，顺时针转 270°，等效于逆时针转 90°。向量从朝上变成朝左，得到 `(−0.762, 0)` mm。
3. 用同样方法核对其余三颗 LED。下表的向量单位均为毫米。

| 位号 | Rotation | 焊盘相对中心 | 撤销旋转后 |
| --- | ---: | --- | --- |
| D2 | 360° | (−0.762, 0) | (−0.762, 0) |
| D3 | 360° | (−0.762, 0) | (−0.762, 0) |
| D4 | 270° | (0, +0.762) | (−0.762, 0) |
| D5 | 0° | (−0.762, 0) | (−0.762, 0) |

**模拟反例**　只在练习中把 D4 的角度换成 90°，保持焊盘坐标不变。撤销旋转后得到 `(+0.762, 0)` mm，方向与 D5 相反。原表中 D4 仍是 270°。

## 离线复核

在本目录运行[检查脚本](check_placement.py)，需要 Python 3.9 或更高版本，只用标准库。第一条命令使用内置的相对坐标，第二条从本地 ZIP 读取原表。两者都不修改文件。

```sh
python check_placement.py
python check_placement.py --zip "4g底板贴片资料.zip"
```

输出以微米计。四行均应显示 `(-762, 0)` 和 `match`，末尾的 `SIMULATED` 行演示角度填错时的 `DIFF`。

**还要核对极性。** 脚本以 D5 为比较基准，只检查这组顶层、同封装、旋转角为 90° 整数倍的记录。四行一致仍无法确认 `Pad` 对应阳极还是阴极。请按器件手册把 A/K 标记与封装焊盘编号、原理图网络和首件实物逐项对照。

[另做一道 LED 限流电阻练习](https://qccom-lab.violetgoldfinch1.chatgpt.site/led#360-5)。该练习的电源、压降与电阻参数均为教学设定，与网关底板用料无关。

## English summary

D2 at 360° and D5 at 0° share the same orientation. Subtract each component center from its pad position and undo the listed rotation. All four top-side LEDs give the same local vector, (−0.762, 0) mm. Changing only D4 from 270° to 90° is a simulated mismatch. Check the datasheet, pad mapping, schematic and assembled board separately to confirm polarity.

Read the four relative offsets with `python3 check_placement.py`. For an independent electrical exercise with synthetic parameters, try the [LED current lab](https://qccom-lab.violetgoldfinch1.chatgpt.site/led-en#360-5).
