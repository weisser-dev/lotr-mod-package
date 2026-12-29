#!/usr/bin/env python3
"""sword.py FOLDER OUT      FOLDER = a warrior `-axe` folder (shoulder.py fix done), OUT = `<same>-sword`

The put-away weapon hangs on bone_r_shoulder_pad with its grip at the bone, in every set the same. That is right for
the two-handed axe (61 cm above the grip, 77 cm below). A two-handed sword has 132 cm above the grip, a one-handed
91 cm, so on the same place it stands far above the head. The bone has its own tracks per animation set, so the
place is moved down along the weapon in the sword sets only: 2hs by 37 cm, 1hw and 1hws by 30 cm. The lower end
then stays inside the span that shoulder.py checked for the axe (77 cm below the old grip). 2hw is not touched."""
import sys, os, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shoulder
from shoulder import *
SLIDE = {'2hs': 0.37, '1hw': 0.30, '1hws': 0.30}
def main(folder, out):
    if os.path.isdir(out): shutil.rmtree(out)
    shutil.copytree(folder, out, symlinks=True)
    G = shoulder.G; gz = (G[0][2], G[1][2], G[2][2]); sk = skl(out + '/skeleton.s2.skl'); lines = []
    for s, d in SLIDE.items():
        f = '%s/animations/%s/_bin/pc64/%s.s2.anim' % (out, s, s); real = os.path.realpath(f)
        if os.path.islink(f): os.remove(f); shutil.copy(real, f)
        for up in (os.path.dirname(f),):
            pass
        n, miss = set_tracks(out, sk, [s], lambda r, p: (r, tuple(p[k] - d * qrot(r, gz)[k] for k in range(3))))
        lines.append('%s: pad bone moved %.0f cm down the weapon in %d tracks (%d clips without a track keep the axe place)' % (s, 100 * d, n, miss))
    open(out + '/sword.tsv', 'w').write('\n'.join(lines) + '\n'); print(os.path.basename(out), '|', ' | '.join(lines))
if __name__ == '__main__': main(sys.argv[1], sys.argv[2])
