#!/usr/bin/env python3
"""names.py - show other hero names in "War in the North: Legacy Edition" (Steam build 25804416).

  names.py GAME ORIG --warrior NAME --mage NAME --ranger NAME
                     [--title-warrior T] [--title-mage T] [--title-ranger T]
  names.py GAME ORIG --check          list what the files show now, changes nothing
  names.py GAME ORIG --restore        take the names out again
  names.py GAME ORIG --scan           search every .sdf below GAME/res for names (slow, finds files not in the list)

GAME  folder that contains res\\ (the game folder or a copy).
ORIG  folder for untouched originals, same layout (res\\...). A missing original is copied from GAME on the first run,
      but only when that file still shows the original names. An original is only read when the file in GAME was renamed
      by some other tool; it is never changed.
A name that is left out stays (or becomes again) the original one. Names: 1-32 characters.

How it works: all texts are UTF-16 strings in .s2.sdf tables. New strings are added between the string pool and the
value table and only the pointers of the changed cells are redirected, so longer and shorter names need no room. The
added block starts with a small list of the old pointers. Each run first takes that block out (this gives the file from
before, byte for byte) and then builds a new one: runs never pile up, and later changes of other tools inside the file
(looks, base stats, texts) survive, because the text always comes from the file in GAME itself.
Exit code: 0 = all right, 1 = wrong call, 2 = at least one file was skipped (see the messages)."""
import argparse, os, re, struct, sys

HEROES = ('warrior', 'mage', 'ranger')
OLD = {'warrior': 'Farin', 'mage': 'Andriel', 'ranger': 'Eradan'}
MAGIC = b'WITNNAME'
# rows whose cells ARE the name or title; they are set in every language (also Russian, Korean, Japanese, Chinese)
NAME_ROWS = {'character_name_dwarf': ('warrior', '%s'), 'character_name_elf': ('mage', '%s'), 'character_name_human': ('ranger', '%s'),
             'farin': ('warrior', '- %s -'), 'andriel': ('mage', '- %s -'), 'eradan': ('ranger', '- %s -')}
TITLE_ROWS = {'champion_erebor': 'warrior', 'loremaster_rivendell': 'mage', 'dunedain_ranger': 'ranger'}
ENTITY = {'res/entities/entitydefs/players/_bin/pc64/dwarf_male.s2.sdf': 'warrior',
          'res/entities/entitydefs/players/_bin/pc64/elf_female_mage.s2.sdf': 'mage',
          'res/entities/entitydefs/players/_bin/pc64/human_male_scout.s2.sdf': 'ranger',
          'res/entities/entitydefs/allies/defender/_bin/pc64/ally_defender.s2.sdf': 'warrior',
          'res/entities/entitydefs/allies/mage/_bin/pc64/ally_mage.s2.sdf': 'mage',
          'res/entities/entitydefs/allies/archer/_bin/pc64/ally_archer.s2.sdf': 'ranger',
          'res/entities/entitydefs/players_character_select/_bin/pc64/warrior_dwarf_male.s2.sdf': 'warrior',
          'res/entities/entitydefs/players_character_select/_bin/pc64/mage_elf_female.s2.sdf': 'mage',
          'res/entities/entitydefs/players_character_select/_bin/pc64/archer_human_male.s2.sdf': 'ranger'}
