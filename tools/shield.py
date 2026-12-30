#!/usr/bin/env python3
"""shield.py measure FOLDER SLOT...      forearm thickness under the shield and where the shield bone sits
shield.py fix FOLDER SLOT GAP        in place: shield bone tracks of the 1hws set moved outward so that the bone sits
                                     GAP metres outside the forearm surface (GAP = the hero's own value, see measure)

The game draws the shield at the shield bone (child of the left forearm) as the clip places it. On a figure with a
thick forearm the hero's place lies inside the arm. Changing the bind of the bone cancels out in the game's prop
formula (W x Bind_fit^-1 x Bind_hero), so the fix moves the position keys of the bone's track: a pure offset in the
forearm's frame, away from the forearm axis in the direction the bone already has."""
import sys, os, glob, struct, math, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(1, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'hero-editor'))
from anim5 import *
from upright import chain
import export3d
os.nice(19)
HERE = os.path.dirname(os.path.abspath(__file__))
def local_points(folder, skfile=None):
    """vertices of the visible meshes in the bind frame of the left forearm"""
    sk = skl(skfile or folder + '/skeleton.s2.skl'); i = sk.find('bip01 l forearm'); q, p = chain(sk, {}, i, 0); qi = qinv(q)
    out = []
    for path in glob.glob(folder + '/*.s2.mdl'):
        mdl = export3d.Model(open(path, 'rb').read()); d = mdl.d; seen = set()
        for s in mdl.visible_slots():
            mesh = mdl.meshes[s]
            if not mesh: continue
            vb = mdl.vbs[mesh['vb']]
            for v in set(mdl.indices(s)):
                if (mesh['vb'], v) in seen or v >= vb['count']: continue
                seen.add((mesh['vb'], v)); w = struct.unpack_from('<3f', d, vb['start'] + v * vb['stride'])
                out.append(qrot(qi, tuple(w[k] - p[k] for k in range(3))))
    return sk, out
def radius(points, s, u):
    """how far the arm reaches from the forearm axis towards u, near the place s along the arm"""
    best = 0.0
    for x, y, z in points:
        if abs(x - s) > 0.07: continue
        a = y * u[0] + z * u[1]; b = abs(-y * u[1] + z * u[0])
        if b < 0.06 and 0 < a < 0.30: best = max(best, a)
    return best
def shield_place(folder, sk):
    f = glob.glob(folder + '/animations/1hws/_bin/pc64/*.s2.anim')
    if not f: return None
    a = Anim(f[0]); h = sk.bones[sk.find('bone_shield')].hash
    for c in ('idle_combat', 'idle_relaxed'):
        if c in a.clips and h in a.tracks(c) and a.tracks(c)[h]['pos']: return a.tracks(c)[h]['pos'][0]
    return sk.bones[sk.find('bone_shield')].t
def measure(folder, slot, model_folder=None, skfile=None):
    sk, pts = local_points(model_folder or folder, skfile or folder + '/skeleton.s2.skl'); p = shield_place(folder, sk)
    r = math.hypot(p[1], p[2]); u = (p[1] / r, p[2] / r); R = radius(pts, p[0], u)
    return dict(along=p[0], bone=r, arm=R, gap=r - R, u=u)
def fix(folder, slot, gap):
    m = measure(folder, slot); shift = m['arm'] + gap - m['bone']
    if shift < 0.015: return m, 0.0, 0
    d = folder + '/animations/1hws'
    if os.path.islink(folder + '/animations'):
        src = os.path.realpath(folder + '/animations'); os.remove(folder + '/animations'); os.makedirs(folder + '/animations')
        for s in os.listdir(src): os.symlink(os.path.realpath(src + '/' + s), folder + '/animations/' + s)
    if os.path.islink(d): src = os.path.realpath(d); os.remove(d); shutil.copytree(src, d)
    path = glob.glob(d + '/_bin/pc64/*.s2.anim')[0]
    if os.path.islink(path): src = os.path.realpath(path); os.remove(path); shutil.copy(src, path)
    a = Anim(path); size = os.path.getsize(path); sk = skl(folder + '/skeleton.s2.skl'); h = sk.bones[sk.find('bone_shield')].hash; done = set(); n = 0
    for c in a.order:
        t = a.tracks(c).get(h)
        if not t or not t['pos'] or t['off'] in done: continue
        done.add(t['off']); a.put_pos(t, [(p[0], p[1] + shift * m['u'][0], p[2] + shift * m['u'][1]) for p in t['pos']]); n += 1
    a.save(path); assert os.path.getsize(path) == size
    open(folder + '/shield.tsv', 'w').write('forearm reaches %.1f cm towards the shield, bone was at %.1f cm, moved out %.1f cm in %d clips of 1hws (gap %.1f cm)\n' % (100 * m['arm'], 100 * m['bone'], 100 * shift, n, 100 * gap))
    return m, shift, n
if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'measure':
        for f, s in zip(a[1::2], a[2::2]):
            m = measure(f, s); print('%-32s shield bone %.1f cm from the forearm axis at %.0f cm along it, arm surface there %.1f cm, gap %+.1f cm' % (os.path.basename(f.rstrip('/')), 100 * m['bone'], 100 * m['along'], 100 * m['arm'], 100 * m['gap']))
    else:
        m, shift, n = fix(a[1], a[2], float(a[3])); print('%s: moved out %.1f cm in %d clips' % (os.path.basename(a[1]), 100 * shift, n))
