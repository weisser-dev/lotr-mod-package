#!/usr/bin/env python3
"""tuck.py IN.s2.mdl OUT.s2.mdl SKL [--cut HEIGHT] [--factor 0.6] [--from 0.42] [--full 0.54] [--uv U0,V0,U1,V1] [--slots 6,15]
Pulls the trousers of a figure in toward the leg bones where a coat skirt hangs over them, so they no longer come
through the coat. Trouser vertices are told by their place on the colour map (--uv, default the trouser part of
gimli_cloth_d). Below --from (height in the bind pose, metres) nothing moves, above --full the distance from the leg
line (hip - knee) is multiplied by --factor. --cut H also takes away the trouser triangles that lie wholly above H (the coat covers that part; their three
indices become one vertex, as meshtool hide does). The file keeps its size."""
import sys, os, struct, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(1, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'hero-editor'))
import export3d
from anim5 import skl
from upright import chain
def main():
    a = sys.argv[1:]; opt = {'--factor': '0.6', '--from': '0.42', '--full': '0.54', '--uv': '0,0.71,0.6,1', '--slots': '6,15', '--cut': '0'}
    for k in list(opt):
        if k in a: i = a.index(k); opt[k] = a[i + 1]; del a[i:i + 2]
    src, dst, skel = a; F, z0, z1 = float(opt['--factor']), float(opt['--from']), float(opt['--full'])
    u0, v0, u1, v1 = (float(x) for x in opt['--uv'].split(','))
    sk = skl(skel); d = bytearray(open(src, 'rb').read()); m = export3d.Model(bytes(d)); size = len(d)
    axis = {}
    for side, sign in (('l', 1), ('r', -1)):
        hip, knee = chain(sk, {}, sk.find('bip01 %s thigh' % side), 0)[1], chain(sk, {}, sk.find('bip01 %s calf' % side), 0)[1]
        axis[1 if hip[0] > 0 else -1] = (hip, knee)
    moved, far, seen = 0, 0.0, set()
    for s in (int(x) for x in opt['--slots'].split(',')):
        me = m.meshes[s]; vb = m.vbs[me['vb']]
        for v in set(m.indices(s)):
            o = vb['start'] + v * vb['stride']
            if o in seen: continue
            seen.add(o)
            x, y, z = struct.unpack_from('<3f', d, o); u, w = struct.unpack_from('<2f', d, o + vb['uv'])
            if not (u0 <= u <= u1 and v0 <= w <= v1) or z <= z0 or z > 1.05: continue
            k = min(1.0, (z - z0) / (z1 - z0)); k = k * k * (3 - 2 * k); f = 1 + (F - 1) * k
            new = [0.0, 0.0, 0.0]; sides = (1, -1) if abs(x) < 0.015 else ((1,) if x > 0 else (-1,))
            for sgn in sides:
                hip, knee = axis[sgn]; ax = [knee[i] - hip[i] for i in range(3)]; L2 = sum(c * c for c in ax)
                t = max(0.0, min(1.0, sum((p - h) * c for p, h, c in zip((x, y, z), hip, ax)) / L2))
                foot = [hip[i] + t * ax[i] for i in range(3)]
                for i, p in enumerate((x, y, z)): new[i] += (foot[i] + (p - foot[i]) * f) / len(sides)
            if len(sides) == 2: new[0] = x
            far = max(far, math.dist(new, (x, y, z))); moved += 1
            struct.pack_into('<3f', d, o, *new)
    cut = float(opt['--cut']); gone = 0
    if cut:
        for s in (int(x) for x in opt['--slots'].split(',')):
            me = m.meshes[s]; vb = m.vbs[me['vb']]
            def trouser(v):                  # on the original data
                o = vb['start'] + v * vb['stride']; z = struct.unpack_from('<f', m.d, o + 8)[0]; u, w = struct.unpack_from('<2f', m.d, o + vb['uv'])
                return u0 <= u <= u1 and v0 <= w <= v1 and cut < z <= 1.05
            for g in me['geoms']:
                count, off = m.geoms[g]
                for k in range(0, count - 2, 3):
                    tri = struct.unpack_from('<3H', d, off + 2 * k)
                    if len(set(tri)) == 3 and all(trouser(v) for v in tri):
                        struct.pack_into('<3H', d, off + 2 * k, tri[0], tri[0], tri[0]); gone += 1
        print('%d trouser triangles above %.2f m taken away' % (gone, cut))
    assert len(d) == size
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True); open(dst, 'wb').write(d)
    print('%d trouser vertices pulled in, furthest %.1f cm -> %s' % (moved, far * 100, dst))
main()
