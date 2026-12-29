#!/usr/bin/env python3
"""Renumber the bones of a model so that it fits another skeleton.

War in the North models (.s2.mdl) address bones by their number in the skeleton
(.s2.skl) they were made for. Enemy and hero skeletons share most bones by name
but number them differently. This tool rewrites the bone lists of a model from
its own skeleton to a target skeleton. A bone the target does not have falls
back to its nearest parent that the target has.

    remap.py MODEL OWN_SKELETON TARGET_SKELETON OUT
"""
import os, struct, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # meshtool, also with python -I


def bones(path):
    """[(name hash, parent number)] in skeleton order."""
    m = open(path, 'rb').read()[128:]
    count = struct.unpack_from('<I', m, 0x20)[0]
    out = []
    for i in range(count):
        rec = 0x48 + i * 104
        name = struct.unpack_from('<I', m, rec + 88)[0]
        parent, number = struct.unpack_from('<HH', m, rec + 96)
        out.append((name, None if parent == 0xFFFF else parent))
    return out


def source(own, target, i, pairs=None):
    """(own bone, target bone) whose bind poses stand for own bone i: the bone
    itself and the one of the same name, or a pair given by hand, or else the
    nearest ancestor that the target has. (None, 0) if nothing fits."""
    by_name = {name: k for k, (name, _) in enumerate(target)}
    j = i
    while True:
        if pairs and j in pairs:
            return j, pairs[j]
        if own[j][0] in by_name:
            return j, by_name[own[j][0]]
        if own[j][1] is None:
            return None, 0
        j = own[j][1]


def bone_map(own, target, pairs=None):
    """Target bone number for each own bone, and the own bones that the target
    does not have by name. pairs {own number: target number} overrides."""
    result, missing = [], []
    for i in range(len(own)):
        j, k = source(own, target, i, pairs)
        if j != i or (pairs and i in pairs):
            missing.append(i)
        result.append(k)
    return result, missing


def parse_pairs(text):
    """'3=59,4=53' -> {3: 59, 4: 53}"""
    return {int(a): int(b) for a, b in (part.split('=') for part in text.split(','))} if text else None


def palettes(data, bone_count=None):
    """Bone lists of the meshes: (offset in file, count), each list once. They
    are read from the mesh table. (An earlier version searched main for them
    and skipped every list with a geometry number of 64 or more.)"""
    import meshtool
    found = {}
    for mesh in meshtool.Model(bytes(data)).meshes:
        if mesh['geom'] is not None:
            found[mesh['bones_at']] = len(mesh['bones'])
    return sorted(found.items())


def main(model, own_skl, target_skl, out):
    own, target = bones(own_skl), bones(target_skl)
    mapping, missing = bone_map(own, target)
    data = bytearray(open(model, 'rb').read())
    lists = palettes(data, len(own))
    used_missing = set()
    for offset, count in lists:
        values = struct.unpack_from('<%dH' % count, data, offset)
        used_missing.update(v for v in values if v in missing)
        struct.pack_into('<%dH' % count, data, offset, *[mapping[v] for v in values])
    open(out, 'wb').write(data)
    print('%d bone lists renumbered, %d of %d bones not in the target (%d of them used: %s)'
          % (len(lists), len(missing), len(own), len(used_missing), sorted(used_missing)))


if __name__ == '__main__':
    if len(sys.argv) != 5:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
