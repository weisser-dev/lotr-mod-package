#!/usr/bin/env python3
"""Swap mesh slots of a model: slots.py MODEL OUT A=B[,A=B...]

A hero's equipment hides body parts by slot number (the chest piece hides the
slot that holds the hero's torso, and so on). A figure from elsewhere keeps
other things in those slots, so parts of it vanish. This swaps the 84-byte
mesh records of slot A and slot B in every detail level; nothing else changes.
"""
import struct
import sys


def main(model, out, pairs):
    d = bytearray(open(model, 'rb').read())
    m = struct.unpack_from('<I', d, 16)[0]
    table = m + struct.unpack_from('<I', d, m + 0xe8)[0]
    slots, lods = struct.unpack_from('<H', d, m + 0x13a)[0], struct.unpack_from('<H', d, m + 0x146)[0]
    for pair in pairs.split(','):
        a, b = (int(x) for x in pair.split('='))
        if not (0 <= a < slots and 0 <= b < slots):
            raise SystemExit('slot out of range (model has %d)' % slots)
        for lod in range(lods):
            ra, rb = table + (lod * slots + a) * 84, table + (lod * slots + b) * 84
            d[ra:ra + 84], d[rb:rb + 84] = d[rb:rb + 84], d[ra:ra + 84]
    open(out, 'wb').write(d)
    print('swapped %s in %d detail level(s)' % (pairs, lods))


if __name__ == '__main__':
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
