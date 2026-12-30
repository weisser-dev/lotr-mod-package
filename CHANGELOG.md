# Changelog

## 0.3.2 - 2026-12-30

- Two players on one screen tested with the new figures (Imyala's Widescreen Mod, virtual controllers): new section in
  the Hero Editor README.
- `campivot.py`: camera shift and height only while aiming (`aim2`), for tall figures that cover the crosshair in split
  screen. Seen on Azog, Bolg, Uruk, Mordor-Ork and Ork-Schamane.

## 0.3.1 - 2026-12-30

- In-game character menu: the heads of tall figures are in the picture. New `headpoint.py` moves the head point of the
  skeleton model; the editor keeps the game's original model (also on older setups). Seen on all ten tall
  figures.
- Start items: the shield is now an additional entry, so start gold and potions stay (seen with Bilbo, Frodo and Hobbit).
- Seen in the game, no longer pending: the hobbits' sword and shield, camera heights, Mordor-Ork's shield,
  Gimli's trousers, the hobbits' heads. Run `Setup.ps1` again after updating.

## 0.3.0 - 2026-12-30

- **Removed: Beschwoerer** (display fault; corrected models crashed the game). 27 figures and the three legends remain.
- New optional `startItems` in `race.json`: the hobbits start with a short sword and a shield (new games only; in-game
  check pending). Run `Setup.ps1` again after updating.
- Camera height follows the figure: new `campivot.py`. Seen in the game on Azog and Uruk; other heights pending.
- New `shield.py`: shield outside thick forearms. Seen on Uruk, Uruk-Bogenschuetze, Bolg, Azog; Mordor-Ork pending.
- Arwen: legs hidden under the dress. Elrond: new `sleeve2.py`, aiming fixed. Both seen in the game.
- Gimli: new `tuck.py` removes trousers above the coat hem (in-game check pending). `coat.py` is an unused variant.
- Editor: `times (ms)` line in `editor.log`, retry on locked text files.

## 0.2.6 - 2026-12-30

- docs: final test results of 2026-12-30 (`figures.md`, reliability and remaining faults in the Hero Editor README).
- Seen in the game since the last entry: own heroes can be edited and deleted; `grip.py` and `ik.py` with the final
  build.

## 0.2.5 - 2026-12-30

- Legends show their own title in the lobby (Gimli, Gandalf, Aragorn) instead of the standard hero's. Seen in the game.
- Gimli's and Gandalf's hair colour is written for hero and companion. Seen in the game.
- Name suggestions for a new own hero come from the chosen people.

## 0.2.4 - 2026-12-30

- `figures.md` filled from the game tests: per figure the tested weapon types, results and known issues.
- New reliability section in the Hero Editor README.
- Beschwoerer ships with the plain model and is listed with a known display fault.
- New `blond.py`: recolours a DXT1 hair texture; used for Legolas, whose hair read as bald. `texalpha.py` repairs
  missing cut-outs in replaced 4K textures (white edges on torn cloth). Tools only, no textures.

## 0.2.3 - 2026-12-30

- Figures with their own body no longer show a second pair of eyeballs above the head or on the face: the model the
  editor uses to hide the hero's armour pieces is now emptied first. Seen in the game (Bilbo, Elrond, Legolas).

## 0.2.2 - 2026-12-30

- The chosen look (face, hair, beard) is now also written into the AI companion definitions; before, a figure wore the
  original hero's hair and beard whenever it was a companion. Seen in the game. Run `Setup.ps1` again after updating.
- New `sleeve.py`: pulls floor-length sleeve drapes of wide-sleeved figures (Elrond, Arwen) to the arm line. Seen in the
  game; Elrond still shows smaller stiff cloth in block and attack.
- `grip.py` and `ik.py`: checked on part of the figures (Reiter-Hauptmann, Bilbo, Frodo).

## 0.2.1 - 2026-12-30

### Weapons in the hands on re-proportioned figures
- New `hand.py`: the game draws weapons and shield with the original hero's bind pose of the attach bones, so they
  floated up to 1 m from the hands of fitted figures. Seen in the game with all weapon types on Ork, Azog, Uruk,
  Ork-Schamane and Agandaur.
- New `grip.py` (two-handed axe and staff slide along the shaft) and `ik.py` (off hand reaches the weapon), both
  *experimental*.
- Recipe for building figures updated (`hero-editor/README.md`).

### Removed
- `axe.py`, `shoulder.py`, `sword.py`: the "back carry" rested on a misreading; the original game carries the relaxed
  two-hander in the hand at the hip.

## 0.2.0 - 2026-12-30

Parts marked *experimental* have not been confirmed in the game yet.

### Hero Editor
- Main menu: Spielen, Eigene Helden, Beenden; own-hero list and team screen. Editing and deleting own heroes is
  *experimental*.
- Terms Standardheld, Legende, Vorlage. A figure belongs to one class, a name appears only once in a team.
- Hero names rewritten in 83 text tables: lobby labels, subtitle speaker, callouts.
- Start weapons per figure (`weapons` in `race.json`), also shown in the menu preview. Other weapon types are being tested.
- Lobby picture of the own team, on by default for teams other than the three standard heroes.
- Intro skip, on by default for those teams; you cut the short video yourself.
- Figures in their own size with fitted skeletons and re-encoded animations; movement test passed without a crash
  (see `figures.md`).
- 3D preview: figures can hold weapons.

### Tools
- New: `build.py`, `figures.py` (figure builds), `anim5.py`, `transplant.py`, `upright.py` (human motion on the
  warrior slot, male motion on the mage slot, *experimental*), `axe.py`, `shoulder.py`, `sword.py` (long weapons on tall
  figures, *experimental*), `names.py`, `startweapons.py`, `lobby.py`, `bikcut.py`.
- `mdlscale.py` adapted to the flat `tools/` folder.

### Docs
- New `figures.md` with the class table; Hero Editor documentation rewritten.

## 0.1.0

First version: mod list, Hero Editor, model and skeleton tools, installer and Mod Manager.
