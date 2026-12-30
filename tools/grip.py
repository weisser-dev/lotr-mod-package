#!/usr/bin/env python3
"""grip.py measure FOLDER SLOT            where both hands sit on a two-handed weapon, per held clip
grip.py fix FOLDER SLOT                in place on a `-hand` folder: slide the weapon along its own axis

The fitted clips carry the weapon bone's offset from the right hand scaled with the figure (animscale), but the weapon
keeps its size. Along the shaft that puts a hand past the end of the weapon (Ork 2h axe block: right hand 125 cm below
the grip origin, the shaft ends at 77 cm; the dwarf has 63 cm). Fix: per clip the weapon bone is moved along the weapon
axis by the smallest amount that brings every holding hand back onto the usable part of the shaft (if the hands are
further apart than the shaft is long: centred). Nothing else changes: no rotation, no arm.

Hero references (made from your own game files): WITN_WORK/t/vanilla/<warrior|ranger|mage>/ with skeleton.s2.skl
and animations/<set>/_bin/pc64/<set>.s2.anim of the slot's original hero (WITN_WORK: default the current folder)."""
import sys, os, glob, shutil, math, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from anim5 import *
from upright import chain
os.nice(19)
# set -> usable part of the weapon axis (model z, metres from the grip origin): two-handed axe shaft, sword grip, staff
RANGE = {('warrior', '2hw'): (-0.72, 0.40), ('mage', '2hw'): (-0.85, 0.85)}      # swords: the grip is short, nothing to slide
SIGN = {'warrior': -1.0, 'ranger': 1.0, 'mage': 1.0}
HERO = {'warrior': 'dwarf', 'ranger': 'male_skeleton', 'mage': 'female_skeleton'}
HELD = re.compile(r'.')     # every clip; a clip in which the slot's own hero is off the shaft too is left alone (VAN)
TIMES = [i / 8 for i in range(9)]
def palm(sk):
    h = sk.find('bip01 r hand'); f = sk.find('bip01 r finger2'); return 0.55 * math.sqrt(sum(x * x for x in sk.bones[f].t)) if f is not None else 0.08
def hands(sk, tr, t, sign, pl):
    q, p = chain(sk, tr, sk.find('bone_r_weapon'), t); ax = qrot(q, (sign, 0.0, 0.0)); out = []
    for h in ('bip01 r hand', 'bip01 l hand'):
        hq, hp = chain(sk, tr, sk.find(h), t); gp = tuple(hp[k] + qrot(hq, (pl, 0.0, 0.0))[k] for k in range(3))
        v = [gp[k] - p[k] for k in range(3)]; s = sum(v[k] * ax[k] for k in range(3)); out.append((s, math.dist(v, [s * a for a in ax])))
    return out
def clip_state(sk, tr, slot, st, pl):
    lo, hi = RANGE[(slot, st)]; near = 0.10 + pl; S = []; perp = [0.0, 0.0]; held = [0, 0]
    for t in TIMES:
        for k, (s, r) in enumerate(hands(sk, tr, t, SIGN[slot], pl)):
            if r < near: S.append(s); perp[k] = max(perp[k], r); held[k] += 1
    if not S: return None
    out = max(0.0, lo - min(S), max(S) - hi)
    a, b = max(S) - hi, min(S) - lo          # allowed slide interval [a, b]
    d = 0.0 if a <= 0.0 <= b else (a if a <= b and a > 0 else b if a <= b else (max(S) + min(S)) / 2 - (lo + hi) / 2)
    return dict(out=out, slide=d, perp=perp, held=held, left=max(0.0, lo - (min(S) - d), (max(S) - d) - hi))
def sets(folder, slot): return [s for (c, s) in RANGE if c == slot and glob.glob('%s/animations/%s/_bin/pc64/*.s2.anim' % (folder, s))]
def measure(folder, slot):
    sk = skl(folder + '/skeleton.s2.skl'); pl = palm(sk); res = {}
    for st in sets(folder, slot):
        a = Anim(glob.glob('%s/animations/%s/_bin/pc64/*.s2.anim' % (folder, st))[0])
        for c in a.order:
            if HELD.match(c):
                r = clip_state(sk, a.tracks(c), slot, st, pl)
                if r: res[(st, c)] = r
    return res
def fix(folder, slot):
    sk = skl(folder + '/skeleton.s2.skl'); pl = palm(sk); h = sk.bones[sk.find('bone_r_weapon')].hash; log = []
    V = R + 't/vanilla/' + slot; vs = skl(V + '/skeleton.s2.skl'); vp = palm(vs)
    if os.path.islink(folder + '/animations'):                # own folder with links per set, so changed sets can be real files
        src = os.path.realpath(folder + '/animations'); os.remove(folder + '/animations'); os.makedirs(folder + '/animations')
        for s in os.listdir(src): os.symlink(os.path.realpath(src + '/' + s), folder + '/animations/' + s)
    for st in sets(folder, slot):
        d = folder + '/animations/' + st
        if os.path.islink(d): src = os.path.realpath(d); os.remove(d); shutil.copytree(src, d)
        path = glob.glob(d + '/_bin/pc64/*.s2.anim')[0]
        if os.path.islink(path): src = os.path.realpath(path); os.remove(path); shutil.copy(src, path)
        a = Anim(path); size = os.path.getsize(path); done = {}; n = 0
        va = Anim(glob.glob('%s/animations/%s/_bin/pc64/*.s2.anim' % (V, st))[0])
        for c in a.order:
            tr = a.tracks(c); w = tr.get(h)
            if not w or not w['pos'] or not w['rot']: continue
            r = clip_state(sk, tr, slot, st, pl) if HELD.match(c) else None
            if not r or abs(r['slide']) < 0.03: continue
            v = clip_state(vs, va.tracks(c), slot, st, vp) if c in va.clips else None
            if v and v['out'] > 0.05: continue
            if w['off'] in done:
                if abs(done[w['off']] - r['slide']) > 0.03: log.append('%s/%s shares its weapon track with another clip that needs %.0f cm, wanted %.0f' % (st, c, 100 * done[w['off']], 100 * r['slide']))
                continue
            done[w['off']] = r['slide']; ax = (SIGN[slot] * r['slide'], 0.0, 0.0)
            pos = [tuple(v[k] + qrot(w['rot'][min(j, len(w['rot']) - 1)], ax)[k] for k in range(3)) for j, v in enumerate(w['pos'])]
            a.put_pos(w, pos); n += 1; log.append('%s/%s: weapon moved %+.0f cm along its axis (hand was %.0f cm past the usable shaft, now %.0f)' % (st, c, 100 * r['slide'], 100 * r['out'], 100 * r['left']))
        if n: a.save(path); assert os.path.getsize(path) == size
        else:
            pass
    open(folder + '/grip.tsv', 'w').write('\n'.join(log) + '\n'); return log
if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'measure':
        for k, r in measure(a[1], a[2]).items(): print('%-4s %-26s past the shaft %3.0f cm, slide %+4.0f cm, beside the axis R %2.0f L %2.0f cm, holding %s' % (k[0], k[1], 100 * r['out'], 100 * r['slide'], 100 * r['perp'][0], 100 * r['perp'][1], r['held']))
    else: print('\n'.join(fix(a[1], a[2])))
