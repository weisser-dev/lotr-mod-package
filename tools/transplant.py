#!/usr/bin/env python3
"""transplant.py OLD.skl NEW.skl HUMAN.skl DWARF_ANIMS HUMAN_ANIMS OUT [--report FILE] [--only SET] [--upright MODE]

Warrior clips that stand like the ranger, in place (same files, same lengths, same clip names, same key
times, same events): OLD.skl = dwarf hero skeleton, NEW.skl = its sklscale.py copy that the game will load,
HUMAN.skl = male hero skeleton, DWARF_ANIMS / HUMAN_ANIMS = the two original animation folders.

1. every file goes through animscale.py (OLD -> NEW), as for the fitted figures before;
2. a dwarf clip that has a human clip of the same name (same set file first, then the sets in SOURCES)
   gets the human motion: for every dwarf track of a body bone the human rotation is sampled at the dwarf
   track's own key times (time as a share of the clip, the clip keeps the dwarf's length), positions are
   carried over relative to the bind offset (limbs), the hips by leg length so the feet stay on the ground.
   Weapon bones get the human rotation times the constant turn between the two rigs (their weapon bones
   are half a turn apart); face, beard, skirt, shield and pad bones keep the dwarf track.
3. the bow set (crossbow), the cinematics and the clips only the dwarf has keep the dwarf motion.
   --upright rest: these (except cinematics) are straightened by upright.py instead.
   --upright all: no human motion at all, every clip except the cinematics is straightened.
   --slot mage: OLD.skl / DWARF_ANIMS are the female hero skeleton and the elf_female folder (other set names).
   --src "2hw=1hw,generic;dw=dw": where a set looks for human clips. --no-human CLIP,CLIP: these keep their own motion.
   --weapon keep: weapon bones keep their own track. --weapon arms: arms, hands and weapon bones keep their own
   track, only root, hips, spine, head and legs get the human motion.
   --thigh 0.5: upright.py turns the thighs only half way to the male idle (mage: a full turn throws a lifted leg sideways).
   --axe-shift 0.4: in the 2hw set the weapon slides 0.4 m towards its head in the right hand. The human
   two-handed sword clips hold the weapon at its end, the dwarf axe has its grip point below the head.
"""
import math, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from anim5 import *
import zlib
def crc(s): return zlib.crc32(s.lower().encode())
MAGE = {'2hw': ['2hs', '1hw', 'generic'], 'dw': ['dw', 'generic', '1hw'], 'bow': ['bow'], 'generic': ['generic'], 'getup': ['getup'],
        'getup_dying': ['getup_dying'], 'character_select': ['character_select']}
# per hero slot: where a set looks for human clips, the set pair that gives the weapon bone turn, the idle pairs for upright.py
PROFILE = {'warrior': (None, ('1hw', '1hw'), [('1hw', '1hw'), ('2hs', '2hs'), ('1hws', '1hws')]),
           'mage': (MAGE, ('dw', 'dw'), [('2hw', '2hs'), ('dw', 'dw')])}
SOURCES = {'1hw': ['1hw', 'generic', '2hs'], '1hws': ['1hws', '1hw', 'generic', '2hs'], '2hs': ['2hs', '1hw', 'generic'],
           '2hw': ['2hs', '1hw', 'generic'], 'generic': ['generic'], 'getup': ['getup'], 'getup_dying': ['getup_dying'],
           'character_select': ['character_select']}
BODY = {crc('bip01' + p) for p in ['', ' pelvis', ' spine', ' spine1', ' spine2', ' neck', ' head']
        + [' %s %s' % (s, l) for s in 'lr' for l in ['clavicle', 'upperarm', 'forearm', 'hand', 'thigh', 'calf', 'foot', 'toe0', 'foretwist']
           + ['finger%d%s' % (f, j) for f in range(5) for j in ('', '1', '2')]]}
WEAPON = {crc('bone_r_weapon'), crc('bone_l_weapon')}
TWIST = {crc('bone_r_upperarm_twist'), crc('bone_l_upperarm_twist')}
SPINE3 = crc('bip01 spine3')
ARMS = {crc('bip01 %s %s' % (s, l)) for s in 'lr' for l in ['clavicle', 'upperarm', 'forearm', 'hand', 'foretwist'] + ['finger%d%s' % (f, j) for f in range(5) for j in ('', '1', '2')]}
LEG = [crc('bip01 %s %s' % (s, l)) for s in 'lr' for l in ('thigh', 'calf', 'foot')]

