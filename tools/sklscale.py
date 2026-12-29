#!/usr/bin/env python3
"""Re-proportion a War in the North skeleton (.s2.skl) without touching its bone set.

    sklscale.py IN.skl OUT.skl [options]     write a re-proportioned copy
    sklscale.py --tree IN.skl [--names MODEL] [--fit FIGURE.skl]
                                             print the bone tree: number, name, group,
                                             bind position (cm), length of the offset from
                                             the parent (cm); with --fit also the length the
                                             same bone has in FIGURE.skl
    sklscale.py --check A.skl [B.skl]        self-consistency of A (inverse bind matrices
                                             against the parent-relative transforms, child
                                             list); with B: which bones differ

Bones, names, numbers, order, parents, rotations, flags, the child list and the file
length stay exactly as they are. Only the place of the bones changes, that is per bone
the offset from its parent. All factors 1 (and no --fit) gives a byte-identical file,
because a bone that does not move keeps its bytes.

Options (every factor multiplies the offset of the named bones from their parent)
  --scale F       everything: a smaller or larger figure of the same proportions
  --legs F        thigh and shin length (offsets of calf and foot)
  --feet F        foot length and ankle height (toe and other bones below the foot)
  --hips F        stance width: sideways part of the offset pelvis -> thigh, and of the
                  other bones that hang directly on the pelvis (skirt roots, hip attach)
  --torso F       spine: offsets of the spine bones and of the neck base, and the
                  up/forward part of the clavicle offset
  --shoulders F   shoulder width: sideways part of the clavicle offset, and the offset
                  clavicle -> upper arm
  --arms F        upper arm and forearm length (offsets of forearm and hand, twist bones)
  --hands F       fingers and whatever else hangs on the hand (weapon bones)
  --neck F        neck length (offsets of the second neck bone and of the head)
  --head F        bones inside the head (face, hair roots)
  --bone N=F      one bone by number or name, e.g. --bone "bip01 l calf=1.2" (repeatable)
  --fit FIGURE.skl
                  take the bone lengths from another skeleton: every body bone (Bip01 ...)
                  that FIGURE has under the same name gets the distance it has there from
                  the bone that is its parent here. For the limbs (calf, foot, toe, upper
                  arm, forearm, hand, fingers) the direction stays the one of IN; for the
                  trunk (spine, neck, head, clavicle, thigh) the whole offset of FIGURE is
                  taken, both stand upright in the bind pose. Bones FIGURE lacks take the mean factor
                  of their fitted sister bones, else --scale (default with --fit: ratio of
                  the head heights). The factors above multiply on top.
  --ground MODE   auto (default): after scaling, the hip bone is moved up or down so that
                  the ankles stand at their old height times scale times feet (with --fit:
                  at the height they have in FIGURE). keep: no such correction.
  --names MODEL   read more bone names from the Havok data of a model (for --tree, --bone)
  -q              no report

What is rewritten in a moved bone (see NOTES.md, 2026-12-29 "sklscale"):
  +0..+47   inverse bind matrix: only its translation column (+12, +28, +44)
  +76..+87  place relative to the parent (in the parent's axes)
The 3x3 part of the inverse bind matrix, the scale (+48) and the rotation (+60) are not
touched: bones keep their directions, so rotation tracks mean the same as before.
Nothing else in the file depends on bone places (no bounds, no hard points).
"""
import math
import os
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # the sister tools, also with python -I
import meshtool

BONES_AT, BONE_SIZE = 0x48, 104


def crc(text):
    return zlib.crc32(text.lower().encode())


def more_names():
    names = ['Bip01 Spine3', 'Bip01 Neck1', 'Bip01 HeadNub', 'Bip01 Footsteps', 'bone_root', 'root', 'bone_camera',
             'bone_beard', 'bone_cape', 'bone_quiver', 'bone_back_attach', 'bone_staff', 'bone_bow']
    for side in 'LR':
        names += ['Bip01 %s %s' % (side, part) for part in
                  ['Toe0Nub', 'ForeTwist1', 'ForeTwist2', 'UpperArmTwist', 'UpperArmTwist1', 'ThighTwist', 'ThighTwist1']
                  + ['Finger%dNub' % f for f in range(5)]]
    return {crc(n): n for n in names}


