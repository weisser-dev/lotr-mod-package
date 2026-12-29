#!/usr/bin/env python3
"""axe.py measure FOLDER [--weapon NAME] [--sets 2hw,1hw,...] [--top N]
   axe.py fix FOLDER OUT [--weapon EXTRA[,EXTRA2]] [--share 0.5]

FOLDER = a warrior figure in work4 layout (<Name>.s2.mdl, skeleton.s2.skl, animations/).
measure: for every clip of the sets, 17 times: how many points of the weapon model (stiff on bone_r_weapon, as the
  dwarf rig carries it = export3d --weapon X@r@turn) lie inside the head or up to 45 cm in front of the face. The head is the solid of 3 cm cells made
  from the vertices on the head bone and its children (head_solid), it goes with the head bone.
fix (sets 2hw, 1hw, 1hws, 2hs with their start weapons; EXTRA = more two-handed weapons that must clear too):
  a clip that has the weapon there for at least --share of its samples gets ONE constant turn of
  bone_r_weapon in the hand's space: the smallest of 26 axes x 4..60 degrees that keeps every weapon point out of
  that margin at every sample; among those the one that leaves the left hand nearest to the weapon.
  Only held poses are changed (HELD: idle_combat/alert/relaxed, strafe_*, sprint_*, turn_*, skill_tankmode_idle);
  blocks, attacks, hit reactions and finishers pass the head on purpose and are only listed in OUT/axe.tsv.
  The turn goes about the middle between the two hands when the left hand is on the weapon (rotation and position
  of the track change), else about the grip (rotation only). Clips where the weapon only passes the head (attacks)
  are left alone and listed in OUT/axe.tsv. If the weapon alone cannot clear because the hand itself is at the head (the fitted figures hold the weapon twice
  as far from the wrist as the dwarf), both collar bones get one constant turn in the chest's space instead
  (smallest of 26 axes x 4..40 degrees). Unchanged files are symbolic links to FOLDER (cp -rL makes real files);
  changed files keep their size."""
import re, math, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'hero-editor'))
from anim5 import *
from upright import chain, crc
import export3d, glob
WRES = R + '../preview3d/work-weapons/res/equipment/weapons/%s/0/_bin/pc64/0.s2.mdl'
SETW = {'2hw': '2hw_axe_02-long_dwf_2', 'character_select': '2hw_axe_02-long_dwf_2', 'generic': '2hw_axe_02-long_dwf_2', '1hw': '1hw_sword_18-broad_dwf_1', '1hws': '1hw_sword_18-broad_dwf_1', '2hs': '2hs_sword_02-bas_gen_1'}
N = 17
MARGIN = 0.06
NOTURN = '--noturn' in sys.argv            # weapon as export3d draws it without @turn (test only)
if NOTURN: sys.argv.remove('--noturn')
def weapon_points(name, step=3):
    """points of the weapon in the space of the dwarf's bone_r_weapon (export3d --weapon X@r@turn)"""
    m = export3d.Model(open(WRES % name, 'rb').read()); P = []
    for s in m.visible_slots():
        vb = m.vbs[m.meshes[s]['vb']]
        for v in range(0, vb['count'], step):
            x, y, z = struct.unpack_from('<3f', m.d, vb['start'] + v * vb['stride'])
            P.append((z, x, y) if NOTURN else (-z, -x, y))
    return P
VOX = 0.03
NEAR = 0.12                              # nearer to the head than this counts as 'at the head' (--near)
def head_solid(folder, sk):
    """The head as a set of 3 cm cells in the head bone's space: the vertices that hang on the head bone and its
    children, filled between the outermost cells along each of the three axes (a cell is solid if all three fills
    have it), then grown by one cell (= the margin)."""
    mdl = export3d.Model(open(glob.glob(folder + '/*.s2.mdl')[0], 'rb').read()); d = mdl.d
    head = sk.find('bip01 head'); on = {head}
    for i in sk.order():
        if sk.bones[i].parent in on: on.add(i)
    hq, hp = chain(sk, {}, head, 0); M = mat(qinv(hq)); cells = set()
    for s in mdl.visible_slots():
        mesh = mdl.meshes[s]; vb = mdl.vbs[mesh['vb']]
        bones, n_inf, skin = mesh['bones'], vb['influences'], vb['skin']
        if not n_inf or skin is None: continue
        for v in sorted(set(mdl.indices(s))):
            if v >= vb['count']: continue
            o = vb['start'] + v * vb['stride']
            top = max(zip(d[o + skin + 4:o + skin + 4 + n_inf], d[o + skin:o + skin + n_inf]))[1]
            if top < len(bones) and bones[top] in on:
                p = struct.unpack_from('<3f', d, o); p = (p[0] - hp[0], p[1] - hp[1], p[2] - hp[2])
                cells.add(tuple(int(math.floor((M[k][0] * p[0] + M[k][1] * p[1] + M[k][2] * p[2]) / VOX)) for k in range(3)))
    fills = []
    for ax in range(3):
        span = {}
        for c in cells:
            key = c[:ax] + c[ax + 1:]; lo, hi = span.get(key, (c[ax], c[ax])); span[key] = (min(lo, c[ax]), max(hi, c[ax]))
        fills.append({key[:ax] + (v,) + key[ax:] for key, (lo, hi) in span.items() for v in range(lo, hi + 1)})
    solid = fills[0] & fills[1] & fills[2] | cells
    k = int(round(NEAR / VOX)); R_ = range(-k, k + 1)
    near = {(c[0] + i, c[1] + j, c[2] + l) for c in solid for i in R_ for j in R_ for l in R_}
    return solid, near, near
