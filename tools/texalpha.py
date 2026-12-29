#!/usr/bin/env python3
"""Find and repair replacement textures that lost their cut-out.

    texalpha.py scan PACK_RES VANILLA_RES      list such textures of a texture pack
    texalpha.py fix  PACK.s2.tex VANILLA.s2.tex OUT.s2.tex
    texalpha.py fixall PACK_RES VANILLA_RES OUT_RES   repaired copies of all that scan lists,
                                                      under the same paths in OUT_RES

Background. The colour map of tattered cloth, fur and hair is a DXT1 texture
with 1-bit transparency: a block whose first colour is not greater than its
second has three colours, and texel value 3 means "see-through". The game
cuts those texels out. A 4K replacement that was converted without the
transparency has ordinary colours there (the orc caster of the "4K enemies"
pack: light grey), so the robe shows light blocks where the holes should be -
on the enemy itself and on a hero slot alike. The model is not involved.

scan compares every DXT1 texture of the pack (PACK_RES is its `res` folder)
with the file of the same path in the untouched game and prints those where
the game has see-through texels in the largest level and the pack has none.
Not every hit is visible in the game: it shows only where the mesh uses those
texels and the pack filled them with a colour that stands out (the orc caster:
light grey; the Ettenmoor orc is in the list too and looks right).

fix copies the see-through texels of the game's texture into every level of
the pack's texture (nearest texel of the game level of the same or the next
smaller size). A block that becomes partly see-through is rewritten in
three-colour form: the two end colours are kept, the two in-between colours of
a four-colour block both become the middle colour. Fully see-through blocks
become black and see-through, as in the game's own files. Nothing else in the
file changes; its length stays the same.

Texture file: 128-byte header, then at 128: +12 u8 format (0 = DXT1), +20 u16
width, +22 u16 height, +28 u16 levels, +32 u32 -> table of (u32 size, u32
offset) per level, offsets from 128 (same as ../hero-editor/PREVIEW3D.md).
"""
import os
import struct
import sys


def levels(b):
    """[(file offset, size, width, height)] or None if the file is not DXT1."""
    if b[:2] != b'pc' or len(b) < 200 or b[140] != 0:
        return None
    w, h = struct.unpack_from('<HH', b, 148)
    n = max(1, struct.unpack_from('<H', b, 156)[0])
    t = 128 + struct.unpack_from('<I', b, 160)[0]
    out = []
    for i in range(n):
        size, off = struct.unpack_from('<II', b, t + 8 * i)
        lw, lh = max(1, w >> i), max(1, h >> i)
        if size != max(1, (lw + 3) // 4) * max(1, (lh + 3) // 4) * 8:
            return None                      # not DXT1 after all (DXT5 has 16 bytes per block)
        out.append((128 + off, size, lw, lh))
    return out


def clear_texels(b, level):
    """Number of see-through texels in a level."""
    off, size, w, h = level
    n = 0
    for c0, c1, bits in struct.iter_unpack('<HHI', memoryview(b)[off:off + size]):
        if c0 <= c1:
            n += bin(bits & bits >> 1 & 0x55555555).count('1')
    return n


def mask(b, level):
    """Rows of booleans: texel is see-through."""
    off, size, w, h = level
    bw, bh = max(1, (w + 3) // 4), max(1, (h + 3) // 4)
    rows = [bytearray(bw * 4) for _ in range(bh * 4)]
    k = 0
    for c0, c1, bits in struct.iter_unpack('<HHI', memoryview(b)[off:off + size]):
        if c0 <= c1:
            x = bits & bits >> 1 & 0x55555555
            if x:
                bx, by = k % bw * 4, k // bw * 4
                for i in range(16):
                    if x >> 2 * i & 1:
                        rows[by + i // 4][bx + i % 4] = 1
        k += 1
    return rows


def fix(pack, vanilla, out):
    b = bytearray(open(pack, 'rb').read())
    v = open(vanilla, 'rb').read()
    lp, lv = levels(b), levels(v)
    if not lp or not lv:
        raise SystemExit('both files must be DXT1 textures')
    masks = {}
    changed = 0
    for off, size, w, h in lp:
        src = next((k for k in range(len(lv)) if lv[k][2] <= w), len(lv) - 1)   # same size or next smaller
        if src not in masks:
            masks[src] = mask(v, lv[src])
        m, vw, vh = masks[src], lv[src][2], lv[src][3]
        bw, bh = max(1, (w + 3) // 4), max(1, (h + 3) // 4)
        xs = [min(vw - 1, x * vw // w) for x in range(bw * 4)]
        for by in range(bh):
            rows = [m[min(vh - 1, (by * 4 + j) * vh // h)] for j in range(4)]
            for bx in range(bw):
                t = 0
                for j in range(4):
                    r = rows[j]
                    for i in range(4):
                        if r[xs[bx * 4 + i]]:
                            t |= 3 << 2 * (j * 4 + i)
                if not t:
                    continue
                o = off + (by * bw + bx) * 8
                c0, c1, bits = struct.unpack_from('<HHI', b, o)
                if t == 0xFFFFFFFF:
                    c0 = c1 = 0
                    bits = t
                else:
                    if c0 > c1:              # four colours -> three: swap the ends, both in-betweens -> middle
                        new = 0
                        for i in range(16):
                            new |= (1, 0, 2, 2)[bits >> 2 * i & 3] << 2 * i
                        c0, c1, bits = c1, c0, new
                    bits |= t
                struct.pack_into('<HHI', b, o, c0, c1, bits)
                changed += 1
    open(out, 'wb').write(b)
    print('%s: %d blocks changed in %d levels (%dx%d, game texture %dx%d)'
          % (os.path.basename(out), changed, len(lp), lp[0][2], lp[0][3], lv[0][2], lv[0][3]))


def scan(pack_res, vanilla_res, out_res=None):
    found = 0
    for root, _, files in os.walk(pack_res):
        for f in sorted(files):
            if not f.lower().endswith('.s2.tex'):
                continue
            p = os.path.join(root, f)
            q = os.path.join(vanilla_res, os.path.relpath(p, pack_res))
            if not os.path.isfile(q):
                continue
            b, v = open(p, 'rb').read(), open(q, 'rb').read()
            lp, lv = levels(b), levels(v)
            if not lp or not lv:
                continue
            gone = clear_texels(v, lv[0])
            if gone and not clear_texels(b, lp[0]):
                found += 1
                print('%5.1f %% of the game texture is see-through, the pack has none: %s'
                      % (100.0 * gone / (lv[0][2] * lv[0][3]), os.path.relpath(p, pack_res)))
                if out_res:
                    o = os.path.join(out_res, os.path.relpath(p, pack_res))
                    os.makedirs(os.path.dirname(o), exist_ok=True)
                    fix(p, q, o)
    print('%d textures lost their cut-out' % found)


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) == 3 and a[0] == 'scan':
        scan(a[1], a[2])
    elif len(a) == 4 and a[0] == 'fix':
        fix(*a[1:])
    elif len(a) == 4 and a[0] == 'fixall':
        scan(a[1], a[2], a[3])
    else:
        raise SystemExit(__doc__)
