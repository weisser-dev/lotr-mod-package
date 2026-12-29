#!/usr/bin/env python3
"""Find the skeleton a model was made for.

    findskl.py MODEL SKELETON.s2.skl|FOLDER ...     (folders are searched for *.s2.skl)

A model does not name its skeleton by bone names; its bone lists are plain
numbers. With the wrong skeleton those numbers mean other bones and the
vertices lie far from them. Per skeleton this prints the share of vertices
that lie more than 30 cm from the bone they hang on most (bind pose) and the
median distance, best first. The right skeleton has a few percent (capes and
skirts), a wrong one 30 % and more, or has too few bones at all.
The resource table of the model names its skeleton (kind 0x1a) and is
printed first; the measurement tells which file that is, or finds the
skeleton when the table has none (hero bodies).
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import meshtool


def fit(mdl, skel):
    """(share of far vertices, median distance) or None if bone numbers are missing."""
    place = [pos for pos, _, _ in skel]
    dist, seen = [], set()
    for n, part in mdl.draws():
        bones = part['bones']
        if any(b >= len(place) for b in bones):
            return None
        for v in sorted(set(mdl.indices(n, part)))[::3]:
            key = (mdl.meshes[n]['vb'], v)
            if key in seen:
                continue
            seen.add(key)
            (x, y, z), idx, wts = mdl.vertex(n, v)
            if not sum(wts):
                continue
            top = max(zip(wts, idx))[1]
            if top >= len(bones):
                continue
            q = place[bones[top]]
            dist.append(((x - q[0]) ** 2 + (y - q[1]) ** 2 + (z - q[2]) ** 2) ** 0.5)
    if not dist:
        return None
    dist.sort()
    return sum(1 for x in dist if x > 0.30) / len(dist), dist[len(dist) // 2]


def main(model, places):
    mdl = meshtool.Model(open(model, 'rb').read())
    files = []
    for p in places:
        if os.path.isdir(p):
            files += [os.path.join(r, f) for r, _, fs in os.walk(p) for f in fs if f.endswith('.s2.skl')]
        else:
            files.append(p)
    top = max(b for _, part in mdl.draws() for b in part['bones'])
    d = mdl.d
    if struct.unpack_from('<I', d, 12)[0] == 12:      # resource table: 48 bytes per entry from 144
        for i in range(struct.unpack_from('<Q', d, 136)[0]):
            no, nl, po, pl, kind = struct.unpack_from('<4QI', d, 144 + i * 48)
            if kind == 0x1a:
                print('the model names the skeleton %s\\%s' % (d[128 + po:128 + po + pl - 1].decode('latin-1'),
                                                             d[128 + no:128 + no + nl - 1].decode('latin-1')))
    print('the model uses bone numbers up to %d' % top)
    rows = []
    for f in sorted(set(files)):
        skel = meshtool.skeleton(f)
        r = fit(mdl, skel)
        rows.append((r[0] if r else 9.0, r[1] if r else 9.0, len(skel), f))
    for far, med, count, f in sorted(rows):
        print(('too few bones    ' if far == 9.0 else '%3.0f %% far, %4.0f cm' % (far * 100, med * 100))
              + '  %3d bones  %s' % (count, f))


if __name__ == '__main__':
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2:])
