#!/usr/bin/env python3
"""hand.py predict FOLDER SLOT                     how far the game shows each prop from its bone (see below)
hand.py fix FOLDER OUT SLOT [--mode bind|inv|tracks]

Game test 2026-12-30: on fitted figures the weapon is not in the hand; the error grows with the difference to the
slot's hero. It fits   prop = W(bone) * Bind_fit(bone)^-1 * Bind_hero(bone)   (W = animated world transform):
the game draws a prop through the bone's skinning matrix, with the bone's bind place of the ORIGINAL hero skeleton.
Ork relaxed two-hander: predicted 75 cm off, at z 1.89 (head 1.95) = "level through the face"; Goblin s080 5 cm = fine.

fix, mode bind (default): the attach bones (weapons, shield, back, hip; shoulder pads if no vertex hangs on them)
  get the hero's bind pose in skeleton.s2.skl (rotation, place relative to the fitted parent, inverse bind matrix).
  Then Bind_fit = Bind_hero for them and the prop sits on the bone. Animations and model are not touched.
mode inv:    only the inverse bind matrix of those bones is changed (probe: does the game read the matrix?)
mode tracks: skeleton untouched, every track of those bones is multiplied by (Bind_fit^-1 * Bind_hero)^-1
             (probe: works whatever file the game takes the fitted bind from; clips without a track stay wrong)"""
import sys, os, struct, shutil, glob, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from anim5 import *
from upright import chain
sys.path.insert(1, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'hero-editor'))
import sklscale, export3d
HERO = {'warrior': 'dwarf', 'ranger': 'male_skeleton', 'mage': 'female_skeleton'}
NAMES = ['bone_r_weapon', 'bone_l_weapon', 'bone_shield', 'bone_backattach1', 'bone_backattach2', 'bone_backattach3', 'bone_backattach4',
         'bone_r_shoulder_pad', 'bone_l_shoulder_pad', 'bone_l_shoulder_pad_01', 'bone_l_shoulder_pad_02', 'bone_r_shoulder_pad_01', 'bone_r_shoulder_pad_02']
import zlib
HASHES = [zlib.crc32(n.encode()) for n in NAMES] + [0x2c5b339f, 0xd0dbdc52, 0xd2b2511b]
import zlib
def hero(slot): return skl(R + 'skl/players/%s/skeleton/skeleton.s2.skl' % HERO[slot])
def used_bones(folder):
    mdl = export3d.Model(open(glob.glob(folder + '/*.s2.mdl')[0], 'rb').read()); d = mdl.d; out = set()
    for s in mdl.visible_slots():
        mesh = mdl.meshes[s]
        if not mesh: continue
        vb = mdl.vbs[mesh['vb']]; bones, n_inf, skin = mesh['bones'], vb['influences'], vb['skin']
        if not n_inf or skin is None: out.update(bones[:1]); continue
        for v in range(vb['count']):
            o = vb['start'] + v * vb['stride']
            for k in range(n_inf):
                if d[o + skin + 4 + k] and d[o + skin + k] < len(bones): out.add(bones[d[o + skin + k]])
    return out
def pairs(folder, slot):
    """(index in the fitted skeleton, K = Bind_fit^-1 * Bind_hero as (quat, place), hero bind) for every attach bone"""
    sk = skl(folder + '/skeleton.s2.skl'); H = hero(slot); used = used_bones(folder); out = []; skipped = []
    for h in HASHES:
        if h not in sk.by_hash or h not in H.by_hash: continue
        i = sk.by_hash[h]
        if i in used: skipped.append(sk.name(i)); continue
        fq, fp = chain(sk, {}, i, 0); dq, dp = chain(H, {}, H.by_hash[h], 0)
        out.append((i, (qnorm(qmul(qinv(fq), dq)), qrot(qinv(fq), tuple(dp[k] - fp[k] for k in range(3)))), (dq, dp)))
    return sk, out, skipped
def predict(folder, slot, clips=None):
    sk, P, skipped = pairs(folder, slot); lines = []
    for i, (Kq, Kp), _ in P: lines.append('%-24s prop shown %3.0f cm from the bone, turned %3.0f deg' % (sk.name(i), 100 * math.sqrt(sum(x * x for x in Kp)), qang(Kq, (0, 0, 0, 1))))
    if skipped: lines.append('not handled (vertices hang on them): ' + ', '.join(skipped))
    return lines