# file -> cells with Farin, Andriel, Eradan (all Latin languages) in the untouched build 25804416
FILES = {
    'res/cinematics/directors/athe/s02_sila/_bin/pc64/athe_s02_sila.s2.sdf': (0, 0, 14),
    'res/cinematics/directors/crndm/100_intro/_bin/pc64/crndm_100_intro.s2.sdf': (7, 0, 7),
    'res/cinematics/directors/crndm/280_aftermath/_bin/pc64/crndm_280_aftermath.s2.sdf': (7, 0, 0),
    'res/cinematics/directors/crndm/285_nobele/_bin/pc64/crndm_285_nobele.s2.sdf': (7, 0, 0),
    'res/cinematics/directors/elfs/s02_gloi/_bin/pc64/elfs_s02_gloi.s2.sdf': (21, 21, 21),
    'res/cinematics/directors/fore/s01_grof/_bin/pc64/fore_s01_grof.s2.sdf': (7, 0, 0),
    'res/cinematics/directors/gori/s01_gori/_bin/pc64/gori_s01_gori.s2.sdf': (14, 0, 0),
    'res/cinematics/directors/m005/pre_luin/_bin/pc64/m005_pre_luin.s2.sdf': (0, 0, 7),
    'res/cinematics/directors/m005/s01_halb/_bin/pc64/m005_s01_halb.s2.sdf': (0, 0, 14),
    'res/cinematics/directors/m012/s01_bele/_bin/pc64/m012_s01_bele.s2.sdf': (28, 28, 28),
    'res/cinematics/directors/m014/s01_elro/_bin/pc64/m014_s01_elro.s2.sdf': (15, 14, 7),
    'res/cinematics/directors/m045/pos_hado/_bin/pc64/m045_pos_hado.s2.sdf': (7, 0, 7),
    'res/cinematics/directors/m120/s01_bele/_bin/pc64/m120_s01_bele.s2.sdf': (7, 7, 7),
    'res/cinematics/directors/m125/s01_ella/_bin/pc64/m125_s01_ella.s2.sdf': (7, 7, 7),
    'res/cinematics/directors/m135/s01_angm/_bin/pc64/m135_s01_angm.s2.sdf': (7, 7, 7),
    'res/cinematics/directors/m135/s01_bilb/_bin/pc64/m135_s01_bilb.s2.sdf': (7, 7, 7),
    'res/cinematics/directors/m135/s01_frod/_bin/pc64/m135_s01_frod.s2.sdf': (7, 7, 7),
    'res/cinematics/directors/m135/s01_lego/_bin/pc64/m135_s01_lego.s2.sdf': (27, 21, 14),
    'res/cinematics/directors/m145/s01_arag/_bin/pc64/m145_s01_arag.s2.sdf': (0, 0, 7),
    'res/cinematics/directors/m150/pos_halb/_bin/pc64/m150_pos_halb.s2.sdf': (13, 7, 28),
    'res/cinematics/directors/m155/pos_dmal/_bin/pc64/m155_pos_dmal.s2.sdf': (0, 0, 7),
    'res/cinematics/directors/m235/s01_elrd/_bin/pc64/m235_s01_elrd.s2.sdf': (7, 7, 14),
    'res/cinematics/directors/m295/pos_elau/_bin/pc64/m295_pos_elau.s2.sdf': (0, 7, 0),
    'res/cinematics/directors/m295/pos_gand/_bin/pc64/m295_pos_gand.s2.sdf': (14, 21, 21),
    'res/cinematics/directors/m295/pos_gloi/_bin/pc64/m295_pos_gloi.s2.sdf': (28, 21, 14),
    'res/cinematics/directors/m300/pos_arag/_bin/pc64/m300_pos_arag.s2.sdf': (14, 21, 21),
    'res/cinematics/directors/m300/s01_arwe/_bin/pc64/m300_s01_arwe.s2.sdf': (21, 21, 21),
    'res/cinematics/directors/m300/s01_giml/_bin/pc64/m300_s01_giml.s2.sdf': (70, 14, 7),
    'res/cinematics/directors/m355/s01_ella/_bin/pc64/m355_s01_ella.s2.sdf': (7, 7, 7),
    'res/cinematics/directors/m440/s01_gwai/_bin/pc64/m440_s01_gwai.s2.sdf': (7, 7, 7),
    'res/cinematics/directors/m445/pos_elrd/_bin/pc64/m445_pos_elrd.s2.sdf': (7, 14, 7),
    'res/cinematics/directors/m445/pos_halb/_bin/pc64/m445_pos_halb.s2.sdf': (0, 7, 7),
    'res/cinematics/directors/m445/s01_bilb/_bin/pc64/m445_s01_bilb.s2.sdf': (7, 7, 7),
    'res/cinematics/directors/m450/pos_angm/_bin/pc64/m450_pos_angm.s2.sdf': (7, 7, 7),
    'res/cinematics/directors/m450/pos_bilb/_bin/pc64/m450_pos_bilb.s2.sdf': (21, 20, 22),
    'res/cinematics/directors/m455/pos_arwe/_bin/pc64/m455_pos_arwe.s2.sdf': (28, 21, 21),
    'res/cinematics/directors/m455/pos_elrd/_bin/pc64/m455_pos_elrd.s2.sdf': (35, 14, 7),
    'res/cinematics/directors/m465/s01_gori/_bin/pc64/m465_s01_gori.s2.sdf': (21, 7, 7),
    'res/cinematics/directors/m500/pos_anar/_bin/pc64/m500_pos_anar.s2.sdf': (0, 42, 0),
    'res/cinematics/directors/m585/s01_nord/_bin/pc64/m585_s01_nord.s2.sdf': (14, 7, 0),
    'res/cinematics/directors/m595/pos_buri/_bin/pc64/m595_pos_buri.s2.sdf': (7, 0, 0),
    'res/cinematics/directors/m595/pos_gloi/_bin/pc64/m595_pos_gloi.s2.sdf': (21, 7, 7),
    'res/cinematics/directors/m600/pos_bele/_bin/pc64/m600_pos_bele.s2.sdf': (0, 0, 6),
    'res/cinematics/directors/m600/pos_bilb/_bin/pc64/m600_pos_bilb.s2.sdf': (28, 27, 29),
    'res/cinematics/directors/m600/pos_elrd/_bin/pc64/m600_pos_elrd.s2.sdf': (7, 14, 14),
    'res/cinematics/directors/m700/pos_bele/_bin/pc64/m700_pos_bele.s2.sdf': (0, 0, 6),
    'res/cinematics/directors/m750/pos_arwe/_bin/pc64/m750_pos_arwe.s2.sdf': (21, 21, 21),
    'res/cinematics/directors/m750/pos_bilb/_bin/pc64/m750_pos_bilb.s2.sdf': (28, 27, 29),
    'res/cinematics/directors/m750/pos_elrd/_bin/pc64/m750_pos_elrd.s2.sdf': (7, 14, 14),
    'res/cinematics/directors/m900/pos_elrd/_bin/pc64/m900_pos_elrd.s2.sdf': (0, 7, 0),
    'res/cinematics/directors/m900/pos_urgo/_bin/pc64/m900_pos_urgo.s2.sdf': (21, 22, 20),
    'res/cinematics/directors/m910/pos_bele/_bin/pc64/m910_pos_bele.s2.sdf': (7, 7, 7),
    'res/cinematics/directors/m915/s01_nord/_bin/pc64/m915_s01_nord.s2.sdf': (0, 6, 7),
    'res/cinematics/directors/m920/pos_bilb/_bin/pc64/m920_pos_bilb.s2.sdf': (7, 7, 7),
    'res/cinematics/directors/miru/s01_arwe/_bin/pc64/miru_s01_arwe.s2.sdf': (14, 14, 14),
    'res/cinematics/directors/miru/s02_arwe/_bin/pc64/miru_s02_arwe.s2.sdf': (21, 14, 14),
    'res/cinematics/directors/miss/pos_luin/_bin/pc64/miss_pos_luin.s2.sdf': (7, 7, 7),
    'res/cinematics/directors/miss/s05_luin/_bin/pc64/miss_s05_luin.s2.sdf': (0, 0, 7),
    'res/cinematics/directors/miss/s07_luin/_bin/pc64/miss_s07_luin.s2.sdf': (0, 0, 7),
    'res/cinematics/directors/nrdnbd/280_bele-fall/_bin/pc64/nrdnbd_280_bele-fall.s2.sdf': (7, 7, 0),
    'res/cinematics/directors/resc/pos_glor/_bin/pc64/resc_pos_glor.s2.sdf': (7, 0, 7),
    'res/cinematics/directors/resc/s03_glor/_bin/pc64/resc_s03_glor.s2.sdf': (21, 21, 21),
    'res/cinematics/directors/true/s01_arwe/_bin/pc64/true_s01_arwe.s2.sdf': (21, 14, 14),
    'res/cinematics/directors/true/s02_arwe/_bin/pc64/true_s02_arwe.s2.sdf': (14, 14, 14),
    'res/cinematics/directors/true/s03_angm/_bin/pc64/true_s03_angm.s2.sdf': (7, 7, 7),
    'res/cinematics/directors/true/s03_arwe/_bin/pc64/true_s03_arwe.s2.sdf': (14, 14, 14),
    'res/cinematics/directors/wood/s01_glor/_bin/pc64/wood_s01_glor.s2.sdf': (7, 7, 7),
    'res/cinematics/directors/work/s02_buri/_bin/pc64/work_s02_buri.s2.sdf': (7, 0, 0),
    'res/entities/entitydefs/allies/archer/_bin/pc64/ally_archer.s2.sdf': (0, 0, 14),
    'res/entities/entitydefs/allies/defender/_bin/pc64/ally_defender.s2.sdf': (14, 0, 0),
    'res/entities/entitydefs/allies/mage/_bin/pc64/ally_mage.s2.sdf': (0, 14, 0),
    'res/entities/entitydefs/players/_bin/pc64/dwarf_male.s2.sdf': (14, 0, 0),
    'res/entities/entitydefs/players/_bin/pc64/elf_female_mage.s2.sdf': (0, 14, 0),
    'res/entities/entitydefs/players/_bin/pc64/human_male_scout.s2.sdf': (0, 0, 14),
    'res/entities/entitydefs/players_character_select/_bin/pc64/archer_human_male.s2.sdf': (0, 0, 7),
    'res/entities/entitydefs/players_character_select/_bin/pc64/mage_elf_female.s2.sdf': (0, 7, 0),
    'res/entities/entitydefs/players_character_select/_bin/pc64/warrior_dwarf_male.s2.sdf': (7, 0, 0),
    'res/gamedata/_bin/pc64/callouts_barrowdowns.s2.sdf': (13, 7, 19),
    'res/gamedata/_bin/pc64/callouts_generic.s2.sdf': (54, 35, 42),
    'res/gamedata/platform/_bin/pc64/gui_tables.s2.sdf': (49, 56, 57),
    'res/gamedata/platform/files/pc/_bin/pc64/gui_tables.s2.sdf': (49, 56, 57),
    'res/gui/frontend/_bin/pc64/frontend_hd.s2.sdf': (7, 7, 7),
    'res/video/cinematics/intro/_bin/pc64/trixie_igopen_cin_uncomp_052711.s2.sdf': (19, 40, 42),
}
WORD = re.compile(r'\b(Farin|Andriel|Eradan)(s|a|ie|em|owi)?\b')     # s: German/English genitive; rest: Polish cases
HERO = {v: k for k, v in OLD.items()}


