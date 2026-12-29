#!/usr/bin/env python3
"""upright.py: straighten dwarf clips without changing their motion (used by transplant.py --upright rest|all).

Reference = the relaxed idle of the dwarf and of the human (1hw, 2hs, 1hws sets; first key). Per bone
c = human * dwarf^-1 (rotation relative to the parent), median over the references.
  Spine, Spine1, Spine2, Neck                   rotation' = c * rotation   (constant turn; Bip01 and Pelvis are
                                                left alone: their idle difference is the facing, 11 deg about the vertical)
  calves                                        the knee angle is reduced: by the idle difference when the
                                                knee is bent as in the idle or more, in proportion below
                                                that (a straight knee stays straight, never bends back)
  thighs                                        rotation' = c^w * rotation, w = 0..1 as the knee of that leg
                                                is bent (1 = as in the dwarf idle or more)
  feet, clavicles, head                         keep the direction in the world they had before (feet stay
                                                flat, the arms keep their aim, the head keeps looking there)
  Bip01 height                                  moved so that the lowest foot/toe bone is as high as before
Times, key counts, clip lengths, all other bones (arms, hands, weapon, face) and their positions stay."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from anim5 import *
import zlib
def crc(s): return zlib.crc32(s.lower().encode())
CONST = [crc('bip01' + p) for p in (' spine', ' spine1', ' spine2', ' neck')]
KEEP = [crc('bip01 ' + p) for p in ('l foot', 'r foot', 'l clavicle', 'r clavicle', 'head')]
FEET = [crc('bip01 %s %s' % (s, l)) for s in 'lr' for l in ('foot', 'toe0')]
REFS = [('1hw', '1hw'), ('2hs', '2hs'), ('1hws', '1hws')]
def angle(q): return 2 * math.acos(min(1.0, abs(q[3])))
def power(q, w):
    """q^w: the same turn by w times the angle"""
    if q[3] < 0: q = tuple(-x for x in q)
    a = angle(q); s = math.sqrt(max(1e-18, 1 - q[3] * q[3]))
    if a < 1e-6: return (0.0, 0.0, 0.0, 1.0)
    k = math.sin(a * w / 2) / s
    return (q[0] * k, q[1] * k, q[2] * k, math.cos(a * w / 2))
def setfile(root, s): return os.path.join(root, s, '_bin', 'pc64', s + '.s2.anim')

def chain(sk, tracks, i, t):
    """world (quat, place) of bone i at time t; the root stays at its bind values"""
    path = []
    while i is not None:
        path.append(i); i = sk.bones[i].parent
    q, p = None, None
    for i in reversed(path):
        b = sk.bones[i]; lq, lp = b.quat, b.t
        tr = tracks.get(b.hash)
        if tr and b.parent is not None:
            if tr['rot']: lq = sample(tr['times'], tr['rot'], t)
            if tr['pos']: lp = sample(tr['times'], tr['pos'], t)
        if q is None: q, p = qnorm(lq), tuple(lp)
        else:
            r = qrot(q, lp); p = (p[0] + r[0], p[1] + r[1], p[2] + r[2]); q = qnorm(qmul(q, lq))
    return q, p

class Upright:
    def __init__(self, old, new, hum, dw, hu, mode, refs=REFS, thigh=1.0):
        self.new = new
        self.thigh = thigh                       # share of the thigh turn that is applied
        rel, knee = {}, {'d': [], 'h': []}
        for sd, sh in refs:
            td, th = Anim(setfile(dw, sd)).tracks('idle_relaxed'), Anim(setfile(hu, sh)).tracks('idle_relaxed')
            for h in CONST + [crc('bip01 %s thigh' % s) for s in 'lr']:
                q = qmul(th[h]['rot'][0], qinv(td[h]['rot'][0]))
                rel.setdefault(h, []).append(q if q[3] >= 0 else tuple(-x for x in q))
            for s in 'lr':
                knee['d'].append(angle(td[crc('bip01 %s calf' % s)]['rot'][0])); knee['h'].append(angle(th[crc('bip01 %s calf' % s)]['rot'][0]))
        self.c = {h: qnorm(tuple(sorted(q[k] for q in v)[len(v) // 2] for k in range(4))) for h, v in rel.items()}
        self.kd, self.kh = sorted(knee['d'])[len(knee['d']) // 2], sorted(knee['h'])[len(knee['h']) // 2]
        print('upright: constant turns (deg): ' + ', '.join('%s %.0f' % (old.name(old.by_hash[h]).replace('Bip01 ', '') or 'Bip01', math.degrees(angle(q))) for h, q in self.c.items())
              + '; knee angle in the idle: dwarf %.0f, human %.0f' % (math.degrees(self.kd), math.degrees(self.kh)))
    def knee(self, a):
        return a * self.kh / self.kd if a < self.kd else a - (self.kd - self.kh)
    def apply(self, an, orig, s, clip, written, st):
        sk = self.new
        cur = an.tracks(clip)
        before = {h: dict(t, rot=list(t['rot']) if t['rot'] else None, pos=list(t['pos']) if t['pos'] else None) for h, t in cur.items()}
        if any(cur[h]['off'] in written for h in cur if h in CONST + KEEP):
            st['shared'] += 1
            return
        changed = set()
        for h in CONST:
            if h in cur and cur[h]['rot']:
                cur[h]['rot'] = [qmul(self.c[h], q) for q in cur[h]['rot']]; changed.add((h, 'rot'))
        for side in 'lr':
            th, ca = crc('bip01 %s thigh' % side), crc('bip01 %s calf' % side)
            kt = before.get(ca)
            if kt and kt['rot']:
                cur[ca]['rot'] = [power(q, self.knee(angle(q)) / angle(q)) if angle(q) > 1e-4 else q for q in kt['rot']]; changed.add((ca, 'rot'))
            if th in cur and cur[th]['rot']:
                t = cur[th]
                out = []
                for k, q in enumerate(t['rot']):
                    w = 1.0
                    if kt and kt['rot']:
                        w = min(1.0, angle(sample(kt['times'], kt['rot'], t['times'][k] if len(t['rot']) > 1 else 0.0)) / self.kd)
                    out.append(qmul(power(self.c[th], w * self.thigh), q))
                t['rot'] = out; changed.add((th, 'rot'))
        for h in KEEP:                                   # parents are done: feet after legs, clavicles and head after the spine
            t = cur.get(h)
            if not t or not t['rot']:
                continue
            i = sk.by_hash[h]; p = sk.bones[i].parent
            out = []
            for k in range(len(t['rot'])):
                x = t['times'][k] if len(t['rot']) > 1 else 0.0
                out.append(qmul(qinv(chain(sk, cur, p, x)[0]), chain(sk, before, i, x)[0]))
            t['rot'] = out; changed.add((h, 'rot'))
        hip = sk.bones[sklscale.carrier(sk)].hash
        t = cur.get(hip)
        if t and t['pos']:
            out = []
            for k, v in enumerate(t['pos']):
                x = t['times'][k] if len(t['pos']) > 1 else 0.0
                lo0 = min(chain(sk, before, sk.by_hash[f], x)[1][2] for f in FEET)
                lo1 = min(chain(sk, cur, sk.by_hash[f], x)[1][2] for f in FEET)
                out.append((v[0], v[1], v[2] + lo0 - lo1))
            t['pos'] = out; changed.add((hip, 'pos'))
        for h, ch in changed:
            t = cur[h]
            written[t['off']] = (clip, h)
            if ch == 'rot':
                q = []
                for v in t['rot']:
                    q.append(tuple(-x for x in v) if q and sum(a * b for a, b in zip(q[-1], v)) < 0 else v)
                an.put_rot(before[h], q); st['rot'] += 1
            else:
                an.put_pos(before[h], t['pos']); st['pos'] += 1
