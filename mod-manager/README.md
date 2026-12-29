# Mod Manager

`ModManager.ps1` switches file mods on and off and keeps the game's own files safe.

- The **library** is one folder next to the game: `steamapps\common\LORWIN-mods\`. Every mod is a folder in
  it that holds the files as they lie in the game folder (`res\...`). A `mod.json` is optional:
  `{ "title": "...", "about": "...", "root": "sub\\folder", "order": 50 }`.
- Switching a mod on copies its files into the game. The first time a file of the game is replaced, the
  game's own file goes to `LORWIN-mods\_manager\original\`. Switching the mod off puts it back; files the
  mod added are removed.
- Two mods with the same file: the one applied later wins, and switching it off hands the file back to the
  earlier one.
- A file that something else changed since the manager wrote it is left alone and named in the output
  (`-Force` overrides).
- It refuses to work while the game runs. It runs no installers and does not patch the program file, so
  the split screen fix, the heap patch and ReShade's own setup stay manual steps.

```
powershell -ExecutionPolicy Bypass -File ModManager.ps1 list
powershell -ExecutionPolicy Bypass -File ModManager.ps1 enable 4k-enemies 4k-npc
powershell -ExecutionPolicy Bypass -File ModManager.ps1 disable 4k-npc
powershell -ExecutionPolicy Bypass -File ModManager.ps1 off        # every mod off, the game's files are back
powershell -ExecutionPolicy Bypass -File ModManager.ps1 verify
powershell -ExecutionPolicy Bypass -File ModManager.ps1 adopt NAME -From OLD-BACKUP-FOLDER
```

`adopt` registers a mod whose files are already in the game (copied by hand); `-From` names a folder with
`files\<game path>` = what was there before and `new-files.txt` = files the mod added.

`mods.json` is the list of mod pages the installer shows. It holds links only.

Tested on a made-up game folder: on, overlap of two mods, off, a file changed by hand, everything off,
adopt. Not yet used on a full game installation.