def fix(folder, out, slot, mode):
    if os.path.isdir(out): shutil.rmtree(out)
    os.makedirs(out)
    for f in glob.glob(folder + '/*.s2.*'):          # the model is never changed: link (install with cp -rL)
        if f.endswith('.s2.mdl'): os.symlink(os.path.realpath(f), out + '/' + os.path.basename(f))
        else: shutil.copy(os.path.realpath(f), out + '/' + os.path.basename(f))
    sk, P, skipped = pairs(folder, slot); log = ['source %s, slot %s, mode %s' % (folder, slot, mode)] + predict(folder, slot)
    if mode in ('tracks', 'show'):
        shutil.copytree(os.path.realpath(folder + '/animations'), out + '/animations', symlinks=False); n = part = files = 0
        inv = {sk.bones[i].hash: (qinv(Kq), tuple(-x for x in qrot(qinv(Kq), Kp))) for i, (Kq, Kp), _ in P}
        if mode == 'show': inv = {sk.bones[i].hash: (Kq, Kp) for i, (Kq, Kp), _ in P}      # picture aid: the bone goes where the game draws the prop
        for path in sorted(glob.glob(out + '/animations/*/_bin/pc64/*.s2.anim') + glob.glob(out + '/animations/*/*/_bin/pc64/*.s2.anim')):
            a = Anim(path); done = set(); size = os.path.getsize(path); ch = 0
            for c in a.order:
                tr = a.tracks(c)
                for h, (iq, ip) in inv.items():
                    w = tr.get(h)
                    if not w or not w['rot'] or not w['pos'] or w['off'] in done: continue
                    done.add(w['off'])
                    if len(w['pos']) not in (1, len(w['rot'])) : part += 1; continue
                    if len(w['pos']) == 1 and len(w['rot']) > 1 and max(qang(w['rot'][0], r) for r in w['rot']) > 1.0: part += 1; continue
                    rot = [qnorm(qmul(r, iq)) for r in w['rot']]
                    pos = [tuple(v[k] + qrot(w['rot'][min(j, len(w['rot']) - 1)], ip)[k] for k in range(3)) for j, v in enumerate(w['pos'])]
                    a.put_pos(w, pos); a.put_rot(w, rot); n += 1; ch = 1
            if ch: a.save(path); assert os.path.getsize(path) == size; files += 1
        log.append('tracks rewritten: %d in %d files; %d tracks left as they are (turning weapon with one place key)' % (n, files, part))
    else:
        os.symlink(os.path.realpath(folder + '/animations'), out + '/animations')
        path = out + '/skeleton.s2.skl'; data = bytearray(open(path, 'rb').read())
        for i, K, (dq, dp) in P:
            r = 128 + sklscale.BONES_AT + i * sklscale.BONE_SIZE; M = mat(qinv(dq)); t = [-(M[k][0] * dp[0] + M[k][1] * dp[1] + M[k][2] * dp[2]) for k in range(3)]
            for k in range(3): struct.pack_into('<4f', data, r + 16 * k, M[k][0], M[k][1], M[k][2], t[k])
            if mode == 'bind':
                Cq, Cp = chain(sk, {}, sk.bones[i].parent, 0); lq = qnorm(qmul(qinv(Cq), dq)); lp = qrot(qinv(Cq), tuple(dp[k] - Cp[k] for k in range(3)))
                struct.pack_into('<4f', data, r + 60, *lq); struct.pack_into('<3f', data, r + 76, *lp)
        open(path, 'wb').write(bytes(data)); log.append('skeleton.s2.skl: %d bones set to the hero bind (%s)' % (len(P), 'rotation, place, inverse matrix' if mode == 'bind' else 'inverse matrix only'))
        log += ['after: ' + l for l in predict(out, slot)] if mode == 'bind' else []
    open(out + '/hand.tsv', 'w').write('\n'.join(log) + '\n'); print(os.path.basename(out) + '\n   ' + '\n   '.join(log))
if __name__ == '__main__':
    a = sys.argv[1:]; mode = 'bind'
    if '--mode' in a: i = a.index('--mode'); mode = a[i + 1]; del a[i:i + 2]
    if a[0] == 'predict': print('\n'.join(predict(a[1], a[2])))
    else: fix(a[1], a[2], a[3], mode)
