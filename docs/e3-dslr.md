# Expeed 3 单反：同一套 XOR 表，两种 B 主体指令集

> 记录日期：2026-12-27
> 对象：Expeed 3 时代的 9 款单反 D4、D800、D800E、D600、D610、D3200、D5200、D7100、Df（各自最新官方固件，2026-12-27 获取）
> 性质：只读静态分析；**不包含固件、密钥或可刷写镜像**

## 结论

Expeed 4/5 的三张 XOR 表同样能解开所有已测 Expeed 3 单反镜像。没有新密钥，也没有新包装：
9 款全是 **packaging A**（`0x00` 处 32 个空格），目录在 body `0x30`，
[`key_all.json`](../key_all.json) 的 `T1` / `T2` / `T3` 通过目录、所有模块 CRC 和包 CRC。
拿 E4/E5 的表直接“强解”就行——能通行是因为本来就是同一套表，而不是因为跳过了校验。

真正分成**两个版本**的，是 **B 主体应用的指令集**：

| B 指令集 | 机型 | B 模块开头字节 | 解码 |
| --- | --- | --- | --- |
| **ARM**，小端（ARM + Thumb-2） | D5200、D7100 | `18 f0 9f e5` × 5、`00 f0 20 e3`、`0d 00 00 ea` | `ldr pc, [pc, #0x18]` × 5；`nop`；`b 0x54` |
| **富士通 FR 家族**，大端（FR60 类编码） | D4、D800、D800E、D600、D610、D3200、Df | `9f 80 50 00 00 00` … | `LDI:32 #0x50000000, R0` … |

**A 模块在 9 款上全是 MIPS32 大端**：前四条指令是
`lui k0,0xbfc0` ; `addiu k0,k0,0x500` ; `jr k0` ; `nop`
（`3c 1a bf c0 27 5a 05 00 03 40 00 08 00 00 00 00`）。

所以“Expeed 3”不是一个 CPU：容器和密钥确实与 Expeed 4/5 共用，但主应用代码依机型是 ARM
或富士通 FR。不能从世代标签反推指令集。

