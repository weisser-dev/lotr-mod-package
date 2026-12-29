#!/usr/bin/env python3
"""Fit the animation clips of a hero to a re-proportioned copy of its skeleton.

    animscale.py OLD.skl NEW.skl IN OUT      IN, OUT: one .s2.anim file, or two folders
                                             (every *.anim below IN is written to the
                                             same relative path below OUT)
    animscale.py --stat SKL IN               count the position tracks and how far they
                                             are from the bind offsets of SKL

Why this is needed. The clips of the hero sets do not only turn the bones: nearly every
bone has a position in nearly every clip (measured 2026-12-29: dwarf 874 clips, human
male 888, elf female 691; only Bip01 Pelvis and the two upper arm twist bones, whose
offset is 0, have none). For most bones that position is the constant bind offset of
the skeleton the clip was made for. A skeleton from sklscale.py alone is therefore
overruled by the clips for every limb; the positions in the clips have to be moved the
same way. NEW.skl must be a sklscale.py copy of OLD.skl (same bones and directions).

What is changed: the position of a track (the one value or all keys), p -> p'
  bone that keeps its offset           nothing, the bytes stay
  the hip carrier (Bip01, child of the root that carries the legs; its position is
  relative to the root, which stands on the ground)
                                       height' = new ankle height + k * (height - old
                                       ankle height), sideways and depth times k, with
                                       k = new / old height of the hips above the ankles
                                       in the bind pose: standing, crouching and lying
                                       all keep the feet on the ground, and the body
                                       travels as far over a planted foot as the leg
                                       allows. A clip that moves it more than
                                       3 m sideways or outside -1.5 .. 3.5 m in height
                                       (a few cutscenes: flights, falls) gets
                                       p' = p + (new - old bind offset) instead.
  other children of the root           p' = p + (new - old bind offset)
  every other bone                     p' = new + k * (p - old), k = |new| / |old|
                                       (bind offsets; k = 1 if the old one is under 1 cm)
  the root bone                        nothing: it carries the path through the level
A position is three u16 of a per-track range; the track is re-encoded with a new range
in the same bytes, so the file length and every offset stay. Rotations, scales, key
times and tracks without a position are not touched. With OLD.skl = NEW.skl the output
is byte-identical.

Track data as read here (export3d.py has the base; additions of 2026-12-29):
  main +0 u32 -> clip records (0x18, larger when a table of sound / effect events
  comes first), +0x10 u32 clip count. Clip record +0x20 is a u16 track count (the u16
  after it is not 0 in partial clips). Track data is padded to 4 bytes. Kind bits 0x10 =
  one scale, 0x02 = scale keys. Order: [u32 n, n-1 u16 times] [float position range]
  [float scale range] [one position 6] [one rotation 8 / one scale 6] [position keys]
  [rotation keys] [scale keys].
"""
import math
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # the sister tools, also with python -I
import sklscale


def clips(m):
    """[(name, seconds, table offset, track count)] of the main part m."""
    out = []
    first = struct.unpack_from('<I', m, 0)[0]
    for c in range(struct.unpack_from('<I', m, 0x10)[0]):
        rec = first + c * 48
        name_at, seconds, table = struct.unpack_from('<IfI', m, rec)
        count = struct.unpack_from('<H', m, rec + 0x20)[0]
        if name_at >= len(m) or table + count * 20 > len(m):
            raise SystemExit('clip record %d is not of the known layout' % c)
        out.append((m[name_at:m.index(b'\0', name_at)].decode('latin-1'), seconds, table, count))
    return out


def positions(m, off, kind):
    """(offset of the range float, offset of the first position, number of positions) of a
    track, or None if it has no position."""
    if not off or not kind & 0x09:
        return None
    o, n = off, 1
    if kind & 0x07:
        n = struct.unpack_from('<I', m, o)[0]
        o += 4 + 2 * (n - 1)
    rng = o
    o += 4
    if kind & 0x12:
        o += 4
    if kind & 0x08:
        return rng, o, 1
    if kind & 0x20:
        o += 8
    if kind & 0x10:
        o += 6
    return rng, o, n


def read(m, where):
    rng_at, at, n = where
    rng = struct.unpack_from('<f', m, rng_at)[0]
    raw = struct.unpack_from('<%dH' % (3 * n), m, at)
    return [[(raw[3 * k + a] / 32767.5 - 1) * rng for a in range(3)] for k in range(n)]


def store(m, where, values):
    rng_at, at, n = where
    rng = max(max(abs(x) for x in v) for v in values) or 1.0
    raw = [min(65535, max(0, int(round((x / rng + 1) * 32767.5)))) for v in values for x in v]
    struct.pack_into('<f', m, rng_at, rng)
    struct.pack_into('<%dH' % (3 * n), m, at, *raw)


