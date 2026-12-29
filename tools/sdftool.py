#!/usr/bin/env python3
"""sdftool.py - reader / in-place patcher for Snowblind ".s2.sdf" definition files
(The Lord of the Rings: War in the North, PC 64-bit).

Usage:
    sdftool.py dump FILE [PATH] [--depth N] [--words WORDFILE] [--refs]
        Print the decoded tree.  Every line shows the file offset of the node
        record, the key, the value type and value, and for leaves the file
        offset of the 4-byte value slot ("@0x...").  PATH limits the output to
        one subtree (same syntax as for "set").  --words adds candidate names
        (one per line) for hash resolving, --refs also lists the reference table.

    sdftool.py set FILE OUT OFFSET_OR_KEY VALUE
        Patch ONE numeric value (float / int / bool) in place and write the
        result to OUT.  The file length never changes.
        OFFSET_OR_KEY is either the file offset of a value slot as printed by
        "dump" (0x... or decimal) or a key path.

    sdftool.py find FILE TEXT
        List all nodes whose key or value contains TEXT (case-insensitive).

Key paths:
    Components are separated by "/".  A component matches a node by its
    resolved name, by "#xxxxxxxx" (the raw 32-bit key hash), by a guessed alias
    (shown as "~alias" in the dump) or, for table rows / cells, by the string
    key.  "name[2]" picks the third match among siblings.  A path may start
    anywhere in the tree (suffix match) but must select exactly one leaf.
    Attribute records (attribute{name, value}) are addressed by attribute name.
    Examples:
        playerclass/~base_stats/str/value          (hero entity definition)
        playerclass/~health_per_level/1/Value
        gamecharacterstats/statlevel/value
        ~start_loot/warrior_dwarf/gold=2.52/quantity   (loottable)

File layout (all little endian; "main" = u32 at file offset 0x10):
    0x00  'pc\\0\\0'
    0x04  float 1.2 (format version)
    0x08  u32 size of main block (file size - main)
    0x0c  u32 8 = no reference table, 12 = reference table at 0x80
    0x10  u32 start of main (0x80 without reference table)
    0x14  u32 0x24, rest of the 128-byte header is zero
    0x80  optional reference table: u64 0x10, u64 count, count * 48 bytes
          (u64 name offset, u64 name length+1, u64 path offset, u64 path
          length+1, u32 resource kind, u32 dependency class, u64 0); offsets are
          relative to 0x80.
    main+0x00 u32 0, u32 0
    main+0x08 u32 offset of the value table (relative to main)
    main+0x0c u32 number of 4-byte value slots, main+0x10 u32 (same or +1)
    main+0x14 root node; nodes are 16 bytes:
          u32 key, u32 type, u32 x, u32 count
          container (type & 1): children are `count` consecutive nodes at
              (offset of this node + x)
          leaf: value is slot number x in the value table
              (file offset = main + value table offset + 4 * x)
          key: crc32 (zlib) of the lower-case name, or, if type & 0x1000, the
              slot number of a string (table row / column name).
    after the nodes: string pool; each string has an 8-byte zero prefix and
          is padded to 4 bytes; string slots hold (pool offset relative to
          main), pointing at the 8-byte prefix.
    then the value table, then a few u32 pointers to the root class names.

Leaf types (low 12 bits): 0x004 string, 0x008 int32, 0x010 float, 0x040 vec3,
    0x100 bool, 0x200 variant (2 slots), 0x400 UTF-16 string, 0x800 name hash.
"""
import struct
import sys
import zlib

T_CONTAINER = 0x001
T_STRING = 0x004
T_INT = 0x008
T_FLOAT = 0x010
T_VEC3 = 0x040
T_BOOL = 0x100
T_VARIANT = 0x200
T_WSTRING = 0x400
T_HASH = 0x800
F_STRKEY = 0x1000

TYPE_NAMES = {T_STRING: 'str', T_INT: 'int', T_FLOAT: 'float', T_VEC3: 'vec3',
              T_BOOL: 'bool', T_VARIANT: 'variant', T_WSTRING: 'wstr',
              T_HASH: 'hash'}