class Sdf:
    def __init__(self, data):
        self.d = d = data
        if d[:4] != b'pc\0\0': raise ValueError('not an .s2.sdf file')
        self.main, = struct.unpack_from('<I', d, 16)
        size, = struct.unpack_from('<I', d, 8)
        if self.main + size != len(d): raise ValueError('unknown layout')
        self.toff, self.count = struct.unpack_from('<II', d, self.main + 8)
        self.at = self.main + self.toff
        if self.at + 4 * self.count > len(d): raise ValueError('value table outside the file')

    def slot(self, i): return struct.unpack_from('<I', self.d, self.at + 4 * i)[0]

    def key(self, i):                                       # narrow string, 8-byte prefix
        p = self.main + self.slot(i) + 8
        return self.d[p:self.d.index(b'\0', p)].decode('utf-8', 'replace')

    def wide(self, i):                                      # UTF-16 string, no prefix; pointer 0 = empty
        v = self.slot(i)
        if not v: return ''
        p = e = self.main + v
        while self.d[e:e + 2] != b'\0\0':
            e += 2
            if e >= self.at: raise ValueError('text without end')
        return self.d[p:e].decode('utf-16-le')

    def cells(self):
        """(slots of the texts: {slot: (row, language)}, all used slots)"""
        out, used, todo = {}, set(), [(self.main + 0x14, '')]
        while todo:
            o, row = todo.pop()
            k, kind, x, n = struct.unpack_from('<4I', self.d, o)
            if kind & 0x1000: used.add(k)
            if kind & 1:
                name = self.key(k) if kind & 0x1000 else row
                todo.extend((o + x + 16 * i, name) for i in range(n))
            else:
                used.add(x)
                if kind & 0x400: out[x] = (row, self.key(k) if kind & 0x1000 else '')
        return out, used