def setname(rel): return rel.split(os.sep)[0]
def setfile(root, s): return os.path.join(root, s, '_bin', 'pc64', s + '.s2.anim')

class Rig:
    """numbers of one skeleton that the hip rule needs"""
    def __init__(self, sk):
        self.sk = sk
        f, c, t = (sk.find('bip01 l ' + n) for n in ('foot', 'calf', 'thigh'))
        self.hip = sklscale.carrier(sk)
        root = sk.bones[self.hip].parent
        self.root = sk.bones[root].hash
        self.leg = math.sqrt(sum(x * x for x in sk.bones[c].t)) + math.sqrt(sum(x * x for x in sk.bones[f].t))
        self.ankle = sk.bones[f].pos[2] - sk.bones[root].pos[2]
        self.joint = sk.bones[t].pos[2] - sk.bones[self.hip].pos[2]      # thigh joint above Bip01, bind pose

def turns(dw, hu, ref=('1hw', '1hw')):
    """constant turn between the rigs for the weapon and twist bones: median of human^-1 * dwarf over the
    clips both 1hw sets share (measured: 0 to 0.7 degrees median spread for the weapon bones)"""
    ad, ah = Anim(setfile(dw, ref[0])), Anim(setfile(hu, ref[1]))
    out = {}
    for h in WEAPON | TWIST:
        rel = []
        for c in ad.order:
            if c in ah.clips:
                x, y = ad.tracks(c).get(h), ah.tracks(c).get(h)
                if x and y and x['rot'] and y['rot']:
                    q = qmul(qinv(y['rot'][0]), x['rot'][0])
                    rel.append(q if q[3] >= 0 else tuple(-v for v in q))
        out[h] = qnorm(tuple(sorted(q[k] for q in rel)[len(rel) // 2] for k in range(4)))
    return out

def keep_sign(qs):
    out = []
    for q in qs:
        if out and sum(a * b for a, b in zip(out[-1], q)) < 0:
            q = tuple(-x for x in q)
        out.append(q)
    return out

def choose(s, n):
    """n key times for the human track s: its own times when they fit (spare keys split the longest
    gaps), else its keys thinned one by one, always dropping the key that linear blending of its
    neighbours replaces best (degrees; 1 cm counts as 2 degrees)."""
    T = list(s['times'])
    if len(T) <= n:
        while len(T) < n:
            k = max(range(len(T) - 1), key=lambda i: T[i + 1] - T[i])
            T.insert(k + 1, (T[k] + T[k + 1]) / 2)
        return T, 0.0
    idx = list(range(len(T)))
    rot, pos = s['rot'] if s['rot'] and len(s['rot']) > 1 else None, s['pos'] if s['pos'] and len(s['pos']) > 1 else None
    def cost(j):                             # error at every dropped key between the neighbours of idx[j]
        a, b = idx[j - 1], idx[j + 1]
        worst = 0.0
        for k in range(a + 1, b):
            f = (T[k] - T[a]) / ((T[b] - T[a]) or 1.0)
            e = 0.0
            if rot: e = qang(sample([0.0, 1.0], [rot[a], rot[b]], f), rot[k])
            if pos: e = max(e, 200 * math.dist(sample([0.0, 1.0], [pos[a], pos[b]], f), pos[k]))
            worst = max(worst, e)
        return worst
    lost = 0.0
    costs = [None] + [cost(j) for j in range(1, len(idx) - 1)] + [None]
    while len(idx) > n:
        j = min(range(1, len(idx) - 1), key=lambda i: costs[i])
        lost = max(lost, costs[j])
        del idx[j]; del costs[j]
        for i in (j - 1, j):
            if 0 < i < len(idx) - 1: costs[i] = cost(i)
    return [T[i] for i in idx], lost

def transplant(an, clip, htr, new, hum, rn, rh, F, written, st, shift=0.0, weapon='human'):
    dtr = an.tracks(clip)
    k_leg = rn.leg / rh.leg
    for h, t in dtr.items():
        if h == SPINE3 and t['rot'] and t['off'] not in written and weapon != 'arms':
            # the female rig has one more spine bone: it carries on straight, so the neck sits as on the male
            written[t['off']] = (clip, h)
            an.put_rot(t, [(0.0, 0.0, 0.0, 1.0)] * len(t['rot']))
        if h not in hum.by_hash:
            continue
        if weapon == 'keep' and h in WEAPON:
            continue
        if weapon == 'arms' and (h in WEAPON or h in ARMS or h in TWIST):
            continue
        kind = 'root' if h == rn.root else 'body' if h in BODY else 'weapon' if h in WEAPON else 'twist' if h in TWIST else None
        if kind is None:
            continue
        if t['off'] in written:
            if written[t['off']] != (clip, h):
                st['shared'] += 1
            continue
        written[t['off']] = (clip, h)
        hb, nb = hum.bones[hum.by_hash[h]], new.bones[new.by_hash[h]]
        s = htr.get(h) or dict(times=[0.0], rot=None, pos=None)
        n = len(t['times'])
        times = t['times']
        if n > 1 and len(s['times']) > 1 and not t['kind'] & 0x02:
            times, lost = choose(s, n)
            st['lost'].append((lost, clip, h))
            raw = [min(65535, max(0, int(round(x * 65535)))) for x in times[1:]]
            raw[-1] = 65535
            struct.pack_into('<%dH' % (n - 1), an.m, t['off'] + 4, *raw)
            times = [0.0] + [x / 65535.0 for x in raw]
        vrot = [qmul(hb.quat, F[h])] if kind == 'weapon' else None
        for ch in ('rot', 'pos'):
            if not t[ch]:
                continue
            src = s[ch] or [hb.quat if ch == 'rot' else hb.t]
            if len(t[ch]) == 1:
                # one value in the dwarf track: the human key nearest to all others
                v = [min(src, key=lambda c: sum(qang(c, x) if ch == 'rot' else math.dist(c, x) for x in src))] if len(src) > 1 else [src[0]]
                if len(src) > 1:
                    st['flat'].append((clip, h, max(qang(v[0], x) if ch == 'rot' else 200 * math.dist(v[0], x) for x in src)))
            else:
                v = [sample(s['times'], src, x) for x in times]
            if ch == 'rot':
                if kind in ('weapon', 'twist'):
                    v = [qmul(x, F[h]) for x in v]
                vrot = v
                an.put_rot(t, keep_sign(v)); st['rot'] += 1
            else:
                if kind == 'root':
                    q = v
                elif h == new.bones[rn.hip].hash:
                    q = [(k_leg * x[0], k_leg * x[1], rn.ankle + k_leg * (x[2] + rh.joint - rh.ankle) - rn.joint) for x in v]
                else:
                    lh, ln = math.sqrt(sum(x * x for x in hb.t)), math.sqrt(sum(x * x for x in nb.t))
                    k = ln / lh if lh > 0.01 else 1.0
                    q = [tuple(nb.t[a] + k * (x[a] - hb.t[a]) for a in range(3)) for x in v]
                    if shift and h == crc('bone_r_weapon'):
                        # the hand moves down the shaft: the weapon slides towards its head (-x of the dwarf's weapon bone)
                        for j in range(len(q)):
                            d = qrot(vrot[j] if len(vrot) == len(q) else vrot[0], (-shift, 0.0, 0.0))
                            q[j] = (q[j][0] + d[0], q[j][1] + d[1], q[j][2] + d[2])
                an.put_pos(t, q); st['pos'] += 1

def main(argv):
    opt = {'--report': None, '--only': None, '--upright': None, '--axe-shift': '0', '--slot': 'warrior', '--weapon': 'human', '--src': '', '--no-human': '', '--thigh': '1'}
    a = list(argv)
    for k in opt:
        if k in a:
            i = a.index(k); opt[k] = a[i + 1]; del a[i:i + 2]
    if len(a) != 6:
        raise SystemExit(__doc__)
    old, new, hum = skl(a[0]), skl(a[1]), skl(a[2])
    dw, hu, out = a[3], a[4], a[5]
    rn, rh, ro = Rig(new), Rig(hum), Rig(old)
    sources, fref, refs = PROFILE[opt['--slot']]
    sources = dict(sources or SOURCES)
    for x in opt['--src'].split(';'):
        if x: sources[x.split('=')[0]] = [y for y in x.split('=')[1].split(',') if y]
    skip = set(opt['--no-human'].split(',')) - {''}
    F = turns(dw, hu, fref)
    print('weapon and twist bone turn between the rigs: ' + ', '.join('%s %.0f deg' % (old.name(old.by_hash[h]), qang(q, (0, 0, 0, 1))) for h, q in F.items() if h in old.by_hash))
    cache = {}
    def human(s):
        if s not in cache:
            p = setfile(hu, s)
            cache[s] = Anim(p) if os.path.exists(p) else None
        return cache[s]
    rep = []
    tot = {'files': 0, 'clips': 0, 'human': 0, 'kept': 0, 'upright': 0}
    up = None
    if opt['--upright']:
        import upright
        up = upright.Upright(old, new, hum, dw, hu, opt['--upright'], refs, float(opt['--thigh']))
    for rel, path in sorted(files(dw).items()):
        s = setname(rel)
        if opt['--only'] and s != opt['--only']:
            continue
        ast = {'clips': 0, 'positions': 0, 'changed': 0, 'far': []}
        an = Anim(animscale.convert(open(path, 'rb').read(), old, new, ast))
        orig = Anim(path) if up else None
        written, st = {}, {'shared': 0, 'flat': [], 'lost': [], 'rot': 0, 'pos': 0}
        n = [0, 0, 0]
        for clip in an.order:
            src = None
            for cand in sources.get(s, []) if opt['--upright'] != 'all' and clip not in skip else []:
                ah = human(cand)
                if ah and clip in ah.clips:
                    src = (cand, ah); break
            if src:
                transplant(an, clip, src[1].tracks(clip), new, hum, rn, rh, F, written, st, float(opt['--axe-shift']) if s == '2hw' else 0.0, opt['--weapon'])
                n[0] += 1
                rep.append('%s\t%s\thuman %s\t%.2f\t%.2f' % (s, clip, src[0], an.clips[clip][0], src[1].clips[clip][0]))
            elif up and s != 'cinematics':
                up.apply(an, orig, s, clip, written, st)
                n[2] += 1
                rep.append('%s\t%s\tdwarf upright\t%.2f\t' % (s, clip, an.clips[clip][0]))
            else:
                n[1] += 1
                if s != 'cinematics':
                    rep.append('%s\t%s\tdwarf kept\t%.2f\t' % (s, clip, an.clips[clip][0]))
        an.save(os.path.join(out, rel))
        tot['files'] += 1; tot['clips'] += sum(n); tot['human'] += n[0]; tot['kept'] += n[1]; tot['upright'] += n[2]
        if s != 'cinematics':
            flat = [f for f in st['flat'] if f[2] > 10]
            print('%-18s clips %3d: human motion %3d, dwarf upright %3d, dwarf kept %3d; tracks rot %d pos %d; shared data skipped %d; '
                  'one-value dwarf tracks where the human bone turns > 10 deg: %d' % (s, sum(n), n[0], n[2], n[1], st['rot'], st['pos'], st['shared'], len(flat)))
            body = [f for f in flat if f[1] in BODY and 'finger' not in old.name(old.by_hash[f[1]]).lower()]
            lost = sorted(st['lost'], reverse=True)
            print('      of these main body bones (no fingers): %d; weapon bones: %d. Keys thinned in %d of %d keyed tracks, loss median %.1f p99 %.1f max %.1f deg'
                  % (len(body), sum(1 for f in flat if f[1] in WEAPON), sum(1 for l in lost if l[0] > 0), len(lost),
                     lost[len(lost) // 2][0] if lost else 0, lost[len(lost) // 100][0] if lost else 0, lost[0][0] if lost else 0))
            for c, h, x in sorted(body, key=lambda f: -f[2])[:4]:
                print('      %s %s %.0f deg' % (c, old.name(old.by_hash[h]), x))
    print(tot)
    if opt['--report']:
        open(opt['--report'], 'w').write('set\tclip\tsource\tseconds dwarf\tseconds human\n' + '\n'.join(rep) + '\n')

if __name__ == '__main__':
    main(sys.argv[1:])
