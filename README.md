# lotr-mod-package

A curated mod list for **The Lord of the Rings: War in the North – Legacy Edition**
(German title: *Der Herr der Ringe: Der Krieg im Norden – Legacy-Version*, Steam app 2523770).

## Why

We play the game in local two-player split screen on a streamed gaming PC and wanted it to
look modern, feel a little darker and stay stable. This list is the set of mods that passed
our tests together, with the reason each one is in it. It contains **links only**: no game
files and no files of other authors. Please download every mod from its own page and support
the people who made it.

Tested on Steam build 25804416 with one and two controllers. Short sessions only so far;
later chapters and online play are not tested.

## The mods

| # | Mod | Author | Why it is in the package |
|---|---|---|---|
| 1 | [Widescreen and Splitscreen fix](https://github.com/Imyala/LOTR-WITN-Legacy-Mod-Widescreen-Splitscreen) | Imyala | Makes local split screen work. We run its setup with `--no-pad-pin`; with the default controller pinning the second player could not join on our machine. |
| 2 | [Legends of the North](https://www.nexusmods.com/lotrwarinthenorthle/mods/33) | Gowdzilla | Play as Aragorn, Gimli and Gandalf instead of Eradan, Farin and Andriel. |
| 3 | [Angmir's Services](https://www.nexusmods.com/lotrwarinthenorthle/mods/11) (Vanilla Mithril) | Draakaan | Better shop, mithril and elf-stone services. Version 2.1.0 was built for an older game build, so we carry its edits over to the current files. |
| 4 | [Respec Me Now](https://www.nexusmods.com/lotrwarinthenorthle/mods/19) | see mod page | Reset skill points while playing. |
| 5 | [The 4K Remaster We Deserve: Enemies](https://www.nexusmods.com/lotrwarinthenorthle/mods/17) | Ragnohr10 | 4K enemy textures. |
| 6 | [The 4K Remaster We Deserve: NPC](https://www.nexusmods.com/lotrwarinthenorthle/mods/16) | Ragnohr10 | 4K textures for non-player characters. |
| 7 | [The 4K Remaster We Deserve: Players and Equipment](https://www.nexusmods.com/lotrwarinthenorthle/mods/15) | Ragnohr10 | 4K heroes, armour and weapons. |
| 8 | [The 4K Remaster We Deserve: Trees and Grass](https://www.nexusmods.com/lotrwarinthenorthle/mods/22) | Ragnohr10 | 4K vegetation. |
| 9 | [ReShade](https://github.com/crosire/reshade) | crosire | Loads the post-processing effects below. |
| 10 | [Numenorean ReShade](https://www.nexusmods.com/lotrwarinthenorthle/mods/12) | see mod page | Sharper, higher-contrast picture; our "light" preset. |
| 11 | [DH_UBER_RT](https://github.com/AlucardDH/dh-reshade-shaders) | AlucardDH | Free screen-space ray tracing (global illumination, ambient occlusion, reflections) for our darker presets. |

Not installed yet, on our list: the [Environments](https://www.nexusmods.com/lotrwarinthenorthle/mods/18)
and [FX](https://www.nexusmods.com/lotrwarinthenorthle/mods/21) parts of the 4K remaster.

## Figures in their own size

A hero slot gives every figure the size of its hero: the warrior slot is dwarf sized, the ranger a man, the mage a woman.
Big orcs looked squashed there and hobbits stretched. A figure folder may therefore bring its own skeleton and animations:

1. `tools/sklscale.py HERO.skl OUT.skl --fit FIGURE.skl` gives the hero skeleton the bone lengths of the figure.
2. `tools/refit.py` binds the figure's model to that skeleton (`tools/mdlscale.py` shrinks a model first, if wanted).
3. `tools/animscale.py HERO.skl OUT.skl ANIMATIONS-IN ANIMATIONS-OUT` re-encodes the hero's clips for the new bone lengths.

The Hero Editor copies skeleton and animations together with the model and puts the originals back when the team changes.
Seen in the game (movement test in Fornost): Azog and Bolg at full size, hobbits at hobbit height, Agandaur, Arwen and
Elrond on the mage. The fitted Carn Dum summoner crashed while loading and stays on the plain hero skeleton.
Cutscenes, doorways and the camera for 2.7 m figures are not checked yet.

## Installer and Mod Manager

[`installer/`](installer) is a small Windows program (`LotrModInstaller.exe`, under Releases, or build it
with `build.cmd`): it finds the game, loads the Hero Editor, the Mod Manager and the tools from this
repository into a mod library next to the game, shows the mods of that library and switches them on and
off. [`mod-manager/`](mod-manager) does the work behind it: every file of the game a mod replaces is
backed up once and put back when the mod is switched off. Mods of other authors are never downloaded for
you; the installer lists their pages.

## Notes from our setup

- **Several 4K packs need more texture memory.** The game has a fixed 1 GB heap; see
  [WitN-HeapExpand](https://github.com/I-love-rings/WitN-HeapExpand) by I-love-rings for the
  background. We raise the same value to 2 GB.
- **Some 4K textures have small holes or no mipmaps** (dark spots turn transparent, grass
  flickers in the distance). We repair these locally before installing.
- **Legends of the North:** on our build Gimli needed his model in all skin slots, otherwise
  only head and hands were drawn.
- **ReShade depth** needs `RESHADE_DEPTH_INPUT_IS_REVERSED=0` and "copy depth buffer before
  clear operations" in this game.
- A Steam update or "verify files" removes file-based mods; install them again afterwards.

## Planned

A first version of the character editor is in [hero-editor](hero-editor/): pick your team of three from the original heroes,
presets such as Aragorn, Gandalf and Gimli, or heroes you build yourself.

## Legal

Unofficial fan project, not affiliated with the rights holders of the game or of
*The Lord of the Rings*. All mods belong to their authors.
