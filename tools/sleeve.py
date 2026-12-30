#!/usr/bin/env python3
"""sleeve.py measure FOLDER            how much cloth hangs far below the arms (rigid on arm bones)
sleeve.py fix FOLDER [--keep 0.12] [--share 0.15]   in place: writes a real model file into FOLDER

Wide sleeves of NPC figures hang on sleeve chain bones the heroes do not have, so refit leaves the drape rigid on
the forearm / upper arm. With the hero's arms hanging (79 degrees down in the relaxed stand) a drape that hangs
1.2 m below the T-pose arm points sideways through the body and stands out on the other side like a wing.
Fix: every vertex is pulled towards the arm line (shoulder - elbow - hand, in the bind pose): the part of its
distance beyond `keep` metres is reduced to `share`, weighted with the vertex's weight on arm bones (so the mesh
does not tear where the coat takes over). Only positions change; weights, normals and size of the file stay.

A plain build without its own skeleton.s2.skl uses WITN_WORK/t/vanilla/<warrior|ranger|mage>/skeleton.s2.skl."""
import sys, os, glob, struct, math, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(1, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'hero-editor'))
from anim5 import *
from upright import chain
import export3d
os.nice(19)
FULL = 1.0
ARM = ('clavicle', 'upperarm', 'forearm', 'foretwist', 'foretwist1', 'uppertwist', 'hand')
def setup(folder):
    path = glob.glob(folder + '/*.s2.mdl')[0]; f = folder + '/skeleton.s2.skl'
    if not os.path.exists(f):                # plain build: the slot's own hero skeleton
        f = '%st/vanilla/%s/skeleton.s2.skl' % (R, next(x for x in ('warrior', 'ranger', 'mage') if '-' + x in os.path.basename(folder.rstrip('/'))))
    sk = skl(f); side = {}
    for s in 'lr':
        for n in ARM:
            i = sk.find('bip01 %s %s' % (s, n))
            if i is not None and n != 'clavicle': side[i] = s
    line = {}
    for s in 'lr':
        P = [chain(sk, {}, sk.find('bip01 %s %s' % (s, n)), 0)[1] for n in ('upperarm', 'forearm', 'hand')]
        d = [P[2][k] - P[1][k] for k in range(3)]; P.append(tuple(P[2][k] + 3 * d[k] for k in range(3)))   # goes on beyond the hand
        line[s] = P
    return path, sk, side, line
def nearest(P, p):
    best = None
    for a, b in zip(P, P[1:]):
        e = [b[k] - a[k] for k in range(3)]; L = sum(x * x for x in e) or 1.0
        f = max(0.0, min(1.0, sum((p[k] - a[k]) * e[k] for k in range(3)) / L)); c = tuple(a[k] + f * e[k] for k in range(3))
        r = math.sqrt(sum((p[k] - c[k]) ** 2 for k in range(3)))
        if best is None or r < best[0]: best = (r, c)
    return best
def vertices(folder):
    """(offset of the position, place, weight on arm bones, side, distance to the arm line, nearest point)"""
    path, sk, side, line = setup(folder); mdl = export3d.Model(open(path, 'rb').read()); d = mdl.d; seen = set(); out = []
    for s, mesh in enumerate(mdl.meshes):
        if not mesh: continue
        vb = mdl.vbs[mesh['vb']]; bones, n_inf, skin = mesh['bones'], vb['influences'], vb['skin']
        if not n_inf or skin is None or vb.get('cloth'): continue
        for v in set(mdl.indices(s)):
            if (mesh['vb'], v) in seen or v >= vb['count']: continue
            seen.add((mesh['vb'], v)); o = vb['start'] + v * vb['stride']; w = {'l': 0.0, 'r': 0.0}; tot = 0.0
            for k in range(n_inf):
                x = d[o + skin + 4 + k]; tot += x
                if x and d[o + skin + k] < len(bones) and bones[d[o + skin + k]] in side: w[side[bones[d[o + skin + k]]]] += x
            sd = 'l' if w['l'] >= w['r'] else 'r'
            if not tot or w[sd] <= 0: continue
            p = struct.unpack_from('<3f', d, o); r, c = nearest(line[sd], p); out.append((o, p, w[sd] / tot, sd, r, c))
    return path, mdl, out
def measure(folder):
    _, _, V = vertices(folder); far = [v for v in V if v[2] >= 0.5 and v[4] > 0.25]
    return len(far), max([v[4] for v in V if v[2] >= 0.5] or [0.0])
def fix(folder, keep=0.12, share=0.15):
    path, mdl, V = vertices(folder); raw = open(path, 'rb').read()
    assert bytes(mdl.d) == raw, 'the model is unpacked differently in memory (cloth buffers), positions cannot be written back'
    d = bytearray(raw); n = 0
    for o, p, w, sd, r, c in V:
        if r <= keep: continue
        f = (keep + (r - keep) * share) / r; q = tuple(c[k] + (p[k] - c[k]) * f for k in range(3))
        w2 = min(1.0, w * FULL)                # FULL > 1: half-weighted coat vertices follow fully
        new = tuple(p[k] + (q[k] - p[k]) * w2 for k in range(3)); struct.pack_into('<3f', d, o, *new); n += 1
    if os.path.islink(path): os.remove(path)
    open(path, 'wb').write(d); return n
if __name__ == '__main__':
    a = sys.argv[1:]; opt = {'--keep': 0.12, '--share': 0.15}
    if '--full' in a: i = a.index('--full'); FULL = float(a[i + 1]); del a[i:i + 2]      # --full 2: weight x 2
    for k in list(opt):
        if k in a: i = a.index(k); opt[k] = float(a[i + 1]); del a[i:i + 2]
    if a[0] == 'measure':
        for f in a[1:]: print('%-34s %4d vertices more than 25 cm below the arm line, furthest %.0f cm' % ((os.path.basename(f.rstrip('/')),) + (lambda r: (r[0], 100 * r[1]))(measure(f))))
    else:
        n = fix(a[1], opt['--keep'], opt['--share']); print('%d vertices pulled in' % n); print('after: %d far, furthest %.0f cm' % (lambda r: (r[0], 100 * r[1]))(measure(a[1])))