NAMES = {**more_names(), **meshtool.COMMON}


class Bone:
    __slots__ = 'inv scale quat t hash parent number flag pos'.split()


class Skeleton:
    """A .s2.skl. main starts at 128:
      +0x10 u32 bone count again, +0x18 u32 -> bones (0x48), +0x20 u32 bone count,
      +0x28 u32 -> child list, +0x30 u32 its length in u32 (3 per bone: for every bone its
      number, its children, 0xffffffff), +0x38 u32 -> list of bone numbers, +0x40 u32 its
      length (1, 2, 3 or 4; the bones' u32 at +100 is 0 .. length-1 in most files).
    Bone, 104 bytes: +0 inverse bind 3x4 (model space -> bone space), +48 3 floats scale,
      +60 4 floats rotation x y z w, +76 3 floats place, the last three relative to the
      parent; +88 u32 crc32 of the lower case name, +92 u32 0, +96 u16 parent (0xffff =
      none), +98 u16 own number, +100 u32 a small class number."""

    def __init__(self, data):
        self.data = bytes(data)
        m = self.data[128:]
        self.count = struct.unpack_from('<I', m, 0x20)[0]
        if struct.unpack_from('<I', m, 0x18)[0] != BONES_AT:
            raise SystemExit('not a skeleton file of the known layout')
        self.bones = []
        for i in range(self.count):
            r = BONES_AT + i * BONE_SIZE
            f = struct.unpack_from('<22f', m, r)
            b = Bone()
            b.inv = [list(f[0:4]), list(f[4:8]), list(f[8:12])]
            b.scale, b.quat, b.t = f[12:15], f[15:19], f[19:22]
            b.hash, _, parent, b.number, b.flag = struct.unpack_from('<IIHHI', m, r + 88)
            b.parent = None if parent == 0xFFFF else parent
            b.pos = place(b.inv)
            self.bones.append(b)
        self.children = [[] for _ in self.bones]
        for i, b in enumerate(self.bones):
            if b.parent is not None:
                self.children[b.parent].append(i)
        self.by_hash = {b.hash: i for i, b in enumerate(self.bones)}

    def order(self):
        """Bone numbers, parents before children (the file does not always keep that order)."""
        out, todo = [], [i for i, b in enumerate(self.bones) if b.parent is None]
        while todo:
            i = todo.pop(0)
            out.append(i)
            todo = self.children[i] + todo
        return out

    def find(self, name):
        return self.by_hash.get(crc(name))

    def name(self, i, names=NAMES):
        return names.get(self.bones[i].hash, '%08x' % self.bones[i].hash)


def inverse3(a):
    (a00, a01, a02), (a10, a11, a12), (a20, a21, a22) = (r[:3] for r in a)
    det = a00 * (a11 * a22 - a12 * a21) - a01 * (a10 * a22 - a12 * a20) + a02 * (a10 * a21 - a11 * a20)
    return [[(a11 * a22 - a12 * a21) / det, (a02 * a21 - a01 * a22) / det, (a01 * a12 - a02 * a11) / det],
            [(a12 * a20 - a10 * a22) / det, (a00 * a22 - a02 * a20) / det, (a02 * a10 - a00 * a12) / det],
            [(a10 * a21 - a11 * a20) / det, (a01 * a20 - a00 * a21) / det, (a00 * a11 - a01 * a10) / det]]


def apply3(a, v):
    return [a[r][0] * v[0] + a[r][1] * v[1] + a[r][2] * v[2] for r in range(3)]


def place(inv):
    """Where the bone sits in the bind pose (model space): -inverse(R) * t."""
    return [-x for x in apply3(inverse3(inv), [inv[0][3], inv[1][3], inv[2][3]])]


# ------------------------------------------------------------- bone groups ---

BODY_PARTS = {}
for _side in 'lr':
    for _part, _group in (('thigh', 'legs'), ('calf', 'legs'), ('foot', 'legs'), ('toe0', 'legs'),
                          ('clavicle', 'arms'), ('upperarm', 'arms'), ('forearm', 'arms'), ('hand', 'arms'),
                          ('foretwist', 'arms')):
        BODY_PARTS[crc('bip01 %s %s' % (_side, _part))] = (_group, _part)
    for _f in range(5):
        for _j in ('', '1', '2'):
            BODY_PARTS[crc('bip01 %s finger%d%s' % (_side, _f, _j))] = ('fingers', 'finger')
