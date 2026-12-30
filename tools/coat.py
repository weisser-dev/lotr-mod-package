#!/usr/bin/env python3
"""coat.py IN.s2.mdl OUT.s2.mdl SKL --slot 1 --lost 10,11,14,29,30,33,13,15,16,18,32,34,35,37 [--in 0.40] [--share 0.3]
A wide coat whose side panels hung on sleeve chain bones the hero does not have: refit put those weights on the arm, so
the panel is a stiff sheet between arm and leg when the arm is raised. For every vertex of the slot that has weight on
such a palette entry (--lost) AND on bones that are not arm bones, the arm weight goes to its other bones (it then hangs
with skirt / legs / trunk), and, as the panel is spread sideways in the bind pose, it is pulled in towards the body:
what lies further out than --in metres from the middle is reduced to --share, in proportion to the weight taken away.
Vertices that hang on the arm alone are left to sleeve.py / sleeve2.py. The file keeps its size."""
import sys, os, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(1, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'hero-editor'))
import export3d
from anim5 import skl
def main():
    a = sys.argv[1:]; opt = {'--slot': '1', '--lost': '', '--in': '0.40', '--share': '0.3'}
    for k in list(opt):
        if k in a: i = a.index(k); opt[k] = a[i + 1]; del a[i:i + 2]
    src, dst, skel = a; lost = {int(x) for x in opt['--lost'].split(',')}; xin, share = float(opt['--in']), float(opt['--share'])
    sk = skl(skel); d = bytearray(open(src, 'rb').read()); m = export3d.Model(bytes(d)); size = len(d)
    s = int(opt['--slot']); me = m.meshes[s]; vb = m.vbs[me['vb']]; n_inf, so = vb['influences'], vb['skin']
    arm = {i for i, b in enumerate(me['bones']) if any(w in sk.name(b).lower() for w in ('upperarm', 'forearm', 'foretwist', 'hand', 'finger', 'clavicle'))}
    done = moved = 0; far = 0.0
    for v in set(m.indices(s)):
        o = vb['start'] + v * vb['stride']; idx = list(d[o + so:o + so + n_inf]); wts = list(d[o + so + 4:o + so + 4 + n_inf])
        if not any(w and i in lost for i, w in zip(idx, wts)): continue
        rest = [(w, i) for i, w in zip(idx, wts) if w and i not in arm]; tot = sum(wts); gone = sum(w for i, w in zip(idx, wts) if w and i in arm)
        if not rest or sum(w for w, _ in rest) < 0.2 * tot: continue
        k = tot / sum(w for w, _ in rest); new = [(int(w * k), i) for w, i in rest]
        new[0] = (new[0][0] + tot - sum(w for w, _ in new), new[0][1])          # same sum as before
        new += [(0, new[0][1])] * (n_inf - len(new))
        d[o + so:o + so + n_inf] = bytes(i for _, i in new); d[o + so + 4:o + so + 4 + n_inf] = bytes(w for w, _ in new); done += 1
        x, y, z = struct.unpack_from('<3f', d, o)
        if abs(x) > xin:
            f = min(1.0, (gone / tot) / 0.3); nx = (xin + (abs(x) - xin) * (1 - (1 - share) * f)) * (1 if x > 0 else -1)
            far = max(far, abs(nx - x)); struct.pack_into('<f', d, o, nx); moved += 1
    assert len(d) == size
    open(dst, 'wb').write(d); print('%d vertices taken off the arm, %d of them pulled in (furthest %.0f cm) -> %s' % (done, moved, far * 100, dst))
main()
