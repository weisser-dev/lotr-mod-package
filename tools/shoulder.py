"""shoulder.py view FOLDER OUT            a copy of FOLDER for pictures (see below)
   shoulder.py fix FOLDER [--weapon EXTRA[,EXTRA]] [--gap 0.07]      changes FOLDER (an -axe folder) in place

Out of combat the game carries the two-handed weapon on bone_r_shoulder_pad of the dwarf rig (child of
Bip01 R Clavicle): its place in 2hw/idle_relaxed is the only bone place that fits the game screenshots of
2026-12-29 for Ork (beside the face at nose height), Azog (above the head), Reiter-Hauptmann (collar) and the
dwarf (on the shoulder beside the neck). Placement in the bone, calibrated on the screenshots (game_frame): in 2hw/idle_relaxed the weapon lies level,
head straight forward, flat side up; the grip is at the bone.
fix: puts the bone, in every clip of every set but the cinematics and in the skeleton's bind pose, where the
  weapon hangs across the back: grip 10 cm below the right shoulder, head up behind the right shoulder, shaft
  towards the left hip, blade flat on the back, --gap off the rearmost surface of the figure (bind pose mesh),
  leaning as the back leans. The place is fixed to the chest as it stands in 2hw/idle_relaxed.
  Vertices of the model that hang on bone_r_shoulder_pad (the pauldron of Ork, Azog, Gundabad) are handed to
  Bip01 R Clavicle in the model file, or the pauldron would travel to the back with the weapon.
view: export3d cannot draw the placement above, so the copy turns the bone (tracks of set 2hw, bind) so that
  `--weapon X@bone_r_shoulder_pad` draws the weapon where the game has it. Only for pictures."""
import sys, os, math, struct, glob, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from axe import *
import sklscale
PAD = 'bone_r_shoulder_pad'
SETS = ('2hw', '2hs', '1hw', '1hws', 'generic', 'bow', 'character_select', 'getup', 'getup_dying')

def mq(c0, c1, c2):
    """quaternion of the rotation with these columns"""
    m = [[c0[0], c1[0], c2[0]], [c0[1], c1[1], c2[1]], [c0[2], c1[2], c2[2]]]
    tr = m[0][0] + m[1][1] + m[2][2]
    if tr > 0:
        s = math.sqrt(tr + 1.0) * 2; q = ((m[2][1] - m[1][2]) / s, (m[0][2] - m[2][0]) / s, (m[1][0] - m[0][1]) / s, 0.25 * s)
    elif m[0][0] > m[1][1] and m[0][0] > m[2][2]:
        s = math.sqrt(1.0 + m[0][0] - m[1][1] - m[2][2]) * 2; q = (0.25 * s, (m[0][1] + m[1][0]) / s, (m[0][2] + m[2][0]) / s, (m[2][1] - m[1][2]) / s)
    elif m[1][1] > m[2][2]:
        s = math.sqrt(1.0 + m[1][1] - m[0][0] - m[2][2]) * 2; q = ((m[0][1] + m[1][0]) / s, 0.25 * s, (m[1][2] + m[2][1]) / s, (m[0][2] - m[2][0]) / s)
    else:
        s = math.sqrt(1.0 + m[2][2] - m[0][0] - m[1][1]) * 2; q = ((m[0][2] + m[2][0]) / s, (m[1][2] + m[2][1]) / s, 0.25 * s, (m[1][0] - m[0][1]) / s)
    return qnorm(q)
