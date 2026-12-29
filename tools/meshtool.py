#!/usr/bin/env python3
"""List, check and hide the meshes of a War in the North model (.s2.mdl).

    meshtool.py list  MODEL [SKL]            one line per mesh, then groups and bones
    meshtool.py check MODEL                  consistency checks of the decoded format
    meshtool.py hide  MODEL OUT MESHES [--lods]
                                             MESHES like 0-41,45 ; --lods also hides
                                             the same slot in the other detail levels

hide keeps the file length and every table as it is. It only overwrites the
16 bit indices of the chosen meshes with one value (the first index of that
mesh), so every triangle has three equal corners and the GPU draws nothing.
Vertices are left alone because neighbouring meshes share them, and counts are
left alone because nobody could test whether the loader accepts zero.

File layout (found in carn_dum_swordsman, arwen, legolas, frodo)

  file  +16 u32 start of main, +20 u32 size of main. Every pointer below is
        relative to the start of main, also those that point behind main.
  main  +0x08 -> bounds: 6 floats xmin xmax ymin ymax zmin zmax (z is up, metres)
        +0x0c -> vertex buffer records, 28 bytes each: +0x10 u32 format,
                 +0x14 u32 vertex count, +0x18 u32 stride; count u16 at main+0x62
        +0x10 -> per vertex buffer u32 byte size, u32 offset
        +0x14 -> geometry table, 24 bytes each: +12 u32 triangles, +16 u32 indices
                 (+8 and +20 are always 2); count u16 at main+0x64
        +0x18 -> index table, 8 bytes each: +4 u32 offset of the u16 index list
                 of that geometry. Indices count from the start of the vertex
                 buffer of the mesh, not from the mesh.
        +0xe4 -> group table (0 if none), 68 bytes each: u32 id, 256 bit mask of
                 mesh slots that belong to the group, 256 bit mask that is its
                 complement (or empty); count u16 at main+0x138
        +0xe8 -> mesh table, 84 bytes each; slots per detail level u16 at
                 main+0x13a, detail levels u16 at main+0x146
  mesh  +0  4 floats bounding sphere x y z r
        +16 -> bone list record: u32 -> u16 bone numbers, u16 count, u16 geometry
               number. 0 means the slot is empty.
        +68 u16 number of the vertex buffer (0xffff in an empty slot)
        +20, +28, +36, +40, +52 further pointers (not needed here, not decoded)
  vertex, by format (seen: 0x10000014 and 0x30000014 36 bytes, 0x10001014 44,
        0x10001114 0x30001114 0x50001114 0x70001114 60, 0x7800d114 88)
        +0  3 float position in bind pose, model space, then float 0
        +16 3 float normal
        then, if the format has 0x100: 3 float tangent and float 1 or -1
        then, if it has 0x1000: 2 float texture coordinates (88: three pairs
        and 8 bytes 0)
        then 4 u8 bone index and 4 u8 weight, that is at stride-8 and stride-4
        (88: stride-12 and stride-8, a u32 colour follows; taken from bit
        0x08000000). The index points into the bone list of the mesh, not into
        the skeleton. The top digit of the format says how many of the four
        are filled: 1 -> 1, 3 -> 2, 5 -> 3, 7 -> 4. The other bytes are
        leftovers and must be ignored; the filled weights add up to 255. A
        rigid mesh is the same with one bone of weight 255.
  A vertex is skinned with the bone list of the mesh that draws it; meshes that
  share vertices use lists that agree for those vertices (check tests this).

Groups. The engine shows or hides whole groups of mesh slots. In the sample:
group 1 is the body as a few large meshes, group 2 the same body cut in pieces
for dismemberment, groups 3 to 12 are head, arms and legs as cut off parts and
the wound caps. On a hero slot apparently all slots are drawn (a guess from
what is seen in the game, the code that chooses groups was not looked at).

Skeleton (.s2.skl): the 3x4 matrix of a bone takes model space to bone space,
so the bone sits at -inverse(R) * t in the bind pose. The name hash at +88 is
crc32 of the lower case bone name; list finds the names in the Havok data of
the model. After hide, check reports unused vertices; that is expected.
"""
import re, struct, sys, zlib

