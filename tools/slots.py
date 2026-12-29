#!/usr/bin/env python3
"""Swap, move and copy the mesh slots of a model, and append new slots.

    slots.py MODEL OUT STEPS [--slots N]
    slots.py MODEL OUT --hero warrior|mage|ranger [--move] [--keep SLOTS]
    slots.py MODEL                    print which slot holds what

    STEPS, separated by commas, done from left to right:
      A=B   swap slot A and slot B (both must exist; the old behaviour)
      A>B   move the mesh of slot A to the empty slot B; A is left empty
      A+B   copy the mesh of slot A to the empty slot B; A keeps it as well
            (both slots then draw the same geometry)
    In A>B and A+B slot B may lie behind the last slot: the model then gets
    more slots. --slots N alone only appends empty slots up to N in all.
    STEPS may be '' with --slots.
    --hero: copy (with --move: move) every mesh that sits in a slot of the
    hero that is not known to stay visible to a new slot behind the hero's
    own slots, in slot order. Known to stay visible with the start gear:
    warrior 0; mage all but 4, 9, 13; ranger 0, 1, 2, 5, 6. (Warrior 4 to 10
    and ranger 7, 8 are not known either way - Adalgar with his body in 4, 5,
    6, 8 showed only his head - so they are treated as hidden. If such a slot
    is in fact drawn, a copied mesh is drawn twice in the same place.)
    --keep 9,13 leaves those slots alone (parts that should stay hidden).
    Meshes emptied by `meshtool.py hide` / `refit.py --hide` are left alone
    too. It prints the steps it uses.

Why. A hero's equipment hides body meshes by slot number (start gear: warrior
1,2,3; mage 4,9,13; ranger 3,4,9,10,11,12,13,14). Slots at or above the hero's
own slot count (warrior 11, mage 15, ranger 15) were never seen hidden. A
figure from elsewhere keeps other things in the hidden slots, and a figure
with fewer slots than the hero has no free visible slot to swap into. So:
append slots and put the meshes there, e.g. for the mage  4+15,9+16,13+17.

A+B or A>B? A+B leaves every old slot exactly as it was in a model that is
known to load; the only new things are more slots and two slots that share a
geometry. A>B leaves an empty slot behind. Empty slots are normal (the game's
own models have them, and Frodo runs on the warrior with slots 1,2,3 emptied),
but one model crashed the game while loading after its meshes were swapped
out of the mage's slots 4, 9 and 13 into empty ones (Radagast, 4=2,13=7,9=8).
The file was valid by everything this tool knows, so the cause is not known;
an empty slot 9 or 13 on the mage is the one combination no working figure
has. Use A+B for slots the game hides anyway.

Format facts used here (see meshtool.py for the rest)

  The mesh table (main+0xe8 ->) has lods * slots records of 84 bytes, detail
  level by detail level; slots is the u16 at main+0x13a, lods the u16 at
  main+0x146. Nothing else in the file is sized by the slot count: the group
  masks (main+0xe4) have 256 bits per group whatever the count, and the other
  tables (materials, textures, geometries, hard points at main+0xec, physics
  shapes at main+0xf0) are indexed by their own numbers.
  A mesh record owns blocks elsewhere in main and points to them:
     +16 part records, +20 u16 list (numbers of physics shapes, count at +58),
     +28 u32 material numbers (count u16 at +62), +32 cloth weights,
     +36 48 bytes, zero in the file (filled by the game at run time),
     +40 spheres of 16 bytes (count u16 at +66), +52 64 bytes: a 3x4 matrix and
     3 sizes, the box around the mesh.
  An empty slot has +16 = 0, no parts, vertex buffer 0xffff, but still its own
  +36 block and a +52 block (unit matrix, sizes 0). In NPC models its material
  list is absent (+28 = 0, count 0), in enemy models it has 8 entries.
  Swapping two whole records therefore keeps every pointer valid.

  Appending slots. The table cannot grow in place, so a new table is written
  at the end of main and main+0xe8 is pointed at it (the old table stays where
  it is, unused). A new empty slot is made like the empty slots of the NPC
  models, with its own +36 and +52 blocks. Main grows by a multiple of 128
  bytes; everything behind main moves back by that much. What lies behind main
  and who points at it (all offsets count from the start of main):
     vertex buffers        <- 8-byte entries (size, offset) at main+0x10 ->
                              (cloth buffers lie inside main and do not move)
     index table           <- main+0x18;  its entries (+4 offset) -> index lists
     shader table A, B     <- main+0x2c, main+0x34; entries (size, offset) ->
                              shader code; counts u16 at main+0x6c, main+0x6e
  These regions cover the file behind main without a gap in all 30 models that
  were looked at, and no other word of main holds one of their offsets.
  File header: u32 at 8 = file length minus start of main, u32 at 20 = size of
  main; both grow.
  A copy (A+B) is a second record with the same pointers but its own +36
  block. Whether the game accepts two slots with one geometry is NOT tested.
  Group masks (enemy models): bit k of a mask is slot k, for all detail
  levels (carn_dum_swordsman and orc_swordsman_ettenmoor only use bits below
  their slot count). The orc caster (21 slots) has bits 21 to 24 set in group
  1, the whole body: leftovers, it seems. Slots appended to it at 21 to 24
  therefore count as part of group 1. A moved or copied mesh takes its group
  bits along (A>B moves them, A+B sets them for B as well); a swap leaves the
  masks alone, as before.
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import meshtool
from meshtool import u16, u32

REC = 84
HEROES = {'warrior': (11, (0,)),               # own slot count, slots SEEN to stay visible with the start gear
          'mage': (15, (0, 1, 2, 3, 5, 6, 7, 8, 10, 11, 12, 14)),
          'ranger': (15, (0, 1, 2, 5, 6))}
MOST = 64                                    # the largest model seen has 48 slots


def put32(d, o, v): struct.pack_into('<I', d, o, v)
def put16(d, o, v): struct.pack_into('<H', d, o, v)


def behind_main(d):
    """Where the data behind main starts (offset from main) and the file
    offsets of every u32 that holds an offset into it."""
    m, size = struct.unpack_from('<II', d, 16)
    fields, starts = [], []
    t = m + u32(d, m + 0x10)
    for b in range(u16(d, m + 0x62)):                  # vertex buffers; cloth buffers are inside main
        if u32(d, t + b * 8 + 4) >= size:
            fields.append(t + b * 8 + 4)
    for head, count in ((0x18, 0x64), (0x2c, 0x6c), (0x34, 0x6e)):
        if not u32(d, m + head):
            continue
        if u32(d, m + head) < size:
            raise SystemExit('table 0x%x lies inside main: layout not understood' % head)
        fields.append(m + head)
        t = m + u32(d, m + head)
        for k in range(u16(d, m + count)):
            if u32(d, t + k * 8 + 4) < size:
                raise SystemExit('table 0x%x entry %d points into main: layout not understood' % (head, k))
            fields.append(t + k * 8 + 4)
    start = min(u32(d, f) for f in fields)
    if start != (size + 127) // 128 * 128:
        raise SystemExit('data behind main starts at 0x%x, expected 0x%x: layout not understood'
                         % (start, (size + 127) // 128 * 128))
    if u32(d, 8) != len(d) - m:
        raise SystemExit('file header: length field does not match the file')
    return start, fields


def grow(d, slots):
    """Give the model `slots` slots per detail level (more than it has).
    Returns the new file as a bytearray."""
    m, size = struct.unpack_from('<II', d, 16)
    old, lods = u16(d, m + 0x13a), u16(d, m + 0x146)
    if slots <= old:
        return bytearray(d)
    if slots > MOST:
        raise SystemExit('%d slots asked for; no model of the game has more than 48, this tool stops at %d'
                         % (slots, MOST))
    start, fields = behind_main(d)
    table = m + u32(d, m + 0xe8)
    if any(d[m + size:m + start]):
        raise SystemExit('the gap between main and the data behind it is not empty: layout not understood')
    add = bytearray()
    base = (size + 15) // 16 * 16                      # offset in main where the new data begins
    new_table = base
    add += bytes(lods * slots * REC)
    blocks = base + len(add)                           # then 112 bytes per new slot: +36 block, +52 block
    for lod in range(lods):
        for s in range(slots):
            at = (lod * slots + s) * REC
            if s < old:
                add[at:at + REC] = d[table + (lod * old + s) * REC:table + (lod * old + s + 1) * REC]
                continue
            b36 = base + len(add)
            add += bytes(48)
            b52 = base + len(add)
            add += struct.pack('<16f', 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0)
            put32(add, at + 36, b36)
            put32(add, at + 52, b52)
            put16(add, at + 68, 0xffff)
    new_size = base + len(add)
    new_start = (new_size + 127) // 128 * 128
    shift = new_start - start
    out = bytearray(d[:m + size]) + bytes(base - size) + add + bytes(new_start - new_size) + d[m + start:]
    for f in fields:                                   # tables behind main have moved themselves
        f2 = f + shift if f >= m + start else f
        put32(out, f2, u32(out, f2) + shift)
    put32(out, m + 0xe8, new_table)
    put16(out, m + 0x13a, slots)
    put32(out, 20, new_size)
    put32(out, 8, len(out) - m)
    assert len(out) == len(d) + shift
    return out


def record(d, lod, slot):
    m = u32(d, 16)
    return m + u32(d, m + 0xe8) + (lod * u16(d, m + 0x13a) + slot) * REC


def filled(d, slot):
    return bool(u32(d, record(d, 0, slot) + 16))


def group_bits(d, a, b, how):
    """how '>' : the group bits of slot a go to slot b; '+': b gets the bits
    of a too."""
    m = u32(d, 16)
    if not u32(d, m + 0xe4):
        return
    gt = m + u32(d, m + 0xe4)
    for g in range(u16(d, m + 0x138)):
        for mask in (gt + g * 68 + 4, gt + g * 68 + 36):
            bit = d[mask + a // 8] >> (a % 8) & 1
            d[mask + b // 8] = d[mask + b // 8] & ~(1 << (b % 8)) | bit << (b % 8)
            if how == '>':
                d[mask + a // 8] &= ~(1 << (a % 8))


def steps(d, text, slots=None):
    d = bytearray(d)
    m = u32(d, 16)
    lods = u16(d, m + 0x146)
    parsed = []
    for part in [p for p in text.split(',') if p.strip()]:
        how = next((c for c in '=>+' if c in part), None)
        try:
            a, b = (int(x) for x in part.split(how))
        except (ValueError, TypeError):
            raise SystemExit('step %r not understood: use A=B (swap), A>B (move) or A+B (copy)' % part)
        parsed.append((a, how, b))
    have = u16(d, m + 0x13a)
    need = max([slots or 0] + [b + 1 for a, how, b in parsed if how in '>+'])
    if slots is not None and slots < have:
        raise SystemExit('the model has %d slots already; slots cannot be taken away' % have)
    if need > have:
        d = grow(d, need)
        print('slots %d -> %d (main grew to 0x%x)' % (have, need, u32(d, 20)))
        have = need
    for a, how, b in parsed:
        if not (0 <= a < have and 0 <= b < have) or a == b:
            raise SystemExit('step %d%s%d: the model has slots 0 to %d%s'
                             % (a, how, b, have - 1, '; use %d>%d or %d+%d to append a slot' % (a, b, a, b)
                                if how == '=' and a < have <= b else ''))
        if how == '=':
            if not filled(d, a) and not filled(d, b):
                raise SystemExit('step %d=%d: both slots are empty' % (a, b))
            if not filled(d, a) or not filled(d, b):
                left = a if filled(d, a) else b
                print('note: %d=%d leaves slot %d empty. One model crashed the game after such swaps (see the '
                      'text at the top of slots.py); %d+%d keeps the mesh in both slots instead.'
                      % (a, b, left, left, b if left == a else a))
            for lod in range(lods):
                ra, rb = record(d, lod, a), record(d, lod, b)
                d[ra:ra + REC], d[rb:rb + REC] = d[rb:rb + REC], d[ra:ra + REC]
            continue
        if not filled(d, a):
            raise SystemExit('step %d%s%d: slot %d is empty, nothing to %s'
                             % (a, how, b, a, 'move' if how == '>' else 'copy'))
        if filled(d, b):
            raise SystemExit('step %d%s%d: slot %d already holds a mesh; a move or copy needs an empty slot '
                             '(use %d=%d to swap)' % (a, how, b, b, a, b))
        for lod in range(lods):
            ra, rb = record(d, lod, a), record(d, lod, b)
            if how == '>':
                d[ra:ra + REC], d[rb:rb + REC] = d[rb:rb + REC], d[ra:ra + REC]
            elif u32(d, ra + 16):                      # copy: same pointers, own run-time block
                own = u32(d, rb + 36)
                if not own:
                    raise SystemExit('slot %d has no block of its own at +36: not an empty slot as known' % b)
                d[rb:rb + REC] = d[ra:ra + REC]
                put32(d, rb + 36, own)
        group_bits(d, a, b, how)
    return d


def show(d):
    mdl = meshtool.Model(bytes(d))
    for s in range(mdl.slots):
        mesh = mdl.meshes[s]
        if not mesh['parts']:
            print('slot %2d  empty' % s)
            continue
        tris = sum(mdl.geoms[p['geom']][0] for p in mesh['parts'])
        ix = set(mdl.indices(s))
        z = [mdl.vertex(s, v)[0][2] for v in ix]
        print('slot %2d  geometry %-7s %5d triangles%s  height %.2f..%.2f m'
              % (s, ','.join(str(p['geom']) for p in mesh['parts']), tris,
                 ' (hidden by meshtool hide)' if len(ix) < 3 else '', min(z), max(z)))


def main(model, out, text, slots=None):
    d = steps(open(model, 'rb').read(), text, slots)
    mdl = meshtool.Model(bytes(d))                     # must still read
    open(out, 'wb').write(d)
    m = u32(d, 16)
    print('%s done in %d detail level(s); %d slots, filled: %s'
          % (text or 'no steps', u16(d, m + 0x146), mdl.slots,
             ','.join(str(s) for s in range(mdl.slots) if mdl.meshes[s]['parts'])))


def hero_steps(d, hero, move=False, keep=()):
    count, visible = HEROES[hero]
    m = u32(d, 16)
    have = u16(d, m + 0x13a)
    free = max(count, have)
    out = []
    mdl = meshtool.Model(bytes(d))
    for s in range(min(count, have)):
        if s not in visible and s not in keep and filled(d, s):
            if len(set(mdl.indices(s))) < 3:           # emptied by meshtool hide: nothing to show
                continue
            out.append('%d%s%d' % (s, '>' if move else '+', free))
            free += 1
    return ','.join(out)


if __name__ == '__main__':
    args = sys.argv[1:]
    slots = None
    if '--hero' in args:
        k = args.index('--hero')
        hero = args[k + 1]
        del args[k:k + 2]
        keep = ()
        if '--keep' in args:
            k = args.index('--keep')
            keep = meshtool.spec(args[k + 1], 256)
            del args[k:k + 2]
        move = '--move' in args
        args = [a for a in args if a != '--move']
        if hero not in HEROES or len(args) != 2:
            raise SystemExit(__doc__)
        text = hero_steps(open(args[0], 'rb').read(), hero, move, keep)
        print('steps for the %s: %s' % (hero, text or 'none needed'))
        main(args[0], args[1], text)
        sys.exit(0)
    if '--slots' in args:
        k = args.index('--slots')
        slots = int(args[k + 1])
        del args[k:k + 2]
    if len(args) == 1:
        show(open(args[0], 'rb').read())
    elif len(args) == 3 or (len(args) == 2 and slots):
        main(args[0], args[1], args[2] if len(args) == 3 else '', slots)
    else:
        raise SystemExit(__doc__)
