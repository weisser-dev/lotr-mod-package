# Collects what the Hero Editor needs, from files the player already has. Nothing is downloaded.
#   -Original  folder with the unmodded game (a copy made before installing mods)
#   -Legends   "01 - INSTALL MOD" folder of Legends of the North (optional: presets Aragorn, Gimli, Gandalf)
#   -GimliFix  optional folder with fixed Gimli skin models (same layout as the game)
param([Parameter(Mandatory)][string]$Original, [string]$Legends, [string]$GimliFix)
$ErrorActionPreference = 'Stop'
$slots = @{ warrior = @{ match = 'players\\dwarf\\|armor\\dw_'; def = 'dwarf_male'; ally = 'defender\_bin\pc64\ally_defender'; preset = 'Gimli' }
            mage    = @{ match = 'players\\elf_female\\|armor\\hf_mag|weapons\\staff_|res\\audio'; def = 'elf_female_mage'; ally = 'mage\_bin\pc64\ally_mage'; preset = 'Gandalf' }
            ranger  = @{ match = 'players\\human_male\\|armor\\em_ar|armor\\hm_ar'; def = 'human_male_scout'; ally = 'archer\_bin\pc64\ally_archer'; preset = 'Aragorn' } }
function Put($from, $to) { New-Item -ItemType Directory -Force (Split-Path $to) | Out-Null; Copy-Item -LiteralPath $from $to -Force }
$rel = @(); foreach ($p in $Legends, $GimliFix) { if ($p) { $r = (Get-Item -LiteralPath $p).FullName; $rel += Get-ChildItem -LiteralPath $r -Recurse -File | ForEach-Object { $_.FullName.Substring($r.Length + 1) } } }
foreach ($s in $slots.Keys) { $n = 0; $m = 0
  $def = "res\entities\entitydefs\players\_bin\pc64\$($slots[$s].def).s2.sdf"; Put "$Original\$def" "$PSScriptRoot\vanilla\$s\$def"
  $ally = "res\entities\entitydefs\allies\$($slots[$s].ally).s2.sdf"; Put "$Original\$ally" "$PSScriptRoot\vanilla\$s\$ally"   # the same hero as AI companion
  foreach ($r in ($rel | Select-Object -Unique | Where-Object { $_ -match $slots[$s].match })) {
    Put "$Original\$r" "$PSScriptRoot\vanilla\$s\$r"; $n++
    foreach ($p in $Legends, $GimliFix) { if ($p -and (Test-Path -LiteralPath "$p\$r")) { Put "$p\$r" "$PSScriptRoot\presets\$($slots[$s].preset)\$r"; $m++ } } }
  # bodies in races\ may replace more files of a hero (its skeleton and animations): keep the originals of those too
  $x = 0; foreach ($body in Get-ChildItem "$PSScriptRoot\races\$s" -Directory -ErrorAction SilentlyContinue) {
    foreach ($f in Get-ChildItem $body.FullName -Recurse -File -Exclude race.json, race.off) { $r = $f.FullName.Substring($body.FullName.Length + 1)
      if (-not (Test-Path -LiteralPath "$PSScriptRoot\vanilla\$s\$r") -and (Test-Path -LiteralPath "$Original\$r")) { Put "$Original\$r" "$PSScriptRoot\vanilla\$s\$r"; $x++ } } }
  "{0,-8} {1} original files, {2} preset files" -f $s, ($n + 2 + $x), $m }
$left = @($rel | Select-Object -Unique | Where-Object { $r = $_; -not ($slots.Values | Where-Object { $r -match $_.match }) }); if ($left) { "WARNING, in no slot: $($left -join ', ')" }
# untouched originals of the files the editor patches (it replaces them itself when a mod or game update changes the game's file)
foreach ($k in @{ keep = 'weapons-original'; file = 'res\gamedata\items\_bin\pc64\named_weapon_data.s2.stf' }, @{ keep = 'weapons-original'; file = 'res\gamedata\items\_bin\pc64\loottable.s2.sdf' }, @{ keep = 'lobby-original'; file = 'res\gui\frontend\_bin\pc64\frontend_background.s2.sdf' }) {
  if ((Test-Path -LiteralPath "$Original\$($k.file)") -and -not (Test-Path -LiteralPath "$PSScriptRoot\$($k.keep)\$($k.file)")) { Put "$Original\$($k.file)" "$PSScriptRoot\$($k.keep)\$($k.file)" } }
$missing = @('WitnNames.ps1', 'WitnWeapons.ps1', 'WitnLobby.ps1', 'intro-skip\trixie_igopen_cin_uncomp_052711.bik' | Where-Object { -not (Test-Path -LiteralPath (Join-Path $PSScriptRoot $_)) })
if ($missing) { "WARNING, missing next to Setup.ps1: $($missing -join ', ')" }
"Setup done: run HeroEditor.ps1 -Export3D once to build the menu figures"
