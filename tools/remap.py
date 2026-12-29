#!/usr/bin/env python3
"""Renumber the bones of a model so that it fits another skeleton.

War in the North models (.s2.mdl) address bones by their number in the skeleton
(.s2.skl) they were made for. Enemy and hero skeletons share most bones by name
but number them differently. This tool rewrites the bone lists of a model from
its own skeleton to a target skeleton. A bone the target does not have falls
back to its nearest parent that the target has.

    remap.py MODEL OWN_SKELETON TARGET_SKELETON OUT
"""
import struct, sys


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


def bone_map(own, target):
    by_name = {name: i for i, (name, _) in enumerate(target)}
    result, missing = [], []
    for i, (name, parent) in enumerate(own):
        j = i
        while own[j][0] not in by_name and own[j][1] is not None:
            j = own[j][1]
        if j != i:
            missing.append(i)
        result.append(by_name.get(own[j][0], 0))
    return result, missing


def palettes(data, bone_count):
    """Bone lists of the meshes: (offset in file, count). A list is referenced by
    u32 offset, u16 count, u16 list number; the list numbers run from 0."""
    start, size = struct.unpack_from('<II', data, 16)
    found = {}
    for i in range(0, size - 8, 4):
        ptr, count, number = struct.unpack_from('<IHH', data, start + i)
        if not (0 < ptr < size - 2 * count and ptr % 2 == 0 and 1 <= count <= bone_count and number < 64):
            continue
        values = struct.unpack_from('<%dH' % count, data, start + ptr)
        if len(set(values)) == count and max(values) < bone_count and (count > 2 or number > 0):
            found.setdefault(number, []).append((start + ptr, count))
    for number, hits in found.items():   # a stray match is a single bone 0; the real list wins
        if len(hits) > 1:
            real = [h for h in hits if h[1] > 1]
            found[number] = real if len(real) == 1 else hits
    numbers = sorted(found)
    if numbers != list(range(numbers[0], numbers[0] + len(numbers))) or numbers[0] > 1 or any(len(v) != 1 for v in found.values()):
        raise SystemExit('bone lists not understood: %r' % {k: v for k, v in found.items()})
    return [found[n][0] for n in numbers]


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
