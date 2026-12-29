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
- Other races are an experiment. The editor offers every folder in `races\<slot>\<name>\` as a race
  for an own hero, but enemy models do not fit the hero skeleton yet: an Uruk comes out badly
  distorted, a warrior of Carn Dûm nearly fits. [`tools/remap.py`](../tools/remap.py) renumbers the
  bones of a model for the hero skeleton, which fixes the arms; loose weapon parts and the hero's
  own clothes are still drawn. No race files are part of this repository.
