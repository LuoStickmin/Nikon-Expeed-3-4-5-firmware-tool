#!/usr/bin/env python3
"""Report the instruction set of each module in an Expeed 3 DSLR image.

All nine Expeed 3 DSLR images tested (2026-12-27) use packaging A and the same
key_all.json XOR tables as Expeed 4/5.  Their A modules all begin with the same
MIPS32 big-endian boot stub.  The B modules come in two instruction sets:

    D5200, D7100                    ARM, little-endian
    D4, D800, D800E, D600, D610,    Fujitsu FR family, big-endian
    D3200, Df                       (FR60 encodings; first instruction is
                                     LDI:32 #0x50000000, R0)

The classification is a byte signature, not a disassembler: it looks at the
first instruction bytes.  For the full evidence see docs/e3-dslr.en.md.

Decryption does not differ between the two groups: both use the same one-pass
XOR with key_all.json (no Fujitsu-specific key or extra layer).  The ISA only
changes the disassembler for the decrypted bytes: a FR60/FR81 SLEIGH language
for the FR group, Capstone for ARM.

Usage
-----
    python e3_probe.py --key key_all.json D5200_0103.bin D800_0111.bin
    python e3_probe.py D5200_0103.dec
    python e3_probe.py D5200_0103.dec.modules/*

Input may be an encrypted original, a decrypted container, or a bare module.
With --key, an encrypted original is decrypted and validated first (directory
and both CRC levels); nothing is written.
"""

import argparse
import sys

import decrypt_firmware as fw

# First instruction bytes of each of the three code starts seen in Expeed 3.
MIPS_STUB = bytes.fromhex("3c1abfc0275a05000340000800000000")
ARM_VECTOR = bytes.fromhex("18f09fe5") * 5
FR_STUB = bytes.fromhex("9f8050000000")   # LDI:32 #0x50000000, R0

LABEL_MIPS = "MIPS32 BE boot stub (lui k0,0xbfc0; jr k0)"
LABEL_ARM = "ARM LE (5 x ldr pc,[pc,#0x18] vector start)"
LABEL_FR = "Fujitsu FR BE (FR60: LDI:32 #0x50000000,R0)"


def isa_hint(blob):
    """Classify a module by its first instruction bytes, or say unknown."""
    if blob.startswith(MIPS_STUB):
        return LABEL_MIPS
    if blob.startswith(ARM_VECTOR):
        return LABEL_ARM
    if blob.startswith(FR_STUB):
        return LABEL_FR
    return "unknown"


def probe_container(path, raw, hdr, tables):
    """Validate one container (plaintext or encrypted) and report its modules."""
    mode = "plaintext"
    body = memoryview(raw)[hdr:]
    try:
        mods = fw.validate_firmware(body)
    except ValueError as plain_error:
        if tables is None:
            print("%s: not a valid plaintext container (%s); pass --key for an "
                  "encrypted original." % (path, plain_error), file=sys.stderr)
            return False
        old_hdr = fw.HDR
        fw.HDR = hdr
        try:
            plain = fw.decrypt(raw, *tables)
        finally:
            fw.HDR = old_hdr
        try:
            mods = fw.validate_firmware(memoryview(plain)[hdr:])
        except ValueError as error:
            print("%s: invalid after decrypting with this key (%s); not a "
                  "validated container." % (path, error), file=sys.stderr)
            return False
        body = memoryview(plain)[hdr:]
        mode = "encrypted"

    print("%s  wrapper=0x%02X  count=%d  mode=%s" % (path, hdr, len(mods), mode))
    for name, start, length in mods:
        payload = bytes(body[start:start + length - 2])
        print("  %-24s len=0x%-9x %s" % (name, length, isa_hint(payload)))
    return True


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Report Expeed 3 DSLR module instruction sets by byte signature.")
    ap.add_argument("files", nargs="+",
                    help="firmware .bin, decrypted .dec, or bare module file(s)")
    ap.add_argument("--key", help="key_all.json; required for encrypted originals")
    args = ap.parse_args(argv)

    tables = fw.load_key(args.key) if args.key else None
    status = 0
    for path in args.files:
        try:
            with open(path, "rb") as fh:
                raw = fh.read()
        except OSError as exc:
            print("%s: %s" % (path, exc), file=sys.stderr)
            status = 2
            continue

        hdr = next((h for h in (0x00, 0x20) if raw[h:h + 32] == b" " * 32), None)
        if hdr is None:
            # Not a container: assume a bare module and classify it here.
            print("%s  %s  head=%s" % (path, isa_hint(raw), raw[:8].hex()))
            continue
        if not probe_container(path, raw, hdr, tables):
            status = 5
    return status


if __name__ == "__main__":
    sys.exit(main())