def seg_dist(p, a, b):
    ab = [b[k] - a[k] for k in range(3)]; t = sum((p[k] - a[k]) * ab[k] for k in range(3)) / (sum(x * x for x in ab) or 1.0)
    t = max(0.0, min(1.0, t)); return math.dist(p, [a[k] + t * ab[k] for k in range(3)])
def mat(q):
    x, y, z, w = q
    return ((1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)), (2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)), (2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)))
class Figure:
    def __init__(self, folder):
        self.folder = folder; self.sk = sk = skl(folder + '/skeleton.s2.skl')
        self.head, self.neck, self.hand, self.wb = (sk.find(n) for n in ('bip01 head', 'bip01 neck', 'bip01 r hand', 'bone_r_weapon'))
        self.solid, self.front, self.grown = head_solid(folder, sk)
    def frames(self, tr):
        """per sample: head world (matrix of the inverse turn, place), hand world (q, p), weapon local (q, p),
        left hand in the right hand's space"""
        out = []
        sk = self.sk; wh = sk.bones[self.wb].hash; b = sk.bones[self.wb]; lh = sk.find('bip01 l hand')
        for k in range(N):
            t = k / (N - 1)
            hq, hp = chain(sk, tr, self.head, t); aq, ap = chain(sk, tr, self.hand, t); _, lp_ = chain(sk, tr, lh, t)
            w = tr.get(wh)
            lq = sample(w['times'], w['rot'], t) if w and w['rot'] else b.quat
            lp = sample(w['times'], w['pos'], t) if w and w['pos'] else b.t
            arm = []
            for side, wq, wp in (('r', aq, ap), ('l', None, lp_)):
                cl = sk.find('bip01 %s clavicle' % side); cb = sk.bones[cl]; ct = tr.get(cb.hash)
                Pq, Pp = chain(sk, tr, cb.parent, t)
                cq = sample(ct['times'], ct['rot'], t) if ct and ct['rot'] else cb.quat
                cp = sample(ct['times'], ct['pos'], t) if ct and ct['pos'] else cb.t
                base = tuple(Pp[i] + qrot(Pq, cp)[i] for i in range(3)); W = qmul(Pq, cq)
                arm.append((Pq, cq, base, qmul(qinv(W), wq) if wq else None, qrot(qinv(W), tuple(wp[i] - base[i] for i in range(3)))))
            out.append((mat(qinv(hq)), hp, aq, ap, lq, lp, lp_, arm))
        return out
    def hands(self, f, arm=None):
        """right hand world (q, p) and left hand place of one sample, with the arms turned by arm in the chest's space"""
        H, hp, aq, ap, lq, lp, lw, A = f
        if not arm: return aq, ap, lw
        (Pq, cq, base, rq, rp), (Pq2, cq2, base2, _, rp2) = A
        W = qmul(qmul(Pq, arm), cq); W2 = qmul(qmul(Pq2, arm), cq2)
        return qmul(W, rq), tuple(base[i] + qrot(W, rp)[i] for i in range(3)), tuple(base2[i] + qrot(W2, rp2)[i] for i in range(3))
    def off(self, fr, turn=None, pivot=None, arm=None):
        """largest distance of the left hand from the weapon's line over the samples"""
        worst = 0.0
        for f in fr:
            aq, ap, lw = self.hands(f, arm); lq, lp = f[4], f[5]
            if turn:
                pv = pivot or lp; r = qrot(turn, tuple(lp[i] - pv[i] for i in range(3)))
                lq, lp = qmul(turn, lq), (pv[0] + r[0], pv[1] + r[1], pv[2] + r[2])
            o = qrot(aq, lp); o = [ap[i] + o[i] for i in range(3)]; ax = qrot(qmul(aq, lq), (1.0, 0.0, 0.0))
            v = [lw[i] - o[i] for i in range(3)]; t = sum(v[i] * ax[i] for i in range(3))
            worst = max(worst, math.dist(v, [t * ax[i] for i in range(3)]))
        return worst
    def clear(self, fr, pts, turn=None, pivot=None, cells=None, arm=None):
        """per sample: number of weapon points inside the (grown) head. turn = extra rotation of the weapon in
        the hand's space about pivot (a place in the hand's space; None = the grip); arm = turn of both clavicles"""
        out = []
        cells = self.grown if cells is None else cells
        for f in fr:
            H, hp, lq, lp = f[0], f[1], f[4], f[5]; aq, ap, _ = self.hands(f, arm)
            if turn:
                pv = pivot or lp; r = qrot(turn, tuple(lp[i] - pv[i] for i in range(3)))
                lq, lp = qmul(turn, lq), (pv[0] + r[0], pv[1] + r[1], pv[2] + r[2])
            q = qmul(aq, lq); o = qrot(aq, lp); o = (ap[0] + o[0] - hp[0], ap[1] + o[1] - hp[1], ap[2] + o[2] - hp[2])
            M = mat(qnorm(q))
            A = [[sum(H[i][k] * M[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
            oo = [H[i][0] * o[0] + H[i][1] * o[1] + H[i][2] * o[2] for i in range(3)]
            n = 0
            for x, y, z in pts:
                c = (int(math.floor((oo[0] + A[0][0] * x + A[0][1] * y + A[0][2] * z) / VOX)), int(math.floor((oo[1] + A[1][0] * x + A[1][1] * y + A[1][2] * z) / VOX)), int(math.floor((oo[2] + A[2][0] * x + A[2][1] * y + A[2][2] * z) / VOX)))
                n += c in cells
            out.append(n)
        return out
    def pivot(self, fr):
        """middle between the grip and the left hand (hand space) when the left hand is on the weapon, else None"""
        if self.off(fr) > 0.15: return None
        mid = [0.0, 0.0, 0.0]
        for f in fr:
            lh = qrot(qinv(f[2]), tuple(f[6][i] - f[3][i] for i in range(3)))
            for i in range(3): mid[i] += (f[5][i] + lh[i]) / 2 / len(fr)
        return tuple(mid)
def sets_of(folder, sets):
    for s in sets:
        p = '%s/animations/%s/_bin/pc64/%s.s2.anim' % (folder, s, s)
        if os.path.exists(p): yield s, p
def measure(folder, weapon, sets, top):
    f = Figure(folder); rows = []
    for s, p in sets_of(folder, sets):
        a = Anim(p); pts = weapon_points(weapon or SETW[s])
        for c in a.order:
            fr = f.frames(a.tracks(c)); cl = f.clear(fr, pts, cells=f.solid); cg = f.clear(fr, pts, cells=f.front)
            rows.append((sum(1 for x in cg if x) / N, sum(1 for x in cl if x) / N, max(cg), s, c))
    bad = sorted((r for r in rows if r[0] > 0), reverse=True)
    print('%s: head %d cells of 3 cm; %d clips, weapon at the head (nearer than %.0f cm) in %d, for half of the clip or more in %d' % (os.path.basename(folder), len(f.solid), len(rows), 100 * NEAR, len(bad), sum(1 for r in bad if r[0] >= 0.5)))
    for r in bad[:top]:
        print('   %-8s %-40s at the head for %3.0f %% of the clip (inside the head %3.0f %%), up to %d of %d weapon points' % (r[3], r[4], 100 * r[0], 100 * r[1], r[2], len(pts)))
    return rows
HELD = re.compile(r'^(idle_combat$|skill_tankmode_idle$|strafe_.*combat)')   # weapon in the hand: combat stances only (relaxed = on the back, see back.py)
AXES = [qnorm((x, y, z, 0.0))[:3] for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if (x, y, z) != (0, 0, 0)]
def fix(folder, out, weapons, share):
    f = Figure(folder); log = []
    os.makedirs(out, exist_ok=True)
    for root, _, fs in os.walk(folder, followlinks=True):
        for n in fs:
            src = os.path.join(root, n); dst = os.path.join(out, os.path.relpath(src, folder))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            if os.path.exists(dst): os.remove(dst)
            if n.endswith(('.anim', '.mdl', '.skl')): os.symlink(os.path.realpath(src), dst)
    wh = f.sk.bones[f.wb].hash
    for s, p in sets_of(folder, ['2hw', '1hw', '1hws', '2hs']):
        a = Anim(p); done = {}; arms = {}; n = 0
        P = [weapon_points(w) for w in [SETW[s]] + (weapons if s == '2hw' else [])]
        for c in a.order:
            tr = a.tracks(c); fr = f.frames(tr); w = tr.get(wh)
            ins = [max(x) for x in zip(*(f.clear(fr, pts, cells=f.front) for pts in P))]
            inside = sum(1 for x in ins if x) / N
            if inside == 0: continue
            if inside < share or not w or not w['rot'] or not HELD.match(c):
                log.append('%s\t%s\tleft alone (at the head for %.0f %%%s)' % (s, c, 100 * inside, ('' if HELD.match(c) else ', not a held pose') if w and w['rot'] else ', no weapon track'))
                continue
            if w['off'] in done:
                log.append('%s\t%s\tshares its weapon track with %s' % (s, c, done[w['off']])); continue
            pv = f.pivot(fr) if w['pos'] else None
            def rots(top):
                for ang in range(4, top + 1, 4):
                    sn = math.sin(math.radians(ang) / 2)
                    yield ang, [((ax[0] * sn, ax[1] * sn, ax[2] * sn, math.cos(math.radians(ang) / 2)), ax) for ax in AXES]
            best = None; o0 = f.off(fr)
            for ang, qs in rots(60):                 # 1. the weapon alone, in the hand
                cand = [(q, ax) for q, ax in qs if not any(any(f.clear(fr, pts, q, pv)) for pts in P)]
                if cand:
                    q, ax = min(cand, key=lambda qa: f.off(fr, qa[0], pv)); best = ('weapon', ang, q, ax, f.off(fr, q, pv)); break
            cl = [tr.get(f.sk.bones[f.sk.find('bip01 %s clavicle' % side)].hash) for side in 'rl']
            if not best and all(t and t['rot'] and t['off'] not in arms for t in cl):
                for ang, qs in rots(40):             # 2. both arms from the collar bones, in the chest's space
                    cand = [(q, ax) for q, ax in qs if not any(any(f.clear(fr, pts, arm=q)) for pts in P)]
                    if cand:
                        q, ax = min(cand, key=lambda qa: f.off(fr, arm=qa[0])); best = ('arms', ang, q, ax, f.off(fr, arm=q)); break
            if not best:
                log.append('%s\t%s\tNOT fixed: neither a turn of the weapon up to 60 deg nor of the arms up to 40 deg clears the head (at the head for %.0f %%)' % (s, c, 100 * inside)); continue
            what, ang, q, ax, o1 = best
            if what == 'weapon':
                if w['pos'] and pv:
                    a.put_pos(w, [tuple(pv[i] + qrot(q, tuple(v[k] - pv[k] for k in range(3)))[i] for i in range(3)) for v in w['pos']])
                a.put_rot(w, [qmul(q, v) for v in w['rot']]); done[w['off']] = c
                log.append('%s\t%s\tweapon turned %d deg about (%.2f %.2f %.2f) of the hand, pivot %s: at the head for %.0f %% -> clear of the margin; left hand off the weapon line %.0f -> %.0f cm'
                           % (s, c, ang, *ax, 'between the hands' if pv else 'the grip', 100 * inside, 100 * o0, 100 * o1))
            else:
                for t in cl: a.put_rot(t, [qmul(q, v) for v in t['rot']]); arms[t['off']] = c
                log.append('%s\t%s\tboth arms turned %d deg about (%.2f %.2f %.2f) of the chest at the collar bones (the weapon alone could not clear: the hand itself is at the head): at the head for %.0f %% -> clear of the margin; left hand off the weapon line %.0f -> %.0f cm'
                           % (s, c, ang, *ax, 100 * inside, 100 * o0, 100 * o1))
            n += 1
        if n:
            dst = os.path.join(out, os.path.relpath(p, folder)); os.remove(dst); a.save(dst)
            assert os.path.getsize(dst) == os.path.getsize(p)
    open(out + '/axe.tsv', 'w').write('\n'.join(log) + '\n')
    print('%s: %d clips changed (%d by the arms), %d left alone, %d not fixed' % (os.path.basename(out), sum('turned' in l for l in log), sum('both arms' in l for l in log), sum('left alone' in l for l in log), sum('NOT' in l for l in log)))
if __name__ == '__main__':
    a = sys.argv[1:]; opt = {'--weapon': '', '--sets': '2hw,1hw,1hws,2hs,generic', '--top': '12', '--share': '0.5', '--near': '0.12'}
    for k in opt:
        if k in a: i = a.index(k); opt[k] = a[i + 1]; del a[i:i + 2]
    NEAR = float(opt['--near'])
    if a[0] == 'measure': measure(a[1], opt['--weapon'], opt['--sets'].split(','), int(opt['--top']))
    elif a[0] == 'fix': fix(a[1], a[2], [w for w in opt['--weapon'].split(',') if w], float(opt['--share']))
    else: raise SystemExit(__doc__)