for _part, _group in (('', 'root'), (' pelvis', 'hips'), (' spine', 'spine'), (' spine1', 'spine'), (' spine2', 'spine'),
                      (' spine3', 'spine'), (' neck', 'head'), (' neck1', 'head'), (' head', 'head')):
    BODY_PARTS[crc('bip01' + _part)] = (_group, _part.strip() or 'root')


def part(sk, i):
    """Body part name of a Bip01 bone ('thigh', 'calf', 'spine1', 'finger', ...), else None."""
    return BODY_PARTS.get(sk.bones[i].hash, (None, None))[1]


def body_ancestor(sk, i):
    """Nearest Bip01 bone above bone i (not i itself), or None."""
    j = sk.bones[i].parent
    while j is not None and sk.bones[j].hash not in BODY_PARTS:
        j = sk.bones[j].parent
    return j


def group(sk, i):
    """root, hips, spine, legs, arms, fingers, head for the body bones; for the others by
    the body bone they hang on: weapon (below a hand), face (below the head), twist (along
    an arm), attach (anything else: skirts, capes, pads, sheaths)."""
    b = sk.bones[i]
    if b.hash in BODY_PARTS:
        return BODY_PARTS[b.hash][0]
    if b.parent is None:
        return 'root'
    a = body_ancestor(sk, i)
    p = part(sk, a) if a is not None else None
    if p == 'hand':
        return 'weapon'
    if p == 'head':
        return 'face'
    if p in ('upperarm', 'forearm', 'foretwist'):
        return 'twist'
    return 'attach'


# ---------------------------------------------------------------- factors ---

TORSO = ('spine', 'spine1', 'spine2', 'spine3', 'neck', 'neck1', 'head', 'clavicle', 'thigh')


def factors(sk, opt, fit=None, report=None):
    """Per bone the three factors (sideways x, depth y, up z, model space) for its offset
    from the parent, and per bone that offset itself (model space): the one of the
    skeleton, or with fit for the bones of the trunk the one the figure has."""
    s = opt.get('scale')
    fitted, base = {}, {}
    if fit is not None:
        head = sk.find('bip01 head'), fit.find('bip01 head')
        if s is None:
            s = fit.bones[head[1]].pos[2] / sk.bones[head[0]].pos[2] if None not in head else 1.0
        for i, b in enumerate(sk.bones):
            if b.hash not in BODY_PARTS or b.parent is None:
                continue
            j, pj = fit.by_hash.get(b.hash), fit.by_hash.get(sk.bones[b.parent].hash)
            if j is None or pj is None:
                continue
            own = math.dist(b.pos, sk.bones[b.parent].pos)
            other = math.dist(fit.bones[j].pos, fit.bones[pj].pos)
            if own > 0.01 and other > 0.005:
                fitted[i] = other / own
                if part(sk, i) in TORSO:      # both stand upright in the bind pose: take the offset as it is
                    base[i] = [fit.bones[j].pos[a] - fit.bones[pj].pos[a] for a in range(3)]
    if s is None:
        s = 1.0
    out = []
    for i, b in enumerate(sk.bones):
        p = part(sk, i)
        g = group(sk, i)
        f = 1.0 if i in base else fitted.get(i)
        if f is None and fit is not None and b.parent is not None:
            sisters = [fitted[k] for k in sk.children[b.parent] if k in fitted]
            f = sum(sisters) / len(sisters) if sisters else None
        if f is None:
            f = s
        v = [f, f, f]
        above = body_ancestor(sk, i)
        above = part(sk, above) if above is not None else None

        def mul(k, axes=(0, 1, 2)):
            for a in axes:
                v[a] *= opt.get(k, 1.0)
        if p in ('calf', 'foot'):
            mul('legs')
        elif p == 'toe0' or (p is None and above in ('foot', 'toe0')):
            mul('feet')
        elif p == 'thigh' or (p is None and b.parent is not None and sk.bones[b.parent].hash == crc('bip01 pelvis')):
            mul('hips', (0,))
        elif p in ('spine', 'spine1', 'spine2', 'spine3', 'neck'):
            mul('torso')
        elif p == 'clavicle':
            mul('shoulders', (0,))
            mul('torso', (1, 2))
        elif p == 'upperarm':
            mul('shoulders')
        elif p in ('forearm', 'hand', 'foretwist') or g == 'twist':
            mul('arms')
        elif p == 'finger' or g == 'weapon':
            mul('hands')
        elif p in ('neck1', 'head'):
            mul('neck')
        elif g == 'face':
            mul('head')
        out.append(v)
    for i, b in enumerate(sk.bones):          # a helper bone that sits exactly on a sister body bone goes with it
        if b.hash in BODY_PARTS or b.parent is None:
            continue
        for j in sk.children[b.parent]:
            if sk.bones[j].hash in BODY_PARTS and math.dist(b.pos, sk.bones[j].pos) < 1e-4 < math.dist(b.pos, sk.bones[b.parent].pos):
                out[i] = list(out[j])
                if j in base:
                    base[i] = base[j]
                break
    for i, k in opt.get('bone', {}).items():
        out[i] = [x * k for x in out[i]]
    if report is not None and fit is not None:
        report.append('fit: %d body bones take their length from the figure (factors %.2f to %.2f), %d of them the whole offset; the rest %.3f'
                      % (len(fitted), min(fitted.values(), default=s), max(fitted.values(), default=s), len(base), s))
    return out, s, base


