#!/usr/bin/env python3
"""blond.py IN.s2.tex OUT.s2.tex [--head]   recolour a DXT1 hair texture to yellow blond, in every level.
Only the two end colours of each 4x4 block are changed (order and index bits are kept consistent), so the
see-through texels, the size and the format stay. Very dark texels (eyelashes, brows, shadow) are kept.
--head: for a head texture with painted scalp hair: only greyish texels in the upper 44 % outside the face are recoloured."""
import struct, sys, math
def levels(b):
    n, _, t = struct.unpack_from('<HHI', b, 156); v = struct.unpack_from('<%dI' % (2 * n), b, 128 + t)
    return [(128 + v[i + 1], v[i]) for i in range(0, 2 * n, 2)]
def rgb(c): return (c >> 11 << 3 | c >> 13, (c >> 5 & 63) << 2 | (c >> 9 & 3), (c & 31) << 3 | (c >> 2 & 7))
def c565(p): return (min(255, int(p[0] + 0.5)) >> 3) << 11 | (min(255, int(p[1] + 0.5)) >> 2) << 5 | (min(255, int(p[2] + 0.5)) >> 3)
TINT = (1.08, 0.95, 0.68)
def blond(p, w):
    L = 0.30 * p[0] + 0.59 * p[1] + 0.11 * p[2]
    k = w * max(0.0, min(1.0, (L - 25) / 35.0))
    if k <= 0: return p
    L2 = 255 * (1 - math.exp(-L / 115.0))        # lighter, bright strands do not clip
    return tuple(p[i] + (min(255.0, L2 * TINT[i]) - p[i]) * k for i in range(3))
def weight(p, v, head, u=0.5):
    if not head: return 1.0
    if abs(u - 0.5) < 0.2 and v > 0.13: return 0.0      # the face
    grey = (0.24 - (p[0] - p[2]) / max(p[0], 1.0)) / 0.08
    return max(0.0, min(1.0, grey)) * max(0.0, min(1.0, (0.44 - v) / 0.03))
def run(src, dst, head=False):
    b = bytearray(open(src, 'rb').read()); assert b[140] == 0, 'not DXT1'
    w0, h0 = struct.unpack_from('<HH', b, 148); n = 0
    for lv, (o, size) in enumerate(levels(b)):
        w, h = max(1, w0 >> lv), max(1, h0 >> lv); bw, bh = max(1, (w + 3) // 4), max(1, (h + 3) // 4)
        for k in range(size // 8):
            x, y, c = struct.unpack_from('<HHI', b, o + 8 * k)
            if x == 0 and y == 0: continue
            v = ((k // bw) + 0.5) / bh; u = ((k % bw) + 0.5) / bw
            px, py = rgb(x), rgb(y); x2, y2 = c565(blond(px, weight(px, v, head, u))), c565(blond(py, weight(py, v, head, u)))
            if (x2, y2) == (x, y): continue
            if x > y:                                   # four colours: must stay x > y
                if x2 < y2: x2, y2 = y2, x2; c ^= 0x55555555
                elif x2 == y2:
                    if x2 < 0xffff: x2 += 1
                    else: y2 -= 1
            else:                                       # three colours + see-through: must stay x <= y
                if x2 > y2:
                    x2, y2 = y2, x2
                    c ^= ~(c >> 1) & 0x55555555         # swap 0 and 1, keep 2 and 3
            struct.pack_into('<HHI', b, o + 8 * k, x2, y2, c & 0xffffffff); n += 1
    open(dst, 'wb').write(b); return n
if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if x != '--head']; print(run(a[0], a[1], '--head' in sys.argv), 'blocks recoloured')
