# Expeed 3 DSLR: the same XOR tables, two B instruction sets

> Recorded: 2026-12-27
> Target: the nine Expeed 3 DSLR models: D4, D800, D800E, D600, D610, D3200,
> D5200, D7100, Df (latest official firmware, retrieved 2026-12-27)
> Nature: read-only static analysis; **no firmware, keys, or flashable images are included**

## Conclusion

The Expeed 4/5 XOR tables also decrypt every Expeed 3 DSLR image tested. There is
no new key and no new wrapper: all nine are **packaging A** (32 spaces at `0x00`),
the directory starts at body `0x30`, and `T1` / `T2` / `T3` from
[`key_all.json`](../key_all.json) pass the directory check, every module CRC and
the package CRC. Running the E4/E5 table over these images is enough — the
"force decrypt" works because it is the same table set, not because validation
is bypassed.

What **does** split in two is the **B main-application instruction set**:

| B instruction set | Models | First bytes of the B module | Decode |
| --- | --- | --- | --- |
| **ARM**, little-endian (ARM + Thumb-2) | D5200, D7100 | `18 f0 9f e5` × 5, `00 f0 20 e3`, `0d 00 00 ea` | `ldr pc, [pc, #0x18]` × 5; `nop`; `b 0x54` |
| **Fujitsu FR family**, big-endian (FR60-class encoding) | D4, D800, D800E, D600, D610, D3200, Df | `9f 80 50 00 00 00` … | `LDI:32 #0x50000000, R0` … |

The **A module is MIPS32 big-endian for all nine**: the first four instructions are
`lui k0,0xbfc0` ; `addiu k0,k0,0x500` ; `jr k0` ; `nop`
(`3c 1a bf c0 27 5a 05 00 03 40 00 08 00 00 00 00`).

So "Expeed 3" is not a single CPU: the container and the key are shared with
Expeed 4/5, but the main application code is either ARM or Fujitsu FR depending
on the model. Do not infer the instruction set from the generation label.

Public listings distinguish an [Expeed 3 (FR) and an Expeed 3 (ARM) line](https://en.wikipedia.org/wiki/Expeed#Variants);
the nine DSLRs tested here do not split cleanly by that marketing label — two
of them carry ARM B code. Check the bytes, not the product-page name.

## 1. Samples

Downloaded on 2026-12-27 from Nikon's download center (the linked `fw/<id>.html`
page); the Windows self-extracting package was unpacked and the listed payload
was taken verbatim. The firmware itself is not redistributed here — only names and
hashes are recorded.

| Model | Version | Nikon page | Payload | Size (B) | SHA-256 |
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

For every image:

* 32 spaces at file offset `0x00` → packaging A (`wrapper=0x00`, `header: 0` in
  `key_all.json`), directory at `0x30`;
* decrypting with `key_all.json` gives a container that passes
  `validate_firmware`: directory structure, every module CRC (CRC-16/XMODEM, poly
  `0x1021`, init 0) and the covering package CRC;
* `repack_firmware.py --selftest` outputs a file **bit-identical** to the input.

`dirsize` is `0x70` (`48 + 32 × 2`) for the eight two-module images and `0x90`
for D4 (`48 + 32 × 3`). All directory tags are zero on these E3 images. There is
no wrapper-B header digest, hence no `K8` to recover for this generation.

## 2. Module directory and instruction set

Lengths include the trailing two-byte module CRC. `_wt5121_.bin` (D4 only) is an
extra data module that does not classify as code (its first bytes are `00 31 32
31 57 54 2d 35`); it is not an A/B firmware image.

| Model | Module | Length | ISA hint |
| --- | --- | ---: | --- |
| D4 | `a720m011102.bin` | `0x100002` | MIPS32 BE boot stub |
| D4 | `_wt5121_.bin` | `0xD907AC` | data / unclassified |
| D4 | `b720111c.bin` | `0xE20000` | **Fujitsu FR BE** |
| D800 | `a630m011100.bin` | `0x100002` | MIPS32 BE boot stub |
| D800 | `b630111b.bin` | `0xE20000` | **Fujitsu FR BE** |
| D800E | `a63em011100.bin` | `0x100002` | MIPS32 BE boot stub |
| D800E | `b63e111b.bin` | `0xE20000` | **Fujitsu FR BE** |
| D600 | `a910010302.bin` | `0x100002` | MIPS32 BE boot stub |
| D600 | `b910104a.bin` | `0xB00000` | **Fujitsu FR BE** |
| D610 | `a1310_010202.bin` | `0x100002` | MIPS32 BE boot stub |
| D610 | `b1310_104.bin` | `0xB00000` | **Fujitsu FR BE** |
| D3200 | `a830m010300.bin` | `0xC0002` | MIPS32 BE boot stub |
| D3200 | `b830104a.bin` | `0xC80000` | **Fujitsu FR BE** |
| D5200 | `a970m010300.bin` | `0x100002` | MIPS32 BE boot stub |
| D5200 | `b970103a.bin` | `0x15A092A` | **ARM LE** |
| D7100 | `a760m010400.bin` | `0x100002` | MIPS32 BE boot stub |
| D7100 | `b760105.bin` | `0x17C962A` | **ARM LE** |
| Df | `a1020_010203.bin` | `0x100002` | MIPS32 BE boot stub |
| Df | `b1020_103.bin` | `0xB00000` | **Fujitsu FR BE** |

`python e3_probe.py --key key_all.json IMAGE.bin` prints exactly these labels
(byte signatures only, no disassembler needed).

## 3. What the two B starts look like

### 3.1 ARM — D5200 and D7100

