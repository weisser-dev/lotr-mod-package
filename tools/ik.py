#!/usr/bin/env python3
"""ik.py measure FOLDER SLOT        gap between the off hand and its place on the weapon, per held clip
ik.py fix FOLDER SLOT [--min 0.08]  in place on a `-hand` folder: the off-hand arm reaches the weapon in held poses

Where the off hand belongs: the weapon keeps its size and sits in the main hand, so the off hand's place is taken
from the weapon. Shaft weapons (two-handed axe, two-handed sword, staff, crossbow): the palm stays where it is ALONG
the weapon axis and goes to the distance from the axis that the slot's own hero has in the same clip at the same time
(scaled with the size of the hand). Crossbow: the hero's own palm place on the weapon. Bow: the string hand goes onto the line from the bow grip through the hero's
string hand. A clip counts as held when its name is a stance / walk / block / aim clip (HELD) and the slot's own hero
has the off hand on the weapon during the whole clip. Attack swings, skills, hit reactions: untouched.

Fix = two-bone IK on upper arm and forearm of the off hand, solved at every key of their rotation tracks: the elbow
angle is changed in the plane the arm already has, then the arm is turned about the shoulder by the shortest arc;
the hand keeps its world orientation. Reach is clamped to 99.9 % of the arm. Tracks are rewritten at the same size.

Hero references (made from your own game files): WITN_WORK/t/vanilla/<warrior|ranger|mage>/ with skeleton.s2.skl
and animations/<set>/_bin/pc64/<set>.s2.anim of the slot's original hero (WITN_WORK: default the current folder)."""
import sys, os, glob, shutil, math, re, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from anim5 import *
from upright import chain
import grip
os.nice(19)
HERE = os.path.dirname(os.path.abspath(__file__))
# slot -> (set, weapon bone, off hand, mode, axis sign)
CASES = {'warrior': [('2hw', 'bone_r_weapon', 'l', 'axis', -1.0), ('2hs', 'bone_r_weapon', 'l', 'axis', -1.0), ('bow', 'bone_r_weapon', 'l', 'point', -1.0)],
         'ranger': [('2hs', 'bone_r_weapon', 'l', 'axis', 1.0), ('bow', 'bone_l_weapon', 'r', 'line', 1.0)],
         'mage': [('2hw', 'bone_r_weapon', 'l', 'axis', 1.0)]}
HELD = re.compile(r'^(idle_combat|idle_relaxed|block_idle|strafe_|sprint_|turn_|skill_tankmode_idle|ranged_aim|ranged_idle|ranged_strafe|bow_aim|bow_idle|bow_strafe)')
ON = 0.13                                   # the hero's palm is on the weapon when it is nearer to the axis than this
def crc(n): return zlib.crc32(n.encode())
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def mul(a, f): return (a[0] * f, a[1] * f, a[2] * f)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def norm(a): return math.sqrt(dot(a, a))
def unit(a):
    n = norm(a); return mul(a, 1 / n) if n > 1e-9 else (0.0, 0.0, 0.0)
def axis_angle(n, f): s = math.sin(f / 2); return (n[0] * s, n[1] * s, n[2] * s, math.cos(f / 2))
def arc(a, b):
    a, b = unit(a), unit(b); c = cross(a, b); d = dot(a, b)
    if d < -0.9999: return (0.0, 0.0, 0.0, 1.0)
    return qnorm((c[0], c[1], c[2], 1 + d))
def palm_local(sk, tr, t, wb, hand, pl):
    """palm point of the hand in the frame of the weapon bone, and the pieces"""
    q, p = chain(sk, tr, sk.find(wb), t); hq, hp = chain(sk, tr, sk.find('bip01 %s hand' % hand), t)
    P = add(hp, qrot(hq, (pl, 0.0, 0.0))); return qrot(qinv(q), sub(P, p)), (q, p), (hq, hp), P