NUMERIC = (T_INT, T_FLOAT, T_BOOL)

# Names whose crc32 matched a key in the examined game files (verified by hash
# match only; see the report for how reliable each group is).
KNOWN_NAMES = """
_block_cooldown _boss _bow_status _camera_stance _capsule_radius_normal
_combat_player_ragdoll_adjust _context_gamepad_01 _dodge_cooldown
_generic_prompter_type _in_cutscene _invalid_target _movement_reset
_no_interrupt _player_dw_dmg_increase _ranged_accuracy _ranged_ammo
_ranged_ammo_max _ranged_charge_time _ranged_charged _ranged_visual_charges
_skill_data_war_tankmode_aggro _skill_mag_ranged_upgrade_charge
_skill_mag_ranged_upgrade_normal _skill_mag_sanctuary_duration
_skill_mag_sanctuary_ranged _skill_war_aoe_upgrade _skill_war_aoe_upgrade_rank
_sprint_duration _turret_ammo_count_check _turret_player_knocked_off
acceleration achievement_tracking action add addition addtype aggromodifier
aim aiming alignment all allylist ammo amount amulets and angle animation
anyrange approach arms arrow arrows attack_priority_medium attack_speed
attack_speed_ranged attacklevel attacktype attribute attributeis attributes
attributesdef autolock axe_1h axe_2h back back_left back_right bank behavior
block_chance block_cooldown blockbreaker blockchance blocking blockstatus
blunt_1h blunt_2h boots bot_command_callout_cooldown bow branch bubbleshield
callout_cue callout_help_disabled camera can_struggle canfire capes chance
class classname classskilllist climbing closest color combat_bank_name
combat_sound_prefix combat_zone command condition constant controller
conversation createbuff creator crit_attack current_behavior currentworld
dagger damagemin damagereduction damagescale damagestrength damagetype data
dead death_type debug_struggle_name default defaultinitial dependency
descriptions dest destination direction disabled display displayname
displaytext distance division downtime draw durabilitycost duration dwarf
dying_resurrected_effect dying_transto_resurrected eagle_attack_ready
eagle_attack_spawned eagle_error_invalid_here eagle_error_invalid_item
eagle_error_invalid_now eagle_error_invalid_target eagle_icon_active
eagle_target_ready eagle_tutorial_finished eagle_use_invalid earrings effects
elf enable enemy entity entry environmental equipment equipmentdamage
equipmentslot event explosion eyes facialhair facing faction factions filters
firearrow firestaff firing first flag flat flyingtext fov fromweapon front
gamecharacterstats gender getup global gloves gravity
group_target_size_requirement hair harpoon harpoon_stuck has_finisher hasbuff
hastarget height heightis heightmax heightmin helms heromode herotype human
idle impulse in_hero_mode inhand initiate interrupts invulnerability iscold
ispartydefeated isplayer items jewelry knocked_down layer left legs lifetime
loop magnitude male map_fragments mass melee message method model modifier
multiplication myself name near_ranged_attack_range net_fire networked
no_interrupt no_quiver no_sever normal_attack normalize not notarget nothing
offset one onhit only operator or orientation other owner pants parry
parrystatus passive physics pivot playanimation player player_dying
playerclass playergender playerlevel playerlist playerrace playerresurrect
playerscale playsound position positional potion prefix prompt pulled
quadruped quantity quiversize race raceskill radius rain random range ranged
ranged_aoe ranged_heavy ranged_projectile_base_speed rangemax rangemin rank
reaction remove repeater_no_strongreload_tutorial requirements resource
resources respawn_prompt_accepted responsibility reticle right rings rules run
scalar scaling script search secrets_found secrets_found2 secrets_prevfound
secrets_prevfound2 select setattributes setequipmentvisibility
setmodelvisibility setup_behavior sever_chance shake shield shields shirts
shoulders shy skill skill_attack skillequipped skills skillset skillslot
skilltable skin slot snap snow soundbankname sounds source specific speed
speed_normal spell spring sprint_cooldown staff starttime statement
status_effect stick strafe strength stronger_attack_test_strong
stronger_attack_test_weak struggle struggled_recently subfolder subtraction
suits sword_1h sword_2h target targeting team teammate teams text
this_action_cooling_down type useaimstrain1 vertical visible walk warpentity
waypoint waypointname weaponequipped weaponrange weapons weight withinviewport
world xbow zone
""".split()

