#!/usr/bin/env python3
"""Turn one figure of War in the North (Legacy Edition) into a preview package
for Viewer3D.ps1: the mesh as text and its diffuse textures as PNG.

    export3d.py info   MODEL.s2.mdl
    export3d.py export MODEL.s2.mdl OUT_DIR --res RES_ROOT [--res RES_ROOT2 ...]
                       [--skl HERO.s2.skl] [--arms DEGREES] [--max-size 1024]
                       [--skip SLOTS] [--only SLOTS] [--name TEXT]
                       [--anim SET.s2.anim] [--clip character_select_idle_1] [--frames 40] [--legs auto]
                       [--add MODEL2.s2.mdl ...] [--weapon MODEL[@BONE[@OPTIONS]] ...]
    export3d.py hero   FOLDER OUT_DIR --res RES_ROOT ... (same options)

--anim (needs --skl): the figure stands in the idle pose of the game's hero selection and the
loop of that clip is baked into figure.w3a (--frames key poses; 1 = the pose alone). Only the
bones of the body follow the clip. A figure in a robe keeps its legs nearly still (--legs 0..1
sets it by hand), one with wide sleeves keeps its arms down (at --arms degrees, at least 68).
--add draws further models of the same skeleton with the figure (armour, hair, beard, eyes).
--weapon (needs --skl, may be given several times) puts a weapon model on a bone of the figure;
it follows that bone through the idle loop. MODEL: a file, a path below a res root such as
equipment\\weapons\\2hw_axe_02-long_dwf_2, or auto (the start weapons of the hero class that
--anim / --skl belong to) / warrior / ranger / mage. BONE: r (right hand, default), l, shield,
a bone name or #crc32. OPTIONS, comma separated: flip, turn, shift=M, scale=F, lay, skl=FILE,
slots=LIST (see parse_weapons). The clip character_select_idle_1 is made for a two-handed
weapon (warrior), sword right + bow left (ranger), a staff standing on the ground (mage).
hero: FOLDER holds one hero look laid out like the game (FOLDER\\res\\characters\\players\\...,
FOLDER\\res\\equipment\\armor\\...); body, armour set, hair, beard and eyes go into one package.

Pure Python 3 standard library (no PIL, no numpy), so it also runs with the
embedded Python of the hero editor on the player's machine. Nothing from the
game is shipped: the package is made from the player's own files.

RES_ROOT is a `res` folder of the game (textures are looked up as
RES_ROOT\\<path from the model>\\_bin\\pc64\\<name>.s2.tex); several roots are
tried in order. --skl with --arms lowers the arms out of the bind pose (linear
blend skinning; the skeleton must be the one the model is bound to, for a
figure of the hero editor that is the skeleton of the hero slot).
--skip / --only take mesh slots like 0-4,9. Meshes that meshtool.py hide has
emptied are left out by themselves, and so are the dismemberment groups of an
enemy model (everything but the first group), and every detail level but the
highest.

Package (OUT_DIR):
    figure.w3d      text, one record per mesh (see write_package)
    figure.w3a      only with --anim: the key poses of the idle loop (see write_animation)
    <texture>.png   diffuse textures, at most --max-size pixels wide or high

Formats: see README.md.
"""
import math
import os
import re
import struct
import sys
import time
import zlib

VERSION = 1


def u16(d, o): return struct.unpack_from('<H', d, o)[0]
def u32(d, o): return struct.unpack_from('<I', d, o)[0]


# ----------------------------------------------------------------- model ---

