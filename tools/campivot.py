#!/usr/bin/env python3
"""campivot.py SKELETON.s2.skl OUT.s2.skl SLOT [-k 0.45 | -z HEIGHT]      SLOT = warrior | ranger | mage
campivot.py --all RACES_OUT [-k 0.45 | -z HEIGHT]                      patched copies for every figure of WITN_WORK/work5/out/*-hand, table on stdout

The aim and walk camera hangs on the hard point "camera" of the slot's skeleton MODEL (bone_camera_pivot), and the game places hard points
like props (hand.py): W(bone) * Bind_fit(bone)^-1 * Bind_hero(bone). On a taller figure the camera so stays at the height of the
original hero. Fix: this one bone gets the hero's INVERSE BIND MATRIX in the figure's skeleton.s2.skl (48 bytes). Its local place stays
the fitted one, so clips without a track for it (68 upper body clips) keep the height, too.
-k: share of the way from the hero's height to the figure's own (1 = the bone itself; game test Azog: 1 aims well but cuts the legs when
walking, 0 shows the waist when aiming); -z: explicit height in metres. Default k 0.45.
-x: extra sideways place of the shown pivot in metres, always (walking, too); minus = the figure's right = figure further left in the picture.
campivot.py --aim FIGURE_FOLDER SKELETON_IN OUT_PLAYER_DIR SHIFT_X       the same shift ONLY while aiming: the pivot's position track in the ranged_*
clips of animations/bow is moved (in place, same file size); if ranged_idle has no such track (dwarf rig) the bone's local place in the skeleton,
which stands in for a missing track, is moved, too. Inverse bind matrix (height, walking) stays as in SKELETON_IN."""
import os, struct, sys, zlib, hashlib
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
from hand import hero, skl, sklscale, chain, used_bones
from anim5 import R
H = zlib.crc32(b'bone_camera_pivot'); W = R + 'work5/out/'
FIGURES = 'Azog Bolg Gundabad-Krieger Ork Reiter-Hauptmann Agandaur Uruk Uruk-Bogenschuetze Mordor-Ork Ork-Schamane Arwen Hexenmeister Bilbo Frodo Hobbit Goblin Elrond Legolas'.split()
at = lambda i: 128 + sklscale.BONES_AT + i * sklscale.BONE_SIZE
def patch(src, dst, slot, k=0.45, z=None, x=0.0):
    sk, he = skl(src), hero(slot); i, j = sk.by_hash[H], he.by_hash[H]; d = bytearray(open(src, 'rb').read())
    h = bytes(he.data[at(j):at(j) + 48]) if hasattr(he, 'data') else None
    q, p = chain(sk, {}, i, 0); hq, hp = chain(he, {}, j, 0)
    if z is not None: k = (z - hp[2]) / (p[2] - hp[2]) if abs(p[2] - hp[2]) > 0.02 else 0
    b = [p[a] - k * (p[a] - hp[a]) for a in range(3)]          # the game shows W * M * hero bind: hero place + (bone place - b)
    b[0] -= x
    M = [struct.unpack_from('<4f', h, 16 * r) for r in range(3)]
    h = b''.join(struct.pack('<4f', *M[r][:3], -sum(M[r][a] * b[a] for a in range(3))) for r in range(3))
    old = bytes(d[at(i):at(i) + 48]); d[at(i):at(i) + 48] = h
    turn = max(abs(a - b) for k in range(3) for a, b in zip(struct.unpack_from('<3f', old, 16 * k), struct.unpack_from('<3f', h, 16 * k)))
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True); open(dst, 'wb').write(d)
    # check with the written matrix: bone at its fitted place, hard point at the hero's
    N = [struct.unpack_from('<4f', d, at(i) + 16 * r) for r in range(3)]; loc = [sum(N[r][a] * hp[a] for a in range(3)) + N[r][3] for r in range(3)]
    shown = tuple(p[a] + sum(N[r][a] * loc[r] for r in range(3)) for a in range(3))
    return shown, hp, turn, sum(a != b for a, b in zip(d, open(src, 'rb').read()))
