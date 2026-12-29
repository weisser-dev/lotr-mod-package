"""The figures of the review: own files, refit options and the hero slots worth looking at.
Usage: not run by itself; build.py imports it. File places are below the work folder WITN_WORK (default: the
current folder), which holds skl/, models/, work2/src/, work3/ and work4/in/ made from your own game files."""
import os
R = os.path.join(os.environ.get('WITN_WORK', os.getcwd()), '')
S2, K = R + 'work2/src/', R + 'skl/'
def n2(p, f=None): return S2 + p + '/_bin/pc64/' + (f or p.split('/')[-1]) + '.s2.mdl'
ORC, URUK, CHAMP = K + 'enemies/orcs/skeleton/orc_skeleton.s2.skl', K + 'enemies/uruk_hai/skeleton/uruk_hai_skeleton.s2.skl', K + 'enemies/orcs_champ/skeleton/skeleton.s2.skl'
CARN, DW, TWIN = K + 'enemies/carn_dum/skeleton/carn_dum_skeleton.s2.skl', K + 'npc/dwarf_soldier/skeleton/dwarf_skeleton.s2.skl', K + 'npc/elladan_elrohir/skeleton/skeleton.s2.skl'
IN = R + 'work4/in/'
W, M, G = 'warrior', 'mage', 'ranger'
# name: (people, model, own skeleton, refit options, slots, first one = slot in the editor today)
FIG = {
 'Ork': ('orcs', n2('enemies/orcs/swordsman/orc_swordsman_ettenmoor'), ORC, '--hide 0-26', [W, G, M]),
 'Goblin': ('orcs', IN + 'goblin_swordsman_elite.s2.mdl', K + 'enemies/goblins/skeleton/goblin_skeleton.s2.skl', '--hide 0-28', [W, G]),
 'Azog': ('orcs', R + 'work3/in/ashen.s2.mdl', CHAMP, '--hide 0-18', [G, W]),
 'Bolg': ('orcs', IN + 'bonecrusher.s2.mdl', CHAMP, '--hide 0-14', [G, W]),
 'Gundabad-Krieger': ('orcs', IN + 'orc_defender_gundabad.s2.mdl', ORC, '--hide 0-27', [G, W]),
 'Uruk': ('orcs', IN + 'defender.s2.mdl', URUK, '--hide 0-13', [G, W, M]),
 'Uruk-Bogenschuetze': ('orcs', IN + 'uruk_archer_01.s2.mdl', URUK, '--hide 0-27', [G, W]),
 'Untoter-Krieger': ('undead', IN + 'undead_swordsman_01.s2.mdl', K + 'enemies/undead/skeleton/skeleton.s2.skl', '--hide 0-20', [G, W]),
 'Beschwoerer': ('undead', n2('enemies/undead_resurrector'), K + 'enemies/undead_resurrector/undead_resurrector.s2.skl', '', [M, G]),
 'Agandaur': ('carndum', R + 'models/agandaur.s2.mdl', K + 'npc/agandaur/agandaur.s2.skl', '--hide 5,7,8', [M, G]),
 'Hexenmeister': ('carndum', IN + 'carn_dum_mage.s2.mdl', CARN, '--hide 0-17', [M, G]),
 'Dunkler-Mensch': ('carndum', IN + 'carn_dum_swordsman.s2.mdl', CARN, '--hide 0-41', [G, W, M]),
 'Schwarzer-Reiter': ('carndum', IN + 'fellbeast_rider.s2.mdl', CARN, '--hide 0-33', [G, W, M]),
 'Reiter-Hauptmann': ('carndum', IN + 'fellbeast_captain.s2.mdl', CARN, '', [G, W, M]),
 'Frodo': ('hobbits', R + 'models/frodo.s2.mdl', K + 'npc/frodo/frodo.s2.skl', '', [W, G]),
 'Bilbo': ('hobbits', n2('npc/bilbo'), K + 'npc/bilbo/bilbo.s2.skl', '--hide 13-15', [W, G]),
 'Hobbit': ('hobbits', n2('npc/hobbits/adalgar_v2'), K + 'npc/hobbits/adalgar_v2/adalgar_v2.s2.skl', '', [W, G]),
 'Zwergen-Hauptmann': ('dwarves', n2('npc/dwarf_soldier/dwarf_captain'), DW, '', [W]),
 'Zwergen-Edelmann': ('dwarves', n2('npc/dwarf_soldier/dwarf_noble'), DW, '--hide 5-9', [W]),
 'Gloin': ('dwarves', n2('npc/gloin'), DW, '--hide 0-10', [W]),
 'Arwen': ('elves', R + 'models/arwen.s2.mdl', K + 'npc/arwen/arwen.s2.skl', '', [M]),
 'Elrond': ('elves', IN + 'elrond.s2.mdl', K + 'npc/elrond/elrond.s2.skl', '', [M, G]),
 'Radagast': ('elves', n2('npc/radagast'), K + 'npc/radagast/radagast.s2.skl', '', [M, G]),
 'Silanna': ('elves', n2('npc/rangers/silanna'), K + 'npc/rangers/silanna/silanna.s2.skl', '', [M, G]),
 'Legolas': ('elves', n2('npc/legolas'), K + 'npc/legolas/legolas.s2.skl', '--pair 3=59,4=53,5=63,6=50', [G]),
 'Elladan': ('elves', n2('npc/elladan_elrohir/elladan/model_no_cloth'), TWIN, '', [G]),
 'Elrohir': ('elves', n2('npc/elladan_elrohir/elrohir/model_no_cloth'), TWIN, '', [G]),
 'Halbarad': ('elves', n2('npc/rangers/halbarad'), K + 'npc/rangers/halbarad/halbarad.s2.skl', '', [G]),
}
SLOT = {W: ('dwarf', 'dwarf', 'body_dwarf'), M: ('female_skeleton', 'elf_female', 'body_elf_female'), G: ('male_skeleton', 'human_male', 'body_human_male')}
VIS = {W: {0}, M: set(), G: {0, 1, 2, 5, 6}}       # hero slots known to stay visible (mage: treat all as hidden)
COUNT = {W: 11, M: 15, G: 15}
def hero_skl(h): return K + 'players/%s/skeleton/skeleton.s2.skl' % SLOT[h][0]
