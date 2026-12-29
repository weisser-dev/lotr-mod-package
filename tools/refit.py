#!/usr/bin/env python3
"""Fit a character model of the game to another skeleton.

usage: refit.py MODEL OWN.skl TARGET.skl OUT [--hide MESHES] [--no-move] [--pair OWN=TARGET,...]
                [--all-bones] [--keep-chains]

Renumbers the bone list of every mesh to the target skeleton (each list once,
read from the mesh table by meshtool) and moves every vertex from the bind
pose of its own skeleton to the bind pose of the target: for a vertex with
bones b and weights w

    new = sum(w * Bind_target(b') * InverseBind_own(b) * old)

where b' is the bone of the same name in the target. A bone the target does
not have uses the pair of its nearest ancestor that exists there, so the part
stays rigid on that ancestor. --pair binds such a bone to a target bone of
another name instead (numbers as meshtool list shows them), e.g. the four hip
flaps of Legolas to the first skirt bones of the male hero: 3=59,4=53,5=63,6=50.
Its vertices are still placed by the ancestor, because the axes of two bones
of different name need not agree; only the bone that drives them changes.
Without the move a figure whose limbs are longer or placed differently is
stretched between the bones. --no-move only renumbers, for comparison.

Only the bones of the body (the Bip01 bones: spine, head, arms, fingers, legs)
place vertices this way. Every other bone (face, skirt, sleeve, hair, twist,
shoulder pad) is still renumbered to the bone of the same name, but its
vertices are placed by its nearest body ancestor. A face or a dress therefore
keeps its shape and moves as one piece with the head or the pelvis, instead of
being pulled to wherever the target keeps its face or skirt bones. --all-bones
switches this off (every bone places its own vertices).
Normals are left as they are. --hide takes mesh numbers as meshtool.py does
(plus all detail levels), e.g. the dismemberment pieces of an enemy.

Meshes of several parts (each part has its own bone list) and cloth meshes
(weights in a table of the mesh, not in the vertex) are handled; see
meshtool.py. OWN.skl must be the skeleton the model was made for: the
resource table of the model names it (kind 0x1a; `findskl.py MODEL FOLDER`
prints it and measures which skeleton file fits).

Bone chains. NPC models can carry one simulated chain of bones (a beard, a
strand of hair): main+0x124 -> 13 u32: -> links (pairs of u16 bone numbers),
count; -> nodes (20 bytes: sphere x y z r, u32 bone number), count; ->
colliders (same 20 bytes), count; u32, 3 x 0, 3 floats. A model without a
chain has 52 zero bytes there. The numbers are bones of OWN.skl, so on the
target skeleton they would mean other bones (Radagast's beard chain 36-39
would have moved, among others, the left thigh of the female hero). refit
renumbers the chain if the target has every bone of it by name, and removes
it otherwise (the 52 bytes are zeroed; the beard then follows the jaw
rigidly). --keep-chains leaves those bytes alone, as older versions did.
Whether the game runs such a chain on a hero slot at all was not seen.

NOT changed, although they also hold bone numbers of OWN.skl: the hard points
(main+0xec, 116 bytes each: u32 bone number or -1, u32 name hash, ...) and the
physics shapes (main+0xf0). Agandaur and the Uruk have both and run in the
game with the old numbers. Also not changed: the bounds in the header, the
sphere and the box of each mesh (a figure that is moved far keeps the old
ones).
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # the sister tools, also with python -I
import zlib

import meshtool
import remap

BODY = {zlib.crc32(('bip01' + part).encode()) for part in
        ['', ' pelvis', ' spine', ' spine1', ' spine2', ' spine3', ' neck', ' neck1', ' head']
        + [' %s %s' % (side, limb) for side in 'lr' for limb in
           ['clavicle', 'upperarm', 'forearm', 'hand', 'thigh', 'calf', 'foot', 'toe0', 'foretwist']
           + ['finger%d%s' % (f, j) for f in range(5) for j in ('', '1', '2')]]}


def matrices(path):
    """Inverse bind matrix (3 rows of 4) for each bone."""
    m = open(path, 'rb').read()[128:]
    count = struct.unpack_from('<I', m, 0x20)[0]
    return [[struct.unpack_from('<4f', m, 0x48 + i * 104 + r * 16) for r in range(3)] for i in range(count)]


def inverse(a):
    (a00, a01, a02, tx), (a10, a11, a12, ty), (a20, a21, a22, tz) = a
    det = a00 * (a11 * a22 - a12 * a21) - a01 * (a10 * a22 - a12 * a20) + a02 * (a10 * a21 - a11 * a20)
    r = [[(a11 * a22 - a12 * a21) / det, (a02 * a21 - a01 * a22) / det, (a01 * a12 - a02 * a11) / det],
         [(a12 * a20 - a10 * a22) / det, (a00 * a22 - a02 * a20) / det, (a02 * a10 - a00 * a12) / det],
         [(a10 * a21 - a11 * a20) / det, (a01 * a20 - a00 * a21) / det, (a00 * a11 - a01 * a10) / det]]
    return [row + [-(row[0] * tx + row[1] * ty + row[2] * tz)] for row in r]


def multiply(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) + (a[i][3] if j == 3 else 0.0) for j in range(4)] for i in range(3)]


def placing(own, target, i, all_bones):
    """(own bone, target bone) whose two bind poses place the vertices of own
    bone i, or (None, 0): the bone itself if it is a body bone that the target
    has, else its nearest such ancestor; the root pair if there is none."""
    by_name = {name: k for k, (name, _) in enumerate(target)}
    j = i
    while True:
        name, parent = own[j]
        if name in by_name and (all_bones or name in BODY or parent is None):
            return j, by_name[name]
        if parent is None:
            return None, 0
        j = parent


def chain(data, mapping, missing):
    """Renumber the simulated bone chain of the model, or remove it if the
    target lacks one of its bones. Returns a text for the report."""
    m = struct.unpack_from('<I', data, 16)[0]
    c = struct.unpack_from('<I', data, m + 0x124)[0]
    if not c:
        return 'no chain'
    p1, n1, p2, n2, p3, n3 = struct.unpack_from('<6I', data, m + c)
    if not n1 + n2 + n3:
        return 'no chain'
    links = [m + p1 + 2 * k for k in range(2 * n1)]
    nodes = [m + p + 20 * k + 16 for p, n in ((p2, n2), (p3, n3)) for k in range(n)]
    bones = [struct.unpack_from('<H', data, o)[0] for o in links] + [struct.unpack_from('<I', data, o)[0] for o in nodes]
    if any(b >= len(mapping) or b in missing for b in bones):
        data[m + c:m + c + 52] = bytes(52)
        return 'chain of bones %s removed (the target lacks %s)' % (
            sorted(set(bones)), sorted({b for b in bones if b >= len(mapping) or b in missing}))
    for o in links:
        struct.pack_into('<H', data, o, mapping[struct.unpack_from('<H', data, o)[0]])
    for o in nodes:
        struct.pack_into('<I', data, o, mapping[struct.unpack_from('<I', data, o)[0]])
    return 'chain of bones %s renumbered to %s' % (sorted(set(bones)), sorted({mapping[b] for b in bones}))


def main(model, own_skl, target_skl, out, hide=None, move_vertices=True, pairs=None, all_bones=False,
         keep_chains=False):
    own, target = remap.bones(own_skl), remap.bones(target_skl)
    own_inv, target_inv = matrices(own_skl), matrices(target_skl)
    mapping, missing = remap.bone_map(own, target, pairs)
    if max(mapping) >= len(target):
        raise SystemExit('--pair names a bone the target does not have')
    move = []                                   # per own bone: matrix from own bind pose to target bind pose
    for i in range(len(own)):
        j, k = placing(own, target, i, all_bones)   # a bone paired by hand is placed by its ancestor too
        if j is None:
            move.append([[1.0, 0, 0, 0], [0, 1.0, 0, 0], [0, 0, 1.0, 0]])
        else:
            move.append(multiply(inverse(target_inv[k]), own_inv[j]))
    data = bytearray(open(model, 'rb').read())
    mdl = meshtool.Model(bytes(data))
    if any(b >= len(own) for _, part in mdl.draws() for b in part['bones']):
        raise SystemExit('the model uses bone numbers that %s does not have (%d bones; the model uses up to %d): '
                         'not its skeleton' % (own_skl, len(own), max(b for _, p in mdl.draws() for b in p['bones'])))
    used = sorted({b for _, part in mdl.draws() for b in part['bones']} & set(missing))
    far, moved = 0.0, 0
    if move_vertices:
        new = {}                                # file offset of a vertex -> new position
        for n, part in mdl.draws():
            bones = part['bones']
            for v in set(mdl.indices(n, part)):
                o = mdl.offset(n, v)
                if o in new:                    # drawn by an earlier mesh too; check shows they agree
                    continue
                (x, y, z), idx, wts = mdl.vertex(n, v)
                total = sum(wts)
                if not total or any(w and b >= len(bones) for b, w in zip(idx, wts)):
                    raise SystemExit('mesh %d vertex %d: weights not understood' % (n, v))
                nx = ny = nz = 0.0
                for b, w in zip(idx, wts):
                    if w:
                        m = move[bones[b]]
                        w /= total
                        nx += w * (m[0][0] * x + m[0][1] * y + m[0][2] * z + m[0][3])
                        ny += w * (m[1][0] * x + m[1][1] * y + m[1][2] * z + m[1][3])
                        nz += w * (m[2][0] * x + m[2][1] * y + m[2][2] * z + m[2][3])
                far = max(far, ((nx - x) ** 2 + (ny - y) ** 2 + (nz - z) ** 2) ** 0.5)
                new[o] = (nx, ny, nz)
        for o, pos in new.items():
            struct.pack_into('<3f', data, o, *pos)
        moved = len(new)
    lists = {part['bones_at']: part['bones'] for _, part in mdl.draws()}
    for offset, values in lists.items():        # every list once, also when meshes share it
        struct.pack_into('<%dH' % len(values), data, offset, *[mapping[b] for b in values])
    assert len(data) == len(mdl.d)
    note = 'chain kept as it is' if keep_chains else chain(data, mapping, set(missing))
    open(out, 'wb').write(data)
    print('%d bone lists renumbered, %d vertices moved (largest move %.2f m), %d of %d bones not in the target, used: %s; %s'
          % (len(lists), moved, far, len(missing), len(own), used or 'none', note))
    if hide:
        meshtool.cmd_hide(out, out, hide, True)


if __name__ == '__main__':
    args = sys.argv[1:]
    hide = pairs = None
    if '--hide' in args:
        k = args.index('--hide'); hide = args[k + 1]; del args[k:k + 2]
    if '--pair' in args:
        k = args.index('--pair'); pairs = remap.parse_pairs(args[k + 1]); del args[k:k + 2]
    no_move, all_bones, keep_chains = '--no-move' in args, '--all-bones' in args, '--keep-chains' in args
    args = [a for a in args if a not in ('--no-move', '--all-bones', '--keep-chains')]
    if len(args) != 4:
        raise SystemExit(__doc__)
    main(*args, hide=hide, move_vertices=not no_move, pairs=pairs, all_bones=all_bones, keep_chains=keep_chains)