def rebuild(sk, fac, ankle=None, base=None):
    """New bind place per bone: parent place + factor * offset (model space axes); the
    offset is the old one unless base has another. ankle: wanted height of the ankles;
    the hip bone (the bone below the root that carries the legs) is shifted to reach it."""
    new = [None] * sk.count
    order = sk.order()
    base = base or {}

    def run(shift):
        for i in order:
            b = sk.bones[i]
            if b.parent is None:
                new[i] = [b.pos[a] * fac[i][a] for a in range(3)]
            else:
                o = sk.bones[b.parent].pos
                off = base.get(i) or [b.pos[a] - o[a] for a in range(3)]
                new[i] = [new[b.parent][a] + off[a] * fac[i][a] for a in range(3)]
            if i == hip:
                new[i][2] += shift
    feet = [k for k in (sk.find('bip01 l foot'), sk.find('bip01 r foot')) if k is not None]
    hip = carrier(sk)
    if not feet or ankle is None:
        hip = None
    run(0.0)
    shift = 0.0
    if hip is not None:
        shift = ankle - sum(new[k][2] for k in feet) / len(feet)
        if abs(shift) > 1e-6:
            run(shift)
        else:
            shift = 0.0
    return new, shift, hip


def carrier(sk):
    """The bone directly below the root that carries the legs (Bip01), or None."""
    hip = sk.find('bip01 l foot')
    if hip is None:
        return None
    while sk.bones[hip].parent is not None and sk.bones[sk.bones[hip].parent].parent is not None:
        hip = sk.bones[hip].parent
    return None if sk.bones[hip].parent is None else hip


def write(sk, new):
    """The file with the bones at their new places. A bone that keeps its offset keeps the
    bytes of its relative place; a bone that does not move keeps its matrix."""
    out = bytearray(sk.data)
    moved = 0
    for i, b in enumerate(sk.bones):
        r = 128 + BONES_AT + i * BONE_SIZE
        if b.parent is None:
            old_off, new_off, frame = b.pos, new[i], None
        else:
            p = sk.bones[b.parent]
            old_off = [b.pos[a] - p.pos[a] for a in range(3)]
            new_off = [new[i][a] - new[b.parent][a] for a in range(3)]
            frame = p.inv
        if max(abs(x - y) for x, y in zip(old_off, new_off)) > 1e-7:
            # relative place = offset seen in the parent's axes; scale it instead of
            # recomputing it, so no rounding of the matrices gets in
            local = new_off if frame is None else apply3(frame, new_off)
            struct.pack_into('<3f', out, r + 76, *local)
        if max(abs(x - y) for x, y in zip(b.pos, new[i])) > 1e-7:
            t = [-x for x in apply3(b.inv, new[i])]
            for row in range(3):
                struct.pack_into('<f', out, r + row * 16 + 12, t[row])
            moved += 1
    return bytes(out), moved


