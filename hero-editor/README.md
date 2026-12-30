# Hero Editor

A start menu in front of the game: choose the team of three, manage your own heroes, play. The menu texts are German.
It works on the files of the game you own; this repository contains only our own code.

Status words used below: **seen** = seen working in the game or on the desktop; **experimental** = written and checked
against the files, but not confirmed in the game.

![menu](menu.jpg)

![create](create.jpg)

*(The two pictures show the first version of the menu.)*

![the own team in the game's lobby](lobby.jpg)

*The game's lobby with the picture of the chosen team (account name painted out).*

## The menu

- **Spielen** (play): pick the three companions, then start.
- **Eigene Helden** (own heroes): list, edit, create and delete your heroes.
- **Beenden** (quit).

Three terms:

- **Standardheld**: the game's own hero (Farin, Andriel, Eradan). Their names and titles stay as the game has them.
- **Legende**: a known figure offered ready-made (Gimli, Gandalf, Aragorn from *Legends of the North*, which you
  download yourself, or a figure whose `race.json` says `"legend": true`).
- **Vorlage**: the body an own hero is built on. An own hero has class, people, template, name, origin and, on the
  class's own body, face, hair, beard and eyes. The class of a saved hero is fixed.

One class per figure, and no name twice in a team: see [figures.md](../figures.md).

**Seen** with the controller: creating, editing, renaming and deleting own heroes, the class of a saved hero staying
fixed, no figure in two classes and no name twice in a team, and the menu returning after the game and starting it again
(four starts in a row). Keyboard and the start through Steam were seen with an earlier version of the menu.

| Screen | Controller | Keyboard |
|---|---|---|
| Main menu | up/down select, A or START confirm, B quit | arrows, Enter, Esc |
| Team (Wähle deine Gefährten) | LB/RB place, left/right figure, up/down legend name, A or START play, B back | Q/E, arrows, Enter, Esc |
| Own heroes | up/down select, A or START edit, X new, Y delete, B back | arrows, Enter, N or Insert, Del, Esc |
| Delete question | A or START yes, B no | Enter, Esc |
| Create / edit | up/down row, left/right change, A or START save, B cancel | arrows, Enter, Esc; letters and Backspace on the name row |
| Error shown | B | Esc |

Inside the game, RT + d-pad right cycles the hero you control. Heroes are chosen and created before the game starts,
not inside the running game. The menu is back the next time you start the
game, after the previous session has ended.

## Setup

1. Keep a copy of the unmodded game folder.
2. Put this folder next to the game folder (or into it), e.g. below
   `...\steamapps\common\`. The [installer](../installer) does this for you.
3. Run once: `Setup.ps1 -Original <copy of the game> [-Legends "<...>\01 - INSTALL MOD"] [-GimliFix <folder>]`.
   It collects the original files the editor replaces. A warning about the missing `intro-skip\...bik` is expected
   until you make that file (see below).
4. Optional: `HeroEditor.ps1 -Export3D` builds all 3D previews now.
5. Run `Hook.ps1` once. It sets the Steam launch option of the game to `"<this folder>\start.cmd" %command%`, so the
   menu appears at every start. `Hook.ps1 -Remove` undoes it. If the editor fails, the game starts as usual.

Problems are written to `editor.log` in this folder. The editor does not change the team while `witn.exe` runs.
A Steam update or "verify files" puts the game's files back.

## What happens when you press Spielen

Figure files, look and base stats are written first; then start weapons, start items, lobby picture, intro and names.
Each of the last five is logged and skipped if it fails; the game starts anyway. `editor.log` gets a `times (ms)` line
with the duration of each step, and a text file held by another program is tried again. `witn.exe` is not touched.

### Names (seen)

The chosen names replace Farin, Andriel and Eradan in the 83 text tables of the game that contain them (2846 text
cells). Seen in the game: lobby labels and titles (e.g. "- Gothmog - / Ork"), speaker names of the intro subtitles and
callouts. The originals are kept in `text-original\`. **Spoken audio keeps the original names**, and words such as
"Zwerg" inside sentences stay. The same is available on the command line: [`tools/names.py`](../tools/names.py).

### Start weapons per figure (seen)

```json
{ "weapons": { "w2_001": "axe2_orc_barbed", "xb_001": "xbow_orc_spiked" } }
```

in a figure's `race.json` gives its start items the look of another item. Damage, name and requirements stay. The
original table is kept in `weapons-original\`. Items per class: warrior `w2_001`, `xb_001`, `cinematic_axe`; mage
`st_003`, `cinematic_staff` (a warrior also `s1_002`, `w1_005`); ranger `s2_002`, `bw_002`, `cinematic_sword`. Looks: `tools/startweapons.py <file> --list`.

Seen in the game: the orc team starts with orc axe, orc crossbow, orc sabre and bow and the skull staff, and the menu
preview shows the same weapons. Other weapon types were tested per figure, see [figures.md](../figures.md).

### Other start items

```json
{ "startItems": { "right": "s1_002", "left": "sh_006" } }
```

in a figure's `race.json` changes what a **new** game starts with (`right`, `left`, `ranged`, each optional); a save keeps
its inventory. The hobbits use this for a short sword and a shield; start gold and potions stay (the shield is a tenth
entry of the start list, the loot table grows by 640 bytes). Items keep their normal names. Items without a level requirement: `s1_002` sword, `w1_005` axe, `s2_001` two-handed sword, `sh_006` shield,
`st_001` staff. The editor patches the start loot table (original in `weapons-original\`); run `Setup.ps1` again after
updating from an older version. Seen in the game with Bilbo, Frodo and Hobbit (Bilbo also as a companion); new games of all three
started with 252 gold (potions counted on Bilbo only).

### Lobby team picture (seen, on by default)

The heroes in the game's lobby are a **video**. For every team that is not the three standard heroes the editor shows a
still picture of the chosen figures in its place, at a common scale (a hobbit small, Agandaur tall), with the game's
labels beside them; the original scene is kept in `lobby-original\`. `"lobbyPicture": false` in `team.json` turns it
off. (Two earlier versions failed: a crash from a wrong mip table in the texture, then a 32 x 32 thumbnail from a
missed size field.)

### Skip the intro (seen, on by default)

The intro video shows the original heroes under the new names, so for teams other than the three standard heroes the
editor renames it to `*.bik.orig` and puts a short one in its place; the game then goes straight to Fornost with the
quest. `"skipIntro": false` in `team.json` turns it off, and the original comes back. The game needs a video there (the
end of the intro starts the first quest), so the short one is cut from your own file and is not shipped; **without that
file the option does nothing**. With Python 3, from the repository folder:

```
python tools\bikcut.py "<game>\res\video\cinematics\intro\_bin\pc64\trixie_igopen_cin_uncomp_052711.bik" ^
    hero-editor\intro-skip\trixie_igopen_cin_uncomp_052711.bik 30
```

(create the folder `hero-editor\intro-skip` first; 30 frames are one second of black picture).

## Own heroes and looks

The game stores twelve looks per hero in `res/entities/entitydefs/players/_bin/pc64/*.s2.sdf`; look 0 is what a **new**
hero starts with. The editor writes your choice there, and into the AI companion definitions
(`res/entities/entitydefs/allies/...`), so a figure also wears it when it is a companion (**seen**). An existing save
keeps the look stored in it. After updating from an older version, run `Setup.ps1` again (without it the editor tries to
keep the companion originals itself).

Preview pictures are optional and not part of this repository: your own screenshots in `previews\<hero>.jpg` (own
heroes: `previews\heroes\<name>.jpg`, figures: `previews\races\<name>.jpg`, options:
`previews\<warrior|mage|ranger>\<Skin|Hair|HairColor|FacialHair|Eyes>-<number from 0>.jpg`).

## Live 3D figures

`export3d.py` converts a body from your own game files into a small package in `models3d\` (mesh, colour textures, the
idle loop of the hero selection, optionally weapons in hand); `Viewer3D.ps1` shows it turning in the menu. It needs
Python 3 (in `..\python\` or on the PATH); without it the menu shows pictures. Formats and limits:
[PREVIEW3D.md](PREVIEW3D.md).

## Figures of the game on a hero slot

Every folder `races\<warrior|mage|ranger>\<name>\` is offered as a figure. It holds files at the paths of the game:

- the figure's model at the path of the hero's body,
- for a figure in its own size also `res\characters\players\<dwarf|female_skeleton|male_skeleton>\skeleton\...` (for
  tall figures with the skeleton model, see step 13 below) and
  `res\characters\players\<dwarf|elf_female|human_male>\animations\...` (about 30 MB),
- `race.json`: `volk` (people), `legend`, `names`, `title`, `stats`, `look`, `fixed`, `weapons`.

The editor copies these files and puts the originals back when the team changes (originals in `vanilla\<slot>\`).

- `"fixed": true` keeps the look whatever is equipped: every armour model of that body type is replaced by an invisible
  one, originals in `armour-original\<slot>`. Equipping another piece has not been tried in the game.
- `"stats": { "str": 14, "int": 8, "agi": 9, "vit": 11 }` sets the base stats of a new hero (seen).
- `"look"` with numbers that have no model hides the hero's own hair, beard and eyes.

**Seen** in the game (Fornost, no enemies): figures with fitted skeletons and re-encoded animations, with all weapon
types of their class. Results and faults per figure are in [figures.md](../figures.md). Cutscenes and doorways for
figures of 2.7 m are not checked.

## Two players on one screen

Tested with the new figures and Imyala's
[War in the North - Widescreen Mod](https://github.com/Imyala/LOTR-WITN-Legacy-Mod-Widescreen-Splitscreen) 1.9.5
(another author's mod, not part of this repository), set up with `--no-pad-pin`, and two virtual controllers.

**Joining:** in the lobby press START on the second controller, move left or right to a free hero, confirm with A on
both controllers, then START on the first controller and A. Player 1 has the left half, player 2 the right one, each
with its own HUD.

**What worked** (four runs):

- Standard heroes (Andriel, Eradan): each controller moves only its own hero; aiming, attacking and blocking work, and
  one player can be in the menu while the other plays.
- Bolg, Bilbo and Agandaur: Bilbo with sword and shield, framed head to feet; Bolg is cut at the lower legs.
- Azog, Elrond and Mordor-Ork.
- A fight in Fornost with Bolg, Bilbo and Agandaur: no crash, weapons stay in the hands, both players and the companion
  can be revived, the marker sits above a downed Bolg, and with all three down both restart at the checkpoint.

**Good to know:**

- Tall figures can cover the crosshair when aiming; see step 14 under
  [Build figures yourself](#build-figures-yourself).
- Changing the hero in the game does nothing with two players, and the pause menu has no entry for it (not tried with
  standard heroes).
- The character menu shows slots and items, but no figure (standard heroes too).
- Either player pauses both; the menu is always in the left half.
- The name above both heroes is the account name.
- A tall figure can fill the other player's half when that player stands close behind it.

**Not tested:** two real controllers, Uruk-Bogenschuetze as a player, Agandaur and Gundabad-Krieger aiming in split
screen, skills (level 1 heroes have none), chapters after Fornost, long sessions.

## Reliability

State of the game tests of 2026-12-30:

- **All 27 figures are OK with every weapon type a level-1 hero can use.** The three legends (Gimli, Gandalf, Aragorn)
  were tested, too. Details: [figures.md](../figures.md).
- **Changed afterwards and seen in the game**: camera height per figure, shield outside thick forearms, Arwen's legs,
  Elrond's sleeves when aiming, the hobbits' sword and shield, Gimli's trousers (lower legs and boots visible in eight
  dodge rolls), the in-game character menu with all ten tall figures, and a marker above a downed tall figure (seen on
  Agandaur, not on Azog or Bolg).
- **Back to the standard heroes** works: original names, titles, looks and the uncut intro. After the last tests all
  2873 kept hero files (954 + 957 + 962, including the skeleton models) and the start loot table were identical to the
  originals.
- **Menu**: create, edit, rename and delete own heroes, class lock, no figure or name twice, menu returns after the game
  and starts it again (four starts in a row).
- **One fight** in Fornost (Goblin, Agandaur, Uruk): no crash; weapons stayed in the hands in strikes, hits, falls and
  revivals; the new names appeared in subtitles and messages. In two block pictures the two-handed axe cannot be seen
  from behind (not explained; the block without enemies was fine).
- **Test starts** (driven by remote control): 30 loaded, 2 crashed (both with a rejected model of the removed
  Beschwoerer), 6 failed in the remote-control harness itself. In the last round no figure crashed the game; failed
  starts came from the test harness and a memory shortage on the test host caused by an unrelated job.
- Now and then the game shows its own "stopped responding" window although it has not hung; close it and play on.
- The one slow team preparation (64 s) was a stalled disk access in the test VM (Windows Storport event), not the editor.
- **Not tested**: finishers, fights with other figures, other armour (needs a higher level), a ranger with two one-handed
  weapons and a mage with a one-handed weapon (need skills), cutscenes after the start of Fornost, ceiling clearance of a raised
  camera in low doorways, longer play sessions.

## Build figures yourself

No figure, skeleton, animation or weapon file is shipped. You make them from your own game with the tools in
[`tools/`](../tools) (Python 3; `lobby.py` also needs Pillow). Extract the files you need from the game into a work
folder and point `WITN_WORK` at it (default: the current folder):

```
<WITN_WORK>/
  skl/            skeletons, paths as below res/characters (without _bin/pc64), e.g.
                  skl/players/<dwarf|female_skeleton|male_skeleton>/skeleton/skeleton.s2.skl
  work2/src/      figure models, paths as in the game below res/characters
  models/         frodo, arwen, agandaur models
  work3/in/       ashen.s2.mdl (Azog)
  work3/anim/     the hero animation folders: dwarf/, elf_female/, human_male/
  work4/in/       the other figure models named in figures.py
  work4/res/      textures for the previews
  t/vanilla/<warrior|mage|ranger>/   the slot's original hero: skeleton.s2.skl and
                                     animations/<set>/_bin/pc64/<set>.s2.anim (used by grip.py and ik.py)
<WITN_WORK>/../preview3d/work/res    hero textures
```

[`figures.py`](../tools/figures.py) lists each figure with its files, hidden meshes and possible classes.
In the commands below `SLOT` is `warrior`, `mage` or `ranger`, `HERO` the slot's original skeleton
(`dwarf`, `female_skeleton`, `male_skeleton`) and `FIG` the folder of the built figure.

**Steps 1 to 3** (fit the figure): `python3 tools/build.py Azog --slot warrior --kind fit --anims` writes model, fitted
skeleton and animations to `work4/out/Azog-warrior-fit/` (this is `FIG`), a preview to `work4/pkg/`, and the single
commands to `COMMANDS.txt`.

1. `sklscale.py HERO.skl FIG/skeleton.s2.skl --fit FIGURE.skl`: bone lengths of the figure (`--scale` with
   `mdlscale.py` first, `--pre` in `build.py`, to shrink a figure).
2. `refit.py MODEL FIGURE.skl FIG/skeleton.s2.skl FIG/<Name>.s2.mdl`: bind the model to that skeleton (`slots.py` moves
   meshes the equipment would hide).
   **2b** (wide-sleeved figures only, such as Elrond and Arwen): `sleeve.py fix FIG` pulls floor-length sleeve drapes
   to the arm line, in place; `sleeve.py measure FIG` shows how much cloth hangs far below the arms. Elrond:
   `sleeve.py fix FIG --keep 0.10 --share 0.06 --full 2`, then `sleeve2.py IN.s2.mdl OUT.s2.mdl FIG/skeleton.s2.skl`
   (shortens the drape beyond the wrist). `coat.py` is a variant for his coat that is not used. Arwen: her legs showed
   through the dress and are hidden with `meshtool.py hide IN OUT 5,6,20,21`.
3. `animscale.py HERO.skl FIG/skeleton.s2.skl HERO_ANIMS FIG/animations`: re-encode the clips.

4. **Motion transplant (experimental)**, only for hobbits on the warrior slot and for male mages:

   ```
   # hobbit: human motion on the warrior slot
   transplant.py DWARF.skl FIG/skeleton.s2.skl HUMAN_MALE.skl ANIMS/dwarf ANIMS/human_male OUT/animations \
       --upright rest --axe-shift 0.40
   # male mage: male motion on the mage slot
   transplant.py FEMALE.skl FIG/skeleton.s2.skl HUMAN_MALE.skl ANIMS/elf_female ANIMS/human_male OUT/animations \
       --slot mage --upright rest --thigh 0 --no-human character_select_idle_1,character_select_flare_1
   ```

   Copy model and `skeleton.s2.skl` of `FIG` into `OUT`; `OUT` is `FIG` from here on.
5. `sklscale.py --check HERO.skl FIG/skeleton.s2.skl`: the skeleton still matches the hero's bone set.
6. `hand.py fix FIG FIG-hand SLOT` (**seen**): the game draws weapons and shield through the bind pose of the
   **original** hero's attach bones, so on a re-proportioned figure they float up to 1 m from the hands. This gives the
   attach bones the hero's bind in `skeleton.s2.skl`. Always run it after a fit; model and animations are only linked.
7. **Camera height** (**seen** on Azog at 1.95 m and Uruk at 1.80 m): aim and walk camera follow the hero's original
   height. `campivot.py FIG-hand/skeleton.s2.skl FIG-hand/skeleton.s2.skl SLOT -z HEIGHT` (or `-k SHARE` of the way to
   the figure's height) moves the camera pivot; `hand.py` leaves this bone alone. Walking and aiming share one height:
   a free aim centre wins over seeing the feet. Heights used: Azog 1.95, Bolg 1.90, Uruk and Uruk-Bogenschuetze 1.80,
   Ork and Gundabad-Krieger 1.73, Ork-Schamane and Mordor-Ork 1.68, Reiter-Hauptmann 1.65, hobbits 1.13 (seen).
8. `grip.py fix FIG-hand SLOT` (**seen**): slides a two-handed axe or staff along its shaft where the hands sit
   past its end.
9. `ik.py fix FIG-hand SLOT` (**seen**): the off-hand arm reaches the weapon in held poses.
   With steps 6, 8 and 9 the figures were seen in the game with their weapons in the hands and no twisted arm.
10. `shield.py fix FIG-hand SLOT 0.015` (thick forearms only; `shield.py measure FIG-hand SLOT` shows the gap): moves
    the shield out of the forearm. **Seen** on Uruk, Uruk-Bogenschuetze, Bolg, Azog and Mordor-Ork.
11. Measure: `hand.py predict FIG-hand SLOT` (the weapon and shield bones must show 0 cm), `grip.py measure FIG-hand
   SLOT`, `ik.py measure FIG-hand SLOT`.
12. Install: `cp -rL FIG-hand` (unchanged files are links), copy model, `skeleton.s2.skl` and animations into
    `races\<slot>\<name>\` at the game paths listed above and add a `race.json`.
13. **Character menu** (**seen**, tall figures only): the in-game character menu scales its copy of the hero by the
    `head_center` point stored in the slot's skeleton **model**, so a tall figure's head is outside the picture.
    `headpoint.py OUT_RACES [NAME ...]` writes skeleton models with the point at the figure's head to
    `OUT_RACES\<slot>\<name>\res\...`; copy them into the figure folders. It reads the figures from
    `work5/out/<name>-<slot>-hand/` and the three original models as `sklmodel/<warrior|ranger|mage>.mdl` (from your own
    game, `human_skel_model.s2.mdl` and its counterparts), both below `WITN_WORK` (default: the current folder). The
    editor keeps the game's original model in `vanilla\<slot>\` before it first uses such a figure.

**Gimli (Legends preset, seen):** his trousers come through the coat skirt. `tuck.py IN.s2.mdl
OUT.s2.mdl DWARF.skl --from 0.36 --full 0.44 --factor 0.6 --cut 0.43` removes the triangles above the coat hem from your
own preset model.

**Textures (optional):** Legolas's hair read as bald, so `blond.py IN.s2.tex OUT.s2.tex` recolours his hair texture
(DXT1) and `--head` the painted scalp hair of the head texture. Put the results into the figure folder at their game
paths.
14. **Aim camera for the half screen** (two players only; **seen** on Azog, Bolg, Uruk, Mordor-Ork, Ork-Schamane): in
    split screen tall figures covered the crosshair. `campivot.aim2` writes a camera track into the aim clips, so only
    aiming changes; walking stays as after step 7. `x` moves sideways (minus: the figure moves left in the picture),
    `z` adds height, both in metres. Write to a new file, then replace the figure folder's animation with it:

    ```
    python3 -c "import sys; sys.path.insert(0, 'tools'); from campivot import aim2; aim2('IN.s2.anim', 'OUT.s2.anim', -0.30)"
    ```

    | Figure | Animation sets | x | z |
    |---|---|---|---|
    | Bolg | bow | -0.30 | 0 |
    | Uruk, Uruk-Bogenschuetze, Mordor-Ork | bow | -0.20 | 0 |
    | Azog (aims at 2.25 m, walks at 1.95) | bow | -0.35 | 0.30 |
    | Ork-Schamane | 2hw, dw | -0.34 | 0.30 |

    Azog's standing aim and strafe clips (dwarf rig) have no camera track, so the camera jumped on the first shot. Give
    them one by reusing the track of a skirt bone that has no vertices on the figure:
    `swap={c: 'bone_skirt_8_2' for c in ('ranged_idle', 'ranged_strafe_forward', 'ranged_strafe_left', 'ranged_strafe_right')}`.
    Lessons: a height in the skeleton's inverse bind matrix (step 7) always applies, a changed rest position does not; a
    clip without a camera track keeps the last value; looking up pitches the camera around the pivot behind the raised
    arm, hence Azog's extra height.

All commands are run as `python3 tools/<name>.py`. `findskl.py`, `meshtool.py`, `remap.py` and `texalpha.py` help to
check a new figure.

## Known limits

Remaining faults, the most visible first:

- Elrond's wide coat sides lift in light and heavy attacks.
- Bolg's head is above the picture edge when aiming.
- Azog's right hand is about 10 cm off the shaft end in the 2h axe block.
- Arwen shows no feet below the hem when running, seen from behind.
- Cosmetic: a black shadow under the orc shoulder plate (painted in the game's own texture); a dark opening at the
  Goblin's shoulder and a gap at the Reiter-Hauptmann's collar (not reproducible outside the game); Radagast's robe
  hides his feet; hobbits carry two-handed weapons low in one hand when relaxed; tiny gaps in the Zwergen-Hauptmann's
  skirt; Gimli's preview in the menu still shows the old dark patches at the thigh.
- Item names are not changed (the hobbits' start sword keeps its normal name), and start items apply to new games only.
- When creating a hero, the "Arwen" template suggests the name "Elladan"; the Azog and Bolg templates offer only one
  name.

Other limits:

- The lobby picture is a still picture; the figures in it do not move. With it turned off, the lobby video shows the
  original heroes.
- The team is chosen in the menu before the start; in the game you can only switch between its three heroes (alone; not with two
  players).
- Transplanted hobbit motion carries two-handed weapons in one hand in the relaxed stance.
- Companions keep the standard start stats of their slot; the editor's stats apply to the hero you control.
- Elrond and Arwen have ordinary wide sleeves instead of floor-length drapes.
- Spoken audio keeps the original names; words such as "Zwerg" inside sentences stay.
- Heroes cannot be created inside the running game; the menu returns after the game ends.
- The mage slot hides more meshes than its start gear suggests; `build.py` moves them behind the hero's own slots.
- Not working: Gloin (crash while loading), Halbarad (black face), the barrow lord (game hangs).
- Removed: Beschwoerer (head and hood far in front of the body; corrected models crashed the game while loading).
- A texture pack can lose the cut-outs of a figure (white edges on torn cloth, "4K enemies"): `tools/texalpha.py`
  repairs them.
- Tested on Steam build 25804416 only. Online play is not tested.
