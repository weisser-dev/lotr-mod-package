# Installer

`LotrModInstaller.exe` is a small window in front of this repository:

- shows its version and the newest version in the repository, with a link to it,
- finds the game through Steam (or you choose the folder),
- **Paket laden / aktualisieren**: downloads this repository and copies `hero-editor`, `mod-manager` and
  `tools` into the mod library `steamapps\common\LORWIN-mods\`; your own heroes, figures and mods stay,
- lists the mods of the library with a tick box each; **Anwenden** switches them on and off through
  [`ModManager.ps1`](../mod-manager), which backs up every file of the game it replaces,
- **Alle Mods aus** puts the game's own files back,
- lists the pages of the mods of this package; download them there, then add the archive with
  **Mod aus ZIP** or **aus Ordner**.

It downloads nothing but this repository. Mods of other authors are never fetched for you.

Build it yourself with `build.cmd` (uses the C# compiler that ships with Windows, no other tools). The exe
is not signed, so Windows SmartScreen asks once before it starts. The window texts are German for now.