# ------------------------------------------------------------------ checks ---

def quat_matrix(q):
    x, y, z, w = q
    n = math.sqrt(x * x + y * y + z * z + w * w) or 1.0
    x, y, z, w = x / n, y / n, z / n, w / n
    return [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]


def check(sk):
    """(largest difference in metres between the stored relative place of a bone and the
    one that follows from the inverse bind matrices, same for the rotation/scale part,
    child list ok?)"""
    worst_t = worst_r = 0.0
    for i, b in enumerate(sk.bones):
        bind = inverse3(b.inv)
        if b.parent is None:
            off, rot = b.pos, bind
        else:
            p = sk.bones[b.parent]
            off = apply3(p.inv, [b.pos[a] - p.pos[a] for a in range(3)])
            rot = [[sum(p.inv[r][k] * bind[k][c] for k in range(3)) for c in range(3)] for r in range(3)]
        worst_t = max(worst_t, max(abs(x - y) for x, y in zip(off, b.t)))
        q = quat_matrix(b.quat)
        for r in range(3):
            for c in range(3):
                worst_r = max(worst_r, abs(q[r][c] * b.scale[c] - rot[r][c]))
    m = sk.data[128:]
    at, n = struct.unpack_from('<I', m, 0x28)[0], struct.unpack_from('<I', m, 0x30)[0]
    lst = struct.unpack_from('<%dI' % n, m, at)
    seen, k = {}, 0
    while k < len(lst):
        e = lst.index(0xFFFFFFFF, k)
        seen[lst[k]] = list(lst[k + 1:e])
        k = e + 1
    ok = all(sorted(seen.get(i, [-1])) == sorted(sk.children[i]) for i in range(sk.count))
    return worst_t, worst_r, ok


def tree(sk, names, fit=None):
    print('%d bones; lengths in cm; place = x (sideways) y (depth, front is -y) z (up)' % sk.count)
    print('%3s %-9s %-44s %8s %8s %8s %8s%s' % ('no', 'group', 'bone', 'x', 'y', 'z', 'length', '   in figure' if fit else ''))

    def show(i, depth):
        b = sk.bones[i]
        length = 0.0 if b.parent is None else math.dist(b.pos, sk.bones[b.parent].pos)
        extra = ''
        if fit:
            j = fit.by_hash.get(b.hash)
            pj = fit.by_hash.get(sk.bones[b.parent].hash) if b.parent is not None else None
            if j is not None and pj is not None:
                extra = '   %8.2f' % (100 * math.dist(fit.bones[j].pos, fit.bones[pj].pos))
            elif j is not None:
                extra = '   (z %.1f)' % (100 * fit.bones[j].pos[2])
            else:
                extra = '          -'
        print('%3d %-9s %-44s %8.2f %8.2f %8.2f %8.2f%s' % (i, group(sk, i), '  ' * depth + sk.name(i, names),
                                                         100 * b.pos[0], 100 * b.pos[1], 100 * b.pos[2], 100 * length, extra))
        for k in sk.children[i]:
            show(k, depth + 1)
    for i, b in enumerate(sk.bones):
        if b.parent is None:
            show(i, 0)
    m = sk.data[128:]
    at, n = struct.unpack_from('<I', m, 0x38)[0], struct.unpack_from('<I', m, 0x40)[0]
    if 0 < n <= 16 and at + 4 * n <= len(m):
        print('list at +0x38: ' + ', '.join('%d %s' % (k, sk.name(k, names)) if k < sk.count else str(k)
                                             for k in struct.unpack_from('<%dI' % n, m, at)))


