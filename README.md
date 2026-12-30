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

## Hero Editor

[hero-editor/](hero-editor/) is a start menu in front of the game: pick your team of three from the standard heroes,
legends such as Gandalf, Aragorn and Gimli, other figures of the game or heroes you build yourself, each in one class
([figures.md](figures.md)). The chosen names appear in the game's texts, figures start with their own weapons, the lobby
shows a picture of the team and the intro can be skipped (all seen in the game). Figures can have their own size with
fitted skeletons and re-encoded animations. On re-proportioned
figures the weapons sit in the hands again (`hand.py`, seen). All 27 figures were OK in the game with every weapon
type a level-1 hero can use; motion transplant is experimental. The figures were also played
[with two players on one screen](hero-editor/README.md#two-players-on-one-screen); the [Hero Editor README](hero-editor/README.md) has the details, the known limits and explains how to build
figures from your own game files. Changes: [CHANGELOG.md](CHANGELOG.md).

![the own team in the game's lobby](hero-editor/lobby.jpg)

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

## Legal

Unofficial fan project, not affiliated with the rights holders of the game or of
*The Lord of the Rings*. All mods belong to their authors.