`D5200_0103` → `b970103a.bin`, and `D7100_0105` → `b760105.bin`, both begin:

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
0x48  "Ver.1.03a"  (D5200)  /  "Ver.1.05"  (D7100)
```

This is the same five-slot ARM exception-vector style used by the Expeed 4/5 B
images, but **little-endian ARM**: Capstone in `CS_ARCH_ARM` + `CS_MODE_ARM |
CS_MODE_LITTLE_ENDIAN` decodes the prologue above, and code after `0x54` is
Thumb-2. These two images are why the whole E3 generation cannot be treated as
"only FR".

### 3.2 Fujitsu FR — the other seven

`D4` `b720111c.bin`, `D800` `b630111b.bin`, `D800E` `b63e111b.bin`,
`D600` `b910104a.bin`, `D610` `b1310_104.bin`, `D3200` `b830104a.bin`,
`Df` `b1020_103.bin` all start with the big-endian FR word `9f 80 50 00 00 00`.
Decoded with the Ghidra FR60/FR81 SLEIGH language (`fr60:BE:16:default`):

```text
0x00/6  LDI:32 #0x50000000, R0
0x06/2  LDI:8  #0x1,  R1          (D4 / D800 / D800E; #0x39 on D3200 / D600 / D610 / Df)
0x08/2  STH R1, @R0
0x0A/6  LDI:32 #0x68000800, R0
0x10/2  MOV RP, R1
0x12/2  ST R1, @R0
0x14/2  ORCCR #0x20
0x16/6  LDI:32 #0x68000804, R0
...
```

The two `LDI:8` immediates differ, but the first instruction is identical on all
seven: a 16-bit big-endian FR encoding that a 32-bit ARM/MIPS decoder cannot
produce sensibly.

### 3.3 Do the Fujitsu FR variants need separate decryption?

No. All seven FR images take the same one-pass decryption as the ARM models and
as Expeed 4/5: the unchanged `T1` / `T2` / `T3` XOR tables from `key_all.json`.
The resulting container passes the directory, module and package CRC checks, and
the B module at that point already begins with the plain FR instructions above
(`9f 80 50 00 00 00` …). There is no Fujitsu-specific key, no separate cipher and
no extra wrapper to peel before reaching the FR code.

What differs is the tool needed **after** decryption: the FR code needs a
FR60/FR81 disassembler (we decoded the prologue with Ghidra's
`fr60:BE:16:default` SLEIGH language). Capstone, used by the Expeed 4/5 ARM
probes, has no FR backend. So "Fujitsu" changes the disassembler choice, not the
decryption step.

| Question | Answer |
| --- | --- |
| Fujitsu-specific XOR table or key? | No — same `T1/T2/T3`, same `key_all.json` |
| Extra decryption layer before FR code? | None needed: after the body XOR the B entry is plain FR code |
| Extra tooling afterwards? | FR60/FR81 disassembler (Ghidra `fr60:BE:16:default`); Capstone covers ARM only |

## 4. Reproduce

```bash
# 1) one encrypted original -> validated .dec + .modules
python decrypt_dslr2.py --key key_all.json --firmware D5200_0103.bin \
    --out D5200_0103.dec

# 2) classify the modules by their first instruction bytes
python e3_probe.py --key key_all.json D5200_0103.bin D800_0111.bin

# 3) prove the container round-trip is bit-exact (no flash)
python repack_firmware.py --key key_all.json --firmware D5200_0103.bin \
    --out D5200_0103.rt.bin --selftest
```

Expected `e3_probe.py` lines (encrypted original):

```text
...\D5200_0103.bin  wrapper=0x00  count=2  mode=encrypted
  a970m010300.bin          len=0x100002    MIPS32 BE boot stub (lui k0,0xbfc0; jr k0)
  b970103a.bin             len=0x15a092a   ARM LE (5 x ldr pc,[pc,#0x18] vector start)
...\D800_0111.bin  wrapper=0x00  count=2  mode=encrypted
  a630m011100.bin          len=0x100002    MIPS32 BE boot stub (lui k0,0xbfc0; jr k0)
  b630111b.bin             len=0xe20000    Fujitsu FR BE (FR60: LDI:32 #0x50000000,R0)
```

`key_all.json` now records all nine files in `sources` (with `header: 0`) and in
`validated`: 21 models, 31 firmware versions in total. The table hashes did not
change, which is the point: no new key was needed.

## 5. Boundaries

* This covers the nine **DSLR** models above; only the latest public firmware
  for each was tested (nine images, 19 modules).
* **Nikon 1** (also marketed with Expeed 3 / 3A) is a different platform and
  container; it is out of scope and was not tested. See
  [`different_packaging_models.en.md`](different_packaging_models.en.md) §5.
* No image was flashed. A valid CRC only says the container is self-consistent;
  it does not prove the camera accepts a modified image.
* `Df`, `D800E`, `D610` and other late E3 entries being FR shows the E3 label
  alone cannot predict the B ISA — and the two ARM E3 entries show it cannot
  predict a new key either. Check both properties per image.

## 6. One-line evidence trail

| Check | Result |
| --- | --- |
| `key_all.json` tables unchanged | T1 `29d2e342…a431`, T2 `6e87de5d…66e0`, T3 `3617957f…9b49` (same as README §4.1) |
| plaintext / wrapper | A (`0x00`) on all 9; 32-space label at `0x00` |
| directory | parses with `count`/`dirsize`; all names valid; all extents chain to the trailer |
| module CRC + package CRC | all pass on all 9 (`validate_firmware`, strict tag rule) |
| repack round-trip | `repack_firmware.py --selftest` byte-identical on all 9 |
| B instruction set | ARM on D5200 / D7100; Fujitsu FR on the other 7 |
| Fujitsu FR decryption | same `T1/T2/T3` and one XOR as ARM/E4/E5; no extra key or layer — only the disassembler differs |
| A instruction set | MIPS32 BE on all 9 |