公开资料把 [Expeed 3 分为 (FR) 与 (ARM) 两个分支](https://en.wikipedia.org/wiki/Expeed#Variants)；
这里实测的 9 款单反并不能按这个宣传标签干净划分——其中两款 B 主体就是 ARM 代码。
看字节，不要看产品页的名字。

## 1. 样本

2026-12-27 取自 Nikon 下载中心（下表链接的 `fw/<id>.html` 页）；解压 Windows 自解压包后原样取其中
payload。固件本身不随仓库分发，只记文件名与哈希。

| 机型 | 版本 | Nikon 页面 | Payload | 大小 (B) | SHA-256 |
| --- | --- | --- | --- | ---: | --- |
| D4 | 1.11 | [261](https://downloadcenter.nikonimglib.com/en/download/fw/261.html) | `D4__0111.bin` | 30,083,150 | `b0d9bb896139e35eea9110a4f6d9228bbf1b72a9753a8917f2fd9d824bd932e4` |
| D800 | 1.11 | [263](https://downloadcenter.nikonimglib.com/en/download/fw/263.html) | `D800_0111.bin` | 15,859,842 | `fc1273aafd9787a665f662224e4b1aa1e0ff12a5af7befb1e3ec5cd112f6f0ab` |
| D800E | 1.11 | [265](https://downloadcenter.nikonimglib.com/en/download/fw/265.html) | `D800E_0111.bin` | 15,859,842 | `8209dd3a57fbc0f5dbc50683aae9daefee60fec016c2afcd43ebc26b9ff0a9c0` |
| D600 | 1.04 | [316](https://downloadcenter.nikonimglib.com/en/download/fw/316.html) | `D600_0104.bin` | 12,583,042 | `61a75874490076b7d893f7cd0c936e8a50d7352613029c975582e389910953af` |
| D610 | 1.04 | [317](https://downloadcenter.nikonimglib.com/en/download/fw/317.html) | `D610_0104.bin` | 12,583,042 | `1154901d764d45e6f4a8037c84c4dde8fc999a9e02281b7661ef6b30c57bbbef` |
| D3200 | 1.04 | [148](https://downloadcenter.nikonimglib.com/en/download/fw/148.html) | `D3200_0104.bin` | 13,893,762 | `caeb16f58049b75afd18a8457ed184f312d6d170bc9c0d2662d674dbdc9651b0` |
| D5200 | 1.03 | [153](https://downloadcenter.nikonimglib.com/en/download/fw/153.html) | `D5200_0103.bin` | 23,726,508 | `b9db6ceb47dd0b1c2f5812eb2409db915a1a634c49a353fa0d4b9a400c9d1f6c` |
| D7100 | 1.05 | [455](https://downloadcenter.nikonimglib.com/en/download/fw/455.html) | `D7100_0105.bin` | 25,990,828 | `e8a660cb2c4d75d1a826a7b0efe19f73d7528dbf6856a93251061d9ea30d3b05` |
| Df | 1.03 | [289](https://downloadcenter.nikonimglib.com/en/download/fw/289.html) | `DF__0103.bin` | 12,583,042 | `4cf3fb8b1f187d4713ea26d5380d7e88f637a17f9b39a9224cab1e3fc1fe86a4` |

每一款都成立：

* 文件偏移 `0x00` 处 32 个空格 → packaging A（`wrapper=0x00`，在 `key_all.json` 中记 `header: 0`），目录在 `0x30`；
* 用 `key_all.json` 解密得到容器，过 `validate_firmware`：目录结构、每个模块 CRC（CRC-16/XMODEM，
  poly `0x1021`，init 0）与覆盖全体的包 CRC 全过；
* `repack_firmware.py --selftest` 输出与输入**逐字节相同**。

八款两模块镜像的 `dirsize = 0x70`（`48 + 32 × 2`），D4 三模块是 `0x90`。E3 这些镜像的目录 tag 都是零；
没有 wrapper-B 头部摘要，所以这一代没有 `K8` 可恢复。

## 2. 模块目录与指令集

长度含末尾 2 字节模块 CRC。`_wt5121_.bin`（仅 D4）是额外的数据模块，不归类为代码（开头是
`00 31 32 31 57 54 2d 35`）；它不是 A/B 固件镜像。

| 机型 | 模块 | 长度 | ISA 提示 |
| --- | --- | ---: | --- |
| D4 | `a720m011102.bin` | `0x100002` | MIPS32 大端引导桩 |
| D4 | `_wt5121_.bin` | `0xD907AC` | 数据 / 未归类 |
| D4 | `b720111c.bin` | `0xE20000` | **富士通 FR，大端** |
| D800 | `a630m011100.bin` | `0x100002` | MIPS32 大端引导桩 |
| D800 | `b630111b.bin` | `0xE20000` | **富士通 FR，大端** |
| D800E | `a63em011100.bin` | `0x100002` | MIPS32 大端引导桩 |
| D800E | `b63e111b.bin` | `0xE20000` | **富士通 FR，大端** |
| D600 | `a910010302.bin` | `0x100002` | MIPS32 大端引导桩 |
| D600 | `b910104a.bin` | `0xB00000` | **富士通 FR，大端** |
| D610 | `a1310_010202.bin` | `0x100002` | MIPS32 大端引导桩 |
| D610 | `b1310_104.bin` | `0xB00000` | **富士通 FR，大端** |
| D3200 | `a830m010300.bin` | `0xC0002` | MIPS32 大端引导桩 |
| D3200 | `b830104a.bin` | `0xC80000` | **富士通 FR，大端** |
| D5200 | `a970m010300.bin` | `0x100002` | MIPS32 大端引导桩 |
| D5200 | `b970103a.bin` | `0x15A092A` | **ARM 小端** |
| D7100 | `a760m010400.bin` | `0x100002` | MIPS32 大端引导桩 |
| D7100 | `b760105.bin` | `0x17C962A` | **ARM 小端** |
| Df | `a1020_010203.bin` | `0x100002` | MIPS32 大端引导桩 |
| Df | `b1020_103.bin` | `0xB00000` | **富士通 FR，大端** |

`python e3_probe.py --key key_all.json IMAGE.bin` 打印的就是这些标签（只按字节特征分类，不需要反汇编器）。

## 3. 两种 B 主体的开头长什么样

### 3.1 ARM —— D5200 与 D7100

`D5200_0103` → `b970103a.bin`，`D7100_0105` → `b760105.bin`，开头：

```text
0x00  18 f0 9f e5   ldr pc, [pc, #0x18]
0x04  18 f0 9f e5   ldr pc, [pc, #0x18]
0x08  18 f0 9f e5   ldr pc, [pc, #0x18]
0x0C  18 f0 9f e5   ldr pc, [pc, #0x18]
0x10  18 f0 9f e5   ldr pc, [pc, #0x18]
0x14  00 f0 20 e3   nop
0x18  0d 00 00 ea   b   0x54
0x1C  18 f0 9f e5
...
0x48  "Ver.1.03a"（D5200） / "Ver.1.05"（D7100）
```

这和 Expeed 4/5 的 B 头是同一套五槽 ARM 异常向量风格，但这里是**小端 ARM**：
Capstone `CS_ARCH_ARM` + `CS_MODE_ARM | CS_MODE_LITTLE_ENDIAN` 能解出上面这段；
`0x54` 之后是 Thumb-2 代码。也正是这两款镜像说明：整个 E3 世代不能只当作“FR”。

### 3.2 富士通 FR —— 其余七款

`D4` `b720111c.bin`、`D800` `b630111b.bin`、`D800E` `b63e111b.bin`、
`D600` `b910104a.bin`、`D610` `b1310_104.bin`、`D3200` `b830104a.bin`、
`Df` `b1020_103.bin` 都以大端 FR 字 `9f 80 50 00 00 00` 开头。
用 Ghidra 的 FR60/FR81 SLEIGH 语言（`fr60:BE:16:default`）解码：

```text
0x00/6  LDI:32 #0x50000000, R0
0x06/2  LDI:8  #0x1,  R1          （D4 / D800 / D800E；D3200 / D600 / D610 / Df 是 #0x39）
0x08/2  STH R1, @R0
0x0A/6  LDI:32 #0x68000800, R0
0x10/2  MOV RP, R1
0x12/2  ST R1, @R0
0x14/2  ORCCR #0x20
0x16/6  LDI:32 #0x68000804, R0
...
```

两条 `LDI:8` 的立即数不同，但七款的**第一条指令完全一致**：16 位大端 FR 编码，
用 32 位 ARM/MIPS 解码器读不出合理的指令。

### 3.3 富士通 FR 版要不要单独解密？

不需要。7 款 FR 镜像和 ARM 的两个 E3、以及 Expeed 4/5 走同一次解密：用 `key_all.json` 里未变的
`T1` / `T2` / `T3` 做同一套 XOR。解出的容器全部通过目录、模块 CRC 和包 CRC；此时 B 模块开头
直接就是上面的明文 FR 指令（`9f 80 50 00 00 00` …）。没有“富士通专用密钥”，也没有单独的密码
或解出 FR 代码前还要再剥的一层包装。

不同的是**解密之后**所用工具：FR 代码需要 FR60/FR81 反汇编器（入口序言我们用 Ghidra 的
`fr60:BE:16:default` SLEIGH 语言解出）。Expeed 4/5 ARM 探针用的 Capstone 没有 FR 后端。
所以富士通只改变反汇编器的选择，不改变解密步骤。

| 问题 | 回答 |
| --- | --- |
| 需要富士通专用 XOR 表/密钥吗？ | 不需要——同一组 `T1/T2/T3`，同一个 `key_all.json` |
| 到 FR 代码前还有额外解密层吗？ | 没有：body XOR 之后 B 入口已是明文 FR 代码 |
| 之后还需要什么工具？ | FR60/FR81 反汇编器（Ghidra `fr60:BE:16:default`）；Capstone 只覆盖 ARM |

## 4. 复现

```bash
# 1) 一份加密原镜像 -> 校验通过的 .dec + .modules
python decrypt_dslr2.py --key key_all.json --firmware D5200_0103.bin \
    --out D5200_0103.dec

# 2) 按首条指令字节给模块分类
python e3_probe.py --key key_all.json D5200_0103.bin D800_0111.bin

# 3) 证明容器往返逐字节一致（不刷机）
python repack_firmware.py --key key_all.json --firmware D5200_0103.bin \
    --out D5200_0103.rt.bin --selftest
```

`e3_probe.py` 的预期行（加密原镜像）：

```text
...\D5200_0103.bin  wrapper=0x00  count=2  mode=encrypted
  a970m010300.bin          len=0x100002    MIPS32 BE boot stub (lui k0,0xbfc0; jr k0)
  b970103a.bin             len=0x15a092a   ARM LE (5 x ldr pc,[pc,#0x18] vector start)
...\D800_0111.bin  wrapper=0x00  count=2  mode=encrypted
  a630m011100.bin          len=0x100002    MIPS32 BE boot stub (lui k0,0xbfc0; jr k0)
  b630111b.bin             len=0xe20000    Fujitsu FR BE (FR60: LDI:32 #0x50000000,R0)
```

`key_all.json` 现在在 `sources`（`header: 0`）与 `validated` 里都记了这 9 个文件：
合计 21 款机型、31 个固件版本。三张表的哈希没变——要点正是**不需要新密钥**。

## 5. 边界

* 覆盖上表 9 款**单反**；每款只测了各自最新公开固件（9 个镜像、19 个模块）。
* **Nikon 1**（也宣传为 Expeed 3 / 3A）是不同平台和容器，不在范围内，未测。见
  [`different_packaging_models.md`](different_packaging_models.md) §5。
* 没有刷机。CRC 通过只说明容器自洽，不说明相机接受修改后的镜像。
* Df、D800E、D610 这些较晚的 E3 是 FR，说明 E3 标签不能预测 B 的 ISA；两款 ARM 的 E3 也说明
  它同样不能预测“需要另找密钥”。每份镜像都要两项都查。

## 6. 一行证据链

| 检查 | 结果 |
| --- | --- |
| `key_all.json` 三张表未变 | T1 `29d2e342…a431`，T2 `6e87de5d…66e0`，T3 `3617957f…9b49`（同 README §4.1） |
| 明文 / 包装 | 9 款全为 A（`0x00`）；32 空格标签在 `0x00` |
| 目录 | `count`/`dirsize` 正常；名称合法；extents 连到 trailer |
| 模块 CRC + 包 CRC | 9 款全部通过（`validate_firmware`，严格 tag 规则） |
| 重打包往返 | 9 款 `repack_firmware.py --selftest` 均逐字节相同 |
| B 指令集 | D5200 / D7100 为 ARM；其余 7 款为富士通 FR |
| 富士通 FR 解密 | 与 ARM/E4/E5 同一组 `T1/T2/T3`、同一次 XOR；无额外密钥或解密层，只影响反汇编器 |
| A 指令集 | 9 款均为 MIPS32 大端 |
