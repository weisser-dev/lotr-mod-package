# Changelog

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