# character_stats attribute names.  Each exists twice in the file, with two
# different unknown name prefixes.  The prefixes themselves were not found,
# only the crc32 state after them (crc32 is continued from that state), so the
# dump prints them as "statA:<name>" / "statB:<name>".
STAT_PREFIX_CRC = {'statA': 0xce6223b7, 'statB': 0xb35a2c56}
STAT_NAMES = """
agility armor autolock bonusdamage cooldown_reduction_class
cooldown_reduction_melee cooldown_reduction_ranged crit_dmg crit_dmg_melee
crit_dmg_ranged crit_drain crit_fill crit_fill_melee crit_fill_ranged crit_pts
damagereflect dodgechance headshot_dmg_mult health_shield healthregen hpleech
hpleech_melee hpleech_ranged intelligence mana_reduction_class
mana_reduction_melee mana_reduction_ranged manaleech manaleech_melee
manaleech_ranged manaregen maxhealth maxmana meleebonusdamage quiver_size
rangedbonusdamage skillcooldown speed strength vendordiscount vitality wear
xp_bonus_mult
""".split()

# Guessed aliases for keys whose real name is unknown.  They are NOT hash
# matches; the dump prints them with a leading "~".
ALIASES = {
    0xa64000a6: 'root',              # root node of every file
    0x9953d388: 'includes',          # list of included AttributesDef blocks
    0x3fa9745d: 'constants',         # attribute group that carries fixed values
    0x54f79169: 'variables',         # attribute group of runtime variables
    0xeac87b49: 'float',             # attribute value node, float
    0x44ca539f: 'bool',              # attribute value node, bool
    0xbbc505c2: 'int',               # attribute value node, int
    0xf739574c: 'string',            # attribute value node, string
    0xfff2546a: 'base_stats',        # playerclass: str/int/agi/vit/hpr/mr table
    0xb68928e2: 'health_per_level',  # playerclass: 40 rows, level -> value
    0x7f4e4164: 'power_per_level',   # playerclass: 40 rows, level -> value
    0x50002084: 'weapon_type_scale',  # playerclass: per weapon type factor
    0x09068ac8: 'skill_tree',        # playerclass: skill grid
    0x91882e5b: 'start_loot_key',    # playerclass: row key in loottable start table
    0x06432a06: 'race',              # playerclass: race string
    0x1f62647a: 'armor_looks',       # hero: boots/gloves/suits/helms/legs/shoulders
    0x04824a66: 'start_loot',        # loottable: starting inventory per hero
    0xff1c3040: 'xp_per_level',      # gamecharacterstats: level -> xp needed
    0x112336c0: 'monsters',          # monstats: hp/dam/exp per difficulty
}


def crc(name):
    return zlib.crc32(name.lower().encode('latin1', 'replace')) & 0xffffffff


class Node(object):
    __slots__ = ('off', 'key', 'type', 'x', 'count', 'kids', 'parent',
                 'voff', 'value', 'skey')

    @property
    def is_container(self):
        return bool(self.type & T_CONTAINER)

    @property
    def base(self):
        return self.type & 0xfff


