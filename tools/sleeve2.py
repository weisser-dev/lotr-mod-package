#!/usr/bin/env python3
"""sleeve2.py IN.s2.mdl OUT.s2.mdl SKL [--past 0.06] [--share 0.1]
Second step after sleeve.py: a wide sleeve whose drape reaches far beyond the hand ALONG the arm stays a long stiff sheet
in front of the hand when the arm points forward (aiming, strikes). Every vertex that hangs on forearm / hand bones and
lies beyond the wrist (measured along elbow - hand in the bind pose) is pushed back along that line: what lies more than
--past metres beyond the wrist is reduced to --share of it, weighted with its weight on forearm bones (hand and fingers are left alone).
Positions only; the file keeps its size."""
import sys, os, struct, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(1, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'hero-editor'))
import export3d
from anim5 import skl
from upright import chain
def main():
    a = sys.argv[1:]; opt = {'--past': '0.06', '--share': '0.1'}
    for k in list(opt):
        if k in a: i = a.index(k); opt[k] = a[i + 1]; del a[i:i + 2]
    src, dst, skel = a; past, share = float(opt['--past']), float(opt['--share'])
    sk = skl(skel); d = bytearray(open(src, 'rb').read()); m = export3d.Model(bytes(d)); size = len(d)
    side = {}
    for s in 'lr':
        E, H = chain(sk, {}, sk.find('bip01 %s forearm' % s), 0)[1], chain(sk, {}, sk.find('bip01 %s hand' % s), 0)[1]
        L = math.dist(E, H); ax = [(H[i] - E[i]) / L for i in range(3)]
        for n in ('forearm', 'foretwist', 'foretwist1'):   # not the hand: palm and fingers must stay
            try: side[sk.find('bip01 %s %s' % (s, n))] = (H, ax)
            except Exception: pass
    side.pop(None, None)
    seen, moved, far = set(), 0, 0.0
    for s in m.visible_slots():
        me = m.meshes[s]; vb = m.vbs[me['vb']]
        if not vb['influences'] or vb['skin'] is None: continue
        for v in set(m.indices(s)):
            o = vb['start'] + v * vb['stride']
            if o in seen: continue
            seen.add(o)
            ws = [(d[o + vb['skin'] + 4 + k], me['bones'][d[o + vb['skin'] + k]]) for k in range(vb['influences']) if d[o + vb['skin'] + 4 + k]]
            arm = [(w, b) for w, b in ws if b in side]
            if not arm: continue
            k = sum(w for w, _ in arm) / sum(w for w, _ in ws); H, ax = side[max(arm)[1]]
            p = struct.unpack_from('<3f', d, o); over = sum((p[i] - H[i]) * ax[i] for i in range(3)) - past
            if over <= 0: continue
            shift = -over * (1 - share) * k
            struct.pack_into('<3f', d, o, *[p[i] + ax[i] * shift for i in range(3)]); moved += 1; far = max(far, -shift)
    assert len(d) == size
    open(dst, 'wb').write(d); print('%d vertices pushed back towards the wrist, furthest %.0f cm -> %s' % (moved, far * 100, dst))
main()