STRIDES = (36, 44, 60, 88, 84)


def u16(d, o): return struct.unpack_from('<H', d, o)[0]
def u32(d, o): return struct.unpack_from('<I', d, o)[0]


class Model:
    def __init__(self, data):
        self.d = d = data
        self.main, self.size = struct.unpack_from('<II', d, 16)
        m = self.main
        self.bounds = struct.unpack_from('<6f', d, m + u32(d, m + 0x08))
        self.vbs = []                        # one dict per vertex buffer
        for b in range(u16(d, m + 0x62)):
            fmt, count, stride = struct.unpack_from('<III', d, m + u32(d, m + 0x0c) + b * 28 + 0x10)
            size, off = struct.unpack_from('<II', d, m + u32(d, m + 0x10) + b * 8)
            skin = stride - (12 if fmt & 0x08000000 else 8)       # a colour follows the weights
            if size != count * stride or m + off + size > len(d) or (stride not in STRIDES and count > 16):   # tiny odd buffers: placeholders
                raise SystemExit('vertex buffer %d not understood: format 0x%08x, stride %d, %d vertices, %d bytes'
                                 % (b, fmt, stride, count, size))
            self.vbs.append({'format': fmt, 'count': count, 'stride': stride, 'start': m + off,
                             'skin': skin, 'influences': ((fmt >> 28 & 7) + 1) // 2})
        self.vcount = sum(vb['count'] for vb in self.vbs)
        gtab, itab = m + u32(d, m + 0x14), m + u32(d, m + 0x18)
        self.geoms = []                      # (triangles, index count, file offset of indices)
        for g in range(u16(d, m + 0x64)):
            two, tris, count, two2 = struct.unpack_from('<4I', d, gtab + g * 24 + 8)
            off = m + u32(d, itab + g * 8 + 4)
            if count != tris * 3 or two != 2 or off + count * 2 > len(d):
                raise SystemExit('geometry %d not understood' % g)
            self.geoms.append((tris, count, off))
        self.slots, self.lods = u16(d, m + 0x13a), u16(d, m + 0x146)
        mtab = m + u32(d, m + 0xe8)
        self.meshes = []                     # dict per mesh, geom None for an empty slot
        for i in range(self.slots * self.lods):
            rec = mtab + i * 84
            sphere = struct.unpack_from('<4f', d, rec)
            ref = u32(d, rec + 16)
            mesh = {'sphere': sphere, 'geom': None, 'bones': (), 'bones_at': None, 'vb': None}
            if ref:
                ptr, count, geom = struct.unpack_from('<IHH', d, m + ref)
                if geom >= len(self.geoms) or not 0 < ptr < self.size:
                    raise SystemExit('mesh %d not understood' % i)
                mesh['geom'] = geom
                mesh['vb'] = u16(d, rec + 68)
                if mesh['vb'] >= len(self.vbs):
                    raise SystemExit('mesh %d names vertex buffer %d' % (i, mesh['vb']))
                mesh['bones'] = struct.unpack_from('<%dH' % count, d, m + ptr)
                mesh['bones_at'] = m + ptr           # file offset of the u16 bone numbers
            self.meshes.append(mesh)
        used = [x['geom'] for x in self.meshes if x['geom'] is not None]
        if sorted(used) != list(range(len(self.geoms))):
            raise SystemExit('meshes and geometries do not match one to one')
        gt = m + u32(d, m + 0xe4)
        self.groups = []                     # (id, [slots]); the NPC models have none
        for g in range(u16(d, m + 0x138) if u32(d, m + 0xe4) else 0):
            mask = int.from_bytes(d[gt + g * 68 + 4:gt + g * 68 + 36], 'little')
            self.groups.append((u32(d, gt + g * 68), [k for k in range(256) if mask >> k & 1]))

    def indices(self, mesh):
        tris, count, off = self.geoms[self.meshes[mesh]['geom']]
        return struct.unpack_from('<%dH' % count, self.d, off)

    def offset(self, mesh, v):
        """File offset of vertex v of the buffer that the mesh draws from; the
        float3 position is the first thing there."""
        vb = self.vbs[self.meshes[mesh]['vb']]
        if v >= vb['count']:
            raise SystemExit('mesh %d uses vertex %d, its buffer has %d' % (mesh, v, vb['count']))
        return vb['start'] + v * vb['stride']

    def vertex(self, mesh, v, data=None):
        """position, bone indices, weights. Only as many indices and weights as
        the format of the buffer holds are returned (1 to 4); the bytes behind
        them are leftovers of the exporter. The indices point into the bone
        list of the mesh."""
        d = self.d if data is None else data
        vb = self.vbs[self.meshes[mesh]['vb']]
        o, n = self.offset(mesh, v), vb['influences']
        s = o + vb['skin']
        return struct.unpack_from('<3f', d, o), tuple(d[s:s + n]), tuple(d[s + 4:s + 4 + n])

    def names(self):
        """{crc32 of the lower case text: text} for every string in main. The
        Havok ragdoll data in main holds the bone names as plain text, and a
        skeleton file stores crc32(lower case name) for each bone."""
        found = re.findall(rb'[ -~]{3,}(?=\0)', self.d[self.main:self.main + self.size])
        return {**COMMON, **{zlib.crc32(t.lower()): t.decode() for t in found}}


def common_names():
    """Bone names seen in several skeletons, for models without Havok data."""
    names = ['Bip01', 'Bip01 Pelvis', 'Bip01 Spine', 'Bip01 Spine1', 'Bip01 Spine2', 'Bip01 Neck', 'Bip01 Head',
             'bone_jaw', 'bone_brow_mid', 'bone_lip_m_lower', 'bone_lip_m_upper', 'bone_shield',
             'bone_dynamic_align_position', 'bone_foot_collision', 'anim_lip_lower_do-not-touch']
    for side in 'LR':
        names += ['Bip01 %s %s' % (side, part) for part in
                  ['Clavicle', 'UpperArm', 'Forearm', 'Hand', 'Thigh', 'Calf', 'Foot', 'Toe0', 'ForeTwist']
                  + ['Finger%d%s' % (f, j) for f in range(5) for j in ('', '1', '2')]]
        names += ['bone_%s_%s' % (side.lower(), part) for part in
                  ['weapon', 'upperarm_twist', 'shoulder_pad', 'hip_attach']
                  + ['sleeve_%d_%d' % (a, b) for a in range(1, 5) for b in range(1, 5)]]
    names += ['bone_skirt_%d_%d' % (a, b) for a in range(1, 13) for b in range(1, 5)]
    names += ['bone_hair_%d' % a for a in range(1, 10)]
    return {zlib.crc32(n.lower().encode()): n for n in names}


COMMON = common_names()


def skeleton(path):
    """[(bind position, parent, name hash)] in bone order. The 3x4 matrix of a
    bone takes model space to bone space (inverse bind), so the place of the
    bone in the bind pose is -inverse(R) * t (some bones carry a scale)."""
    m = open(path, 'rb').read()[128:]
    out = []
    for i in range(u32(m, 0x20)):
        rec = 0x48 + i * 104
        f = struct.unpack_from('<12f', m, rec)
        parent = u16(m, rec + 96)
        (a, b, c, tx), (d, e, g, ty), (h, i, j, tz) = f[0:4], f[4:8], f[8:12]
        det = a * (e * j - g * i) - b * (d * j - g * h) + c * (d * i - e * h) or 1.0
        inv = ((e * j - g * i, c * i - b * j, b * g - c * e),
               (g * h - d * j, a * j - c * h, c * d - a * g),
               (d * i - e * h, b * h - a * i, a * e - b * d))
        pos = tuple(-(r[0] * tx + r[1] * ty + r[2] * tz) / det for r in inv)
        out.append((pos, None if parent == 0xFFFF else parent, u32(m, rec + 88)))
    return out


def spec(text, limit):
    out = []
    for part in text.split(','):
        a, _, b = part.partition('-')
        out.extend(range(int(a), int(b or a) + 1))
    if not out or max(out) >= limit:
        raise SystemExit('mesh numbers run from 0 to %d' % (limit - 1))
    return sorted(set(out))


def cmd_list(path, skl=None):
    mdl = Model(open(path, 'rb').read())
    skel = skeleton(skl) if skl else []
    known = mdl.names()
    names = [known.get(h, '') for pos, parent, h in skel]
    label = lambda b: '%d' % b + (':' + names[b].replace('Bip01 ', '').replace('bone_', '').replace(' ', '')
                                  if b < len(names) and names[b] else '')
    print('main 0x%x +0x%x, %d detail levels x %d slots' % (mdl.main, mdl.size, mdl.lods, mdl.slots))
    for b, vb in enumerate(mdl.vbs):
        print('vertex buffer %d: %d vertices of %d bytes at 0x%x, format 0x%08x, %d bones per vertex at +%d, weights at +%d'
              % (b, vb['count'], vb['stride'], vb['start'], vb['format'], vb['influences'], vb['skin'], vb['skin'] + 4))
    print('bounds x %.3f..%.3f  y %.3f..%.3f  z %.3f..%.3f' % mdl.bounds)
    member = {}
    for gid, slots in mdl.groups:
        for s in slots:
            member.setdefault(s, []).append(gid)
    owners = {}
    for i, mesh in enumerate(mdl.meshes):
        if mesh['geom'] is not None:
            for v in set(mdl.indices(i)):
                owners[mesh['vb'], v] = owners.get((mesh['vb'], v), 0) + 1
    used_bones = set()
    for i, mesh in enumerate(mdl.meshes):
        lod, slot = divmod(i, mdl.slots)
        head = 'mesh %2d lod %d groups %-6s' % (i, lod, ','.join(map(str, member.get(slot, []))) or '-')
        if mesh['geom'] is None:
            print(head, 'empty')
            continue
        tris, count, off = mdl.geoms[mesh['geom']]
        ix = mdl.indices(i)
        verts = sorted(set(ix))
        pos = [mdl.vertex(i, v)[0] for v in verts]
        lo = [min(p[k] for p in pos) for k in range(3)]
        hi = [max(p[k] for p in pos) for k in range(3)]
        shared = sum(1 for v in verts if owners[mesh['vb'], v] > 1)
        used_bones.update(mesh['bones'])
        print(head, 'geom %2d  buffer %d verts %4d (%d..%d, 0x%x..0x%x%s)  tris %4d  indices %5d at 0x%x  '
              'box x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f  bones %s'
              % (mesh['geom'], mesh['vb'], len(verts), verts[0], verts[-1], mdl.offset(i, verts[0]),
                 mdl.offset(i, verts[-1]) + mdl.vbs[mesh['vb']]['stride'], ', %d shared' % shared if shared else '',
                 tris, count, off, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2],
                 ' '.join(label(b) for b in mesh['bones'])))
    print()
    for gid, slots in mdl.groups:
        print('group %2d: slots %s' % (gid, ','.join(map(str, slots))))
    print()
    if skel:
        print('bones of the skeleton (x = no mesh uses it), place in the bind pose:')
    for b in sorted(used_bones) if not skel else range(len(skel)):
        line = 'bone %3d %s %-28s' % (b, ' ' if b in used_bones else 'x', names[b] if b < len(names) else '')
        if b < len(skel):
            line += ' at %6.3f %6.3f %6.3f  parent %s' % (skel[b][0] + (skel[b][1],))
        print(line)


def cmd_check(path):
    mdl = Model(open(path, 'rb').read())
    d, bad = mdl.d, 0
    def report(ok, text):
        nonlocal bad
        bad += not ok
        print('ok  ' if ok else 'FAIL', text)
    seen, ranges, where = {}, [], {}
    in_range = bones_ok = weights_ok = finite = agree = True
    for i, mesh in enumerate(mdl.meshes):
        if mesh['geom'] is None:
            continue
        tris, count, off = mdl.geoms[mesh['geom']]
        ranges.append((off, off + count * 2))
        ix = set(mdl.indices(i))
        if max(ix) >= mdl.vbs[mesh['vb']]['count']:
            in_range = False
            continue
        for v in ix:
            pos, bi, w = mdl.vertex(i, v)
            where[mesh['vb'], v] = pos
            finite &= all(abs(p) < 100 for p in pos)          # also false for nan
            weights_ok &= sum(w) == 255
            bones_ok &= all(b < len(mesh['bones']) for b, x in zip(bi, w) if x)
            real = tuple(sorted((mesh['bones'][b], x) for b, x in zip(bi, w)
                                if x and b < len(mesh['bones'])))
            agree &= seen.setdefault((mesh['vb'], v), real) == real
    report(in_range, 'every index is below the vertex count of its buffer')
    report(len(seen) == mdl.vcount, 'every vertex is used: %d of %d' % (len(seen), mdl.vcount))
    report(finite, 'all positions are finite and small')
    b = mdl.bounds
    inside = all(b[2 * k] - 0.01 <= pos[k] <= b[2 * k + 1] + 0.01 for pos in where.values() for k in range(3))
    report(inside, 'all positions lie inside the bounds of the header')
    report(weights_ok, 'the weights of every vertex add up to 255')
    report(bones_ok, 'every weighted bone index is inside the bone list of its mesh')
    report(agree, 'meshes that share a vertex give it the same skeleton bones')
    ranges.sort()
    tiled = all(a[1] <= b[0] < a[1] + 128 for a, b in zip(ranges, ranges[1:]))
    report(tiled, 'index lists follow each other without overlap (gaps below 128 bytes: alignment)')
    ends = sorted((vb['start'], vb['start'] + vb['count'] * vb['stride']) for vb in mdl.vbs) + ranges[:1]
    report(all(a[1] <= b[0] for a, b in zip(ends, ends[1:])),
           'vertex buffers do not overlap and the index lists start behind them')
    return bad


def cmd_hide(path, out, meshes, lods=False):
    data = bytearray(open(path, 'rb').read())
    mdl = Model(bytes(data))
    chosen = spec(meshes, len(mdl.meshes))
    if lods:
        chosen = sorted({l * mdl.slots + c % mdl.slots for c in chosen for l in range(mdl.lods)})
    done, tris_gone = [], 0
    for i in chosen:
        geom = mdl.meshes[i]['geom']
        if geom is None:
            continue
        tris, count, off = mdl.geoms[geom]
        first = data[off:off + 2]
        data[off:off + count * 2] = first * count
        done.append(i)
        tris_gone += tris
    assert len(data) == len(mdl.d)
    open(out, 'wb').write(data)
    print('%d meshes hidden (%d triangles): %s' % (len(done), tris_gone, ','.join(map(str, done))))


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) in (2, 3) and a[0] == 'list':
        cmd_list(*a[1:])
    elif len(a) == 2 and a[0] == 'check':
        sys.exit(1 if cmd_check(a[1]) else 0)
    elif len(a) in (4, 5) and a[0] == 'hide' and a[4:] in ([], ['--lods']):
        cmd_hide(a[1], a[2], a[3], lods=len(a) == 5)
    else:
        raise SystemExit(__doc__)
