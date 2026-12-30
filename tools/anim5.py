#!/usr/bin/env python3
"""anim5.py: read AND write the tracks of a .s2.anim in place (formats: ../hero-editor/PREVIEW3D.md, animscale.py).
Usage: module for transplant.py, upright.py, hand.py, grip.py, ik.py and sleeve.py; not run by itself.
Track = dict(off, kind, hash, times [0..1], pos [(x,y,z)] or None, rot [(x,y,z,w)] or None, at_rng, at_pos, at_rot)."""
import math, os, struct, sys
R = os.path.join(os.environ.get('WITN_WORK', os.getcwd()), '')   # work folder, see figures.py
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import sklscale, animscale

class Anim:
    def __init__(self, path):
        self.path = path
        self.d = bytearray(path if isinstance(path, (bytes, bytearray)) else open(path, 'rb').read())
        self.start = struct.unpack_from('<I', self.d, 16)[0]
        self.m = memoryview(self.d)[self.start:]
        self.clips = {}
        self.order = []
        self.first = struct.unpack_from('<I', self.m, 0)[0]
        for c, (name, seconds, table, count) in enumerate(animscale.clips(bytes(self.m))):
            self.clips[name.lower()] = (seconds, table, count, self.first + c * 48)
            self.order.append(name.lower())
    def tracks(self, clip):
        seconds, table, count, _ = self.clips[clip]
        m, out = self.m, {}
        for i in range(count):
            off, _, h, _, _, kind = struct.unpack_from('<IIIIHH', m, table + i * 20)
            if not off:
                continue
            t = dict(off=off, kind=kind, hash=h, times=[0.0], pos=None, rot=None, at_rng=None, at_pos=None, at_rot=None)
            o = off
            if kind & 0x07:
                n = struct.unpack_from('<I', m, o)[0]
                t['times'] += [x / 65535.0 for x in struct.unpack_from('<%dH' % (n - 1), m, o + 4)]
                o += 4 + 2 * (n - 1)
            n = len(t['times'])
            if kind & 0x09:
                t['at_rng'] = o; o += 4
            if kind & 0x12:
                o += 4
            if kind & 0x08:
                t['at_pos'] = o; o += 6
            if kind & 0x20:
                t['at_rot'] = o; o += 8
            if kind & 0x10:
                o += 6
            if kind & 0x01:
                t['at_pos'] = o; o += 6 * n
            if kind & 0x04:
                t['at_rot'] = o; o += 8 * n
            if t['at_pos'] is not None:
                k = n if kind & 0x01 else 1
                rng = struct.unpack_from('<f', m, t['at_rng'])[0]
                raw = struct.unpack_from('<%dH' % (3 * k), m, t['at_pos'])
                t['pos'] = [tuple((raw[3 * j + a] / 32767.5 - 1) * rng for a in range(3)) for j in range(k)]
            if t['at_rot'] is not None:
                k = n if kind & 0x04 else 1
                r = []
                for v in struct.unpack_from('<%dQ' % k, m, t['at_rot']):
                    x, y, z = ((v >> s & 0x1fffff) / 1048576.0 - 1 for s in (0, 21, 42))
                    w = math.sqrt(max(0.0, 1 - x * x - y * y - z * z))
                    r.append((x, y, z, -w if v >> 63 else w))
                t['rot'] = r
            out[h] = t
        return out
    def put_pos(self, t, values):
        assert len(values) == len(t['pos'])
        rng = max(max(abs(x) for x in v) for v in values) or 1.0
        raw = [min(65535, max(0, int(round((x / rng + 1) * 32767.5)))) for v in values for x in v]
        struct.pack_into('<f', self.m, t['at_rng'], rng)
        struct.pack_into('<%dH' % len(raw), self.m, t['at_pos'], *raw)
    def put_rot(self, t, values):
        assert len(values) == len(t['rot'])
        out = []
        for q in values:
            n = math.sqrt(sum(x * x for x in q)) or 1.0
            x, y, z, w = (c / n for c in q)
            v = 0
            for s, c in zip((0, 21, 42), (x, y, z)):
                v |= min(0x1fffff, max(0, int(round((c + 1) * 1048576.0)))) << s
            if w < 0:
                v |= 1 << 63
            out.append(v)
        struct.pack_into('<%dQ' % len(out), self.m, t['at_rot'], *out)
    def save(self, path):
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        open(path, 'wb').write(bytes(self.d))

def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return (aw*bx + ax*bw + ay*bz - az*by, aw*by - ax*bz + ay*bw + az*bx, aw*bz + ax*by - ay*bx + az*bw, aw*bw - ax*bx - ay*by - az*bz)
def qinv(a): return (-a[0], -a[1], -a[2], a[3])
def qnorm(a):
    n = math.sqrt(sum(x * x for x in a)) or 1.0
    return tuple(x / n for x in a)
def qrot(q, v):
    x, y, z, w = qmul(qmul(q, (v[0], v[1], v[2], 0.0)), qinv(q)); return (x, y, z)
def qang(a, b):
    return math.degrees(2 * math.acos(min(1.0, abs(sum(x * y for x, y in zip(a, b))))))
def sample(times, values, t):
    if len(values) == 1:
        return values[0]
    k = 0
    while k + 2 < len(times) and times[k + 1] <= t:
        k += 1
    a, b = values[k], values[k + 1]
    span = times[k + 1] - times[k]
    f = 0.0 if span <= 0 else max(0.0, min(1.0, (t - times[k]) / span))
    if len(a) == 4:
        if sum(x * y for x, y in zip(a, b)) < 0:
            b = tuple(-x for x in b)
        return qnorm(tuple(x + (y - x) * f for x, y in zip(a, b)))
    return tuple(x + (y - x) * f for x, y in zip(a, b))

def skl(path): return sklscale.Skeleton(open(path, 'rb').read())

def fk(sk, tracks, t, root=False):
    """world (quat, place) per bone at time t; a bone without a track keeps its bind values.
    root=False: the root bone stays at its bind place (as the renderer does)."""
    out = [None] * sk.count
    for i in sk.order():
        b = sk.bones[i]
        q, p = b.quat, b.t
        tr = tracks.get(b.hash)
        if tr and (root or b.parent is not None):
            if tr['rot']: q = sample(tr['times'], tr['rot'], t)
            if tr['pos']: p = sample(tr['times'], tr['pos'], t)
        if b.parent is None:
            out[i] = (qnorm(q), tuple(p))
        else:
            pq, pp = out[b.parent]
            r = qrot(pq, p)
            out[i] = (qnorm(qmul(pq, q)), (pp[0] + r[0], pp[1] + r[1], pp[2] + r[2]))
    return out
def files(root):
    return {os.path.relpath(p, root): p for p in animscale.files(root)}
def mat(q):
    x, y, z, w = q
    return ((1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)), (2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)), (2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)))