class SDF(object):
    def __init__(self, data):
        self.d = d = data
        if d[:2] != b'pc' or len(d) < 0x94:
            raise ValueError('not a pc .s2.sdf file')
        self.version, self.msize, self.kind, self.main = struct.unpack_from('<fIII', d, 4)
        if self.main + self.msize != len(d):
            raise ValueError('header size fields do not match the file length')
        z0, z1, self.vtab, self.vcount, self.vcount2 = struct.unpack_from('<5I', d, self.main)
        self.vbase = self.main + self.vtab
        if self.vbase + 4 * self.vcount > len(d):
            raise ValueError('value table runs past the end of the file')
        self.names = {}
        self.nodes = []
        self.slot_users = {}
        self.root = self._walk(self.main + 0x14, None)

    # -- low level ---------------------------------------------------------
    def _cstr(self, rel):
        o = self.main + rel + 8          # skip the 8-byte string prefix
        e = self.d.find(b'\0', o)
        return self.d[o:e].decode('latin1')

    def _wstr(self, rel):
        o = self.main + rel + 8
        e = o
        while e + 1 < len(self.d) and self.d[e:e + 2] != b'\0\0':
            e += 2
        return self.d[o:e].decode('utf-16-le', 'replace')

    def _slot(self, idx):
        return struct.unpack_from('<I', self.d, self.vbase + 4 * idx)[0]

    def _walk(self, off, parent):
        d = self.d
        n = Node()
        n.off, n.parent, n.kids, n.voff, n.value, n.skey = off, parent, [], None, None, None
        n.key, n.type, n.x, n.count = struct.unpack_from('<4I', d, off)
        self.nodes.append(n)
        if n.type & F_STRKEY:
            p = self._slot(n.key) if n.key < self.vcount else 0
            n.skey = self._cstr(p) if 0 < p < self.msize else ''
        if n.is_container:
            for i in range(n.count):
                n.kids.append(self._walk(off + n.x + 16 * i, n))
            return n
        if n.x >= self.vcount:
            raise ValueError('node at 0x%x points outside the value table' % off)
        n.voff = self.vbase + 4 * n.x
        self.slot_users.setdefault(n.x, []).append(n)
        b = n.base
        raw = self._slot(n.x)
        if b == T_STRING:
            n.value = self._cstr(raw) if 0 < raw < self.msize else None
        elif b == T_WSTRING:
            n.value = self._wstr(raw) if 0 < raw < self.msize else None
        elif b == T_FLOAT:
            n.value = struct.unpack_from('<f', d, n.voff)[0]
        elif b == T_INT:
            n.value = struct.unpack_from('<i', d, n.voff)[0]
        elif b == T_VEC3:
            n.value = struct.unpack_from('<3f', d, n.voff)
        elif b == T_VARIANT:
            n.value = struct.unpack_from('<2I', d, n.voff)
        else:                             # bool, hash, unknown
            n.value = raw
        return n

    # -- names -------------------------------------------------------------
    def add_names(self, words):
        for w in words:
            w = w.strip()
            if w:
                self.names.setdefault(crc(w), w.lower())

    def harvest_names(self):
        """Use every string stored in the file itself as a name candidate."""
        words = set()
        for n in self.nodes:
            for s in (n.skey, n.value if isinstance(n.value, str) else None):
                if s:
                    words.add(s)
                    for part in s.replace('\\', ' ').replace(':', ' ').replace('.', ' ').split():
                        words.add(part)
        self.add_names(words)

    def hname(self, h):
        if h in self.names:
            return self.names[h]
        if h in ALIASES:
            return '~' + ALIASES[h]
        return '#%08x' % h

    def is_attr(self, n):
        """attribute{name=<hash>, <typed value>} record of an AttributesDef."""
        return (n.is_container and n.key == 0xfa7aeffb and len(n.kids) == 2
                and n.kids[0].base == T_HASH and not n.kids[1].is_container)

    def label(self, n):
        if n.type & F_STRKEY:
            return n.skey
        if self.is_attr(n):
            return self.hname(n.kids[0].value)
        return self.hname(n.key)

    def labels(self, n):
        """All spellings a path component may use for this node."""
        out = {self.label(n).lower()}
        if n.type & F_STRKEY:
            return out
        h = n.kids[0].value if self.is_attr(n) else n.key
        out.add('#%08x' % h)
        if h in self.names:
            out.add(self.names[h])
        if h in ALIASES:
            out.add('~' + ALIASES[h])
            out.add(ALIASES[h])
        return out

    def target(self, n):
        return n.kids[1] if self.is_attr(n) else n

    # -- formatting --------------------------------------------------------
    def fmt_value(self, n):
        b = n.base
        v = n.value
        if b == T_FLOAT:
            return '%.9g' % v
        if b == T_VEC3:
            return '(%.9g, %.9g, %.9g)' % v
        if b == T_HASH:
            return self.hname(v) if v in self.names else '#%08x' % v
        if b == T_VARIANT:
            return 'type=0x%x raw=0x%x' % v
        if b in (T_STRING, T_WSTRING):
            return 'null' if v is None else repr(v)
        if b == T_BOOL:
            return str(v)
        return str(v)

    def dump(self, n=None, depth=0, maxdepth=None, out=sys.stdout):
        n = n or self.root
        pad = '  ' * depth
        key = self.label(n)
        if n.type & F_STRKEY:
            key = '"%s"' % key
        if self.is_attr(n):
            t = n.kids[1]
            out.write('%06x  %sattr %s : %s = %s  @0x%x\n' % (
                n.off, pad, key, TYPE_NAMES.get(t.base, '0x%x' % t.base),
                self.fmt_value(t), t.voff))
            return
        if n.is_container:
            out.write('%06x  %s%s {%d}\n' % (n.off, pad, key, n.count))
            if maxdepth is None or depth < maxdepth:
                for k in n.kids:
                    self.dump(k, depth + 1, maxdepth, out)
            return
        out.write('%06x  %s%s : %s = %s  @0x%x\n' % (
            n.off, pad, key, TYPE_NAMES.get(n.base, '0x%x' % n.base),
            self.fmt_value(n), n.voff))

    def refs(self):
        if self.kind != 12:
            return []
        d = self.d
        marker, count = struct.unpack_from('<QQ', d, 0x80)
        res = []
        for i in range(count):
            no, nl, po, pl, kind, dep, zero = struct.unpack_from('<QQQQIIQ', d, 0x90 + 48 * i)
            res.append((d[0x80 + no:0x80 + no + nl - 1].decode('latin1'),
                        d[0x80 + po:0x80 + po + pl - 1].decode('latin1'), kind, dep))
        return res

    # -- path lookup -------------------------------------------------------
    def resolve(self, path):
        """Return the list of nodes selected by a key path."""
        comps = []
        for c in path.strip('/').split('/'):
            idx = None
            if c.endswith(']') and '[' in c:
                c, i = c[:-1].rsplit('[', 1)
                idx = int(i)
            comps.append((c.lower(), idx))

        def match_children(parent, comp):
            name, idx = comp
            hits = [k for k in parent.kids if name in self.labels(k)]
            if idx is not None:
                hits = hits[idx:idx + 1]
            return hits

        name0, idx0 = comps[0]
        starts = []
        if idx0 is None:
            starts = [n for n in self.nodes if name0 in self.labels(n)]
        else:
            for p in self.nodes:
                if p.is_container:
                    starts.extend(match_children(p, comps[0]))
        cur = starts
        for comp in comps[1:]:
            nxt = []
            for n in cur:
                if n.is_container and not self.is_attr(n):
                    nxt.extend(match_children(n, comp))
            cur = nxt
        return cur

    # -- patching ----------------------------------------------------------
    def patch(self, node, text):
        """Return new file bytes with the numeric leaf `node` set to `text`."""
        b = node.base
        if node.is_container or b not in NUMERIC:
            raise ValueError('refusing: node at 0x%x is not a numeric leaf (type 0x%x)'
                             % (node.off, node.type))
        users = self.slot_users.get(node.x, [])
        if len(users) != 1:
            raise ValueError('refusing: value slot %d is shared by %d nodes' % (node.x, len(users)))
        if b == T_FLOAT:
            new = struct.pack('<f', float(text))
        elif b == T_INT:
            new = struct.pack('<i', int(text, 0))
        else:
            if text.lower() not in ('0', '1', 'true', 'false'):
                raise ValueError('bool value must be 0/1/true/false')
            new = struct.pack('<I', 1 if text.lower() in ('1', 'true') else 0)
        out = bytearray(self.d)
        out[node.voff:node.voff + 4] = new
        return bytes(out)


