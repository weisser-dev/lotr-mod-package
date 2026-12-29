#!/usr/bin/env python3
"""bikcut.py IN.bik OUT.bik FRAMES - keep only the first frames of a Bink 2 file (KB2n). Only the head of IN is read."""
import struct, sys
f = open(sys.argv[1], 'rb'); keep = int(sys.argv[3])
h = bytearray(f.read(48)); assert h[:4] == b'KB2n'
size, n, largest, n2 = struct.unpack_from('<4I', h, 4); tracks, = struct.unpack_from('<I', h, 40); assert n == n2 and 0 < keep < n
h += f.read(12 * tracks); table = struct.unpack('<%dI' % (n + 1), f.read(4 * n + 4)); start = len(h) + 4 * n + 4
assert table[0] & ~1 == start and table[0] & 1, 'unknown layout'
end = table[keep] & ~1; f.seek(start); data = f.read(end - start); assert len(data) == end - start
cut = 4 * (n - keep); t = [(x & ~1) - cut | x & 1 for x in table[:keep + 1]]; t[keep] &= ~1
sizes = [(b & ~1) - (a & ~1) for a, b in zip(t, t[1:])]
struct.pack_into('<4I', h, 4, len(h) + 4 * keep + 4 + len(data) - 8, keep, max(sizes), keep)
open(sys.argv[2], 'wb').write(h + struct.pack('<%dI' % (keep + 1), *t) + data); print(keep, 'frames,', len(h) + 4 * keep + 4 + len(data), 'bytes')