class Model:
    """The parts of a .s2.mdl that a still picture needs."""

    def __init__(self, data):
        self.d = d = data
        if d[:2] != b'pc':
            raise SystemExit('not a pc resource file')
        self.main, self.size = struct.unpack_from('<II', d, 16)
        m = self.main
        # resource table in front of main: what the model loads besides itself
        self.resources = []                  # (name, path, kind)
        if u32(d, 12) == 12:
            for i in range(struct.unpack_from('<Q', d, 136)[0]):
                no, nl, po, pl, kind, _ = struct.unpack_from('<6Q', d, 144 + i * 48)
                self.resources.append((d[128 + no:128 + no + nl - 1].decode('latin-1'),
                                       d[128 + po:128 + po + pl - 1].decode('latin-1'), kind & 0xffffffff))
        # texture table: 32 bytes each, +8 u32 number in the resource table, +16 u32 0 = file,
        # 1 = made by the engine (no file), 3 = cube map
        self.textures = []                   # (name, path); name None if there is no 2D file
        ttab = m + u32(d, m + 0x3c)
        for i in range(u16(d, m + 0x66)):
            res, _, kind = struct.unpack_from('<III', d, ttab + i * 32 + 8)
            ok = kind == 0 and res < len(self.resources) and self.resources[res][2] == 0x0e
            self.textures.append(self.resources[res][:2] if ok else (None, ''))
        self.bounds = struct.unpack_from('<6f', d, m + u32(d, m + 0x08))
        self.vbs = []
        for b in range(u16(d, m + 0x62)):
            fmt, count, stride = struct.unpack_from('<III', d, m + u32(d, m + 0x0c) + b * 28 + 0x10)
            size, off = struct.unpack_from('<II', d, m + u32(d, m + 0x10) + b * 8)
            ok = size == count * stride and m + off + size <= len(d) and stride >= 28
            self.vbs.append({'format': fmt, 'count': count, 'stride': stride, 'start': m + off, 'ok': ok,
                             'cloth': fmt & 0xf == 1, 'normal': 16,
                             'uv': (16 + 12 + (16 if fmt & 0x100 else 0)) if fmt & 0x1000 else None,
                             'skin': stride - (12 if fmt & 0x08000000 else 8),
                             'influences': ((fmt >> 28 & 7) + 1) // 2})
        gtab, itab = m + u32(d, m + 0x14), m + u32(d, m + 0x18)
        self.geoms = []
        for g in range(u16(d, m + 0x64)):
            tris, count = struct.unpack_from('<II', d, gtab + g * 24 + 12)
            self.geoms.append((count, m + u32(d, itab + g * 8 + 4)))
        # materials: 96 bytes each; +0x14 -> list of (u32 sampler state, u16 stage, u16 texture number),
        # +0x46 u16 length of that list, +0x28 u32 flags, +0x50 u32 number of the shader
        self.materials = []
        mat = m + u32(d, m + 0x24)
        for i in range(u16(d, m + 0x6a)):
            rec = mat + i * 96
            ptr, count = u32(d, rec + 0x14), u16(d, rec + 0x46)
            tex = [struct.unpack_from('<IHH', d, m + ptr + k * 8) for k in range(count)] if ptr else []
            self.materials.append({'textures': [t for _, _, t in tex], 'stages': [s for _, s, _ in tex],
                                   'flags': u32(d, rec + 0x28), 'shader': u32(d, rec + 0x50),
                                   'raw': d[rec:rec + 96]})
        self.slots, self.lods = u16(d, m + 0x13a), u16(d, m + 0x146)
        mtab = m + u32(d, m + 0xe8)
        self.meshes = []
        for i in range(self.slots * self.lods):
            rec = mtab + i * 84
            ref = u32(d, rec + 16)
            mesh = None
            if ref:
                # +56 u16 parts; each part (20 bytes at +16 ->) has its own bone list and geometry
                parts = [struct.unpack_from('<IHH', d, m + ref + k * 20) for k in range(max(1, u16(d, rec + 56)))]
                mref = u32(d, rec + 28)
                mesh = {'geom': parts[0][2], 'geoms': [g for _, _, g in parts], 'vb': u16(d, rec + 68),
                        'lists': [struct.unpack_from('<%dH' % count, d, m + ptr) for ptr, count, _ in parts],
                        'material': u32(d, m + mref) if mref else None,
                        'skin_table': m + u32(d, rec + 32) if u32(d, rec + 32) else None}
                mesh['bones'] = sum(mesh['lists'], ())
            self.meshes.append(mesh)
        self.normalise()
        gt = u32(d, m + 0xe4)
        self.groups = []
        for g in range(u16(d, m + 0x138) if gt else 0):
            mask = int.from_bytes(d[m + gt + g * 68 + 4:m + gt + g * 68 + 36], 'little')
            self.groups.append((u32(d, m + gt + g * 68), [k for k in range(256) if mask >> k & 1]))

    def normalise(self):
        """Bring the two rare kinds of mesh into the common form, in a private copy of the data,
        so that the rest of the exporter needs to know one kind only.
        Cloth buffers (format ends in 1: float3 position, float3 normal, tangent, uv, no bone
        bytes; the weights are 16-byte records of the mesh: 4 u8 index, 4 x 0, 4 u8 weight, ...)
        are rewritten as ordinary skinned vertices behind the file.
        A mesh of several parts (each with its own bone list) gets one joined bone list, and the
        bone indices of the vertices of the later parts are shifted by the lists before them."""
        d = bytearray(self.d)
        for b, vb in enumerate(self.vbs):
            if not vb['cloth'] or not vb['ok']:
                continue
            table = next((x['skin_table'] for x in self.meshes if x and x['vb'] == b and x['skin_table']), None)
            fmt, old, start = vb['format'], vb['stride'], vb['start']
            rest = 24 + (16 if fmt & 0x100 else 0)           # normal, tangent
            uv = rest if fmt & 0x1000 else None
            out = bytearray()
            for v in range(vb['count']):
                o = start + v * old
                out += d[o:o + 12] + bytes(4) + d[o + 12:o + rest]
                if uv is not None:
                    out += d[o + uv:o + uv + 8]
                if table is not None:
                    out += d[table + v * 16:table + v * 16 + 4] + d[table + v * 16 + 8:table + v * 16 + 12]
                else:
                    out += bytes(8)
            stride = len(out) // max(1, vb['count'])
            vb.update(start=len(d), stride=stride, uv=(stride - 16) if uv is not None else None,
                      skin=stride - 8, influences=4 if table is not None else 0)
            d += out
        shifted = set()
        for mesh in self.meshes:
            if not mesh or len(mesh['lists']) < 2 or mesh['vb'] >= len(self.vbs):
                continue
            vb, base = self.vbs[mesh['vb']], len(mesh['lists'][0])
            for g, bones in zip(mesh['geoms'][1:], mesh['lists'][1:]):
                count, off = self.geoms[g]
                for v in set(struct.unpack_from('<%dH' % count, d, off)):
                    if v < vb['count'] and (mesh['vb'], v) not in shifted and vb['influences'] and base < 256 - len(bones):
                        shifted.add((mesh['vb'], v))
                        o = vb['start'] + v * vb['stride'] + vb['skin']
                        for k in range(vb['influences']):
                            d[o + k] = min(255, d[o + k] + base)
                base += len(bones)
        self.d = bytes(d)

    def indices(self, i):
        out = ()
        for g in self.meshes[i]['geoms']:
            count, off = self.geoms[g]
            out += struct.unpack_from('<%dH' % count, self.d, off)
        return out

    def diffuse(self, material):
        """Number of the colour texture of a material, or None. The material
        lists its textures in shader order, the role is only visible in the
        name: <something>_d is the colour map (_n normal, _s specular, ...)."""
        if material is None or material >= len(self.materials):
            return None
        cand = []
        for t in self.materials[material]['textures']:
            if t < len(self.textures) and self.textures[t][0]:
                name, path = self.textures[t][0].lower(), self.textures[t][1].lower()
                if re.search(r'_d(_?\d+)?$', name) or PACKED.search(name):
                    detail = any(w in name for w in ('noise', 'detail', '_det', 'tile', 'scale', 'surface'))
                    cand.append((detail, 'textures_common' in path, len(cand), t))
        if not cand:                         # eyes of some figures: <name>_eye
            for t in self.materials[material]['textures']:
                if t < len(self.textures) and self.textures[t][0]:
                    name = self.textures[t][0].lower()
                    if 'eye' in name and not re.search(r'env|_ao|_n$|_s$', name):
                        return t
        return min(cand)[3] if cand else None

    def cutout(self, material, diffuse=None):
        """Number of the separate opacity map of a material, or None:
        <name>_cutout (clothes with holes) or <name>_t next to <name>_d (hair, fur)."""
        if material is None or material >= len(self.materials):
            return None
        base = None
        if diffuse is not None:
            base = re.sub(r'_d(_?\d+)?$', '', self.textures[diffuse][0].lower())
        for t in self.materials[material]['textures']:
            if t < len(self.textures) and self.textures[t][0]:
                name = self.textures[t][0].lower()
                if name.endswith('_cutout') or (base and name == base + '_t'):
                    return t
        return None

    def visible_slots(self):
        """Slots of the highest detail level that hold something to draw."""
        keep = None
        drawn = [s for s in range(self.slots) if self.meshes[s] is not None]
        prepared = any(len(set(self.indices(s))) < 3 for s in drawn)     # meshtool hide was used on it
        if self.groups and not prepared:     # enemy: first group = whole body, the others are cut pieces
            in_any = {s for _, slots in self.groups for s in slots}
            keep = set(self.groups[0][1]) | (set(range(self.slots)) - in_any)
        out = []
        for s in range(self.slots):
            mesh = self.meshes[s]
            if mesh is None or (keep is not None and s not in keep):
                continue
            vb = self.vbs[mesh['vb']] if mesh['vb'] < len(self.vbs) else None
            if vb is None or not vb['ok']:
                continue
            ix = self.indices(s)
            if len(set(ix[:300])) < 3 and len(set(ix)) < 3:      # emptied by meshtool hide
                continue
            out.append(s)
        return out


def skeleton(path):
    """[(inverse bind 3x4, parent, name hash)] of a .s2.skl"""
    m = open(path, 'rb').read()[128:]
    out = []
    for i in range(u32(m, 0x20)):
        rec = 0x48 + i * 104
        f = struct.unpack_from('<12f', m, rec)
        parent = u16(m, rec + 96)
        out.append(((f[0:4], f[4:8], f[8:12]), None if parent == 0xFFFF else parent, u32(m, rec + 88)))
    return out


# --------------------------------------------------------------- texture ---

class Texture:
    """.s2.tex: 128 byte file header ('pc', version, u32 size of the rest), then at 128:
    +12 u8 format (0 DXT1, else by size: 16 bytes per block = DXT5, 4 bytes per texel = BGRA),
    +20 u16 width, +22 u16 height, +28 u16 mip levels, +32 u32 -> table of (u32 size, u32 offset)
    per level; all offsets count from 128."""

    def __init__(self, path):
        self.d = d = open(path, 'rb').read()
        if d[:2] != b'pc' or len(d) < 200:
            raise ValueError('not a texture')
        k = 128
        self.format = d[k + 12]
        self.width, self.height = struct.unpack_from('<HH', d, k + 20)
        self.levels = max(1, u16(d, k + 28))
        table = k + u32(d, k + 32)
        self.mips = [struct.unpack_from('<II', d, table + 8 * i) for i in range(self.levels)]

    def kind(self, level=0):
        w, h = max(1, self.width >> level), max(1, self.height >> level)
        blocks = max(1, (w + 3) // 4) * max(1, (h + 3) // 4)
        size = self.mips[level][0]
        if size == blocks * 8:
            return 'dxt1'
        if size == blocks * 16:
            return 'dxt5'
        if size == w * h * 4:
            return 'bgra'
        if size == w * h:
            return 'l8'
        raise ValueError('texture format %d with %d bytes for %dx%d not understood' % (self.format, size, w, h))

    def decode(self, max_size=1024):
        """(width, height, RGBA bytes, has_alpha). Takes the first mip level
        that fits; a texture without small enough levels is thinned out by
        whole blocks (nearest neighbour)."""
        level = 0
        while level + 1 < self.levels and max(self.width >> level, self.height >> level) > max_size:
            level += 1
        w, h = max(1, self.width >> level), max(1, self.height >> level)
        step = 1
        while max(w, h) // step > max_size:
            step *= 2
        size, off = self.mips[level]
        data = self.d[128 + off:128 + off + size]
        kind = self.kind(level)
        if kind == 'bgra':
            rows = []
            for y in range(0, h, step):
                row = bytearray(data[y * w * 4:(y + 1) * w * 4])
                if step > 1:
                    row = bytearray(b''.join(bytes(row[x * 4:x * 4 + 4]) for x in range(0, w, step)))
                row[0::4], row[2::4] = row[2::4], row[0::4]
                rows.append(bytes(row))
            pix = b''.join(rows)
            return len(rows[0]) // 4, len(rows), pix, min(pix[3::4]) < 250
        if kind == 'l8':
            pix = bytearray(4 * w * h)
            pix[0::4] = pix[1::4] = pix[2::4] = data
            pix[3::4] = b'\xff' * (w * h)
            return w, h, bytes(pix), False
        return decode_dxt(data, w, h, kind, step)


def decode_dxt(data, w, h, kind, step=1):
    bw, bh = max(1, (w + 3) // 4), max(1, (h + 3) // 4)
    unit = 8 if kind == 'dxt1' else 16
    co = unit - 8                            # the colour part of a block
    rows = []
    unpack = struct.unpack_from
    transparent = False
    lut5 = [(i * 527 + 23) >> 6 for i in range(32)]
    lut6 = [(i * 259 + 33) >> 6 for i in range(64)]
    for by in range(0, bh, step):
        r0, r1, r2, r3 = [], [], [], []
        base = by * bw * unit
        for bx in range(0, bw, step):
            o = base + bx * unit
            c0, c1, bits = unpack('<HHI', data, o + co)
            ar, ag, ab = lut5[c0 >> 11], lut6[c0 >> 5 & 63], lut5[c0 & 31]
            br, bg, bb = lut5[c1 >> 11], lut6[c1 >> 5 & 63], lut5[c1 & 31]
            if kind == 'dxt1':
                if c0 > c1:
                    lut = (bytes((ar, ag, ab, 255)), bytes((br, bg, bb, 255)),
                           bytes(((2 * ar + br) // 3, (2 * ag + bg) // 3, (2 * ab + bb) // 3, 255)),
                           bytes(((ar + 2 * br) // 3, (ag + 2 * bg) // 3, (ab + 2 * bb) // 3, 255)))
                else:
                    lut = (bytes((ar, ag, ab, 255)), bytes((br, bg, bb, 255)),
                           bytes(((ar + br) // 2, (ag + bg) // 2, (ab + bb) // 2, 255)), b'\0\0\0\0')
                    if not transparent and bits & (bits >> 1) & 0x55555555:
                        transparent = True
                b = bits & 255; r0.append(lut[b & 3] + lut[b >> 2 & 3] + lut[b >> 4 & 3] + lut[b >> 6])
                b = bits >> 8 & 255; r1.append(lut[b & 3] + lut[b >> 2 & 3] + lut[b >> 4 & 3] + lut[b >> 6])
                b = bits >> 16 & 255; r2.append(lut[b & 3] + lut[b >> 2 & 3] + lut[b >> 4 & 3] + lut[b >> 6])
                b = bits >> 24; r3.append(lut[b & 3] + lut[b >> 2 & 3] + lut[b >> 4 & 3] + lut[b >> 6])
            else:
                rgb = ((ar, ag, ab), (br, bg, bb),
                       ((2 * ar + br) // 3, (2 * ag + bg) // 3, (2 * ab + bb) // 3),
                       ((ar + 2 * br) // 3, (ag + 2 * bg) // 3, (ab + 2 * bb) // 3))
                a0, a1 = data[o], data[o + 1]
                abits = int.from_bytes(data[o + 2:o + 8], 'little')
                if a0 > a1:
                    al = (a0, a1, (6 * a0 + a1) // 7, (5 * a0 + 2 * a1) // 7, (4 * a0 + 3 * a1) // 7,
                          (3 * a0 + 4 * a1) // 7, (2 * a0 + 5 * a1) // 7, (a0 + 6 * a1) // 7)
                else:
                    al = (a0, a1, (4 * a0 + a1) // 5, (3 * a0 + 2 * a1) // 5, (2 * a0 + 3 * a1) // 5,
                          (a0 + 4 * a1) // 5, 0, 255)
                if not transparent and (min(a0, a1) < 250 or a0 <= a1):
                    transparent = True           # maybe; export() looks at the texels
                for r, row in enumerate((r0, r1, r2, r3)):
                    px = bytearray(16)
                    for x in range(4):
                        k = r * 4 + x
                        c = rgb[bits >> (2 * k) & 3]
                        px[x * 4] = c[0]; px[x * 4 + 1] = c[1]; px[x * 4 + 2] = c[2]
                        px[x * 4 + 3] = al[abits >> (3 * k) & 7]
                    row.append(bytes(px))
        if step > 1:                         # one texel per kept block
            rows.append(b''.join(p[:4] for p in r0))
        else:
            rows += [b''.join(r0), b''.join(r1), b''.join(r2), b''.join(r3)]
    if step > 1:
        ow, oh = len(rows[0]) // 4, len(rows)
        return ow, oh, b''.join(rows), transparent
    if bw * 4 != w or bh * 4 != h:           # levels smaller than a block
        rows = [r[:w * 4] for r in rows[:h]]
    return w, h, b''.join(rows), transparent


def alpha_share(pix):
    """(share of texels below 16, share between 16 and 239) of the alpha channel"""
    a = pix[3::4]
    n = len(a) or 1
    hist = [0] * 256
    for v, c in zip(range(256), map(a.count, range(256))):
        hist[v] = c
    return sum(hist[:16]) / n, sum(hist[16:240]) / n


def with_mask(w, h, pix, mw, mh, mask):
    """pix with the green channel of mask as alpha (mask stretched to the size of pix)."""
    out = bytearray(pix)
    g = mask[1::4]
    if (mw, mh) == (w, h):
        out[3::4] = g
    else:
        xs = [x * mw // w for x in range(w)]
        rows = []
        for y in range(h):
            row = g[(y * mh // h) * mw:(y * mh // h + 1) * mw]
            rows.append(bytes(row[x] for x in xs))
        out[3::4] = b''.join(rows)
    return bytes(out)


def write_png(path, w, h, rgba, alpha=True):
    """8 bit PNG, RGBA or RGB, straight alpha."""
    if alpha:
        stride, colour, src = w * 4, 6, rgba
    else:
        buf = bytearray(w * h * 3)
        buf[0::3], buf[1::3], buf[2::3] = rgba[0::4], rgba[1::4], rgba[2::4]
        stride, colour, src = w * 3, 2, bytes(buf)
    raw = b''.join(b'\0' + src[y * stride:(y + 1) * stride] for y in range(h))

    def chunk(tag, body):
        return struct.pack('>I', len(body)) + tag + body + struct.pack('>I', zlib.crc32(tag + body))
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, colour, 0, 0, 0))
                + chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b''))


def find_texture(roots, name, path):
    for root in roots:
        for p in (os.path.join(root, *path.split('\\'), '_bin', 'pc64', name + '.s2.tex'),
                  os.path.join(root, name + '.s2.tex')):          # flat folder (for tests)
            if os.path.isfile(p):
                return p
    return None


# ------------------------------------------------------------------ pose ---

def mat_mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) + (a[i][3] if j == 3 else 0.0) for j in range(4)]
            for i in range(3)]


def mat_inv(a):
    (a00, a01, a02, tx), (a10, a11, a12, ty), (a20, a21, a22, tz) = a
    det = a00 * (a11 * a22 - a12 * a21) - a01 * (a10 * a22 - a12 * a20) + a02 * (a10 * a21 - a11 * a20)
    r = [[(a11 * a22 - a12 * a21) / det, (a02 * a21 - a01 * a22) / det, (a01 * a12 - a02 * a11) / det],
         [(a12 * a20 - a10 * a22) / det, (a00 * a22 - a02 * a20) / det, (a02 * a10 - a00 * a12) / det],
         [(a10 * a21 - a11 * a20) / det, (a01 * a20 - a00 * a21) / det, (a00 * a11 - a01 * a10) / det]]
    return [row + [-(row[0] * tx + row[1] * ty + row[2] * tz)] for row in r]


def rotation_about(point, axis, angle):
    """3x4 matrix: rotate by angle (radians) about the line through point along axis."""
    x, y, z = axis
    n = math.sqrt(x * x + y * y + z * z) or 1.0
    x, y, z = x / n, y / n, z / n
    c, s = math.cos(angle), math.sin(angle)
    t = 1 - c
    r = [[t * x * x + c, t * x * y - s * z, t * x * z + s * y],
         [t * x * y + s * z, t * y * y + c, t * y * z - s * x],
         [t * x * z - s * y, t * y * z + s * x, t * z * z + c]]
    return [r[i] + [point[i] - sum(r[i][k] * point[k] for k in range(3))] for i in range(3)]


IDENTITY = [[1.0, 0, 0, 0], [0, 1.0, 0, 0], [0, 0, 1.0, 0]]


def arm_segments(skel):
    """Bones of both arms (not the hands) -> (start, end, bone) of their arm segment in the bind
    pose: upper arm with its twist and pad bones, forearm with its twist and sleeve bones."""
    crc = lambda s: zlib.crc32(s.encode())
    by_hash = {h: i for i, (_, _, h) in enumerate(skel)}
    place = []
    for inv, parent, h in skel:
        b = mat_inv(inv)
        place.append((b[0][3], b[1][3], b[2][3]))
    children = {}
    for i, (_, parent, _) in enumerate(skel):
        children.setdefault(parent, []).append(i)

    def below(i, stop):
        out, todo = [], [i]
        while todo:
            j = todo.pop()
            if j == stop:
                continue
            out.append(j)
            todo += children.get(j, [])
        return out
    drape = {}
    for side in 'lr':
        up, fore, hand = (by_hash.get(crc('bip01 %s %s' % (side, part))) for part in ('upperarm', 'forearm', 'hand'))
        if up is None or fore is None:
            continue
        end = place[hand] if hand is not None else place[fore]
        for j in below(up, fore):
            drape[j] = (place[up], place[fore], up)
        for j in below(fore, hand):
            drape[j] = (place[fore], end, fore)
    return drape


def arm_pose(skel, degrees, elbow=12.0, turns_only=False):
    """One 3x4 matrix per bone (model space, bind pose -> posed) that lowers
    both arms: each upper arm turns about the front/back axis through its
    shoulder until it points `degrees` further down, the forearm bends a
    little. Everything below a turned bone follows.
    turns_only: instead {bone name hash: the turn of that bone alone}, for clip_pose."""
    crc = lambda s: zlib.crc32(s.encode())
    by_hash = {h: i for i, (_, _, h) in enumerate(skel)}
    place = []
    for inv, parent, h in skel:
        b = mat_inv(inv)
        place.append((b[0][3], b[1][3], b[2][3]))
    own = [IDENTITY] * len(skel)
    for side in 'lr':
        up, fore, hand = (by_hash.get(crc('bip01 %s %s' % (side, part))) for part in ('upperarm', 'forearm', 'hand'))
        if up is None or fore is None:
            continue
        s, e = place[up], place[fore]
        arm = (e[0] - s[0], e[1] - s[1], e[2] - s[2])
        length = math.sqrt(sum(c * c for c in arm)) or 1.0
        # angle of the arm below the horizontal now; turn it down to `degrees` in the plane
        # spanned by the arm and straight down
        down_now = math.asin(max(-1.0, min(1.0, -arm[2] / length)))
        turn = math.radians(degrees) - down_now
        if turn > 0.01:
            axis = (-arm[1], arm[0], 0.0)
            own[up] = rotation_about(s, axis, turn)
            # cloth that hangs from the arm (sleeve chains) keeps hanging straight down
            sleeves = {crc('bone_%s_sleeve_%d_%d' % (side, a, b)) for a in range(1, 9) for b in range(1, 9)}
            for i, (_, parent, h) in enumerate(skel):
                if h in sleeves and (parent is None or skel[parent][2] not in sleeves):
                    own[i] = rotation_about(place[i], axis, -turn)
            if hand is not None and elbow:
                hpos = place[hand]
                fa = (hpos[0] - e[0], hpos[1] - e[1], hpos[2] - e[2])
                # bend the forearm forward (the figure looks along -y)
                bend_axis = (fa[2], 0.0, -fa[0])                      # fa x (0,-1,0)
                own[fore] = rotation_about(e, bend_axis, math.radians(elbow))
    if turns_only:
        return {skel[i][2]: m for i, m in enumerate(own) if m is not IDENTITY}
    drape = arm_segments(skel)
    total = [None] * len(skel)

    def resolve(i):
        if total[i] is None:
            parent = skel[i][1]
            # a child is first moved by its own turn (about its bind place), then by all of its parents
            total[i] = own[i] if parent is None else mat_mul(resolve(parent), own[i])
        return total[i]
    for i in range(len(skel)):
        resolve(i)
    return total, drape


def smooth(lo, hi, x):
    t = max(0.0, min(1.0, (x - lo) / (hi - lo)))
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------- animation ---

class Animation:
    """.s2.anim: clips of one skeleton. main (file offset in u32 at 16): +0 u32 -> clip records
    (0x18 in most files, further back in some combat sets), +0x10 u32 clip count; one 48-byte
    record per clip: u32 -> name, float seconds, u32 -> track table, float, 16 bytes 0,
    u16 track count (= bones of the skeleton; the two bytes behind it are not always 0).
    Track table: 20 bytes per bone: u32 -> data (0 = none), u32 0, u32 crc32 of the bone name,
    u32 bone number, u16 0, u16 kind. kind is a set of bits:
        0x20 one rotation      0x04 rotation keys
        0x08 one position      0x01 position keys      (0x10 / 0x02: scale, not read)
    Data, not aligned: if there are keys: u32 n, then n-1 u16 key times (the first key is at 0,
    0xffff = end); if it has a position: float range; then the one position, the one rotation,
    the position keys, the rotation keys (whichever exist). A position is 3 u16
    (value = (u / 32767.5 - 1) * range), relative to the parent bone. A rotation is a little
    endian u64: three 21-bit numbers x y z (value = n / 2^20 - 1), top bit = w is negative,
    w = sqrt(1 - x2 - y2 - z2).
    A bone without rotation or position keeps the one of the bind pose."""

    def __init__(self, path):
        d = open(path, 'rb').read()
        self.m = m = d[u32(d, 16):]                  # main; a resource table may come first
        self.clips = {}
        first = u32(m, 0)
        if not 0x18 <= first <= len(m) - 48:
            first = 0x18
        for c in range(u32(m, 0x10)):
            rec = first + c * 48
            name_at, seconds, table = struct.unpack_from('<IfI', m, rec)
            name = m[name_at:m.index(b'\0', name_at)].decode('latin-1')
            self.clips[name] = (seconds, table, u16(m, rec + 0x20))

    def tracks(self, clip):
        """{bone name hash: (times, positions or None, rotations or None)}; times in 0..1"""
        seconds, table, count = self.clips[clip]
        m, out = self.m, {}
        for i in range(count):
            off, _, name, bone, _, kind = struct.unpack_from('<IIIIHH', m, table + i * 20)
            if not off or kind & ~0x2d:
                continue
            times, o = [0.0], off
            if kind & 0x05:
                n = u32(m, o)
                times += [t / 65535.0 for t in struct.unpack_from('<%dH' % (n - 1), m, o + 4)]
                o += 4 + 2 * (n - 1)
            pos = rot = None
            rng = 0.0
            if kind & 0x09:
                rng = struct.unpack_from('<f', m, o)[0]
                o += 4

            def read_pos(n, o):
                raw = struct.unpack_from('<%dH' % (3 * n), m, o)
                return [tuple((raw[3 * k + j] / 32767.5 - 1) * rng for j in range(3)) for k in range(n)]

            def read_rot(n, o):
                out_ = []
                for v in struct.unpack_from('<%dQ' % n, m, o):
                    x, y, z = ((v >> s & 0x1fffff) / 1048576.0 - 1 for s in (0, 21, 42))
                    w = math.sqrt(max(0.0, 1 - x * x - y * y - z * z))
                    out_.append((x, y, z, -w if v >> 63 else w))
                return out_
            # single values first, then the keys; position before rotation in both
            if kind & 0x08:
                pos = read_pos(1, o); o += 6
            if kind & 0x20:
                rot = read_rot(1, o); o += 8
            if kind & 0x01:
                pos = read_pos(len(times), o); o += 6 * len(times)
            if kind & 0x04:
                rot = read_rot(len(times), o)
            out[name] = (times, pos, rot)
        return out


# the bones of the body itself; skirt, sleeve, hair, face and weapon bones are not in it
BODY = {zlib.crc32(('bip01' + part).encode()) for part in
        ['', ' pelvis', ' spine', ' spine1', ' spine2', ' spine3', ' neck', ' neck1', ' head']
        + [' %s %s' % (side, limb) for side in 'lr' for limb in
           ['clavicle', 'upperarm', 'forearm', 'hand', 'thigh', 'calf', 'foot', 'toe0', 'foretwist']
           + ['finger%d%s' % (f, j) for f in range(5) for j in ('', '1', '2')]]}


LEGS = {zlib.crc32(('bip01 %s %s' % (side, limb)).encode()) for side in 'lr' for limb in ('thigh', 'calf', 'foot', 'toe0')}


def matrix_quat(m):
    """Rotation of a 3x4 matrix (its axes may carry a scale) as x y z w."""
    r = [[m[i][j] for j in range(3)] for i in range(3)]
    for j in range(3):
        n = math.sqrt(sum(r[i][j] ** 2 for i in range(3))) or 1.0
        for i in range(3):
            r[i][j] /= n
    t = r[0][0] + r[1][1] + r[2][2]
    if t > 0:
        s = math.sqrt(t + 1) * 2
        return ((r[2][1] - r[1][2]) / s, (r[0][2] - r[2][0]) / s, (r[1][0] - r[0][1]) / s, s / 4)
    i = max(range(3), key=lambda k: r[k][k])
    j, k = (i + 1) % 3, (i + 2) % 3
    s = math.sqrt(max(1e-12, 1 + r[i][i] - r[j][j] - r[k][k])) * 2
    q = [0.0, 0.0, 0.0, 0.0]
    q[i] = s / 4; q[j] = (r[j][i] + r[i][j]) / s; q[k] = (r[k][i] + r[i][k]) / s; q[3] = (r[k][j] - r[j][k]) / s
    return tuple(q)


def robe(mdl, slots, skel):
    """True if the figure wears something long that does not follow the legs: many vertices
    below the knees that hang on the hips or the spine. Its legs would step through it."""
    by_hash = {h: i for i, (_, _, h) in enumerate(skel)}
    calf = by_hash.get(zlib.crc32(b'bip01 l calf'))
    if calf is None:
        return False
    knee = mat_inv(skel[calf][0])[2][3]
    leg = {i for i, (_, _, h) in enumerate(skel) if h in LEGS}      # skirt bones below them count as loose
    d, loose, seen = mdl.d, 0, set()
    for s in slots:
        mesh = mdl.meshes[s]
        vb = mdl.vbs[mesh['vb']]
        bones, n_inf, skin = mesh['bones'], vb['influences'], vb['skin']
        if not n_inf or skin is None:        # cloth the game simulates
            for v in set(mdl.indices(s)):
                if v < vb['count'] and (mesh['vb'], v) not in seen:
                    seen.add((mesh['vb'], v))
                    loose += struct.unpack_from('<f', d, vb['start'] + v * vb['stride'] + 8)[0] < knee - 0.05
            continue
        for v in set(mdl.indices(s)):
            if (mesh['vb'], v) in seen or v >= vb['count']:
                continue
            seen.add((mesh['vb'], v))
            o = vb['start'] + v * vb['stride']
            if struct.unpack_from('<f', d, o + 8)[0] < knee - 0.05:
                top = max(zip(d[o + skin + 4:o + skin + 4 + n_inf], d[o + skin:o + skin + n_inf]))[1]
                if top < len(bones) and bones[top] not in leg:
                    loose += 1
    return loose > 120


def wide_sleeves(mdl, slots, skel):
    """True if much cloth hangs far from the forearms (wide sleeves). On a raised forearm
    it would stand out stiffly, so such figures keep their arms down."""
    drape = arm_segments(skel)
    by_hash = {h: i for i, (_, _, h) in enumerate(skel)}
    fore = {by_hash.get(zlib.crc32(('bip01 %s forearm' % side).encode())) for side in 'lr'}
    d, far_ones, seen = mdl.d, 0, set()
    for s in slots:
        mesh = mdl.meshes[s]
        vb = mdl.vbs[mesh['vb']]
        bones, n_inf, skin = mesh['bones'], vb['influences'], vb['skin']
        if not n_inf or skin is None:
            continue                         # not bound to bones
        for v in set(mdl.indices(s)):
            if (mesh['vb'], v) in seen or v >= vb['count']:
                continue
            seen.add((mesh['vb'], v))
            o = vb['start'] + v * vb['stride']
            top = max(zip(d[o + skin + 4:o + skin + 4 + n_inf], d[o + skin:o + skin + n_inf]))[1]
            seg = drape.get(bones[top]) if top < len(bones) else None
            if not seg or seg[2] not in fore:
                continue
            a, b, _ = seg
            e = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
            ln = math.sqrt(sum(c * c for c in e)) or 1.0
            if axis_offset(a, (e[0] / ln, e[1] / ln, e[2] / ln), struct.unpack_from('<3f', d, o))[1] > 0.17:
                far_ones += 1
    return far_ones > 60


def quat_matrix(q):
    x, y, z, w = q
    n = math.sqrt(x * x + y * y + z * z + w * w) or 1.0
    x, y, z, w = x / n, y / n, z / n, w / n
    return [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]


def sample(times, values, t):
    """value at time t (0..1): position (lerp) or rotation (shortest lerp, normalised later)"""
    if len(values) == 1:
        return values[0]
    k = 0
    while k + 2 < len(times) and times[k + 1] <= t:
        k += 1
    a, b = values[k], values[k + 1]
    span = times[k + 1] - times[k]
    f = 0.0 if span <= 0 else max(0.0, min(1.0, (t - times[k]) / span))
    if len(a) == 4 and sum(x * y for x, y in zip(a, b)) < 0:
        b = tuple(-x for x in b)
    return tuple(x + (y - x) * f for x, y in zip(a, b))


def clip_pose(skel, tracks, t, anchor=True, turn=None, legs=1.0, hold=None):
    """One 3x4 matrix per bone (model space, bind pose -> pose of the clip at time t in 0..1).
    anchor: the root bone keeps its bind place and direction, so the figure stays where the
    model stands (clips carry the place of the scene they were made for).
    hold: {bone name hash: turn in the bind pose (arm_pose turns_only)}: these bones do not
    follow the clip, they keep their bind direction plus that turn."""
    bind = [mat_inv(inv) for inv, _, _ in skel]
    world = [None] * len(skel)

    def resolve(i):
        if world[i] is not None:
            return world[i]
        inv, parent, name = skel[i]
        local = bind[i] if parent is None else mat_mul(mat_inv(bind[parent]), bind[i])
        tr = tracks.get(name)
        if hold and name in hold:
            tr = None
            local = mat_mul(local, mat_mul(skel[i][0], mat_mul(hold[name], bind[i])))
        if tr and not (anchor and parent is None):
            times, pos, rot = tr
            new = [row[:] for row in local]
            if rot:
                q = sample(times, rot, t)
                if legs < 1.0 and name in LEGS:          # stay near the bind pose
                    b = matrix_quat(local)
                    if sum(x * y for x, y in zip(b, q)) < 0:
                        q = tuple(-x for x in q)
                    q = tuple(x + (y - x) * legs for x, y in zip(b, q))
                r = quat_matrix(q)
                for j in range(3):               # keep the scale that the bind pose has on this axis
                    sc = math.sqrt(sum(local[k][j] ** 2 for k in range(3)))
                    for k in range(3):
                        new[k][j] = r[k][j] * sc
            if pos:
                p = sample(times, pos, t)
                for k in range(3):
                    new[k][3] = p[k]
            local = new
        world[i] = local if parent is None else mat_mul(resolve(parent), local)
        return world[i]
    out = [mat_mul(resolve(i), skel[i][0]) for i in range(len(skel))]
    return [mat_mul(turn, m) for m in out] if turn else out


def misfit(mdl, slots, skel):
    """Share of the vertices that lie far (45 cm) from the bone they hang on most. A model
    on its own skeleton has few (up to 0.15, capes and robes); bound to another skeleton it
    is 0.4 and more, and any pose would tear it apart."""
    place = []
    for inv, _, _ in skel:
        b = mat_inv(inv)
        place.append((b[0][3], b[1][3], b[2][3]))
    d, far, n = mdl.d, 0, 0
    for s in slots:
        mesh = mdl.meshes[s]
        vb = mdl.vbs[mesh['vb']]
        bones, n_inf, skin = mesh['bones'], vb['influences'], vb['skin']
        if not n_inf or skin is None:
            continue
        for v in sorted(set(mdl.indices(s)))[::5]:
            if v >= vb['count']:
                continue
            o = vb['start'] + v * vb['stride']
            top = max(zip(d[o + skin + 4:o + skin + 4 + n_inf], d[o + skin:o + skin + n_inf]))[1]
            n += 1
            if top >= len(bones) or bones[top] >= len(skel):
                far += 1
                continue
            x, y, z = struct.unpack_from('<3f', d, o)
            q = place[bones[top]]
            far += (x - q[0]) ** 2 + (y - q[1]) ** 2 + (z - q[2]) ** 2 > 0.2025
    return far / n if n else 0.0


class Pose(list):
    """The matrices of a pose, plus .props (see hand_props)."""
    props = None


def hand_props(skel):
    """Bones below a hand that are not fingers hold a weapon. Figures converted from another
    skeleton can have coat tails on them, which then fly about with the hand: build_meshes
    moves such vertices, if they are far from the hand, with the hips instead.
    {bone: place of its hand in the bind pose, None: the hip bone}"""
    hands = {zlib.crc32(('bip01 %s hand' % side).encode()) for side in 'lr'}
    hips = next((i for i, (_, _, h) in enumerate(skel) if h == zlib.crc32(b'bip01 pelvis')), 0)
    out = {None: hips}
    for i, (_, parent, h) in enumerate(skel):
        if h in BODY:
            continue
        j = parent
        while j is not None and skel[j][2] not in BODY:
            j = skel[j][1]
        if j is not None and skel[j][2] in hands:
            b = mat_inv(skel[j][0])
            out[i] = (b[0][3], b[1][3], b[2][3])
    return out


def facing(skel, poses):
    """Angle (radians, about the vertical) by which the hips are turned away from the bind
    pose, averaged over the poses. Clips of the hero selection stand at an angle."""
    hips = {zlib.crc32(b'bip01 pelvis'), zlib.crc32(b'bip01')}
    i = next((k for k, (_, _, h) in enumerate(skel) if h == zlib.crc32(b'bip01 pelvis')),
             next((k for k, (_, _, h) in enumerate(skel) if h in hips), None))
    if i is None:
        return 0.0
    sx = sy = 0.0
    for pose in poses:
        m = pose[i]
        sx += -m[0][1]; sy += -m[1][1]               # where the bind pose forward (0,-1,0) points now
    return math.atan2(sx, -sy)


# ---------------------------------------------------------------- export ---

def parse_slots(text):
    out = set()
    for part in (text or '').split(','):
        if part:
            a, _, b = part.partition('-')
            out.update(range(int(a), int(b or a) + 1))
    return out


PLUMB = 0.8                              # how far hanging cloth is pulled plumb (0..1)
HANG_NEAR, HANG_FAR = 0.07, 0.16         # metres from the arm axis: below = arm, above = hanging cloth


def axis_offset(a, e, p):
    """(vector from the line a + t*e to p, its length); e has length 1"""
    ox, oy, oz = p[0] - a[0], p[1] - a[1], p[2] - a[2]
    t = ox * e[0] + oy * e[1] + oz * e[2]
    ox, oy, oz = ox - t * e[0], oy - t * e[1], oz - t * e[2]
    return (ox, oy, oz), math.sqrt(ox * ox + oy * oy + oz * oz)


def hang_angles(mdl, slots, pose, drape):
    """Sleeves and cape ends are bound to the arm bones and turn with them. Per
    arm segment: if the vertices far from the arm axis lie on one side of it
    (cloth, not armour all around) and do not point up after the pose, the
    angle that turns them about the arm until they hang down.
    {bone: {'a','e' bind axis, 'pa','pe' posed axis, 'phi'}} for every bone of such a segment."""
    d = mdl.d
    sums = {}                                # segment bone -> [sx, sy, sz, weight]
    seen = set()
    for s in slots:
        mesh = mdl.meshes[s]
        vb = mdl.vbs[mesh['vb']]
        bones, n_inf, skin = mesh['bones'], vb['influences'], vb['skin']
        if not n_inf or skin is None:
            continue                         # not bound to bones
        for v in set(mdl.indices(s)):
            if (mesh['vb'], v) in seen or v >= vb['count']:
                continue
            seen.add((mesh['vb'], v))
            o = vb['start'] + v * vb['stride']
            idx, wts = d[o + skin:o + skin + n_inf], d[o + skin + 4:o + skin + 4 + n_inf]
            top = max(zip(wts, idx))[1]
            seg = drape.get(bones[top]) if top < len(bones) else None
            if not seg:
                continue
            a, b, sb = seg
            e = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
            ln = math.sqrt(sum(c * c for c in e)) or 1.0
            e = (e[0] / ln, e[1] / ln, e[2] / ln)
            off, far = axis_offset(a, e, struct.unpack_from('<3f', d, o))
            k = smooth(HANG_NEAR, HANG_FAR, far)
            if k > 0:
                acc = sums.setdefault(sb, [0.0, 0.0, 0.0, 0.0, a, e])
                acc[0] += k * off[0] / far; acc[1] += k * off[1] / far; acc[2] += k * off[2] / far; acc[3] += k
    segments = {}
    for sb, (sx, sy, sz, w, a, e) in sums.items():
        ln = math.sqrt(sx * sx + sy * sy + sz * sz)
        if w < 20 or ln / w < 0.5:
            continue                         # too few, or all around the arm
        m = pose[sb]
        rot = lambda v: tuple(m[i][0] * v[0] + m[i][1] * v[1] + m[i][2] * v[2] for i in range(3))
        pe = rot(e)
        n = math.sqrt(sum(c * c for c in pe)) or 1.0
        pe = (pe[0] / n, pe[1] / n, pe[2] / n)
        pa = tuple(m[i][0] * a[0] + m[i][1] * a[1] + m[i][2] * a[2] + m[i][3] for i in range(3))
        mean = rot((sx / ln, sy / ln, sz / ln))
        t = mean[0] * pe[0] + mean[1] * pe[1] + mean[2] * pe[2]
        mean = (mean[0] - t * pe[0], mean[1] - t * pe[1], mean[2] - t * pe[2])
        g = (pe[2] * pe[0], pe[2] * pe[1], pe[2] * pe[2] - 1.0)       # down, made perpendicular to the arm
        nm, ng = math.sqrt(sum(c * c for c in mean)), math.sqrt(sum(c * c for c in g))
        if nm < 1e-6 or ng < 0.2:
            continue
        mean, g = tuple(c / nm for c in mean), tuple(c / ng for c in g)
        cos = sum(x * y for x, y in zip(mean, g))
        if cos < -0.25:
            continue                         # points up: spikes, shoulder armour
        cr = (mean[1] * g[2] - mean[2] * g[1], mean[2] * g[0] - mean[0] * g[2], mean[0] * g[1] - mean[1] * g[0])
        phi = math.atan2(sum(x * y for x, y in zip(cr, pe)), cos)
        segments[sb] = {'a': a, 'e': e, 'pa': pa, 'pe': pe, 'phi': phi}
    return {bone: segments[seg[2]] for bone, seg in drape.items() if seg[2] in segments}


def build_meshes(mdl, slots, pose=None, drape=None, positions_only=False):
    """Per slot: positions, normals, uvs (lists of tuples, y up, facing +z) and
    triangles, with only the vertices the mesh uses."""
    d = mdl.d
    hang = hang_angles(mdl, slots, pose, drape) if pose and drape else {}
    props = getattr(pose, 'props', None) or {}
    result = []
    for s in slots:
        mesh = mdl.meshes[s]
        vb = mdl.vbs[mesh['vb']]
        ix = mdl.indices(s)
        used = sorted(set(ix))
        if used[-1] >= vb['count']:
            continue
        number = {v: k for k, v in enumerate(used)}
        stride, start = vb['stride'], vb['start']
        pos, nrm, uvs = [], [], []
        bones, n_inf, skin = mesh['bones'], vb['influences'], vb['skin']
        for v in used:
            o = start + v * stride
            x, y, z, _, nx, ny, nz = struct.unpack_from('<7f', d, o)
            if pose and not n_inf and None in props:
                # cloth the game simulates (no bone weights): it goes along with the hips
                m = pose[props[None]]
                x, y, z, nx, ny, nz = (m[0][0] * x + m[0][1] * y + m[0][2] * z + m[0][3],
                                       m[1][0] * x + m[1][1] * y + m[1][2] * z + m[1][3],
                                       m[2][0] * x + m[2][1] * y + m[2][2] * z + m[2][3],
                                       m[0][0] * nx + m[0][1] * ny + m[0][2] * nz,
                                       m[1][0] * nx + m[1][1] * ny + m[1][2] * nz,
                                       m[2][0] * nx + m[2][1] * ny + m[2][2] * nz)
            elif pose and n_inf and skin is not None:
                idx, wts = d[o + skin:o + skin + n_inf], d[o + skin + 4:o + skin + 4 + n_inf]
                total = sum(wts)
                if total and all(b < len(bones) and bones[b] < len(pose) for b, w in zip(idx, wts) if w):
                    px = py = pz = qx = qy = qz = 0.0
                    for b, w in zip(idx, wts):
                        if w:
                            bone = bones[b]
                            if bone in props:    # bound to something held in the hand, but far from it
                                hx, hy, hz = props[bone]
                                if (x - hx) ** 2 + (y - hy) ** 2 + (z - hz) ** 2 > 0.09:
                                    bone = props[None]
                            m = pose[bone]
                            w /= total
                            px += w * (m[0][0] * x + m[0][1] * y + m[0][2] * z + m[0][3])
                            py += w * (m[1][0] * x + m[1][1] * y + m[1][2] * z + m[1][3])
                            pz += w * (m[2][0] * x + m[2][1] * y + m[2][2] * z + m[2][3])
                            qx += w * (m[0][0] * nx + m[0][1] * ny + m[0][2] * nz)
                            qy += w * (m[1][0] * nx + m[1][1] * ny + m[1][2] * nz)
                            qz += w * (m[2][0] * nx + m[2][1] * ny + m[2][2] * nz)
                    top = max(zip(wts, idx))[1]
                    h = hang.get(bones[top]) if top < len(bones) else None
                    if h:
                        # cloth far from the arm is turned about the arm until it hangs down
                        far = axis_offset(h['a'], h['e'], (x, y, z))[1]
                        k = smooth(HANG_NEAR, HANG_FAR, far)
                        if k > 0:
                            r = rotation_about(h['pa'], h['pe'], h['phi'] * k)
                            px, py, pz = (r[i][0] * px + r[i][1] * py + r[i][2] * pz + r[i][3] for i in range(3))
                            qx, qy, qz = (r[i][0] * qx + r[i][1] * qy + r[i][2] * qz for i in range(3))
                            # the arm is not level, so "down, square to the arm" still slants:
                            # the further out, the more the cloth is pulled plumb
                            off, far2 = axis_offset(h['pa'], h['pe'], (px, py, pz))
                            c = PLUMB * smooth(HANG_NEAR, 0.30, far)
                            if far2 > 1e-6 and off[2] < 0 and c > 0:
                                nd = (off[0] / far2 * (1 - c), off[1] / far2 * (1 - c), off[2] / far2 * (1 - c) - c)
                                nl = math.sqrt(nd[0] ** 2 + nd[1] ** 2 + nd[2] ** 2) or 1.0
                                px += nd[0] / nl * far2 - off[0]
                                py += nd[1] / nl * far2 - off[1]
                                low = min(pz, 0.03)          # not through the ground
                                pz = max(pz + nd[2] / nl * far2 - off[2], low)
                    x, y, z, nx, ny, nz = px, py, pz, qx, qy, qz
            ln = math.sqrt(nx * nx + ny * ny + nz * nz)
            if not 1e-6 < ln < 1e6:
                nx, ny, nz, ln = 0.0, -1.0, 0.0, 1.0
            pos.append((x, z, -y))                                   # game: z up, looks along -y
            nrm.append((nx / ln, nz / ln, -ny / ln))
            uvs.append(struct.unpack_from('<2f', d, o + vb['uv']) if vb['uv'] is not None else (0.0, 0.0))
        if positions_only:
            result.append({'slot': s, 'pos': pos})
            continue
        tris = [(number[ix[k]], number[ix[k + 1]], number[ix[k + 2]]) for k in range(0, len(ix) - 2, 3)]
        tris = [t for t in tris if t[0] != t[1] and t[1] != t[2] and t[0] != t[2]]
        # counter-clockwise seen from where the normals point (WPF front face)
        agree = 0
        for a, b, c in tris[:400]:
            pa, pb, pc = pos[a], pos[b], pos[c]
            ux, uy, uz = pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2]
            vx, vy, vz = pc[0] - pa[0], pc[1] - pa[1], pc[2] - pa[2]
            gx, gy, gz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
            n = nrm[a]
            agree += 1 if gx * n[0] + gy * n[1] + gz * n[2] > 0 else -1
        if agree < 0:
            tris = [(a, c, b) for a, b, c in tris]
        if tris:
            result.append({'slot': s, 'material': mesh['material'], 'pos': pos, 'nrm': nrm, 'uv': uvs, 'tris': tris})
    return result


# --------------------------------------------------------------- weapons ---

# short names for --weapon MODEL@BONE
WEAPON_BONES = {'r': 'bone_r_weapon', 'l': 'bone_l_weapon', 'shield': 'bone_shield', '': 'bone_r_weapon'}

# --weapon auto: what a new hero of each class holds in the hero selection. Paths below a res
# root. The clip character_select_idle_1 is made for these: the warrior carries a two-handed
# axe across the body (right hand at the grip, left hand further up the shaft), the ranger a
# long sword in the right hand with the point to the ground and a bow in the left fist, the
# mage stands her staff on the ground with the right hand.
# loottable.s2.sdf start_loot: warrior iw=w2_001 (+ crossbow xb_001), ranger iw=s2_002 + bow
# bw_002, mage iw=st_003. Which model an item code shows was not found in any table; the
# models here are chosen by the looks of new heroes in the game and by name. The crossbow or
# bow that the game hangs on the back outside the hero selection is not drawn by `auto`.
CLASS_WEAPONS = {
    'warrior': [('equipment/weapons/2hw_axe_02-long_dwf_2/0/_bin/pc64/0.s2.mdl', 'r', '')],
    'ranger': [('equipment/weapons/2hs_sword_02-bas_gen_1/0/_bin/pc64/0.s2.mdl', 'r', ''),
               ('equipment/weapons/bows/bow_bow_02-ranger_gen_1/0/_bin/pc64/0.s2.mdl', 'l', '')],
    'mage': [('equipment/weapons/staff_staff_01-med_gen_1/0/_bin/pc64/0.s2.mdl', 'r', '')],
}
CLASS_WORDS = (('warrior', ('dwarf',)), ('ranger', ('human_male', 'male_skeleton')), ('mage', ('elf_female', 'female_skeleton')))


def bone_hash(name):
    """crc32 of a bone name; '#04ba186e' gives the number itself (bones whose name is not known)."""
    return int(name[1:], 16) if name.startswith('#') else zlib.crc32(name.lower().encode())


def hero_class(*paths):
    """warrior / ranger / mage from the path of the skeleton or the animation set, or None."""
    for path in paths:
        low = (path or '').replace('\\', '/').lower()
        for name, words in CLASS_WORDS:
            if any('/%s/' % w in low for w in words):
                return name
    return None


def parse_weapons(values, roots, skl=None, anim=None, log=print):
    """--weapon values -> [(model file, bone name, {option: value})].
    MODEL[@BONE[@OPTION,OPTION...]]; MODEL is a file, or a path below one of the res roots
    (with or without \\_bin\\pc64\\<name>.s2.mdl), or auto / warrior / ranger / mage for the
    table above. BONE: r (default) l shield, or the name of any bone of the skeleton.
    Options: flip (turned half round its long axis; on bone_l_weapon, the mirror image of the
    right one, a weapon is turned so by itself and flip turns it back), turn (end over end: the point where the
    pommel was), shift=METRES (moved along its long axis towards the point), scale=FACTOR,
    lay (for a bone on the back: the weapon lies along the bone's y axis, flat on its x axis),
    skl=FILE (the model is a figure that carries the weapon as a mesh on that bone of its own
    skeleton FILE), slots=LIST (only these mesh slots of the model)."""
    out = []
    for value in values:
        fields = value.split('@')
        model, bone = fields[0], fields[1] if len(fields) > 1 else ''
        opts = {}
        for o in (fields[2].split(',') if len(fields) > 2 else []):
            if o:
                k, _, v = o.partition('=')
                opts[k.lower()] = v or True
        if model.lower() in ('auto', 'warrior', 'ranger', 'mage'):
            cls = hero_class(anim, skl) if model.lower() == 'auto' else model.lower()
            if cls is None:
                log('--weapon auto: the class is not clear from --anim / --skl, no weapon')
                continue
            todo = [(m, b, dict(opts)) for m, b, _ in CLASS_WEAPONS[cls] if not bone or bone.lower() == b]
        else:
            todo = [(model, bone, opts)]
        for model, bone, opts in todo:
            path = model if os.path.isfile(model) else None
            if path is None:
                rel = model.replace('\\', '/').strip('/')
                leaf = rel.split('/')[-1]
                for root in roots:
                    for cand in (rel, '%s/_bin/pc64/%s.s2.mdl' % (rel, leaf), '%s/0/_bin/pc64/0.s2.mdl' % rel):
                        f = os.path.join(root, *cand.split('/'))
                        if os.path.isfile(f):
                            path = path or f
            if path is None:
                log('weapon model not found: ' + model)
                continue
            out.append((path, WEAPON_BONES.get(bone.lower(), bone), opts))
    return out


def weapon_shape(path, bone, opts, log=print):
    """One weapon, in the space of the bone that carries it: (model, [per slot: slot, material,
    vertices (x y z, nx ny nz, u v) and triangles]).
    A weapon model lies along its z axis, grip at the origin, point or head at +z, edge along
    x, flat side along y. The weapon bones of the skeletons look along the weapon with their x
    axis (point at +x), the edge lies along their y axis: bone = (z, x, y) of the model.
    With skl=FILE the model is a figure (Agandaur) whose weapon is a mesh on that bone of its
    own skeleton; its bind pose gives the place in the bone directly."""
    mdl = Model(open(path, 'rb').read())
    d, own, pick = mdl.d, None, None
    if opts.get('skl'):
        own_skel = skeleton(opts['skl'])
        own = next((i for i, (_, _, h) in enumerate(own_skel) if h == bone_hash(bone)), None)
        if own is None:
            log('%s has no bone %s' % (opts['skl'], bone))
            return mdl, []
        inv = own_skel[own][0]
    slots = [s for s in range(mdl.slots) if mdl.meshes[s] is not None and mdl.meshes[s]['vb'] < len(mdl.vbs)
             and mdl.vbs[mdl.meshes[s]['vb']]['ok']] if own is not None else mdl.visible_slots()
    if opts.get('slots'):
        pick = parse_slots(opts['slots'])
        slots = [s for s in slots if s in pick]
    # in the weapon's own frame (x along it, y edge, z flat side): flip, turn, scale, shift
    flip = bool(opts.get('flip')) != (bone.lower() == 'bone_l_weapon')      # the left bone mirrors the right
    sy = (-1.0 if flip else 1.0) * (-1.0 if opts.get('turn') else 1.0)
    sx, sz = -1.0 if opts.get('turn') else 1.0, -1.0 if flip else 1.0
    scale, shift, lay = float(opts.get('scale', 1.0)), float(opts.get('shift', 0.0)), bool(opts.get('lay'))
    out = []
    for s in slots:
        mesh = mdl.meshes[s]
        vb = mdl.vbs[mesh['vb']]
        ix = mdl.indices(s)
        used = sorted(set(ix))
        if not used or used[-1] >= vb['count']:
            continue
        stride, start, skin, n_inf = vb['stride'], vb['start'], vb['skin'], vb['influences']
        if own is not None and pick is None:
            # of a figure only the meshes that hang on this bone
            if not n_inf or skin is None:
                continue
            on = 0
            for v in used:
                o = start + v * stride
                top = max(zip(d[o + skin + 4:o + skin + 4 + n_inf], d[o + skin:o + skin + n_inf]))[1]
                on += top < len(mesh['bones']) and mesh['bones'][top] == own
            if on < 0.9 * len(used):
                continue
        verts = []
        for v in used:
            o = start + v * stride
            x, y, z, _, nx, ny, nz = struct.unpack_from('<7f', d, o)
            if own is not None:
                x, y, z, nx, ny, nz = (inv[0][0] * x + inv[0][1] * y + inv[0][2] * z + inv[0][3],
                                       inv[1][0] * x + inv[1][1] * y + inv[1][2] * z + inv[1][3],
                                       inv[2][0] * x + inv[2][1] * y + inv[2][2] * z + inv[2][3],
                                       inv[0][0] * nx + inv[0][1] * ny + inv[0][2] * nz,
                                       inv[1][0] * nx + inv[1][1] * ny + inv[1][2] * nz,
                                       inv[2][0] * nx + inv[2][1] * ny + inv[2][2] * nz)
            else:
                x, y, z, nx, ny, nz = z, x, y, nz, nx, ny
            x, y, z, nx, ny, nz = sx * x * scale + shift, sy * y * scale, sz * z * scale, sx * nx, sy * ny, sz * nz
            if lay:
                x, y, z, nx, ny, nz = z, x, y, nz, nx, ny
            uv = struct.unpack_from('<2f', d, o + vb['uv']) if vb['uv'] is not None else (0.0, 0.0)
            verts.append((x, y, z, nx, ny, nz, uv))
        number = {v: k for k, v in enumerate(used)}
        tris = [(number[ix[k]], number[ix[k + 1]], number[ix[k + 2]]) for k in range(0, len(ix) - 2, 3)]
        tris = [t for t in tris if t[0] != t[1] and t[1] != t[2] and t[0] != t[2]]
        if tris:
            out.append({'slot': s, 'material': mesh['material'], 'verts': verts, 'tris': tris})
    return mdl, out


def place_weapon(shape, skel, bone, pose=None, positions_only=False):
    """The meshes of weapon_shape in the pose (None = bind pose), in the form build_meshes gives.
    The weapon is stiff and goes with its one bone."""
    m = mat_inv(skel[bone][0])                       # bone -> model space in the bind pose
    if pose is not None:
        m = mat_mul(pose[bone], m)
    result = []
    for part in shape:
        pos, nrm, uvs = [], [], []
        for x, y, z, nx, ny, nz, uv in part['verts']:
            px, py, pz = (m[i][0] * x + m[i][1] * y + m[i][2] * z + m[i][3] for i in range(3))
            pos.append((px, pz, -py))
            if not positions_only:
                qx, qy, qz = (m[i][0] * nx + m[i][1] * ny + m[i][2] * nz for i in range(3))
                ln = math.sqrt(qx * qx + qy * qy + qz * qz)
                if not 1e-6 < ln < 1e6:
                    qx, qy, qz, ln = 0.0, -1.0, 0.0, 1.0
                nrm.append((qx / ln, qz / ln, -qy / ln))
                uvs.append(uv)
        if positions_only:
            result.append({'slot': part['slot'], 'pos': pos})
            continue
        tris, agree = part['tris'], 0
        for a, b, c in tris[:400]:                   # counter-clockwise seen from where the normals point
            pa, pb, pc = pos[a], pos[b], pos[c]
            ux, uy, uz = pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2]
            vx, vy, vz = pc[0] - pa[0], pc[1] - pa[1], pc[2] - pa[2]
            n = nrm[a]
            agree += 1 if (uy * vz - uz * vy) * n[0] + (uz * vx - ux * vz) * n[1] + (ux * vy - uy * vx) * n[2] > 0 else -1
        if agree < 0:
            tris = [(a, c, b) for a, b, c in tris]
        result.append({'slot': part['slot'], 'material': part['material'], 'pos': pos, 'nrm': nrm, 'uv': uvs, 'tris': tris})
    return result


def drop_clear_triangles(m, w, h, alpha):
    """Removes triangles whose texture is see-through everywhere (seven samples).
    The viewer blends without sorting, and an invisible triangle would still
    hide what is drawn behind it later."""
    def a(u, v):
        return alpha[int((v % 1.0) * h) % h * w + int((u % 1.0) * w) % w]
    uv, keep = m['uv'], []
    for t in m['tris']:
        (u0, v0), (u1, v1), (u2, v2) = uv[t[0]], uv[t[1]], uv[t[2]]
        if (a(u0, v0) > 8 or a(u1, v1) > 8 or a(u2, v2) > 8 or a((u0 + u1) / 2, (v0 + v1) / 2) > 8
                or a((u1 + u2) / 2, (v1 + v2) / 2) > 8 or a((u0 + u2) / 2, (v0 + v2) / 2) > 8
                or a((u0 + u1 + u2) / 3, (v0 + v1 + v2) / 3) > 8):
            keep.append(t)
    m['tris'] = keep


def write_animation(path, slots, frames, seconds):
    """figure.w3a, little endian: 'W3DA', u32 1, u32 frames, float seconds of the loop, u32 meshes,
    float unit; per mesh u32 slot, u32 vertices; then per mesh, per frame, per vertex 3 int16
    (x y z of figure.w3d = value * unit). Frame 0 is the pose in figure.w3d; the loop is
    frames evenly spaced, the last one leads back into the first."""
    top = max(abs(c) for fr in frames for mesh in fr for p in mesh for c in p) or 1.0
    unit = top / 32767.0
    with open(path, 'wb') as f:
        f.write(b'W3DA' + struct.pack('<IIfIf', 1, len(frames), seconds, len(slots), unit))
        for k, slot in enumerate(slots):
            f.write(struct.pack('<II', slot, len(frames[0][k])))
        for k in range(len(slots)):
            for fr in frames:
                flat = [int(round(c / unit)) for p in fr[k] for c in p]
                f.write(struct.pack('<%dh' % len(flat), *flat))


LIGHT_TARGET, LIGHT_MAX = 62.0, 2.0       # wanted mean texture brightness (0..255), largest light factor


def write_package(out_dir, name, meshes, light=1.0, frame=None):
    """figure.w3d, text, numbers separated by blanks:
        W3D 1
        name <text>
        light <factor>                              (1 = normal; more for dark textures)
        bounds xmin xmax ymin ymax zmin zmax        (y up, metres, feet near y = 0, looks along +z)
        mesh <slot> <vertices> <triangles> <mode> <texture file or ->
             mode: opaque | cutout (PNG has holes) | blend (soft alpha: draw last)
        P x y z x y z ...        N the same for normals        T u v u v ...        I a b c ...
    The four lists are in the form that the WPF Parse() methods of Point3DCollection,
    Vector3DCollection, PointCollection and Int32Collection read."""
    # frame: the meshes the bounds are taken from (the figure without what it holds, so that a
    # long staff does not change the size at which the viewer shows the figure)
    frame = frame or meshes
    lo = [min(p[k] for m in frame for p in m['pos']) for k in range(3)]
    hi = [max(p[k] for m in frame for p in m['pos']) for k in range(3)]
    cx, cz = (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2

    def rank(m):
        # solid meshes first; those with see-through texels after them from the inside out
        # (mean distance from the body axis), because the viewer cannot sort them while it turns
        if m['mode'] == 'opaque':
            return (0, m['slot'])
        return (1, sum(math.hypot(p[0] - cx, p[2] - cz) for p in m['pos']) / len(m['pos']))
    lines = ['W3D %d' % VERSION, 'name ' + name, 'light %.2f' % light,
             'bounds ' + ' '.join('%.4f %.4f' % (lo[k], hi[k]) for k in range(3))]
    for m in sorted(meshes, key=rank):
        lines.append('mesh %d %d %d %s %s' % (m['slot'], len(m['pos']), len(m['tris']), m['mode'], m['texture'] or '-'))
        lines.append('P ' + ' '.join('%.4f,%.4f,%.4f' % p for p in m['pos']))
        lines.append('N ' + ' '.join('%.3f,%.3f,%.3f' % p for p in m['nrm']))
        lines.append('T ' + ' '.join('%.5f,%.5f' % p for p in m['uv']))
        lines.append('I ' + ' '.join('%d %d %d' % t for t in m['tris']))
    with open(os.path.join(out_dir, 'figure.w3d'), 'w', encoding='ascii', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')


# hair, beard, brows of the heroes: one texture with brightness in red and opacity in green
PACKED = re.compile(r'_d-t-[a-z]$')
HAIR_TINT = (0.46, 0.33, 0.24)           # the colour is set in the game; a mid brown here

def bare_body(mdl, slots, dressed):
    """The body model of a hero holds its skin twice (with and without the shadow of a hood)
    and its underclothes, which the game takes away where armour is worn. Keeps one of two
    equal meshes and, if the figure is dressed, leaves the underclothes out."""
    out, seen = [], set()
    for s in slots:
        mesh = mdl.meshes[s]
        mat = mesh['material']
        key = (mesh['vb'], len(mdl.indices(s)), mdl.diffuse(mat))
        if key in seen and key[1] > 300:
            continue
        seen.add(key)
        names = ' '.join(mdl.textures[t][0].lower() for t in mdl.materials[mat]['textures']
                         if t < len(mdl.textures) and mdl.textures[t][0]) if mat is not None and mat < len(mdl.materials) else ''
        t = mdl.diffuse(mat)
        colour = mdl.textures[t][0].lower() if t is not None else ''
        if dressed and re.search(r'_clothes(_|$)|detail|_det', colour) and 'skin' not in names:
            continue                         # underclothes (hands are skin on the clothes texture)
        out.append(s)
    return out


PART = 1000                              # slot numbers of the 2nd, 3rd... model start at 1000, 2000...


def export(model, out_dir, roots, skl=None, arms=0.0, max_size=1024, skip=None, only=None, name=None, log=print,
           anim=None, clip='character_select_idle_1', frames=40, body_only=True, legs=None, more=(), hero=False,
           weapons=()):
    """model: the body. more: further models on the same skeleton that are drawn with it
    (armour pieces, hair, beard, eyes of a hero); skip/only count for the body alone.
    weapons: --weapon values (see parse_weapons); each is drawn stiff on its bone."""
    t0 = time.time()
    parts = []                               # (model, its slots)
    for k, path in enumerate([model] + list(more)):
        mdl = Model(open(path, 'rb').read())
        slots = mdl.visible_slots()
        if k == 0:
            slots = [s for s in slots if s not in (skip or ()) and (not only or s in only)]
            if hero:
                slots = bare_body(mdl, slots, dressed=len(more) > 3)
        parts.append((mdl, slots))
    if skl:
        worst = max(misfit(mdl, slots, skeleton(skl)) for mdl, slots in parts)
        if worst > 0.28:
            log('%s is not bound to the skeleton %s (%.0f %% of it far from its bones): kept in its bind pose'
                % (model, skl, worst * 100))
            skl = anim = None
    held = []                                # (model, bone number, shape) of every weapon
    if weapons and not skl:
        log('--weapon needs --skl (and a figure that is bound to it): no weapon drawn')
    elif weapons:
        skel = skeleton(skl)
        for path, bone, opts in parse_weapons(weapons, roots, skl, anim, log):
            b = next((i for i, (_, _, h) in enumerate(skel) if h == bone_hash(bone)), None)
            if b is None:
                log('%s has no bone %s: %s not drawn' % (skl, bone, path))
                continue
            try:
                wmdl, shape = weapon_shape(path, bone, opts, log)
            except (OSError, ValueError, struct.error, IndexError, SystemExit) as e:
                log('weapon %s not read: %s' % (path, e))
                continue
            if shape:
                held.append((wmdl, b, shape))
            else:
                log('nothing to draw in weapon ' + path)
    pose, drape = arm_pose(skeleton(skl), arms) if skl and arms and not anim else (None, None)
    poses = []
    if anim:
        if not skl:
            raise SystemExit('--anim needs --skl')
        skel, an = skeleton(skl), Animation(anim)
        if clip not in an.clips:
            raise SystemExit('no clip %s in %s; it has: %s' % (clip, anim, ', '.join(sorted(an.clips))))
        tracks = an.tracks(clip)
        if body_only:
            keep = set(BODY)
            for _, b, _ in held:             # a held weapon follows its bone (and what carries that bone)
                while b is not None and skel[b][2] not in keep:
                    keep.add(skel[b][2])
                    b = skel[b][1]
            tracks = {h: t for h, t in tracks.items() if h in keep}
        seconds = an.clips[clip][0]
        frames = max(1, frames)
        if legs is None:                     # auto: a robe keeps the legs nearly still
            legs = 0.25 if any(robe(mdl, slots, skel) for mdl, slots in parts) else 1.0
        hold = None
        if any(wide_sleeves(mdl, slots, skel) for mdl, slots in parts):
            # wide sleeves: the arms hang at the sides (the fingers still follow the clip)
            hold = arm_pose(skel, max(arms, 68.0), turns_only=True)
            for side in 'lr':                # the whole arm down to the hand keeps out of the clip
                for part in ('clavicle', 'upperarm', 'forearm', 'foretwist', 'hand'):
                    hold.setdefault(zlib.crc32(('bip01 %s %s' % (side, part)).encode()), IDENTITY)
        poses = [clip_pose(skel, tracks, k / frames, legs=legs, hold=hold) for k in range(frames)]
        if hold and held:
            # the arms hang, but a weapon keeps the direction and height the clip gives it (a
            # staff still stands on the ground) and only moves sideways to where the hand is now
            free = [clip_pose(skel, tracks, k / frames, legs=legs) for k in range(frames)]
            for b in {b for _, b, _ in held}:
                j = b
                while j is not None and skel[j][2] not in hold:
                    j = skel[j][1]
                if j is None:
                    continue
                o = mat_inv(skel[j][0])
                o = (o[0][3], o[1][3], o[2][3])
                for pose_k, free_k in zip(poses, free):
                    now, then = ([m[i][0] * o[0] + m[i][1] * o[1] + m[i][2] * o[2] + m[i][3] for i in range(2)]
                                 for m in (pose_k[j], free_k[j]))
                    m = [list(row) for row in free_k[b]]
                    m[0][3] += now[0] - then[0]
                    m[1][3] += now[1] - then[1]
                    pose_k[b] = m
        yaw = facing(skel, poses)
        turn = rotation_about((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), -yaw)      # face the front on average
        poses = [Pose(mat_mul(turn, m) for m in pose) for pose in poses]
        for pose in poses:
            pose.props = hand_props(skel)
        pose, drape = poses[0], arm_segments(skel)
    meshes = []
    for k, (mdl, slots) in enumerate(parts):
        for m in build_meshes(mdl, slots, pose, drape):
            m['part'], m['own'], m['slot'] = k, m['slot'], m['slot'] + k * PART
            meshes.append(m)
    if not meshes:
        raise SystemExit('nothing to draw in ' + model)
    models = [mdl for mdl, _ in parts]
    if held:
        skel = skeleton(skl)
    for wmdl, b, shape in held:
        for m in place_weapon(shape, skel, b, pose):
            m['part'], m['own'], m['slot'], m['held'] = len(models), m['slot'], m['slot'] + len(models) * PART, True
            meshes.append(m)
        models.append(wmdl)
    os.makedirs(out_dir, exist_ok=True)
    done = {}                                # (texture, mask) -> (file, mode)
    alphas = {}                              # file -> (width, height, alpha channel)
    lums = {}                                # file -> mean brightness 0..255 of its solid texels
    for m in meshes:
        mdl = models[m['part']]
        t = mdl.diffuse(m['material'])
        m['texture'], m['mode'] = None, 'opaque'
        if t is None:
            # no colour map: eye reflections, glow cards and the like. Not drawn.
            m['mode'] = 'skip'
            continue
        c = mdl.cutout(m['material'], t)
        key = (mdl.textures[t], mdl.textures[c] if c is not None else None)
        if key not in done:
            tname, tpath = mdl.textures[t]
            src = find_texture(roots, tname, tpath)
            if src is None:
                log('texture not found: %s\\%s' % (tpath, tname))
                done[key] = (None, 'opaque')
            else:
                try:
                    w, h, pix, has_alpha = Texture(src).decode(max_size)
                    if c is not None:        # opacity in a texture of its own (green channel)
                        csrc = find_texture(roots, *mdl.textures[c])
                        if csrc:
                            cw, ch, cpix, _ = Texture(csrc).decode(max_size)
                            pix, has_alpha = with_mask(w, h, pix, cw, ch, cpix), True
                        else:
                            log('texture not found: %s\\%s' % (mdl.textures[c][1], mdl.textures[c][0]))
                except Exception as e:
                    log('texture %s not decoded: %s' % (tname, e))
                    done[key] = (None, 'opaque')
                else:
                    low = tname.lower()
                    if PACKED.search(low) or (c is None and low.endswith('_t')):
                        # hair: brightness in red, opacity in green. Lashes: opacity alone.
                        pix, hair = bytearray(pix), PACKED.search(low)
                        for k in range(0, len(pix), 4):
                            v = min(255.0, 30 + pix[k] * 1.6) if hair else 40.0
                            pix[k + 3] = pix[k + 1]
                            pix[k], pix[k + 1], pix[k + 2] = int(v * HAIR_TINT[0]), int(v * HAIR_TINT[1]), int(v * HAIR_TINT[2])
                        has_alpha = True
                    mode = 'opaque'
                    if has_alpha:
                        clear, soft = alpha_share(pix)
                        if clear + soft > 0.02:
                            mode = 'blend' if soft > 0.25 else 'cutout'
                    fname = tname.lower().replace(' ', '_') + ('_cut' if c is not None else '') + '.png'
                    write_png(os.path.join(out_dir, fname), w, h, pix, alpha=mode != 'opaque')
                    done[key] = (fname, mode)
                    if mode != 'opaque':
                        alphas[fname] = (w, h, pix[3::4])
                    step = 4 * 37                    # every 37th texel is enough for a mean
                    seen = [(pix[k], pix[k + 1], pix[k + 2]) for k in range(0, len(pix), step) if pix[k + 3] > 127]
                    lums[fname] = sum(0.30 * r + 0.59 * g + 0.11 * b for r, g, b in seen) / (len(seen) or 1)
        m['texture'], m['mode'] = done[key]
        if m['texture'] in alphas:
            drop_clear_triangles(m, *alphas[m['texture']])
    drawn = [m for m in meshes if m['mode'] != 'skip' and m['tris']]
    anim_file = os.path.join(out_dir, 'figure.w3a')
    if len(poses) > 1:
        keep = [m['slot'] for m in drawn]
        frames_pos = [[m['pos'] for m in drawn]]
        for pose_k in poses[1:]:
            frame = []
            for k, (mdl, _) in enumerate(parts):
                own = [m['own'] for m in drawn if m['part'] == k]
                frame += [m['pos'] for m in build_meshes(mdl, own, pose_k, drape, positions_only=True)]
            for k, (wmdl, b, shape) in enumerate(held):
                own = [m['own'] for m in drawn if m['part'] == len(parts) + k]
                frame += [m['pos'] for m in place_weapon([p for p in shape if p['slot'] in own], skel, b, pose_k, positions_only=True)]
            frames_pos.append(frame)
        write_animation(anim_file, keep, frames_pos, seconds)
    elif os.path.exists(anim_file):
        os.remove(anim_file)
    # light hint: figures with dark textures (Agandaur, the black riders) get more light
    body = [m for m in drawn if not m.get('held')] or drawn          # the figure without what it holds
    weight = sum(len(m['tris']) for m in body if m['texture'] in lums) or 1
    mean = sum(lums[m['texture']] * len(m['tris']) for m in body if m['texture'] in lums) / weight
    light = max(1.0, min(LIGHT_MAX, LIGHT_TARGET / max(mean, 1.0))) if lums else 1.0
    write_package(out_dir, name or os.path.basename(os.path.abspath(out_dir)), drawn, light, frame=body)
    used = {m['texture'] for m in drawn}
    for f in os.listdir(out_dir):            # pictures of an earlier export of this package
        if f.lower().endswith('.png') and f not in used:
            os.remove(os.path.join(out_dir, f))
    log('%s: %d meshes, %d vertices, %d triangles, %d textures, light %.2f, %d frames, %.1f s'
        % (out_dir, len(drawn), sum(len(m['pos']) for m in drawn), sum(len(m['tris']) for m in drawn),
           len([1 for f, _ in done.values() if f]), light, len(poses), time.time() - t0))
    return drawn


def info(model):
    mdl = Model(open(model, 'rb').read())
    print('%d slots x %d detail levels, %d materials, %d textures, groups %s'
          % (mdl.slots, mdl.lods, len(mdl.materials), len(mdl.textures), [(g, len(s)) for g, s in mdl.groups]))
    for b, vb in enumerate(mdl.vbs):
        print('vertex buffer %d: format 0x%08x stride %d count %d uv at %s%s'
              % (b, vb['format'], vb['stride'], vb['count'], vb['uv'], '' if vb['ok'] else '  NOT UNDERSTOOD'))
    vis = set(mdl.visible_slots())
    for s in range(mdl.slots):
        mesh = mdl.meshes[s]
        if mesh is None:
            continue
        mat = mesh['material']
        t = mdl.diffuse(mat)
        m = mdl.materials[mat] if mat is not None and mat < len(mdl.materials) else None
        print('slot %3d %s tris %5d material %s flags %s shader %s diffuse %-28s all: %s'
              % (s, 'draw' if s in vis else 'skip', len(mdl.indices(s)) // 3, mat,
                 '%x' % m['flags'] if m else '-', m['shader'] if m else '-',
                 mdl.textures[t][0] if t is not None else '-',
                 ' '.join(str(mdl.textures[x][0]) if x < len(mdl.textures) else '?%d' % x for x in m['textures']) if m else ''))


def hero_models(folder):
    """The models of one hero look below a folder laid out like the game (FOLDER\\res\\characters\\players\\
    <race>\\figure\\..., FOLDER\\res\\equipment\\armor\\<set>\\<piece>_00\\...): the body (first skin), the first
    eyes, hair and beard, and the pieces of the armour set that has the most pieces. Body first."""
    found = {}
    for base, _, files in os.walk(folder):
        for f in files:
            if f.lower().endswith('.s2.mdl'):
                rel = os.path.relpath(os.path.join(base, f), folder).replace('\\', '/').lower()
                found[rel] = os.path.join(base, f)
    def first(word):
        hits = sorted(r for r in found if '/figure/%s/' % word in r)
        return [found[hits[0]]] if hits else []
    body = first('skins')
    if not body:
        raise SystemExit('no figure\\skins\\...\\*.s2.mdl below ' + folder)
    sets = {}
    for r in sorted(found):
        if '/equipment/armor/' in r:
            name, piece = r.split('/equipment/armor/')[1].split('/')[:2]
            sets.setdefault(name, {}).setdefault(piece.split('_')[0], found[r])       # one per kind of piece
    armour = list(max(sets.values(), key=len).values()) if sets else []
    return body + armour + first('hair') + first('facial_hair') + first('eyes')


def main(argv):
    if len(argv) == 2 and argv[0] == 'info':
        return info(argv[1])
    if len(argv) >= 3 and argv[0] in ('export', 'hero'):
        args = argv[1:]
        args0 = [a for a in args if not a.startswith('--')][:1] or ['']
        opt = {'--add': [], '--weapon': [], '--res': [], '--skl': None, '--arms': '0', '--max-size': '1024', '--skip': '', '--only': '', '--name': None,
               '--anim': None, '--clip': 'character_select_idle_1', '--frames': '40', '--legs': 'auto', '--bones': 'body'}
        rest = []
        while args:
            a = args.pop(0)
            if a in opt:
                if not args:
                    raise SystemExit(a + ' needs a value')
                if a in ('--res', '--add', '--weapon'):
                    opt[a].append(args.pop(0))
                else:
                    opt[a] = args.pop(0)
            else:
                rest.append(a)
        more = opt['--add']
        if argv[0] == 'hero' and len(rest) == 2:
            models = hero_models(rest[0])
            rest[0], more = models[0], models[1:] + more
            if os.path.isdir(os.path.join(args0[0], 'res')):
                opt['--res'].insert(0, os.path.join(args0[0], 'res'))     # its own textures first
        if len(rest) == 2 and opt['--res']:
            export(rest[0], rest[1], opt['--res'], more=more, hero=argv[0] == 'hero', skl=opt['--skl'], arms=float(opt['--arms']),
                   max_size=int(opt['--max-size']), skip=parse_slots(opt['--skip']), only=parse_slots(opt['--only']),
                   name=opt['--name'], anim=opt['--anim'], clip=opt['--clip'], frames=int(opt['--frames']),
                   body_only=opt['--bones'] != 'all', legs=None if opt['--legs'] == 'auto' else float(opt['--legs']),
                   weapons=opt['--weapon'])
            return
    raise SystemExit(__doc__)


if __name__ == '__main__':
    main(sys.argv[1:])