def convert(data, old, new, stats):
    d = bytearray(data)
    start = struct.unpack_from('<I', d, 16)[0]
    m = memoryview(d)[start:]
    hip = sklscale.carrier(old)
    plan = {}
    for i, (a, b) in enumerate(zip(old.bones, new.bones)):
        if a.parent is None or max(abs(x - y) for x, y in zip(a.t, b.t)) < 1e-7:
            continue
        la = math.sqrt(sum(x * x for x in a.t))
        lb = math.sqrt(sum(x * x for x in b.t))
        mode = 'hip' if i == hip else 'add' if old.bones[a.parent].parent is None else 'limb'
        plan[a.hash] = (mode, a.t, b.t, lb / la if la > 0.01 else 1.0)
    if hip is not None and old.bones[hip].hash in plan:
        # height of the hips above the ankles scales with the leg; the ankles keep their own height
        foot = old.find('bip01 l foot')
        root = old.bones[hip].parent
        a0 = old.bones[foot].pos[2] - old.bones[root].pos[2]
        a1 = new.bones[foot].pos[2] - new.bones[root].pos[2]
        t0, t1 = old.bones[hip].t, new.bones[hip].t
        leg = (t1[2] - a1) / (t0[2] - a0) if abs(t0[2] - a0) > 0.05 else 1.0
        plan[old.bones[hip].hash] = ('hip', t0, t1, (leg, a0, a1))
    main = bytes(m)
    done = set()
    for name, seconds, table, count in clips(main):
        stats['clips'] += 1
        for i in range(count):
            off, _, h, _, _, kind = struct.unpack_from('<IIIIHH', main, table + i * 20)
            where = positions(main, off, kind)
            if where is None:
                continue
            stats['positions'] += 1
            if h not in plan or off in done:
                continue
            done.add(off)                      # tracks can share their data
            mode, t0, t1, k = plan[h]
            p = read(main, where)
            if mode == 'hip':
                if isinstance(k, float):
                    k = (k, 0.0, 0.0)
                far = (max(math.hypot(v[0] - t0[0], v[1] - t0[1]) for v in p) > 3.0
                       or min(v[2] for v in p) < -1.5 or max(v[2] for v in p) > 3.5)
                if far:
                    mode = 'add'
                    stats['far'].append(name)
            if mode == 'add':
                q = [[v[a] + t1[a] - t0[a] for a in range(3)] for v in p]
            elif mode == 'hip':
                leg, a0, a1 = k
                q = [[t1[0] + leg * (v[0] - t0[0]), t1[1] + leg * (v[1] - t0[1]), a1 + leg * (v[2] - a0)] for v in p]
            else:
                q = [[t1[a] + k * (v[a] - t0[a]) for a in range(3)] for v in p]
            store(m, where, q)
            stats['changed'] += 1
    return bytes(d)


def stat(skl, folder):
    sk = sklscale.Skeleton(open(skl, 'rb').read())
    rows = {}
    n = 0
    for path in files(folder):
        d = open(path, 'rb').read()
        m = d[struct.unpack_from('<I', d, 16)[0]:]
        for name, seconds, table, count in clips(m):
            n += 1
            for i in range(count):
                off, _, h, _, _, kind = struct.unpack_from('<IIIIHH', m, table + i * 20)
                if h not in sk.by_hash:
                    continue
                r = rows.setdefault(sk.by_hash[h], [0, 0, 0, []])
                where = positions(m, off, kind)
                if where is None:
                    r[0] += 1
                    continue
                r[2 if kind & 0x01 else 1] += 1
                t0 = sk.bones[sk.by_hash[h]].t
                r[3].append(max(math.dist(v, t0) for v in read(m, where)))
    print('%d clips. Per bone: clips without position / with one position / with position keys; '
          'largest distance of the track from the bind offset: median and maximum over the clips, cm' % n)
    for i in sorted(rows):
        a, b, c, dev = rows[i]
        dev.sort()
        print('%3d %-9s %-28s %5d %5d %5d   %8.2f %10.2f' % (i, sklscale.group(sk, i), sk.name(i), a, b, c,
                                                            100 * dev[len(dev) // 2] if dev else 0, 100 * dev[-1] if dev else 0))


def files(path):
    if os.path.isfile(path):
        return [path]
    return sorted(os.path.join(r, f) for r, _, fs in os.walk(path) for f in fs if f.endswith('.anim'))


def main(argv):
    if len(argv) == 3 and argv[0] == '--stat':
        return stat(argv[1], argv[2])
    if len(argv) != 4:
        raise SystemExit(__doc__)
    old = sklscale.Skeleton(open(argv[0], 'rb').read())
    new = sklscale.Skeleton(open(argv[1], 'rb').read())
    if old.count != new.count or any((a.hash, a.parent) != (b.hash, b.parent) or a.quat != b.quat
                                     for a, b in zip(old.bones, new.bones)):
        raise SystemExit('NEW.skl is not a re-proportioned copy of OLD.skl')
    src, dst = argv[2], argv[3]
    stats = {'clips': 0, 'positions': 0, 'changed': 0, 'far': []}
    todo = files(src)
    for path in todo:
        out = dst if os.path.isfile(src) else os.path.join(dst, os.path.relpath(path, src))
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        open(out, 'wb').write(convert(open(path, 'rb').read(), old, new, stats))
    print('%d files, %d clips, %d position tracks, %d rewritten; hip carrier moved by offset instead of factor in %d clips%s'
          % (len(todo), stats['clips'], stats['positions'], stats['changed'], len(stats['far']),
             ': ' + ', '.join(stats['far'][:12]) + (' ...' if len(stats['far']) > 12 else '') if stats['far'] else ''))


if __name__ == '__main__':
    main(sys.argv[1:])