def strip(data):
    """The file without the block of an earlier run (unchanged when there is none)."""
    s = Sdf(data)
    p = data.rfind(MAGIC, s.main, s.at)
    if p < 0: return data
    toff, size, n = struct.unpack_from('<3I', data, p + 8)
    if s.main + toff != p or toff + size != s.toff: raise ValueError('damaged name block')
    d = bytearray(data)
    for i in range(n):
        slot, old = struct.unpack_from('<II', data, p + 20 + 8 * i)
        struct.pack_into('<I', d, s.at + 4 * slot, old)
    del d[p:p + size]
    struct.pack_into('<I', d, 8, len(d) - s.main)
    struct.pack_into('<I', d, s.main + 8, toff)
    return bytes(d)


def renamed(text, row, path, names, titles):
    hero = ENTITY.get(path)
    if hero and row in ('DefaultPlayerName', OLD[hero]):
        return names.get(hero, text)
    if row in NAME_ROWS:
        hero, form = NAME_ROWS[row]
        return form % names[hero] if hero in names else text
    if row in TITLE_ROWS:
        return titles.get(TITLE_ROWS[row], text)

    def one(m):
        hero = HERO[m[1]]
        if hero not in names: return m[0]
        new = names[hero]
        if m[2] == 's': return new + ('\u2019' if new[-1].lower() in 's\u00dfxz' else 's')
        return new                                          # Polish cases: the plain name
    return WORD.sub(one, text)


