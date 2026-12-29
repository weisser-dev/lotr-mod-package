#!/usr/bin/env python3
"""lobby.py - show a picture of the own team in the lobby instead of the video with Farin, Andriel and Eradan.

  lobby.py ORIGINAL_frontend_background.s2.sdf PICTURE OUTDIR [TEXTURE]      (needs Pillow)

Writes below OUTDIR (same layout as the game folder):
  res/gui/frontend/_bin/pc64/frontend_background.s2.sdf   the lobby scene; its black cover becomes the picture
  res/gui/misc/_bin/pc64/lobby_team.s2.tex                the picture, 1920 x 1080, uncompressed RGBA
TEXTURE: other texture for the cover, such as gui\\frontend\\no_compress\\logo_aspyr; PICTURE '-' writes no .tex.
Undo: put the original .sdf back and delete the .tex. Seen in the game.
(The first version crashed the game: its .tex had pixels where the mip table belongs.)"""
import os, struct, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from names import Sdf
W, H = 1920, 1080

def tex(px, w, h, units=(1280, 720)):
    """.s2.tex, uncompressed RGBA, one mip level; units = size on the screen (the screen is 1280 x 720).
    Checked: from the pixels of logo_aspyr.s2.tex this gives the original file byte for byte.
      file 0    'pc', float 1.05, size of main, 8, 128 = start of main, 136 = start of the pixels in main
      main 0    head; +20 width, height u16; +28 mip levels u16; +32 place of the mip table; +96 bytes per line
      main 128  units; main 136 pixels; zeros up to a multiple of 128; mip table (size, place) = LAST 8 bytes"""
    assert len(px) == w * h * 4
    table = -(-(136 + len(px)) // 128) * 128
    a = struct.pack('<IfIIII', 0x6370, 1.05, table + 8, 8, 128, 136).ljust(128, b'\0')
    b = bytearray(136)
    struct.pack_into('<IIIIIHHII', b, 0, 0, 0, 32, 4, 64, w, h, 0x40001, 1)
    struct.pack_into('<IIII', b, 32, table, 0, 0, 128); struct.pack_into('<I', b, 96, w * 4)
    struct.pack_into('<II', b, 128, *units)
    return a + (bytes(b) + px).ljust(table, b'\0') + struct.pack('<II', len(px), 136)

def picture(img): return tex(img.convert('RGB').resize((W, H), Image.LANCZOS).convert('RGBA').tobytes(), W, H)

def scene(data, folder='gui\\misc', name='lobby_team', size=(1280, 720), scale=(1, 1), z=1):
    s = Sdf(data); d = bytearray(data); f3 = lambda o: struct.unpack_from('<3f', d, o)
    # value places of "BlackCover" in the scene LoopingLobbyVid (build 25804416)
    for o in (0x12d8, 0x1364, 0x13d4, 0x1414):
        assert f3(o) == (40.21875, 40.21875, 1), hex(o); struct.pack_into('<3f', d, o, *scale, 1)
    for o in (0x12e4, 0x1374, 0x13e4, 0x1424):
        assert struct.unpack_from('<4f', d, o) == (1, 1, 1, 0), hex(o); struct.pack_into('<f', d, o + 12, 1)
    for o in (0x12cc, 0x1358, 0x13c8, 0x1408):                  # place; the video lies at depth 0.5
        assert f3(o) == (0, 0, 1), hex(o); struct.pack_into('<f', d, o + 8, z)
    assert struct.unpack_from('<2f', d, 0x1328) == (32, 32)     # own size of the element, times scale = size on the screen
    struct.pack_into('<2f', d, 0x1328, *size)
    slot = (0x1318 - s.at) // 4; assert s.key(slot) == 'black' and s.key(slot + 1) == 'gui\\misc'
    new = b''; folder, name = folder.encode(), name.encode()
    for text, at in ((name, slot), (folder, slot + 1)):
        struct.pack_into('<I', d, s.at + 4 * at, s.toff + len(new))
        new += bytes(8) + text + b'\0'; new += bytes(-len(new) % 4)
    new += bytes(8); new += bytes(-len(new) % 16)
    # list of the resources this file needs: a third entry
    refs = sorted([(name, folder, 14, 2), (b'black', b'gui\\misc', 14, 2)], key=lambda r: r[1] + b'\\' + r[0]) + [(b'frontend_bg', b'video\\frontend_bg', 24, 4)]
    assert s.main == 0x180 and struct.unpack_from('<QQ', d, 0x80) == (16, 2)
    table = struct.pack('<QQ', 16, len(refs)); text = b''; base = 16 + 48 * len(refs)
    for name, path, kind, dep in refs:
        a = base + len(text); text += name + b'\0'; text += bytes(-len(text) % 4)
        b = base + len(text); text += path + b'\0'; text += bytes(-len(text) % 4)
        table += struct.pack('<QQQQIIQ', a, len(name) + 1, b, len(path) + 1, kind, dep, 0)
    d[s.at:s.at] = new
    struct.pack_into('<I', d, 8, len(d) - s.main); struct.pack_into('<I', d, s.main + 8, s.toff + len(new))
    table += text; table += bytes(-len(table) % 128)            # main starts on such a boundary and counts from itself
    d[0x80:s.main] = table; struct.pack_into('<I', d, 16, 0x80 + len(table))
    return bytes(d)

def main(a):
    if len(a) not in (3, 4): print(__doc__); return 1
    folder, name = (a[3] if len(a) == 4 else 'gui\\misc\\lobby_team').rsplit('\\', 1)
    out = [('res/gui/frontend/_bin/pc64/frontend_background.s2.sdf', scene(open(a[0], 'rb').read(), folder, name))]
    if a[1] != '-': out.append(('res/%s/_bin/pc64/%s.s2.tex' % (folder.replace('\\', '/'), name), picture(Image.open(a[1]))))
    for path, data in out:
        p = os.path.join(a[2], path); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(data); print(p, len(data))
    return 0

if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
