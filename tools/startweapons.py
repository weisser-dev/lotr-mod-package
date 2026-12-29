#!/usr/bin/env python3
"""startweapons.py - give single items another look in named_weapon_data.s2.stf (War in the North: Legacy Edition).

  startweapons.py ORIGINAL.stf OUT.stf w2_001=axe2_orc_barbed st_003=stf_orc_spiked ...
  startweapons.py ORIGINAL.stf --list [TEXT]     looks (column "graphic") and how many items use them

The look name must be used by at least one item already: only the cell (place and length of the text) is copied, the
file keeps its size. Damage, name and requirements of the item stay. The look -> model and icon table is
gamedata/items/loottable.s2.sdf (rows "<look>": filename, inventoryIcon, proxy)."""
import collections, struct, sys
B = 0x80
def main(a):
    if len(a) < 2: print(__doc__); return 1
    d = bytearray(open(a[0], 'rb').read()); q = lambda o: struct.unpack_from('<Q', d, B + o)[0]
    text = lambda o: bytes(d[B + struct.unpack_from('<Q', d, o)[0]:][:struct.unpack_from('<I', d, o + 8)[0]]).split(b'\0')[0].decode('utf-8')
    names = [text(B + q(0x20) + 24 * i) for i in range(q(0x28))]; g = names.index('graphic')
    rows = {}
    for i in range(q(0x38)):
        at, n = struct.unpack_from('<QI', d, B + q(0x30) + 16 * i); rows[text(B + at)] = B + at + 16 * g
    looks = {}; use = collections.Counter()
    for cell in rows.values(): t = text(cell); looks.setdefault(t, bytes(d[cell:cell + 16])); use[t] += 1
    if a[1] == '--list':
        for t in sorted(use): 
            if len(a) < 3 or a[2] in t: print(use[t], t)
        return 0
    for x in a[2:]:
        item, look = x.split('=')
        if item not in rows or look not in looks: print('unknown item or look:', x); return 1
        print(item, text(rows[item]), '->', look); d[rows[item]:rows[item] + 16] = looks[look]
    open(a[1], 'wb').write(d); return 0
if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