def build(data, path, names, titles):
    """(new file, changed cells); data must be a stripped file"""
    s = Sdf(data)
    cells, used = s.cells()
    new, texts = {}, {}
    for slot, (row, lang) in cells.items():
        old = s.wide(slot)
        text = renamed(old, row, path, names, titles)
        if text != old: texts[slot] = text
    if not texts: return data, 0
    patch = []
    for slot in sorted(texts):
        patch.append(slot)
        # the slot behind a pointer is its upper half; the files repeat the pointer there, so keep that form
        if slot + 1 not in used and slot + 1 < s.count and s.slot(slot + 1) == s.slot(slot): patch.append(slot + 1)
    if s.toff % 4: raise ValueError('value table not aligned')
    block = bytearray(20 + 8 * len(patch)) + bytes(8)
    where = {}
    for text in texts.values():
        if text in where: continue
        where[text] = s.toff + len(block)
        block += text.encode('utf-16-le') + b'\0\0'
        block += bytes(-len(block) % 4)
    block += bytes(8)
    block += bytes(-len(block) % 16)                        # keeps the alignment of the value table
    block[:20] = MAGIC + struct.pack('<3I', s.toff, len(block), len(patch))
    for i, slot in enumerate(patch): struct.pack_into('<II', block, 20 + 8 * i, slot, s.slot(slot))
    d = bytearray(data)
    for slot in patch:
        struct.pack_into('<I', d, s.at + 4 * slot, where[texts[slot if slot in texts else slot - 1]])
    d[s.at:s.at] = block
    struct.pack_into('<I', d, 8, len(d) - s.main)
    struct.pack_into('<I', d, s.main + 8, s.toff + len(block))
    return bytes(d), len(texts)


