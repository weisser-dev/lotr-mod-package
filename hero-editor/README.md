# Hero Editor (early version)

A start menu in front of the game, in three screens:

- **Start**: play, create a new hero, quit.
- **Create a new hero**: class, name, origin, face, hair, hair colour, beard and eyes, with a
  picture of the chosen option if you have made the pictures. The hero is saved.
- **Choose your companions**: for each of the three places pick the original hero (Farin, Andriel,
  Eradan), the preset (Gimli, Gandalf, Aragorn; needs *Legends of the North*, which you download
  yourself) or one of your own heroes.

![menu](menu.jpg)

![create](create.jpg)

Controller: stick or d-pad to move, A or START to confirm, B back, LB/RB place, Y deletes an own
hero. Any connected controller works, so two players can set up their heroes together. Keyboard:
arrows, Enter, Esc, Del; a name can be typed. The menu texts are German for now.

Preview pictures are optional and not part of this repository: put your own screenshots into
`previews\<hero>.jpg` (own heroes: `previews\heroes\<name>.jpg`, options:
`previews\<warrior|mage|ranger>\<Skin|Hair|HairColor|FacialHair|Eyes>-<number from 0>.jpg`).
The game has its own appearance dialog; [`tools/luatool.py`](../tools/luatool.py) with
[`tools/example_wrap_bree.lua`](../tools/example_wrap_bree.lua) opens it in Bree, which is how the
option pictures were taken.

## How it works

The game stores twelve looks per hero in `res/entities/entitydefs/players/_bin/pc64/*.s2.sdf`;
look 0 is what a **new** hero starts with. The editor writes your choice there and copies the
original or preset model files of each hero into the game. `witn.exe` is not touched.

## Setup

1. Keep a copy of the unmodded game folder.
2. Put this folder next to the game folder (or into it).
3. Run once: `Setup.ps1 -Original <copy of the game> [-Legends "<...>\01 - INSTALL MOD"]`.
   It collects the original files of the three heroes and, if given, the preset files.
4. Run `Hook.ps1` once. It sets the Steam launch option of the game to
   `"<this folder>\start.cmd" %command%`, so the menu appears every time the game starts.
   `Hook.ps1 -Remove` undoes it. If the editor ever fails, the game starts as usual.

This repository contains only our own code: no game files and no files of other mods.

## Limits

- Applies to new heroes. An existing save keeps the look stored in it.
- The hero selection screen and the intro video of the game still show the original heroes.
- Tested on Steam build 25804416: Eradan with several faces and hair styles, Andriel with one
  own look, mixed teams, start through Steam. Not every value has been seen in the game yet.
- Other figures of the game on a hero slot. The editor offers every folder in
  `races\<slot>\<name>\` as a ready hero in the team screen and as a race for an own hero. Such a
  folder holds the figure's model at the path of the hero's body, made on your own machine from your
  own game files with the tools in [`tools/`](../tools):
  - [`refit.py`](../tools/refit.py) renumbers the bones for the hero skeleton and moves every vertex
    from the figure's bind pose to the hero's; `--hide` removes an enemy's dismemberment pieces.
  - [`slots.py`](../tools/slots.py) swaps mesh slots, because a hero's equipment hides body parts by
    slot number.
  - A `race.json` with look numbers that have no model hides the hero's own hair, beard and eyes; the
    hero's own small eye model copied over the start armour models hides the start clothes.
    `slots.py --hero warrior|mage|ranger` copies meshes that the start equipment would hide into
    new slots behind the hero's own. [`findskl.py`](../tools/findskl.py) finds the skeleton a model
    was made for.
  - Seen in the game on build 25804416, standing in the character screen: mage, swordsman and two
    riders of Carn Dûm, orcs of several kinds, a goblin, two Uruks, an undead warrior, the
    resurrector, Agandaur, Arwen, Elrond, his two sons, Legolas, Radagast, a woman of the rangers,
    Frodo, Bilbo, another hobbit, a dwarf captain and a dwarf noble.
  - Size comes from the slot's skeleton, not from the model: the warrior slot makes every figure
    dwarf-sized, the ranger slot human-sized. Large orcs therefore look squashed on the warrior and
    are built for the ranger slot instead; hobbits on the warrior slot have the right height but the
    dwarf's wide stance.
  - The mage's equipment hides more slots than the start gear suggests: a head in a low slot stays
    invisible until it is copied behind the hero's own slots (`slots.py MODEL OUT "5+18,6+19"`).
  - Seen moving in the first Fornost level (light and heavy attack, ranged shot, roll, skill, run)
    without torn or stretched meshes: sixteen of these figures. Fights against enemies, cutscenes
    and other armour are not checked yet.
  - Not working yet: Gloin (the game crashes while loading), Halbarad (black face), the barrow lord
    (game hangs).
  - Testing tip: after a crash, wait and close the crash reporter before the next start, or Steam
    answers "game already running". [`example_warp_fornost.lua`](../tools/example_warp_fornost.lua)
    wrapped around the Bree script with `luatool.py wrap` brings the party to Fornost 40 s after
    the start.
  - A texture pack can break a figure: "4K enemies" lost the cut-out of some textures (the orc
    shaman's robe shows light blocks). [`texalpha.py`](../tools/texalpha.py) finds such textures and
    copies the cut-out back from the game's own texture.
  - `"fixed": true` in `race.json` keeps the figure's look whatever is equipped: when the team is
    applied the editor replaces every armour model of that body type by the invisible one and keeps
    the game's models in `armour-original\<slot>`; they are put back when the slot gets another hero.
    Seen: the game runs with all armour of the three body types replaced, and the models come back.
    Not seen yet: putting on another piece in the game.
  - `"stats": { "str": 14, "int": 8, "agi": 9, "vit": 11 }` in `race.json` sets the base stats of a
    new hero (Strength, Will, Dexterity, Stamina; the original heroes have 42 points in total). The
    editor writes them into the hero definition of Steam build 25804416 and leaves any other build
    alone. [`sdftool.py`](../tools/sdftool.py) reads and patches the game's `.s2.sdf` definitions.
    Seen in the game: the orc's statistics page shows Strength 14, Dexterity 9, Stamina 11, Will 8.
  - Giving the slot the figure's own skeleton instead does not work (the figure collapses).
  No race files and no pictures from the game are part of this repository.

## Peoples, legends and templates

Every body in `races\<slot>\<name>\` has a `race.json`:

- `"volk"`: the people it belongs to (Ork, Hobbit, Elb, Carn Dûm ...). Creating a hero goes class, people, template, name, origin.
- `"legend": true`: a known figure, offered ready-made in the team screen. Every body is also a template for own heroes.
- `"names"`: suggested names; for a legend, up/down in the team screen picks one (Gorbag, Shagrat ...).
- `"stats"`, `"look"`, `"fixed"` as described above.

The name shown in the game (statistics page, messages) is rewritten in the game's interface text table
(`gui_tables.s2.sdf`); the game's own file is kept in `text-original\`. Spoken lines keep the old name.
Seen in the game: statistics page and summary show the chosen name (Gorbag, Uglúk, Agandaur).

## Live 3D figures

`export3d.py` converts a body from the player's own game files into a small package in `models3d\` (mesh, colour
textures, 40 poses of the game's character-select idle loop); `Viewer3D.ps1` shows it turning in the menu.
It needs a Python 3 (in `..\python\` or on the PATH); without it the menu falls back to pictures in `previews\`.
Formats and limits: [PREVIEW3D.md](PREVIEW3D.md). Seen working on the desktop for the figures, the three
original heroes and the three Legends presets; own heroes with a chosen face still use pictures.