def target(pf, pv, mode, sign, k):
    """where the palm belongs, in the weapon frame; None = the hero does not hold here"""
    if mode == 'axis':
        a = (sign, 0.0, 0.0); perp_v = sub(pv, mul(a, dot(pv, a)))
        if norm(perp_v) > ON: return None
        perp_f = sub(pf, mul(a, dot(pf, a)))
        return add(mul(a, dot(pf, a)), mul(unit(perp_f), norm(perp_v) * k))
    if mode == 'point': return pv          # crossbow: the hero's own place under the stock
    d = unit(pv); return mul(d, dot(pf, d))
def has(sk, tr, names): return all(sk.find(n) is not None and sk.bones[sk.find(n)].hash in tr and tr[sk.bones[sk.find(n)].hash]['rot'] for n in names)
class Job:
    def __init__(self, folder, slot):
        self.folder, self.slot = folder, slot; self.sk = skl(folder + '/skeleton.s2.skl'); self.pl = grip.palm(self.sk)
        self.V = R + 't/vanilla/' + slot; self.vs = skl(self.V + '/skeleton.s2.skl'); self.vp = grip.palm(self.vs)
    def setfile(self, st):
        g = glob.glob('%s/animations/%s/_bin/pc64/*.s2.anim' % (self.folder, st)); return g[0] if g else None
    def gaps(self, a, va, c, case, times):
        """gap per time, or None when the clip is not a held one for this case"""
        st, wb, hand, mode, sign = case
        if not HELD.match(c) or c not in va.clips or (mode != 'axis' and 'aim' not in c): return None
        tr, vtr = a.tracks(c), va.tracks(c); arm = ['bip01 %s %s' % (hand, n) for n in ('upperarm', 'forearm', 'hand')]
        if not has(self.sk, tr, arm + [wb]) or not has(self.vs, vtr, [wb]): return None
        out = []
        for t in times:
            pf = palm_local(self.sk, tr, t, wb, hand, self.pl)[0]; pv = palm_local(self.vs, vtr, t, wb, hand, self.vp)[0]
            T = target(pf, pv, mode, sign, self.pl / self.vp)
            if T is None: return None
            out.append(norm(sub(pf, T)))
        return out
    def measure(self):
        res = {}
        for case in CASES[self.slot]:
            f = self.setfile(case[0]); vf = glob.glob('%s/animations/%s/_bin/pc64/*.s2.anim' % (self.V, case[0]))
            if not f or not vf: continue
            a, va = Anim(f), Anim(vf[0])
            for c in a.order:
                g = self.gaps(a, va, c, case, [i / 8 for i in range(9)])
                if g: res[(case[0], c)] = max(g)
        return res
    def solve(self, tr, vtr, t, case):
        st, wb, hand, mode, sign = case; sk = self.sk
        iu, ifo, ih = (sk.find('bip01 %s %s' % (hand, n)) for n in ('upperarm', 'forearm', 'hand'))
        assert sk.bones[ifo].parent == iu and sk.bones[ih].parent == ifo
        RU, S = chain(sk, tr, iu, t); RF, E = chain(sk, tr, ifo, t); RH, Wp = chain(sk, tr, ih, t); RC = chain(sk, tr, sk.bones[iu].parent, t)[0]
        orig = (qnorm(qmul(qinv(RC), RU)), qnorm(qmul(qinv(RU), RF)), qnorm(qmul(qinv(RF), RH)))
        pf, (wq, wp), _, P = palm_local(sk, tr, t, wb, hand, self.pl); pv = palm_local(self.vs, vtr, t, wb, hand, self.vp)[0]
        T = target(pf, pv, mode, sign, self.pl / self.vp)
        if T is None: return orig
        Tw = add(wp, qrot(wq, T)); delta = sub(Tw, P)
        if norm(delta) < 0.005: return orig
        Wt = add(Wp, delta); la, lb = norm(sub(E, S)), norm(sub(Wp, E))
        d = min(max(norm(sub(Wt, S)), abs(la - lb) + 0.01), (la + lb) * 0.999)
        u, v = sub(S, E), sub(Wp, E); th0 = math.acos(max(-1.0, min(1.0, dot(unit(u), unit(v))))); th1 = math.acos(max(-1.0, min(1.0, (la * la + lb * lb - d * d) / (2 * la * lb))))
        n = cross(u, v); n = unit(n) if norm(n) > 1e-5 else qrot(RF, (0.0, 0.0, 1.0))
        Q1 = axis_angle(n, th1 - th0); W1 = add(E, qrot(Q1, v)); Q2 = arc(sub(W1, S), sub(Wt, S))
        RU2 = qnorm(qmul(Q2, RU)); RF2 = qnorm(qmul(Q2, qmul(Q1, RF)))
        return (qnorm(qmul(qinv(RC), RU2)), qnorm(qmul(qinv(RU2), RF2)), qnorm(qmul(qinv(RF2), RH)))
    def own(self, st):
        """make the set's file a real file of this folder"""
        folder = self.folder
        if os.path.islink(folder + '/animations'):
            src = os.path.realpath(folder + '/animations'); os.remove(folder + '/animations'); os.makedirs(folder + '/animations')
            for s in os.listdir(src): os.symlink(os.path.realpath(src + '/' + s), folder + '/animations/' + s)
        d = folder + '/animations/' + st
        if os.path.islink(d): src = os.path.realpath(d); os.remove(d); shutil.copytree(src, d)
        path = glob.glob(d + '/_bin/pc64/*.s2.anim')[0]
        if os.path.islink(path): src = os.path.realpath(path); os.remove(path); shutil.copy(src, path)
        return path
    def fix(self, least=0.08):
        log = []; sk = self.sk
        for case in CASES[self.slot]:
            st, wb, hand, mode, sign = case; f = self.setfile(st); vf = glob.glob('%s/animations/%s/_bin/pc64/*.s2.anim' % (self.V, st))
            if not f or not vf: continue
            a, va = Anim(f), Anim(vf[0]); todo = []
            for c in a.order:
                g = self.gaps(a, va, c, case, [i / 8 for i in range(9)])
                if g and least < max(g) <= (0.30 if mode == "axis" else 9): todo.append((c, max(g)))      # above 30 cm the hand is free on purpose (other motion)
            if not todo: continue
            path = self.own(st); a = Anim(path); size = os.path.getsize(path); done = set(); plan = []
            hs = [sk.bones[sk.find('bip01 %s %s' % (hand, n))].hash for n in ('upperarm', 'forearm', 'hand')]
            for c, before in todo:
                tr, vtr = a.tracks(c), va.tracks(c); cache = {}; skip = False
                for k, h in enumerate(hs):
                    w = tr[h]
                    if w['off'] in done: skip = True
                if skip: log.append('%s/%s: shares an arm track with a clip already done, left' % (st, c)); continue
                for k, h in enumerate(hs):
                    w = tr[h]; done.add(w['off']); times = w['times'] if len(w['rot']) == len(w['times']) else [0.5]; new = []
                    for j, t in enumerate(times):
                        if t not in cache: cache[t] = self.solve(tr, vtr, t, case)
                        q = cache[t][k]; o = w['rot'][j]
                        new.append(tuple(-x for x in q) if dot(q[:3], o[:3]) + q[3] * o[3] < 0 else q)
                    plan.append((c, h, new))
            for c, h, new in plan: a.put_rot(a.tracks(c)[h], new)
            a.save(path); assert os.path.getsize(path) == size
            a = Anim(path)
            for c, before in todo:
                g = self.gaps(a, va, c, case, [i / 8 for i in range(9)]); log.append('%s/%s: off hand %.0f -> %.0f cm from its place' % (st, c, 100 * before, 100 * max(g) if g else -1))
        open(self.folder + '/ik.tsv', 'w').write('\n'.join(log) + '\n'); return log
if __name__ == '__main__':
    a = sys.argv[1:]; least = 0.08
    if '--min' in a: i = a.index('--min'); least = float(a[i + 1]); del a[i:i + 2]
    j = Job(a[1], a[2])
    if a[0] == 'measure':
        for k, g in j.measure().items(): print('%-4s %-32s %3.0f cm' % (k[0], k[1], 100 * g))
    else: print('\n'.join(j.fix(least)))