def hits(data):
    s = Sdf(data)
    n = dict.fromkeys(OLD.values(), 0)
    for slot in s.cells()[0]:
        for name in {m[1] for m in WORD.finditer(s.wide(slot))}: n[name] += 1
    return tuple(n[OLD[h]] for h in HEROES)


def read(p):
    with open(p, 'rb') as f: return f.read()


def write(p, data):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.new', 'wb') as f: f.write(data)
    os.replace(p + '.new', p)


def untouched(data, path):
    """does the file still show the original names? (other mods may change a few other texts)"""
    return all(have >= want * 0.8 for have, want in zip(hits(data), FILES[path]))


def source(game, orig, path):
    """the file without our names, from GAME if possible; keeps an original"""
    live = strip(read(os.path.join(game, path)))
    keep = os.path.join(orig, path)
    if untouched(live, path):
        if not os.path.exists(keep): write(keep, live)
        return live
    if os.path.exists(keep):
        data = strip(read(keep))
        if untouched(data, path): return data
    raise ValueError('was renamed by another tool and ORIG has no untouched copy')


def show(game, path):
    data = read(os.path.join(game, path))
    s = Sdf(data)
    p = data.rfind(MAGIC, s.main, s.at)
    n = struct.unpack_from('<I', data, p + 16)[0] if p >= 0 else 0
    print('%-9s Farin %3d  Andriel %3d  Eradan %3d  %s' % (('renamed' if n else 'original',) + hits(data) + (path,)))
    return hits(data)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('game'); a.add_argument('orig')
    for h in HEROES: a.add_argument('--' + h); a.add_argument('--title-' + h)
    for m in ('check', 'restore', 'scan'): a.add_argument('--' + m, action='store_true')
    a = a.parse_args()
    names = {h: getattr(a, h).strip() for h in HEROES if getattr(a, h)}
    titles = {h: getattr(a, 'title_' + h).strip() for h in HEROES if getattr(a, 'title_' + h)}
    if not (names or titles or a.check or a.restore or a.scan):
        print('nothing to do: give a name or --check / --restore / --scan'); return 1
    for t in list(names.values()) + list(titles.values()):
        if not 0 < len(t) <= 40 or any(ord(c) < 32 or c in '$%' for c in t): print('bad name:', repr(t)); return 1
    if a.scan:
        for folder, _, files in os.walk(os.path.join(a.game, 'res')):
            for f in sorted(files):
                if not f.endswith('.sdf'): continue
                p = os.path.join(folder, f); d = read(p)
                if not any(n.encode('utf-16-le') in d for n in OLD.values()): continue
                r = os.path.relpath(p, a.game).replace(os.sep, '/')
                if any(hits(d)): print('%-10s' % ('in list' if r in FILES else 'NOT listed'), *hits(d), r)
        return 0
    bad = done = cells = 0; left = [0, 0, 0]
    for path in FILES:
        live = os.path.join(a.game, path)
        try:
            if a.check:
                left = [x + y for x, y in zip(left, show(a.game, path))]; continue
            data, n = source(a.game, a.orig, path), 0
            if not a.restore: data, n = build(data, path, names, titles)
            Sdf(data).cells()                               # must still parse
            if data != read(live): write(live, data); done += 1
            cells += n
        except (OSError, ValueError, IndexError, struct.error) as e:
            bad += 1; print('SKIPPED', path, '-', e)
    if a.check: print('text cells left: Farin %d, Andriel %d, Eradan %d' % tuple(left))
    else: print('%d files written, %d unchanged, %d skipped, %d text cells renamed' % (done, len(FILES) - done - bad, bad, cells))
    return 2 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