def aim2(anim_in, anim_out, x, skip=('ranged_fire_instant',), swap=None, z=0.0):
    """aim only, clips only: every ranged_* clip that has the pivot track (plus bow_equip) gets x (and z = height, only while aiming) added. swap={clip: bone name}: a clip WITHOUT the track
    gets one in the place of that bone's constant track (same table size; needs a donor track in ranged_strafe_back). The game keeps the last value of
    an untracked bone (test 2026-12-30: rest place in the skeleton is not used), so ranged_idle and the strafes need a track of their own."""
    from hand import Anim
    a = Anim(anim_in); m = a.m; log = []; E = '<IIIIHH'
    for c, bone in (swap or {}).items():
        s, t, n, _ = a.clips[c]; rows = [bytes(m[t + 20 * i:t + 20 * i + 20]) for i in range(n)]; T = a.tracks(c); assert H not in T
        k = next(i for i, r in enumerate(rows) if struct.unpack(E, r)[2] == zlib.crc32(bone.encode())); old = struct.unpack(E, rows.pop(k))
        ds, dt, dn, _ = a.clips['ranged_strafe_back']; donor = next(e for e in (struct.unpack_from(E, m, dt + 20 * i) for i in range(dn)) if e[2] == H)
        assert donor[5] == 0x28 and donor[3] >> 16 == 0
        off = donor[0]
        if old[5] == 0x28: off = old[0]; m[off:off + 20] = bytes(m[donor[0]:donor[0] + 20])      # own data where the old track had 20 bytes, else shared
        rows.append(struct.pack(E, off, *donor[1:])); rows.sort(key=lambda r: struct.unpack(E, r)[3] & 0xffff); m[t:t + 20 * n] = b''.join(rows)
    done = set()
    for c in a.order:
        w = a.tracks(c).get(H) if (c.startswith('ranged_') or c == 'bow_equip') and c not in skip else None
        if w:
            if w['off'] not in done: a.put_pos(w, [(v[0] + x, v[1], v[2] + z) for v in w['pos']]); done.add(w['off'])
            log.append(c)
    a.save(anim_out); assert os.path.getsize(anim_out) == os.path.getsize(anim_in)
    return log, [c for c in a.order if c.startswith('ranged_') and c not in log]
def aim(folder, src, out, x):
    from hand import Anim
    a = Anim(folder + '/animations/bow/_bin/pc64/bow.s2.anim'); size = len(a.d); log = []; d = bytearray(open(src, 'rb').read()); i = skl(src).by_hash[H]
    for c in a.order:
        w = a.tracks(c).get(H) if c.startswith('ranged_') else None
        if w: a.put_pos(w, [(v[0] + x, v[1], v[2]) for v in w['pos']]); log.append(c)
    a.save(out + '/animations/bow/_bin/pc64/bow.s2.anim'); assert os.path.getsize(out + '/animations/bow/_bin/pc64/bow.s2.anim') == size
    if 'ranged_idle' not in log:
        o = at(i) + 76; v = struct.unpack_from('<3f', d, o); struct.pack_into('<f', d, o, v[0] + x); log.append('+ local place in the skeleton %s' % (v,))
    dst = out + '/skeleton/_bin/pc64/skeleton.s2.skl'; os.makedirs(os.path.dirname(dst), exist_ok=True); open(dst, 'wb').write(d); return log
if __name__ == '__main__':
    if sys.argv[1] == '--aim': print(aim(*sys.argv[2:5], float(sys.argv[5]))); sys.exit()
    opt = {}
    for f in ('-k', '-z', '-x'):
        if f in sys.argv: n = sys.argv.index(f); opt[f[1]] = float(sys.argv[n + 1]); del sys.argv[n:n + 2]
    if sys.argv[1] == '--all':
        for f in FIGURES:
            slot = next(s for s in ('warrior', 'ranger', 'mage') if os.path.isdir(W + f + '-' + s + '-hand')); src = W + f + '-' + slot + '-hand'
            rel = {'warrior': 'dwarf', 'ranger': 'male_skeleton', 'mage': 'female_skeleton'}[slot]
            dst = '%s/%s/%s/res/characters/players/%s/skeleton/_bin/pc64/skeleton.s2.skl' % (sys.argv[2], slot, f, rel)
            free = skl(src + '/skeleton.s2.skl').by_hash[H] not in used_bones(src)
            p, hp, turn, n = patch(src + '/skeleton.s2.skl', dst, slot, **opt)
            print('%-20s %-8s camera now %.2f -> %.2f (%+.2f m, sideways %+.2f %+.2f) turn diff %.3f, %d bytes, no vertices on bone: %s, %s' % (f, slot, hp[2], p[2], p[2] - hp[2], p[0] - hp[0], p[1] - hp[1], turn, n, free, hashlib.md5(open(dst, 'rb').read()).hexdigest()))
    else: print(patch(*sys.argv[1:4], **opt))