def main(argv):
    args, opt, names, fit_path, mode, ground, quiet = [], {'bone': {}}, dict(NAMES), None, 'scale', 'auto', False
    raw_bones = []
    it = iter(argv)
    for a in it:
        if a in ('--tree', '--check'):
            mode = a[2:]
        elif a == '-q':
            quiet = True
        elif a == '--fit':
            fit_path = next(it)
        elif a == '--ground':
            ground = next(it)
        elif a == '--names':
            names.update(meshtool.Model(open(next(it), 'rb').read()).names())
        elif a == '--bone':
            raw_bones.append(next(it))
        elif a[2:] in ('scale', 'legs', 'feet', 'hips', 'torso', 'shoulders', 'arms', 'hands', 'neck', 'head') and a.startswith('--'):
            opt[a[2:]] = float(next(it))
        elif a.startswith('-'):
            raise SystemExit(__doc__)
        else:
            args.append(a)
    if not args or ground not in ('auto', 'keep'):
        raise SystemExit(__doc__)
    sk = Skeleton(open(args[0], 'rb').read())
    fit = Skeleton(open(fit_path, 'rb').read()) if fit_path else None
    if mode == 'tree':
        return tree(sk, names, fit)
    if mode == 'check':
        t, r, ok = check(sk)
        print('%s: %d bones, relative places agree with the matrices within %.5f cm, rotations within %.5f, child list %s'
              % (args[0], sk.count, 100 * t, r, 'ok' if ok else 'DIFFERS from the parent numbers'))
        if len(args) > 1:
            other = Skeleton(open(args[1], 'rb').read())
            same = (other.count == sk.count and all(
                (a.hash, a.parent, a.number, a.flag, a.scale, a.quat) == (b.hash, b.parent, b.number, b.flag, b.scale, b.quat)
                and all(a.inv[r][:3] == b.inv[r][:3] for r in range(3)) for a, b in zip(sk.bones, other.bones)))
            moved = sum(math.dist(a.pos, b.pos) > 1e-6 for a, b in zip(sk.bones, other.bones)) if other.count == sk.count else -1
            print('%s: same bones, names, numbers, parents and directions: %s; %d bones stand elsewhere; bytes outside the bones equal: %s'
                  % (args[1], 'yes' if same else 'NO', moved,
                     'yes' if sk.data[:128 + BONES_AT] == other.data[:128 + BONES_AT]
                     and sk.data[128 + BONES_AT + sk.count * BONE_SIZE:] == other.data[128 + BONES_AT + sk.count * BONE_SIZE:] else 'NO'))
        return
    if len(args) != 2:
        raise SystemExit(__doc__)
    for text in raw_bones:
        key, _, f = text.rpartition('=')
        i = int(key) if key.isdigit() else sk.by_hash.get(crc(key))
        if i is None or i >= sk.count:
            raise SystemExit('no bone %r in %s' % (key, args[0]))
        opt['bone'][i] = opt['bone'].get(i, 1.0) * float(f)
    report = []
    fac, s, base = factors(sk, opt, fit, report)
    ankle = None
    feet = [k for k in (sk.find('bip01 l foot'), sk.find('bip01 r foot')) if k is not None]
    if ground == 'auto' and feet:
        if fit is not None and fit.find('bip01 l foot') is not None:
            ankle = fit.bones[fit.find('bip01 l foot')].pos[2]
        else:
            ankle = sum(sk.bones[k].pos[2] for k in feet) / len(feet) * s * opt.get('feet', 1.0)
    new, shift, hip = rebuild(sk, fac, ankle, base)
    data, moved = write(sk, new)
    open(args[1], 'wb').write(data)
    if not quiet:
        for line in report:
            print(line)
        if shift:
            print('ground: %s moved %+.1f cm so that the ankles stand %.1f cm high' % (sk.name(hip, names), 100 * shift, 100 * ankle))
        for label, bone in (('head', 'bip01 head'), ('hips', 'bip01 pelvis'), ('knee', 'bip01 l calf'), ('ankle', 'bip01 l foot'),
                            ('shoulder', 'bip01 l upperarm'), ('hand', 'bip01 l hand')):
            k = sk.find(bone)
            if k is not None:
                print('  %-8s x %7.1f  z %7.1f   ->   x %7.1f  z %7.1f cm' % (label, 100 * sk.bones[k].pos[0], 100 * sk.bones[k].pos[2],
                                                                             100 * new[k][0], 100 * new[k][2]))
        t, r, ok = check(Skeleton(data))
        print('%s: %d of %d bones moved%s; check: relative places within %.5f cm of the matrices, child list %s'
              % (args[1], moved, sk.count, '' if moved else ' (file is byte-identical)', 100 * t, 'ok' if ok else 'DIFFERS'))


if __name__ == '__main__':
    main(sys.argv[1:])
