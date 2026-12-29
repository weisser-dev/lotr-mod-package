#!/usr/bin/env python3
"""mdlscale.py MODEL OUT FACTOR   make a model uniformly smaller or larger (about the floor point between the feet).

Every vertex position is multiplied by FACTOR; bone lists, weights, normals, tables and file length stay.
The model then belongs to its own skeleton scaled by the same factor:
    sklscale.py OWN.skl OWN-scaled.skl --scale FACTOR --ground keep
Use: refit.py only moves the joints to the hero's places, the flesh around them keeps its thickness. A 2.7 m orc on
a 2 m skeleton therefore gets short limbs of full thickness (squashed). Scaled first, its thickness fits the new
length. Bounds, mesh spheres and boxes, hard points and physics shapes keep their old (larger) values."""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import meshtool
def main(src, out, f):
    data = bytearray(open(src, 'rb').read()); mdl = meshtool.Model(bytes(data)); n = 0
    for vb in mdl.vbs:
        if vb['stride'] < 28:
            continue
        for v in range(vb['count']):
            o = vb['start'] + v * vb['stride']
            struct.pack_into('<3f', data, o, *[x * f for x in struct.unpack_from('<3f', data, o)]); n += 1
    open(out, 'wb').write(data); print('%d vertices times %g' % (n, f))
if __name__ == '__main__':
    if len(sys.argv) != 4: raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2], float(sys.argv[3]))