def load(path, words=None):
    with open(path, 'rb') as f:
        s = SDF(f.read())
    s.add_names(KNOWN_NAMES)
    for tag, state in STAT_PREFIX_CRC.items():
        for w in STAT_NAMES:
            s.names.setdefault(zlib.crc32(w.encode(), state) & 0xffffffff, tag + ':' + w)
    s.harvest_names()
    if words:
        with open(words, 'r', errors='replace') as f:
            s.add_names(f.read().split('\n'))
    return s


def find_target(s, spec):
    """OFFSET_OR_KEY -> exactly one leaf node, or raise ValueError."""
    try:
        off = int(spec, 0)
    except ValueError:
        off = None
    if off is not None:
        hits = [n for n in s.nodes if not n.is_container and n.voff == off]
        if not hits:
            raise ValueError('0x%x is not the value slot of any leaf node '
                             '(use the "@0x..." offset printed by dump)' % off)
        return hits[0]
    hits = [s.target(n) for n in s.resolve(spec)]
    hits = [n for n in hits if not n.is_container]
    if len(hits) != 1:
        msg = 'key path selects %d leaves, need exactly 1' % len(hits)
        if hits:
            msg += ': ' + ', '.join('@0x%x' % n.voff for n in hits[:12])
        raise ValueError(msg)
    return hits[0]