def mmul(A, B): return [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
def mT(A): return [[A[j][i] for j in range(3)] for i in range(3)]
def cols(M): return tuple(tuple(M[i][j] for i in range(3)) for j in range(3))
def game_frame():
    """G: columns = the weapon model's x y z axes in the pad bone's frame. Calibrated on the game screenshots: in
    2hw/idle_relaxed the weapon lies level, head straight forward, blade flat (its flat side up)."""
    sk = skl(R + 'skl/players/dwarf/skeleton/skeleton.s2.skl')
    tr = Anim(R + 'work3/anim/dwarf/2hw/_bin/pc64/2hw.s2.anim').tracks('idle_relaxed')
    q, _ = chain(sk, tr, sk.find(PAD), 0.3); qi = qinv(q)
    gz = qrot(qi, (0.0, -1.0, 0.0)); gy = qrot(qi, (0.0, 0.0, 1.0))
    gx = (gy[1] * gz[2] - gy[2] * gz[1], gy[2] * gz[0] - gy[0] * gz[2], gy[0] * gz[1] - gy[1] * gz[0])
    return [[gx[i], gy[i], gz[i]] for i in range(3)]
G = game_frame()
# export3d draws bone = (z, x, y) of the model (E); bone_view = bone * MV with MV * E = G
E_ = [[0.0, 0.0, 1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]]
MV = mq(*cols(mmul(G, mT(E_))))

def model_file(folder): return glob.glob(folder + '/*.s2.mdl')[0]

def vertices(folder, sk):
    """bind pose vertices: (x, y, z, bone with the largest weight)"""
    mdl = export3d.Model(open(model_file(folder), 'rb').read()); d = mdl.d; out = []
    for s in mdl.visible_slots():
        mesh = mdl.meshes[s]; vb = mdl.vbs[mesh['vb']]; bones, n_inf, skin = mesh['bones'], vb['influences'], vb['skin']
        for v in sorted(set(mdl.indices(s))):
            if v >= vb['count']: continue
            o = vb['start'] + v * vb['stride']; top = None
            if n_inf and skin is not None:
                k = max(zip(d[o + skin + 4:o + skin + 4 + n_inf], d[o + skin:o + skin + n_inf]))[1]
                top = bones[k] if k < len(bones) else None
            out.append(struct.unpack_from('<3f', d, o) + (top,))
    return out

def patch_model(folder, sk):
    """vertices on the pad bone go to the clavicle: every bone list entry of the model. Returns entries changed."""
    path = model_file(folder); data = bytearray(open(path, 'rb').read()); mdl = export3d.Model(bytes(data))
    pad, clav = sk.find(PAD), sk.find('bip01 r clavicle'); m = mdl.main; n = 0; seen = set()
    mtab = m + struct.unpack_from('<I', data, m + 0xe8)[0]
    for i in range(mdl.slots * mdl.lods):
        rec = mtab + i * 84; ref = struct.unpack_from('<I', data, rec + 16)[0]
        if not ref: continue
        for k in range(max(1, struct.unpack_from('<H', data, rec + 56)[0])):
            ptr, count, _ = struct.unpack_from('<IHH', data, m + ref + k * 20)
            for j in range(count):
                at = m + ptr + 2 * j
                if at not in seen and struct.unpack_from('<H', data, at)[0] == pad:
                    struct.pack_into('<H', data, at, clav); n += 1
                seen.add(at)
    if n:
        if os.path.islink(path): os.remove(path)
        open(path, 'wb').write(bytes(data))
    return n

def set_bind(folder, sk, lq, lp):
    """bind pose of the pad bone: rotation, place (relative to the clavicle) and inverse bind matrix"""
    path = folder + '/skeleton.s2.skl'; data = bytearray(open(path, 'rb').read()); i = sk.find(PAD); b = sk.bones[i]
    Cq, Cp = chain(sk, {}, b.parent, 0); q = qnorm(qmul(Cq, lq)); p = tuple(Cp[k] + qrot(Cq, lp)[k] for k in range(3))
    r = 128 + sklscale.BONES_AT + i * sklscale.BONE_SIZE; M = mat(qinv(q)); t = [-(M[k][0] * p[0] + M[k][1] * p[1] + M[k][2] * p[2]) for k in range(3)]
    for k in range(3): struct.pack_into('<4f', data, r + 16 * k, M[k][0], M[k][1], M[k][2], t[k])
    struct.pack_into('<4f', data, r + 60, *lq); struct.pack_into('<3f', data, r + 76, *lp)
    if os.path.islink(path): os.remove(path)
    open(path, 'wb').write(bytes(data))

def set_tracks(folder, sk, sets, fn):
    """fn(rot, pos) -> (rot, pos) for every track of the pad bone; returns tracks written, clips without one"""
    h = sk.bones[sk.find(PAD)].hash; n = miss = 0
    for s, path in sets_of(folder, list(sets)):
        a = Anim(path); done = set(); size = os.path.getsize(path)
        for c in a.order:
            w = a.tracks(c).get(h)
            if not w or not w['rot']: miss += 1; continue
            if w['off'] in done: continue
            done.add(w['off'])
            for k in range(len(w['rot'])):
                pass
            rot, pos = [], []
            for k, v in enumerate(w['rot']):
                r_, p_ = fn(v, w['pos'][min(k, len(w['pos']) - 1)] if w['pos'] else None); rot.append(r_)
            if w['pos']:
                pos = [fn(w['rot'][min(k, len(w['rot']) - 1)], v)[1] for k, v in enumerate(w['pos'])]; a.put_pos(w, pos)
            a.put_rot(w, rot); n += 1
        if os.path.islink(path): os.remove(path)
        a.save(path); assert os.path.getsize(path) == size
    return n, miss

def view(folder, out):
    if os.path.isdir(out): shutil.rmtree(out)
    os.makedirs(out + '/animations')
    for f in glob.glob(folder + '/*.s2.*'): shutil.copy(os.path.realpath(f), out + '/' + os.path.basename(f))
    for s in os.listdir(folder + '/animations'):
        if s in ('2hw', '2hs', '1hw', '1hws'): shutil.copytree(folder + '/animations/' + s, out + '/animations/' + s, symlinks=False)
        else: os.symlink(os.path.realpath(folder + '/animations/' + s), out + '/animations/' + s)
    sk = skl(out + '/skeleton.s2.skl'); patch_model(out, sk); b = sk.bones[sk.find(PAD)]
    set_tracks(out, sk, ['2hw', '2hs', '1hw', '1hws'], lambda r, p: (qmul(r, MV), p)); set_bind(out, sk, qmul(b.quat, MV), b.t)

def solve(folder, extra, gap, log=print):
    sk = skl(folder + '/skeleton.s2.skl'); V = vertices(folder, sk)
    S = chain(sk, {}, sk.find('bip01 r upperarm'), 0)[1]; Hp = chain(sk, {}, sk.find('bip01 l thigh'), 0)[1]
    # arms (T pose) do not count as back: only what lies between the shoulders
    half = abs(S[0]) + 0.06; cell = 0.04; col = {}; row = {}
    arms = {sk.find('bip01 l clavicle'), sk.find('bip01 r clavicle')}; head = {sk.find('bip01 neck'), sk.find('bip01 head')}
    for i in sk.order():
        p_ = sk.bones[i].parent
        if p_ in arms: arms.add(i)
        if p_ in head and i not in arms: head.add(i)
    for x, y, z, top in V:
        if abs(x) > half or top in arms or z < Hp[2] + 0.05: continue      # arms, pauldrons with their spikes and what hangs below the hips do not count as back
        k = (int(math.floor(x / cell)), int(math.floor(z / cell))); col[k] = max(col.get(k, -9.0), y)
        if top in head: row[k[1]] = max(row.get(k[1], -9.0), y)
    def back(x, z):
        i, j = int(math.floor(x / cell)), int(math.floor(z / cell)); best = None
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                v = col.get((i + a, j + b))
                if v is not None and (best is None or v > best): best = v
        r = row.get(j)                           # beside the head: not farther forward than the back of skull and neck
        if r is not None and (best is None or r > best): best = r
        return best
    P = []
    for w in ['2hw_axe_02-long_dwf_2'] + extra:
        mdl = export3d.Model(open(R + '../preview3d/work-weapons/res/equipment/weapons/%s/0/_bin/pc64/0.s2.mdl' % w, 'rb').read())
        for s in mdl.visible_slots():
            mesh = mdl.meshes[s]; vb = mdl.vbs[mesh['vb']]
            for v in sorted(set(mdl.indices(s)))[::3]:
                if v < vb['count']: P.append(struct.unpack_from('<3f', mdl.d, vb['start'] + v * vb['stride']))
    top = (0.7 * S[0], S[2] + 0.05); bot = (0.7 * Hp[0], Hp[2]); L = math.hypot(top[0] - bot[0], top[1] - bot[1])
    u0 = ((top[0] - bot[0]) / L, (top[1] - bot[1]) / L)
    best = None
    for phi in range(-15, 40, 5):
        c, s = math.cos(math.radians(phi)), math.sin(math.radians(phi))
        u = (u0[0], -u0[1] * s, u0[1] * c); n = (0.0, c, s); xd = (n[1] * u[2] - n[2] * u[1], n[2] * u[0] - n[0] * u[2], n[0] * u[1] - n[1] * u[0])
        O = (top[0] - 0.10 * u[0], 0.0, top[1] - 0.10 * u[2]); rel = []
        for mx, my, mz in P:
            p = tuple(O[k] + mx * xd[k] + my * n[k] + mz * u[k] for k in range(3)); bk = back(p[0], p[2])
            if bk is not None: rel.append((p[1] - bk, abs(mx) < 0.03 and abs(my) < 0.03))
        y0 = gap - min(r for r, _ in rel); shaft = [r + y0 for r, sh in rel if sh]; score = sum(shaft) / len(shaft)
        if best is None or score < best[0]: best = (score, phi, (O[0], y0 - 0.0 + 0.0, O[2]), u, n, xd)
    score, phi, O, u, n, xd = best
    O = (O[0], O[1] + 0.0, O[2])
    # bone rotation B with B * G = (model x, y, z in the world)
    T_ = [[xd[i], n[i], u[i]] for i in range(3)]
    q = mq(*cols(mmul(T_, mT(G))))
    Sq, Sp = chain(sk, {}, sk.find('bip01 spine2'), 0)
    rq = qmul(qinv(Sq), q); rp = qrot(qinv(Sq), tuple(O[k] - Sp[k] for k in range(3)))
    log('%s: grip at (%.0f %.0f %.0f) cm in the bind pose, shaft %.0f deg off upright towards the right shoulder, leaning %d deg, shaft on average %.0f cm off the rearmost surface'
        % (os.path.basename(folder), 100 * O[0], 100 * O[1], 100 * O[2], math.degrees(math.atan2(-u0[0], u0[1])), phi, 100 * score))
    return sk, rq, rp

def fix(folder, extra, gap):
    lines = []
    sk, rq, rp = solve(folder, extra, gap, lines.append)
    a = Anim(next(p for s, p in sets_of(folder, ['2hw']))); tr = a.tracks('idle_relaxed'); b = sk.bones[sk.find(PAD)]
    Sq, Sp = chain(sk, tr, sk.find('bip01 spine2'), 0.3); Cq, Cp = chain(sk, tr, b.parent, 0.3)
    wq = qmul(Sq, rq); wp = tuple(Sp[k] + qrot(Sq, rp)[k] for k in range(3))
    lq = qnorm(qmul(qinv(Cq), wq)); lp = qrot(qinv(Cq), tuple(wp[k] - Cp[k] for k in range(3)))
    moved = patch_model(folder, sk)
    n, miss = set_tracks(folder, sk, SETS, lambda r, p: (lq, lp)); set_bind(folder, sk, lq, lp)
    lines.append('bone_r_shoulder_pad: %d tracks set to the back carry, %d clips without a track use the new bind pose of skeleton.s2.skl; model: %d bone list entries moved from the pad bone to Bip01 R Clavicle' % (n, miss, moved))
    open(folder + '/shoulder.tsv', 'w').write('\n'.join(lines) + '\n'); print('\n   '.join(lines))

if __name__ == '__main__':
    a = sys.argv[1:]; opt = {'--weapon': '', '--gap': '0.07'}
    for k in list(opt):
        if k in a: i = a.index(k); opt[k] = a[i + 1]; del a[i:i + 2]
    if a[0] == 'view': view(a[1], a[2])
    else: fix(a[1], [w for w in opt['--weapon'].split(',') if w], float(opt['--gap']))