def main(argv):
    if len(argv) < 3 or argv[1] not in ('dump', 'set', 'find'):
        sys.stderr.write(__doc__)
        return 2
    cmd = argv[1]
    args = argv[2:]
    words = None
    depth = None
    show_refs = False
    pos = []
    i = 0
    while i < len(args):
        a = args[i]
        if cmd != 'set' and a == '--words':
            words = args[i + 1]
            i += 2
        elif cmd != 'set' and a == '--depth':
            depth = int(args[i + 1])
            i += 2
        elif cmd != 'set' and a == '--refs':
            show_refs = True
            i += 1
        else:
            pos.append(a)
            i += 1
    try:
        s = load(pos[0], words)
        if cmd == 'dump':
            print('# %s: version %.2f, kind %d, main 0x%x (+0x%x), value table 0x%x, %d slots, %d nodes'
                  % (pos[0], s.version, s.kind, s.main, s.msize, s.vbase, s.vcount, len(s.nodes)))
            if show_refs:
                for j, (name, path, kind, dep) in enumerate(s.refs()):
                    print('# ref %3d kind %2d dep %d  %s\\%s' % (j, kind, dep, path, name))
            if len(pos) > 1:
                hits = s.resolve(pos[1])
                if not hits:
                    raise ValueError('path not found: ' + pos[1])
                for n in hits:
                    s.dump(n, 0, depth)
            else:
                s.dump(s.root, 0, depth)
        elif cmd == 'find':
            needle = pos[1].lower()
            for n in s.nodes:
                text = s.label(n) + ' ' + (s.fmt_value(n) if not n.is_container else '')
                if needle in text.lower():
                    chain = []
                    p = n
                    while p is not None:
                        chain.append(s.label(p))
                        p = p.parent
                    print('%06x  %s%s' % (n.off, '/'.join(reversed(chain)),
                                          '' if n.is_container else ' = %s  @0x%x' % (s.fmt_value(n), n.voff)))
        else:
            if len(pos) != 4:
                raise ValueError('usage: set FILE OUT OFFSET_OR_KEY VALUE')
            node = find_target(s, pos[2])
            new = s.patch(node, pos[3])
            assert len(new) == len(s.d)
            check = SDF(new)               # the patched file must still parse
            assert len(check.nodes) == len(s.nodes)
            with open(pos[1], 'wb') as f:
                f.write(new)
            after = [n for n in check.nodes if n.off == node.off][0]
            print('%s @0x%x (%s): %s -> %s, wrote %s (%d bytes, length unchanged)'
                  % (s.label(node.parent) + '/' + s.label(node) if node.parent else s.label(node),
                     node.voff, TYPE_NAMES[node.base], s.fmt_value(node),
                     check.fmt_value(after), pos[1], len(new)))
    except (ValueError, IndexError, OSError, struct.error) as e:
        sys.stderr.write('error: %s\n' % e)
        return 1
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main(sys.argv))
    except BrokenPipeError:
        # output was piped into head/less and closed early
        import os
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        sys.exit(0)
