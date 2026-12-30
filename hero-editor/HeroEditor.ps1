# Hero Editor for The Lord of the Rings: War in the North - Legacy Edition.
# A start menu in front of the game: choose the team of three (standard hero, legend or own hero), manage own heroes, play.
# Controller: stick or d-pad to move, A or START confirm, B back; own heroes: X new, Y delete. Keyboard: arrows, Enter, Esc, N, Del.
# Usage: HeroEditor.ps1 [-Game <folder of witn.exe>] [-Apply] [-NoStart] [-Once] [game command of Steam ...]
# The editor stays: hidden while the game runs, back with the main menu afterwards. -Once: exit after the game instead.
[CmdletBinding(PositionalBinding = $false)]   # the words Steam passes must all land in $Command
param([string]$Game, [switch]$Apply, [switch]$NoStart, [switch]$Export3D, [switch]$Once, [Parameter(ValueFromRemainingArguments)]$Command)
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not $Game) { $up = Split-Path -Parent $here   # the editor may sit in the game folder, next to it, or in a mod folder next to it
  $Game = @($up, (Join-Path $up 'LORWIN'), (Join-Path (Split-Path -Parent $up) 'LORWIN')) | Where-Object { Test-Path (Join-Path $_ 'witn.exe') } | Select-Object -First 1 }
if (-not $Game -or -not (Test-Path (Join-Path $Game 'witn.exe'))) { throw 'Game folder not found: pass -Game <folder of witn.exe>' }
$vanilla = Join-Path $here 'vanilla'      # original files of the three heroes (made by Setup.ps1)
$presets = Join-Path $here 'presets'      # one folder per preset, same layout as the game
$cfgFile = Join-Path $here 'team.json'
$heroFile = Join-Path $here 'heroes.json'   # own heroes: name, slot, race, look
$pics = Join-Path $here 'previews'         # optional pictures: <hero>.jpg, <slot>\<look>-<number>.jpg
$defs = 'res\entities\entitydefs\players\_bin\pc64'
$allyDefs = 'res\entities\entitydefs\allies'   # the same three heroes as AI companions: own definitions with their own look tables
$slots = [ordered]@{
  warrior = @{ title = 'Krieger'; race = 'Zwerg';  hero = 'Farin';   preset = 'Gimli';   def = 'dwarf_male';       ally = 'defender\_bin\pc64\ally_defender'; looks = [ordered]@{ Skin = 5; Hair = 6; HairColor = 5; FacialHair = 6; Eyes = 8 }; origins = 'Erebor', 'Eisenberge', 'Blaue Berge', 'Nordinbad', 'Graue Berge'; names = 'Borin', 'Thorgrim', 'Hadrin', 'Kargan', 'Durak', 'Brunar', 'Skorri', 'Uldrik'; presetTitle = 'Gloins Sohn'; presetLook = @{ HairColor = 2 } }
  mage    = @{ title = 'Magier';  race = 'Elbin';  hero = 'Andriel'; preset = 'Gandalf'; def = 'elf_female_mage';  ally = 'mage\_bin\pc64\ally_mage'; looks = [ordered]@{ Skin = 5; Hair = 7; HairColor = 8; Eyes = 8 }; origins = 'Bruchtal', 'Düsterwald', 'Lórien', 'Graue Anfurten', 'Lindon'; names = 'Elyra', 'Sindael', 'Mirwen', 'Thaliel', 'Nimriel', 'Aerlin', 'Ilvane', 'Morgath'; presetTitle = 'Der Graue Pilger'; presetLook = @{ HairColor = 3 } }
  ranger  = @{ title = 'Waldläufer'; race = 'Mensch'; hero = 'Eradan'; preset = 'Aragorn'; def = 'human_male_scout'; ally = 'archer\_bin\pc64\ally_archer'; looks = [ordered]@{ Skin = 5; Hair = 6; HairColor = 8; FacialHair = 6; Eyes = 8 }; origins = 'Dúnedain des Nordens', 'Bree', 'Gondor', 'Rohan', 'Thal', 'Angmar'; names = 'Aldric', 'Corwin', 'Theron', 'Maelor', 'Garrick', 'Draven', 'Varek', 'Rhogar'; presetTitle = 'Erbe Isildurs' }
}
$labels = @{ Skin = 'Gesicht'; Hair = 'Frisur'; HairColor = 'Haarfarbe'; FacialHair = 'Bart'; Eyes = 'Augen' }
$modes = 'standard', 'preset', 'race', 'hero'   # race: a ready hero with one of the bodies in races\<slot>\
$races = @{}   # per slot: the original race first, then every folder in races\<slot>\ (a body made of files of the game)
foreach ($s in $slots.Keys) { $races[$s] = @($slots[$s].race) + @(Get-ChildItem (Join-Path $here "races\$s") -Directory -ErrorAction SilentlyContinue | ForEach-Object Name) }
$logFile = Join-Path $here 'editor.log'
function Write-Log($t) { try { Add-Content -LiteralPath $logFile -Value ('{0}  {1}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $t) -Encoding UTF8 } catch { } }
function Write-Whole($file, [byte[]]$bytes) {   # never a half-written file: write next to it, then move
  New-Item -ItemType Directory -Force (Split-Path $file) | Out-Null; [IO.File]::WriteAllBytes("$file.new", $bytes); Move-Item -LiteralPath "$file.new" -Destination $file -Force }
# A figure belongs to one class only. The same folder name under several races\<slot>\: races\classes.json ({ "name": "slot" })
# says which one counts, else the alphabetically first slot. The others are dropped here, so nothing below ever sees them.
$classes = $null; $classFile = Join-Path $here 'races\classes.json'
if (Test-Path -LiteralPath $classFile) { try { $classes = Get-Content -LiteralPath $classFile -Raw -Encoding UTF8 | ConvertFrom-Json } catch { Write-Log "races\classes.json not readable: $($_.Exception.Message)" } }
$inSlots = @{}
foreach ($s in $slots.Keys) { foreach ($r in @($races[$s] | Select-Object -Skip 1)) { if (-not $inSlots[$r]) { $inSlots[$r] = @() }; $inSlots[$r] += $s } }
foreach ($r in @($inSlots.Keys)) { $in = @($inSlots[$r]); if ($in.Count -lt 2) { continue }
  $keep = "$($classes.$r)"
  if ($in -notcontains $keep) { $keep = @($in | Sort-Object)[0]; Write-Log "figure '$r' is in races\ of $($in -join ', '): only $keep is used (name the class in races\classes.json)" }
  foreach ($s in $in) { if ($s -ne $keep) { $races[$s] = @($races[$s] | Where-Object { $_ -ne $r }) } } }
# race.json of a body: "volk" (people, groups the bodies when creating a hero), "legend": true (a known figure, offered ready-made
# in the team screen; every body is also a template for own heroes), "names" (suggested names), "stats", "look", "fixed",
# "title" (shown under the name), "weapons" ({ "item": "look" }, see WitnWeapons.ps1).
$raceInfo = @{}
foreach ($s in $slots.Keys) { $raceInfo[$s] = @{}; foreach ($r in @($races[$s] | Select-Object -Skip 1)) { $f = Join-Path $here "races\$s\$r\race.json"
    $raceInfo[$s][$r] = $(if (Test-Path -LiteralPath $f) { Get-Content -LiteralPath $f -Raw -Encoding UTF8 | ConvertFrom-Json }) } }
function Volk-Of($s, $race) { if ($race -eq $slots[$s].race) { return $race }; $v = $raceInfo[$s][$race].volk; if ($v) { "$v" } else { 'Fremdes Volk' } }
function Volks($s) { $l = @(); foreach ($r in $races[$s]) { $v = Volk-Of $s $r; if ($l -notcontains $v) { $l += $v } }; $l }
function Bodies($s, $volk) { @($races[$s] | Where-Object { (Volk-Of $s $_) -eq $volk }) }
$originsOf = @{ 'Ork' = 'Gundabad', 'Moria', 'Mordor', 'Ettenöden', 'Nebelgebirge'; 'Goblin' = 'Nebelgebirge', 'Moria', 'Gundabad'; 'Uruk' = 'Isengart', 'Mordor'; 'Hobbit' = 'Auenland', 'Bree', 'Bockland'
  'Carn Dûm' = 'Carn Dûm', 'Angmar', 'Rhudaur'; 'Untoter' = 'Hügelgräberhöhen', 'Fornost', 'Angmar'; 'Zauberer' = 'Valinor', 'Rhosgobel', 'Isengart'
  'Zwerg' = 'Erebor', 'Eisenberge', 'Blaue Berge', 'Graue Berge'; 'Elb' = 'Bruchtal', 'Düsterwald', 'Lórien', 'Graue Anfurten'; 'Mensch' = 'Dúnedain des Nordens', 'Bree', 'Gondor', 'Rohan', 'Thal' }
function Origins($h) { $v = Volk-Of $h.slot $h.race; if ($h.race -ne $slots[$h.slot].race -and $originsOf[$v]) { $originsOf[$v] } else { $slots[$h.slot].origins } }
# name suggestions by people, used besides the "names" of race.json (names a legend carries are filtered out later)
$volkNames = @{ 'Ork' = 'Grishnákh', 'Muzgash', 'Lagduf', 'Radbug', 'Gorbag', 'Shagrat', 'Yazneg', 'Narzug', 'Snaga', 'Gorgol'; 'Uruk' = 'Lurtz', 'Uglúk', 'Mauhúr', 'Lugdush', 'Sharku'
  'Goblin' = 'Grinnah', 'Golfimbul', 'Snaga', 'Pizgal', 'Ugrash'; 'Hobbit' = 'Samweis', 'Meriadoc', 'Peregrin', 'Lotho', 'Drogo', 'Hamfast'; 'Carn Dûm' = 'Gulzar', 'Mordrak', 'Zaphor', 'Ulgarth'
  'Untoter' = 'Gravnir', 'Morvath', 'Durzul', 'Carthaen'; 'Zauberer' = 'Alatar', 'Pallando', 'Curunír', 'Aiwendil'; 'Zwerg' = $slots.warrior.names; 'Elb' = $slots.mage.names; 'Mensch' = $slots.ranger.names }
function Names($h) {   # of the figure, then of its people; the class's generic list only for the slot's own body
  if ($h.race -eq $slots[$h.slot].race) { return $slots[$h.slot].names }
  $v = Volk-Of $h.slot $h.race
  @(@($raceInfo[$h.slot][$h.race].names) + @(foreach ($s in $slots.Keys) { foreach ($r in @($races[$s] | Select-Object -Skip 1)) { if ((Volk-Of $s $r) -eq $v) { $raceInfo[$s][$r].names } } }) + @($volkNames[$v]) | Where-Object { $_ }) }

# ---- own heroes and team: load, save
$heroes = New-Object Collections.ArrayList
if (Test-Path $heroFile) { $list = Get-Content $heroFile -Raw -Encoding UTF8 | ConvertFrom-Json   # PowerShell 5 hands an array over as one object: loop over the variable
  foreach ($h in $list) {
    if (-not $h.name -or -not $slots.Contains("$($h.slot)")) { continue }
    if ($h.race -and $h.race -notin $races[$h.slot]) { Write-Log "own hero '$($h.name)': figure '$($h.race)' is not available on $($h.slot), using the standard body" }
    $look = @{}; foreach ($k in $slots[$h.slot].looks.Keys) { $n = $h.look.$k; $look[$k] = if ($n -is [int] -and $n -ge 0 -and $n -lt $slots[$h.slot].looks[$k]) { $n } else { 0 } }
    [void]$heroes.Add(@{ name = "$($h.name)"; slot = "$($h.slot)"; race = $(if ($h.race -in $races[$h.slot]) { "$($h.race)" } else { $slots[$h.slot].race }); origin = $(if ($h.origin) { "$($h.origin)" } else { $slots[$h.slot].origins[0] }); look = $look }) } }
function Save-Heroes { ConvertTo-Json @($heroes) -Depth 4 | Set-Content $heroFile -Encoding UTF8 }
function Own($s) { @($heroes | Where-Object { $_.slot -eq $s }) }
$team = @{}
foreach ($s in $slots.Keys) { $team[$s] = @{ mode = 'standard'; name = '' } }
$settings = @{ lobbyPicture = $true; skipIntro = $true }   # switches in team.json, next to the three slots
if (Test-Path $cfgFile) {
  $j = Get-Content $cfgFile -Raw -Encoding UTF8 | ConvertFrom-Json
  foreach ($k in @($settings.Keys)) { if ($null -ne $j.$k) { $settings[$k] = "$($j.$k)" -notin 'False', '0', '' } }
  foreach ($s in $slots.Keys) { if ($j.$s -and $j.$s.mode -in $modes) { $team[$s].mode = $j.$s.mode; $team[$s].name = $(if ($j.$s.mode -in 'hero', 'race') { "$($j.$s.name)" } else { '' }); if ($j.$s.alias) { $team[$s].alias = "$($j.$s.alias)" } }
    if ($team[$s].mode -eq 'race' -and $team[$s].name -notin @($races[$s] | Select-Object -Skip 1)) { $team[$s] = @{ mode = 'standard'; name = '' } }
    if ($team[$s].mode -eq 'hero' -and -not (Own $s | Where-Object { $_.name -eq $team[$s].name })) { $team[$s] = @{ mode = 'standard'; name = '' } } }
}
function Save-Team { $all = @{}; foreach ($k in $team.Keys) { $all[$k] = $team[$k] }; foreach ($k in $settings.Keys) { $all[$k] = $settings[$k] }
  $all | ConvertTo-Json -Depth 4 | Set-Content $cfgFile -Encoding UTF8 }

# ---- hero definition: the default look of a new hero
function Find-Look([byte[]]$b, $keys, $source) {   # place of look 0 of every key in a definition (hero or companion)
  $base = [BitConverter]::ToUInt32($b, 16)
  if ($base + [BitConverter]::ToUInt32($b, 8) -ne $b.Length) { throw "unknown layout: $source" }
  $l1 = [Text.Encoding]::GetEncoding(28591); $t = $l1.GetString($b); $places = @{}
  foreach ($key in $keys) {
    $name = if ($key -eq 'Skin') { 'ind0' } else { $key }; $hits = @(); $at = $base
    while (($at = $t.IndexOf("$name`0", $at + 1, [StringComparison]::Ordinal)) -gt 0) {
      if ($t[$at - 1] -match '[A-Za-z]') { continue }
      $ptr = $l1.GetString([BitConverter]::GetBytes([uint32]($at - $base - 8))); $i = $base - 1
      while (($i = $t.IndexOf($ptr, $i + 1, [StringComparison]::Ordinal)) -gt 0) {
        if (($i - $base) % 4) { continue }
        $ok = $true; if ($key -ne 'Skin') { foreach ($n in 0..11) { $f = [BitConverter]::ToSingle($b, $i + 4 + 4 * $n); if ($f -lt 0 -or $f -ge 64 -or $f -ne [math]::Floor($f)) { $ok = $false } } }
        if ($ok) { $hits += $i + 4 } } }
    if ($hits.Count -ne 1) { throw "$key`: $($hits.Count) places in $source, expected 1" }
    $places[$key] = $hits[0]
  }
  $places
}
function Set-Look([string]$source, [string]$target, $look) {
  $b = [IO.File]::ReadAllBytes($source); $places = Find-Look $b @($look.Keys) $source
  foreach ($key in $look.Keys) { [BitConverter]::GetBytes([single]$look[$key]).CopyTo($b, $places[$key]) }
  [IO.File]::WriteAllBytes($target, $b)
}
function Keep-Extra($s) {   # a figure brings a file that vanilla\<slot> of an older setup does not have yet: the game's file is still the original, keep it
  $name = $team[$s].name; if ($team[$s].mode -eq 'hero') { $name = (Own $s | Where-Object { $_.name -eq $team[$s].name } | Select-Object -First 1).race }
  $body = Join-Path $here "races\$s\$name"; if (-not $name -or -not (Test-Path -LiteralPath $body)) { return }
  foreach ($f in Get-ChildItem -LiteralPath $body -Recurse -File -Exclude race.json, race.off) { $r = $f.FullName.Substring($body.Length + 1)
    $keep = Join-Path $vanilla "$s\$r"; $live = Join-Path $Game $r
    if ((Test-Path -LiteralPath $keep) -or -not (Test-Path -LiteralPath $live)) { continue }
    $now = (Get-FileHash -LiteralPath $live).Hash   # copied into the game by hand: not an original
    $same = @(Get-ChildItem (Join-Path $here "races\$s\*\$r") -File -ErrorAction SilentlyContinue | Where-Object { (Get-FileHash -LiteralPath $_.FullName).Hash -eq $now })
    if ($same.Count) { Write-Log "original of $r not kept: the game already has the one of $($same[0].FullName)"; continue }
    Write-Whole $keep ([IO.File]::ReadAllBytes($live)); Write-Log "original kept: $s\$r" }
}
function Keep-Ally($s) {   # vanilla\<slot> of an older setup has no companion definition: add the original once
  # Taken from text-original (untouched copy of the names step), else from the game without the names block. Look 0 of an
  # original companion is that of the original hero: anything else was already changed and is not kept as an original.
  $r = "$allyDefs\$($slots[$s].ally).s2.sdf"; $keep = Join-Path $vanilla "$s\$r"
  $text = Join-Path $here "text-original\$r"   # the names step would else keep the companion with the new look as its original
  if (Test-Path -LiteralPath $keep) { if (-not (Test-Path -LiteralPath $text)) { Write-Whole $text ([IO.File]::ReadAllBytes($keep)) }; return $true }
  $keys = @($slots[$s].looks.Keys); $why = 'no copy found'
  $hero = [IO.File]::ReadAllBytes((Join-Path $vanilla "$s\$defs\$($slots[$s].def).s2.sdf")); $hp = Find-Look $hero $keys 'hero'
  foreach ($from in $text, (Join-Path $Game $r)) {
    if (-not (Test-Path -LiteralPath $from)) { continue }
    try { [byte[]]$b = [WitnNames]::Strip([IO.File]::ReadAllBytes($from)); $p = Find-Look $b $keys $from
      $other = @($keys | Where-Object { [BitConverter]::ToSingle($b, $p[$_]) -ne [BitConverter]::ToSingle($hero, $hp[$_]) })
      if ($other.Count) { $why = "$from was changed ($($other -join ', '))"; continue }
      Write-Whole $keep $b; if (-not (Test-Path -LiteralPath $text)) { Write-Whole $text $b }; Write-Log "companion ${s}: original kept from $from"; return $true } catch { $why = "$from - $($_.Exception.Message)" } }
  Write-Log "companion ${s}: no original, it keeps the look of the standard hero - $why"; return $false
}

$armour = @{ warrior = @('dw_*'); mage = @('ef_*', 'hf_*'); ranger = @('em_*', 'hm_*', 'human_male_quiver_*') }   # armour folders by body type
$figure = @{ warrior = 'dwarf'; mage = 'elf_female'; ranger = 'human_male' }
function Race-Info($s) {   # race.json of the figure on this slot, or $null
  $race = $null
  if ($team[$s].mode -eq 'race') { $race = $team[$s].name }
  if ($team[$s].mode -eq 'hero') { $race = (Own $s | Where-Object { $_.name -eq $team[$s].name } | Select-Object -First 1).race }
  if (-not $race) { return $null }
  $f = Join-Path $here "races\$s\$race\race.json"; if (Test-Path $f) { Get-Content $f -Raw -Encoding UTF8 | ConvertFrom-Json }
}
function Hide-Model([byte[]]$b, $source) {   # the same model, drawing nothing: every triangle gets three equal corners
  # Size, tables and counts stay as they are (like race\meshtool.py hide); a model with zeroed data crashes the game.
  if ($b.Length -lt 0x200) { throw "unknown model: $source" }
  $main = [BitConverter]::ToUInt32($b, 16)
  if ($main + [BitConverter]::ToUInt32($b, 8) -ne $b.Length) { throw "unknown model: $source" }
  $geoms = $main + [BitConverter]::ToUInt32($b, $main + 0x14); $lists = $main + [BitConverter]::ToUInt32($b, $main + 0x18); $n = [BitConverter]::ToUInt16($b, $main + 0x64)
  if (-not $n) { throw "no mesh in $source" }
  for ($g = 0; $g -lt $n; $g++) {
    $tris = [BitConverter]::ToUInt32($b, $geoms + 24 * $g + 12); $count = [BitConverter]::ToUInt32($b, $geoms + 24 * $g + 16); $at = $main + [BitConverter]::ToUInt32($b, $lists + 8 * $g + 4)
    if ($count -ne 3 * $tris -or $at + 2 * $count -gt $b.Length) { throw "unknown mesh $g in $source" }
    for ($i = 1; $i -lt $count; $i++) { $b[$at + 2 * $i] = $b[$at]; $b[$at + 2 * $i + 1] = $b[$at + 1] } }
  , $b
}
function Set-Armour($s, $fixed, $step) {
  # Fixed look ("fixed": true in race.json): every armour model of this body type is replaced by the hero's own
  # small eye model with all triangles emptied, so equipped pieces count with their values but the figure always looks
  # the same. Not emptied, each worn piece drew the hero's eyes at the hero's eye height (over a small figure's head).
  # The game's models are kept in armour-original\<slot> and put back when the slot is no longer fixed.
  $root = Join-Path $Game 'res\equipment\armor'; $keep = Join-Path $here "armour-original\$s"; $flag = Join-Path $keep 'fixed.txt'
  $models = @(foreach ($p in $armour[$s]) { Get-ChildItem (Join-Path $root $p) -Recurse -Filter *.mdl -ErrorAction SilentlyContinue })
  if ($step -eq 'before' -and $fixed -and -not (Test-Path $flag)) {
    foreach ($f in $models) { $t = Join-Path $keep $f.FullName.Substring($root.Length + 1); New-Item -ItemType Directory -Force (Split-Path $t) | Out-Null
      Copy-Item -LiteralPath $f.FullName $t -Force -ErrorAction Stop }
    Set-Content $flag 'The armour models of the game are kept here while the fixed look is on.' }
  if ($step -eq 'before' -and -not $fixed -and (Test-Path $flag)) {
    foreach ($f in Get-ChildItem $keep -Recurse -Filter *.mdl) { Copy-Item -LiteralPath $f.FullName (Join-Path $root $f.FullName.Substring($keep.Length + 1)) -Force -ErrorAction Stop }
    Remove-Item $flag }
  if ($step -eq 'after' -and $fixed) {
    $eyes = Get-ChildItem (Join-Path $vanilla "$s\res\characters\players\$($figure[$s])\figure\eyes") -Recurse -Filter *.mdl | Select-Object -First 1
    [byte[]]$empty = Hide-Model ([IO.File]::ReadAllBytes($eyes.FullName)) $eyes.FullName
    foreach ($f in $models) { [IO.File]::WriteAllBytes($f.FullName, $empty) } }
}
# Base stats of a new hero (Strength, Will, Dexterity, Stamina): four floats in the hero definition, 8 bytes apart.
# Place and original values are those of Steam build 25804416; anything else is left alone.
$statAt = @{ warrior = @{ at = 0xcf908; was = 12, 10, 9, 11 }; mage = @{ at = 0xd14e8; was = 10, 12, 11, 9 }; ranger = @{ at = 0xd1e8c; was = 11, 9, 12, 10 } }
function Set-Stats($s, $file, $stats) {
  if (-not $stats) { return }
  $b = [IO.File]::ReadAllBytes($file); $at = $statAt[$s].at; $i = 0
  foreach ($k in 'str', 'int', 'agi', 'vit') { if ([BitConverter]::ToSingle($b, $at + 8 * $i) -ne $statAt[$s].was[$i]) { return }; $i++ }
  $i = 0; foreach ($k in 'str', 'int', 'agi', 'vit') { $v = $stats.$k
    if ($null -ne $v -and [single]$v -ge 5 -and [single]$v -le 20) { [Array]::Copy([BitConverter]::GetBytes([single]$v), 0, $b, $at + 8 * $i, 4) }; $i++ }
  [IO.File]::WriteAllBytes($file, $b)
}
# The names the game shows (lobby, statistics, subtitles, spoken lines) are rewritten by WitnNames.ps1; start weapons and
# lobby picture: WitnWeapons.ps1, WitnLobby.ps1. A part that does not load is only logged: the game must still start.
foreach ($part in 'WitnNames.ps1', 'WitnWeapons.ps1', 'WitnLobby.ps1') { try { . (Join-Path $here $part) } catch { Write-Log "${part}: $($_.Exception.Message)" } }
function Alias-List($s) { if ($team[$s].mode -ne 'race') { return @() }; $n = @((Race-Info $s).names | Where-Object { $_ }); if ($n.Count) { $n } else { @($team[$s].name) } }
function Shown-Name($s) { switch ($team[$s].mode) { 'standard' { $slots[$s].hero } 'preset' { $slots[$s].preset } 'hero' { $team[$s].name }
    default { $n = @(Alias-List $s); if ($team[$s].alias -and $team[$s].alias -in $n) { $team[$s].alias } else { $n[0] } } } }
function Names-Of($s, $c) {   # every name the choice $c can be shown with on slot $s
  switch ($c.mode) { 'standard' { $slots[$s].hero } 'preset' { $slots[$s].preset } 'hero' { $c.name }
    default { $n = @($raceInfo[$s][$c.name].names | Where-Object { $_ }); if ($n.Count) { $n } else { $c.name } } } }
function Taken($s) { @($slots.Keys | Where-Object { $_ -ne $s } | ForEach-Object { Shown-Name $_ }) }   # names the other two slots show
function Free-Of($s, $c) { $t = @(Taken $s); @(Names-Of $s $c | Where-Object { $t -notcontains $_ }) }
function Fix-Team {   # no name twice in the team (team.json from an older version)
  $seen = @()
  foreach ($s in $slots.Keys) {
    if ($seen -contains (Shown-Name $s)) { $free = @(Alias-List $s | Where-Object { $seen -notcontains $_ })
      if ($free.Count) { $team[$s].alias = $free[0] } else { $team[$s] = @{ mode = 'standard'; name = '' } } }
    $seen += Shown-Name $s } }
function Hero-Pictures($o) {   # for Picture: own screenshot, the body of another people, the chosen hair or face, the standard hero
  "heroes\$($o.name)"; if ($o.race -ne $slots[$o.slot].race) { "races\$($o.race)" }; "$($o.slot)\Hair-$($o.look.Hair)"; "$($o.slot)\Skin-$($o.look.Skin)"; $slots[$o.slot].hero }
function Shown-Title($s) {   # title under the name; empty = the game's own, only right for the standard hero
  if ($team[$s].mode -eq 'standard') { return '' }
  if ($team[$s].mode -eq 'preset') { return $slots[$s].presetTitle }
  if ($team[$s].mode -eq 'race') { $x = "$((Race-Info $s).title)"; if ($x) { return $x }; return (Volk-Of $s $team[$s].name) }
  $o = Own $s | Where-Object { $_.name -eq $team[$s].name } | Select-Object -First 1
  $v = Volk-Of $s $o.race; if ($o.origin -and $o.origin -ne $v) { "$v aus $($o.origin)" } else { $v } }
function Lobby-Figures {   # name, title and the preview the editor has of each team member: 3D package, else picture
  foreach ($s in $slots.Keys) {
    $who = $team[$s].name; if ($team[$s].mode -eq 'standard') { $who = $slots[$s].hero }; if ($team[$s].mode -eq 'preset') { $who = $slots[$s].preset }
    $from = @($who); if ($team[$s].mode -eq 'race') { $from = @("races\$who") }
    if ($team[$s].mode -eq 'hero') { $from = @(Hero-Pictures (Own $s | Where-Object { $_.name -eq $who } | Select-Object -First 1) | Where-Object { $_ -notlike '*\Hair-*' -and $_ -notlike '*\Skin-*' }) }   # not the close-ups
    $fig = @{ name = (Shown-Name $s); title = (Shown-Title $s); package = $null; picture = $null }
    if (-not $fig.title) { $fig.title = $(if ($team[$s].mode -eq 'preset') { 'Legende' } else { "$($slots[$s].race) · $($slots[$s].title)" }) }
    foreach ($n in $from) {
      if ($n -notlike 'heroes\*') { $m = $n -replace '^races\\', ''
        $in = @($slots.Keys | Where-Object { $races[$_] -contains $m -or $slots[$_].hero -eq $m -or $slots[$_].preset -eq $m })
        $pkg = Join-Path $here "models3d\$(if ($in.Count -gt 1) { "$m@$s" } else { $m })"
        if (-not (Test-Path -LiteralPath (Join-Path $pkg 'figure.w3d')) -and (Get-Command Figure3D -ErrorAction SilentlyContinue)) { $null = Figure3D $m 100 $s }
        if (Test-Path -LiteralPath (Join-Path $pkg 'figure.w3d')) { $fig.package = $pkg } }
      $file = Join-Path $pics "$n.jpg"; if (-not (Test-Path -LiteralPath $file)) { $file = Get-ChildItem (Join-Path $pics $n) -Filter *.jpg -ErrorAction SilentlyContinue | Sort-Object Name | Select-Object -First 1 | ForEach-Object FullName }
      if ($file) { $fig.picture = $file }
      if ($fig.package -or $fig.picture) { break } }
    $fig }
}
# The intro video (1 GB) is swapped for a short black one; the game's own file stays next to it as *.bik.orig.
function Set-Intro([bool]$skip) {
  $live = Join-Path $Game 'res\video\cinematics\intro\_bin\pc64\trixie_igopen_cin_uncomp_052711.bik'; $keep = "$live.orig"
  $short = Join-Path $here 'intro-skip\trixie_igopen_cin_uncomp_052711.bik'
  $isShort = (Test-Path -LiteralPath $live) -and (Get-Item -LiteralPath $live).Length -lt 10MB
  if ($skip -and (Test-Path -LiteralPath $short)) {
    if ($isShort) { return }
    if ((Test-Path -LiteralPath $keep) -and (Test-Path -LiteralPath $live) -and (Get-Item -LiteralPath $live).Length -ne (Get-Item -LiteralPath $keep).Length) {
      Write-Log "intro: the game's video and $keep differ, both left alone"; return }
    if (-not (Test-Path -LiteralPath $keep) -and -not (Test-Path -LiteralPath $live)) { Write-Log 'intro: no intro video in the game'; return }
    Copy-Item -LiteralPath $short "$live.new" -Force
    if (-not (Test-Path -LiteralPath $keep)) { Move-Item -LiteralPath $live -Destination $keep }
    Move-Item -LiteralPath "$live.new" -Destination $live -Force   # over an identical second copy at most (Steam file check)
    Write-Log 'intro: short video in place' }
  elseif ((Test-Path -LiteralPath $keep) -and ($isShort -or -not (Test-Path -LiteralPath $live))) {
    Move-Item -LiteralPath $keep -Destination $live -Force; Write-Log 'intro: original video restored' }
}
function Set-Weapons {   # every slot changes only its own items
  $looks = @{}
  foreach ($s in $slots.Keys) { $w = (Race-Info $s).weapons; if ($w) { foreach ($item in $WitnSlotItems[$s]) { if ($w.$item) { $looks[$item] = "$($w.$item)" } } } }
  Set-StartWeapons -Game $Game -Orig (Join-Path $here 'weapons-original') -Looks $looks }
function Set-Items {   # other start items of a figure (new game only), race.json "startItems"
  $items = @{}
  foreach ($s in $slots.Keys) { $i = (Race-Info $s).startItems; if ($i) { $items[$s] = $i } }
  $r = Set-StartItems -Game $Game -Orig (Join-Path $here 'weapons-original') -Items $items; if ($r) { Write-Log $r } }
function Set-Lobby {
  $standard = -not @($slots.Keys | Where-Object { $team[$_].mode -ne 'standard' }).Count
  $bitmap = $null
  if ($settings.lobbyPicture -and -not $standard) {   # no picture: the video again, never the picture of an earlier team
    try { $bitmap = New-LobbyBitmap @(Lobby-Figures) (Join-Path $here 'background.jpg') } catch { Write-Log "lobby picture: $($_.Exception.Message)" } }
  try { Set-LobbyPicture -Game $Game -Orig (Join-Path $here 'lobby-original') -Bitmap $bitmap } finally { if ($bitmap) { $bitmap.Dispose() } } }
function Set-TeamNames {   # standard heroes keep their names and titles in every language (their keys are left out)
  $shown = @{}; $titles = @{}
  foreach ($s in $slots.Keys) { if ($team[$s].mode -ne 'standard') { $shown[$s] = Shown-Name $s; $t = Shown-Title $s; if ($t) { $titles[$s] = $t } } }
  $r = Set-WitnNames -Game $Game -Orig (Join-Path $here 'text-original') -Names $shown -Titles $titles
  Write-Log "names: $r"; foreach ($e in $WitnNameErrors) { Write-Log "names: skipped $e" } }
function Apply-Team {
  if (Get-Process witn -ErrorAction SilentlyContinue) { throw 'Das Spiel läuft noch.' }
  $whole = [Diagnostics.Stopwatch]::StartNew()
  foreach ($s in $slots.Keys) {
    $src = Join-Path $vanilla $s; if (-not (Test-Path $src)) { throw "Originaldateien fehlen: $src (Setup.ps1 ausführen)" }
    $hasAlly = $false; try { $hasAlly = Keep-Ally $s } catch { Write-Log "companion ${s}: $($_.Exception.Message)" }
    if ($team[$s].mode -in 'hero', 'race') { Keep-Extra $s }
    $files = Get-ChildItem $src -Recurse -File | ForEach-Object { $_.FullName.Substring($src.Length + 1) }
    $fixed = [bool](Race-Info $s).fixed; Set-Armour $s $fixed 'before'
    $pre = Join-Path $presets $slots[$s].preset
    foreach ($r in $files) { $from = Join-Path $src $r
      if ($team[$s].mode -eq 'preset' -and (Test-Path -LiteralPath (Join-Path $pre $r))) { $from = Join-Path $pre $r }
      Copy-Item -LiteralPath $from (Join-Path $Game $r) -Force -ErrorAction Stop }
    $def = "$defs\$($slots[$s].def).s2.sdf"; $ally = "$allyDefs\$($slots[$s].ally).s2.sdf"
    if ($team[$s].mode -eq 'preset' -and $slots[$s].presetLook) {   # the Legends mod brings models only: the colour of the standard hero would stay
      Set-Look (Join-Path $Game $def) (Join-Path $Game $def) $slots[$s].presetLook
      if ($hasAlly) { try { Set-Look (Join-Path $Game $ally) (Join-Path $Game $ally) $slots[$s].presetLook } catch { Write-Log "companion ${s}: $($_.Exception.Message)" } } }
    if ($team[$s].mode -eq 'race') { $look = @{}; foreach ($k in $slots[$s].looks.Keys) { $look[$k] = 0 }; $h = @{ race = $team[$s].name; look = $look } }
    if ($team[$s].mode -eq 'hero') { $h = Own $s | Where-Object { $_.name -eq $team[$s].name } | Select-Object -First 1
      if (-not $h) { throw "Held nicht gefunden: $($team[$s].name)" } }
    if ($team[$s].mode -in 'hero', 'race') {
      $body = Join-Path $here "races\$s\$($h.race)"; $look = @{}; foreach ($k in $h.look.Keys) { $look[$k] = $h.look[$k] }
      $info = Join-Path $body 'race.json'   # optional: looks this body forces, e.g. a number without a model hides the hero's own hair
      if (Test-Path $info) { $forced = (Get-Content $info -Raw -Encoding UTF8 | ConvertFrom-Json).look; foreach ($k in @($look.Keys)) { if ($null -ne $forced.$k) { $look[$k] = [int]$forced.$k } } }
      Set-Look (Join-Path $src $def) (Join-Path $Game $def) $look
      if ($hasAlly) { try { Set-Look (Join-Path $src $ally) (Join-Path $Game $ally) $look } catch { Write-Log "companion ${s}: $($_.Exception.Message)" } }   # same look when the computer plays this hero
      Set-Stats $s (Join-Path $Game $def) (Race-Info $s).stats
      if (Test-Path $body) { foreach ($f in Get-ChildItem $body -Recurse -File -Exclude race.json, race.off) { $r = $f.FullName.Substring($body.Length + 1)
          if ($files -notcontains $r) { throw "races\$s\$($h.race): $r is not a file of this hero" }
          Copy-Item -LiteralPath $f.FullName (Join-Path $Game $r) -Force -ErrorAction Stop } } }
    Set-Armour $s $fixed 'after'
  }
  # extras: a failure is logged and the game starts anyway. Names last: they go into the hero definitions as Set-Look and
  # Set-Stats left them (both use fixed places, which the added text block would move).
  $before = $whole.ElapsedMilliseconds; $took = @()
  foreach ($step in @{ what = 'start weapons'; run = { $r = Set-Weapons; Write-Log $r } }, @{ what = 'start items'; run = { Set-Items } }, @{ what = 'lobby picture'; run = { Set-Lobby } },
      @{ what = 'intro'; run = { Set-Intro ($settings.skipIntro -and (@($slots.Keys | Where-Object { $team[$_].mode -ne 'standard' }).Count -gt 0)) } }, @{ what = 'names'; run = { Set-TeamNames } }) {
    $clock = [Diagnostics.Stopwatch]::StartNew()
    try { & $step.run } catch { Write-Log "$($step.what): $($_.Exception.Message) $($_.InvocationInfo.PositionMessage -replace '\s+', ' ')" }
    $took += "$($step.what) $($clock.ElapsedMilliseconds)" }
  Write-Log "times (ms): files $before, $($took -join ', ')"
}
function Start-Game {   # with the command Steam passed: run it and hand back the process, Wait-Game then stays with it
  if ($NoStart) { return }
  if (-not $Command) { Start-Process 'steam://rungameid/2523770'; return }
  $run = @{ FilePath = $Command[0]; WorkingDirectory = (Split-Path -Parent $Command[0]); PassThru = $true }; $rest = @($Command | Select-Object -Skip 1); if ($rest) { $run.ArgumentList = $rest }
  Start-Process @run }
function Wait-Game($p) {   # until the game ends; returns the seconds it ran, -1 if it never appeared
  $clock = [Diagnostics.Stopwatch]::StartNew(); $alive = 0.0; $seen = [bool]$p
  if ($p) { $p.WaitForExit(); $alive = $clock.Elapsed.TotalSeconds }
  while ($true) { Start-Sleep 2   # the game may restart itself through Steam, and a steam:// start gives no process: watch the name
    if (Get-Process witn -ErrorAction SilentlyContinue) { $seen = $true; $alive = $clock.Elapsed.TotalSeconds }
    elseif ($clock.Elapsed.TotalSeconds - $alive -gt $(if ($seen) { 8 } else { 180 })) { break } }
  if ($seen) { [int]$alive } else { -1 } }
Fix-Team
if ($Apply) { Apply-Team; $p = Start-Game; if ($p) { $null = Wait-Game $p }; 'team applied'; return }

# ---- window
Add-Type -AssemblyName PresentationFramework, PresentationCore, WindowsBase
Add-Type -Namespace HeroEditor -Name Pad -MemberDefinition '[DllImport("xinput1_4.dll")] public static extern int XInputGetState(int index, byte[] state); [DllImport("user32.dll")] public static extern bool SetForegroundWindow(System.IntPtr window);'
$w = New-Object Windows.Window -Property @{ WindowStyle = 'None'; WindowState = 'Maximized'; Topmost = $true; Background = '#0b0d10'; Title = 'Hero Editor'; FontFamily = 'Georgia' }
$root = New-Object Windows.Controls.Grid
0..2 | ForEach-Object { $root.RowDefinitions.Add((New-Object Windows.Controls.RowDefinition -Property @{ Height = @('Auto', '*', 'Auto')[$_] })) }
function Text($text, $size, $color) { New-Object Windows.Controls.TextBlock -Property @{ Text = $text; FontSize = $size; Foreground = $color; TextAlignment = 'Center'; Margin = '0,6,0,6' } }
$imgCache = @{}; $anim = New-Object Collections.ArrayList   # pictures on screen that play a frame sequence
function Bitmap($f) { if (-not $imgCache[$f]) { $bmp = New-Object Windows.Media.Imaging.BitmapImage; $bmp.BeginInit(); $bmp.CacheOption = 'OnLoad'; $bmp.UriSource = [Uri]$f; $bmp.EndInit(); $bmp.Freeze(); $imgCache[$f] = $bmp }; $imgCache[$f] }
# background.jpg, if there is one: behind every screen, darkened
$outer = New-Object Windows.Controls.Grid; $w.Content = $outer
$backFile = Join-Path $here 'background.jpg'
if (Test-Path -LiteralPath $backFile) { try { $outer.Background = New-Object Windows.Media.ImageBrush -Property @{ ImageSource = (Bitmap $backFile); Stretch = 'UniformToFill' }
    $outer.Children.Add((New-Object Windows.Controls.Border -Property @{ Background = 'Black'; Opacity = 0.55 })) | Out-Null } catch { Write-Log "background.jpg: $($_.Exception.Message)" } }
$outer.Children.Add($root) | Out-Null
# Live 3D figure (Viewer3D.ps1): a body in races\ is exported once from the player's own game files into models3d\<name>
# (export3d.py, needs a Python: ..\python\ or one on the PATH) and then shown turning. Without Python or package: pictures.
$models3d = Join-Path $here 'models3d'; $viewers = @{}; $no3d = @{}; $tried3d = @{}
if (Test-Path (Join-Path $here 'Viewer3D.ps1')) { . (Join-Path $here 'Viewer3D.ps1') }
$python = @(Get-ChildItem (Join-Path (Split-Path -Parent $here) 'python') -Recurse -Filter python.exe -ErrorAction SilentlyContinue | Select-Object -First 1 | ForEach-Object FullName) + @(Get-Command python.exe -ErrorAction SilentlyContinue | ForEach-Object Source) | Select-Object -First 1
$sklOf = @{ warrior = 'dwarf'; mage = 'female_skeleton'; ranger = 'male_skeleton' }
$animOf = @{ warrior = 'dwarf'; mage = 'elf_female'; ranger = 'human_male' }
function Figure3D($name, $height, $slot = $null) {   # the viewer element for a body in races\, a standard hero or a preset; or $null
  if (-not (Get-Command New-Viewer3D -ErrorAction SilentlyContinue)) { return $null }
  $in = @($slotNames | Where-Object { $races[$_] -contains $name -or $slots[$_].hero -eq $name -or $slots[$_].preset -eq $name })
  $s = $(if ($slot -and $in -contains $slot) { $slot } else { $in | Select-Object -First 1 })
  $id = $(if ($in.Count -gt 1) { "$name@$s" } else { $name })   # a body offered on two slots has two sizes, so two packages
  if ($no3d[$id]) { return $null }
  $pkg = Join-Path $models3d $id
  $own = $(if ($s -and $slots[$s].hero -ne $name -and $slots[$s].preset -ne $name) { $raceInfo[$s][$name] }); $weapons = $own.weapons; $items = $own.startItems
  $hands = @($s); if (($weapons -or $items) -and (Get-Command Preview-Weapons -ErrorAction SilentlyContinue)) { $hands = @(Preview-Weapons $s $weapons $items) }
  $stamp = Join-Path $pkg 'weapons.txt'; $had = "$s"; if (Test-Path -LiteralPath $stamp) { $had = "$(Get-Content -LiteralPath $stamp -Raw)".Trim() }
  if (-not (Test-Path -LiteralPath (Join-Path $pkg 'figure.w3d')) -or (-not $tried3d[$id] -and (-not (Test-Path -LiteralPath (Join-Path $pkg 'figure.w3a')) -or $had -ne ($hands -join ';')))) {   # no package yet, one without the idle loop or with other weapons: export (once per session)
    $tried3d[$id] = $true
    $from = $null; $how = 'export'; $body = $null
    if ($s -and $slots[$s].hero -eq $name) { $from = Join-Path $vanilla $s; $how = 'hero' }
    elseif ($s -and $slots[$s].preset -eq $name) { $from = Join-Path $presets $name; $how = 'hero' }
    elseif ($s) { $body = Join-Path $here "races\$s\$name"; $from = Get-ChildItem (Join-Path $body 'res\characters') -Recurse -Filter tattoo_00.s2.mdl -ErrorAction SilentlyContinue | Select-Object -First 1 | ForEach-Object FullName }
    # skeleton and idle clip: the body's own when it brings them (a figure with its own proportions), else the untouched hero's
    $skl = "res\characters\players\$($sklOf[$s])\skeleton\_bin\pc64\skeleton.s2.skl"; $anim = "res\characters\players\$($animOf[$s])\animations\character_select\_bin\pc64\character_select.s2.anim"
    $sklFile = @($body, (Join-Path $vanilla $s), $Game | Where-Object { $_ -and (Test-Path -LiteralPath (Join-Path $_ $skl)) } | Select-Object -First 1 | ForEach-Object { Join-Path $_ $skl })[0]
    $animFile = @($body, (Join-Path $vanilla $s), $Game | Where-Object { $_ -and (Test-Path -LiteralPath (Join-Path $_ $anim)) } | Select-Object -First 1 | ForEach-Object { Join-Path $_ $anim })[0]
    $hold = @(foreach ($x in $hands) { '--weapon'; $x })
    if ($python -and $from -and (Test-Path -LiteralPath $from)) { try { & $python -I (Join-Path $here 'export3d.py') $how $from $pkg --res (Join-Path $Game 'res') --skl $sklFile --anim $animFile --arms 55 @hold --name $name 2>&1 | Out-Null
          if ($LASTEXITCODE -eq 0) { Set-Content -LiteralPath $stamp -Value ($hands -join ';') -Encoding UTF8 } } catch { } }
    if (-not (Test-Path -LiteralPath (Join-Path $pkg 'figure.w3d'))) { $no3d[$id] = $true; return $null } }
  if ($Export3D) { return $id }
  $key = "$id|$([int]$height)"
  if (-not $viewers[$key]) { try { $viewers[$key] = New-Viewer3D -Package $pkg -Width ([int]($height * 0.8)) -Height ([int]$height) -Brightness 1.5 -SecondsPerTurn 0 -Yaw 0 -RefHeight 2.9 } catch { $no3d[$id] = $true; return $null } }
  $v = $viewers[$key]; if ($v.Parent) { $v.Parent.Child = $null }; $v }
function Picture([string[]]$names, $height, $fill = $false, $slot = $null) {
  # The first that exists: a folder <name>\ with frames (played back and forth) or <name>.jpg; else an empty frame.
  # $fill: use the full width and show the upper part of the picture.
  $box = New-Object Windows.Controls.Border -Property @{ Height = $height; Margin = '0,8,0,8'; Background = '#0e1115'; CornerRadius = '4'; ClipToBounds = $true }
  foreach ($n in $names) { $m3 = $(if ($n -like 'races\*') { $n.Substring(6) } elseif ($slots.Values | Where-Object { $_.hero -eq $n -or $_.preset -eq $n }) { $n }); if ($m3) { $v = Figure3D $m3 $height $slot; if ($v) { $box.Child = $v; return $box } }
    $frames = @(Get-ChildItem (Join-Path $pics $n) -Filter *.jpg -ErrorAction SilentlyContinue | Sort-Object Name | ForEach-Object FullName)
    if (-not $frames) { $f = Join-Path $pics "$n.jpg"; if (Test-Path -LiteralPath $f) { $frames = @($f) } }
    if (-not $frames) { continue }
    $img = New-Object Windows.Controls.Image -Property @{ Source = (Bitmap $frames[0]); Stretch = $(if ($fill) { 'UniformToFill' } else { 'Uniform' }); VerticalAlignment = $(if ($fill) { 'Top' } else { 'Center' }) }
    if ($frames.Count -gt 1) { [void]$anim.Add(@{ image = $img; frames = $frames; at = 0; step = 1 }) }
    $box.Child = $img; return $box }
  $box.Child = Text 'kein Vorschaubild' 18 '#3a424c'; $box.Child.VerticalAlignment = 'Center'; $box }
$head = Text '' 44 '#d8b45a'; $head.Margin = '0,34,0,6'; $root.Children.Add($head) | Out-Null
$body = New-Object Windows.Controls.Grid; [Windows.Controls.Grid]::SetRow($body, 1); $root.Children.Add($body) | Out-Null
$foot = Text '' 22 '#9aa3ad'; $foot.Margin = '0,8,0,30'; [Windows.Controls.Grid]::SetRow($foot, 2); $root.Children.Add($foot) | Out-Null
$state = @{ screen = 'start'; row = 0; slot = 0; msg = ''; new = $null; edit = $null; pick = 0; confirm = $false; busy = $false; err = ''; play = $false; proc = $null; warn = ''; front = $false }
$slotNames = @($slots.Keys); $menu = 'Spielen', 'Eigene Helden', 'Beenden'
if ($Export3D) {   # build every missing 3D package now, so the menu never waits for one (a few seconds each)
  foreach ($s in $slotNames) { foreach ($n in @($slots[$s].hero, $slots[$s].preset) + @($races[$s] | Select-Object -Skip 1)) { if ($n) { $r = Figure3D $n 100 $s; "{0,-8} {1,-22} {2}" -f $s, $n, $(if ($r) { 'ok' } else { 'no package' }) } } }
  return }
function Choices($s) {   # what this slot offers now: never a name another slot shows
  $all = @(@{ mode = 'standard'; name = '' }, @{ mode = 'preset'; name = '' }) + @($races[$s] | Select-Object -Skip 1 | Where-Object { $raceInfo[$s][$_].legend } | ForEach-Object { @{ mode = 'race'; name = $_ } }) + @(Own $s | ForEach-Object { @{ mode = 'hero'; name = $_.name } })
  $t = @(Taken $s); @($all | Where-Object { @(Names-Of $s $_ | Where-Object { $t -notcontains $_ }).Count -gt 0 }) }
function Reserved-Names {   # standard heroes and legends: no own hero may take one of these
  foreach ($s in $slots.Keys) { $slots[$s].hero; $slots[$s].preset
    foreach ($r in @($races[$s] | Select-Object -Skip 1)) { if ($raceInfo[$s][$r].legend) { $r; $raceInfo[$s][$r].names | Where-Object { $_ } } } } }
function Name-Taken($name, $self) {   # $self: the own hero being edited, or $null
  (@(Reserved-Names) -contains $name) -or (@($heroes | Where-Object { $_.name -eq $name -and -not [object]::ReferenceEquals($_, $self) }).Count -gt 0) }
function Free-Names($h, $self) {
  $l = @(Names $h | Where-Object { -not (Name-Taken $_ $self) } | Select-Object -Unique)
  if (-not $l.Count) { $l = @($slots[$h.slot].names | Where-Object { -not (Name-Taken $_ $self) }) }   # the people has no free name left
  if (-not $l.Count) { $base = $slots[$h.slot].names[0]; $k = 2; while (Name-Taken "$base $k" $self) { $k++ }; $l = @("$base $k") }
  $l }
function New-Hero($s) { $look = [ordered]@{}; foreach ($k in $slots[$s].looks.Keys) { $look[$k] = 0 }
  $h = @{ slot = $s; race = $slots[$s].race; origin = $slots[$s].origins[0]; look = $look; name = '' }; $h.name = @(Free-Names $h $null)[0]; $h }
function Copy-Hero($o) { $look = [ordered]@{}; foreach ($k in $slots[$o.slot].looks.Keys) { $look[$k] = [int]$o.look[$k] }   # to edit: the list entry stays untouched until saved
  @{ slot = $o.slot; race = $o.race; origin = $o.origin; look = $look; name = $o.name } }
function CreateRows { $h = $state.new; $r = @('slot'); if (@(Volks $h.slot).Count -gt 1) { $r += 'volk' }; if (@(Bodies $h.slot (Volk-Of $h.slot $h.race)).Count -gt 1) { $r += 'race' }
  $r + 'name' + 'origin' + $(if ($h.race -eq $slots[$h.slot].race) { @($slots[$h.slot].looks.Keys) } else { @() }) + 'save' }   # own face, hair and beard only on the slot's own body
function Panel($column, $active) { $bd = New-Object Windows.Controls.Border -Property @{ Margin = '24,12,24,12'; Padding = '18'; BorderThickness = '2'; CornerRadius = '6'; Background = '#14181d'; BorderBrush = $(if ($active) { '#d8b45a' } else { '#2a3038' }) }
  $sp = New-Object Windows.Controls.StackPanel; $bd.Child = $sp; [Windows.Controls.Grid]::SetColumn($bd, $column); $body.Children.Add($bd) | Out-Null; $sp }
function Line($sp, $t, $sel, $size = 26) { $sp.Children.Add((Text $(if ($sel) { "◄   $t   ►" } else { $t }) $size $(if ($sel) { '#ffffff' } else { '#9aa3ad' }))) | Out-Null }
function Render {
  $anim.Clear(); $body.Children.Clear(); $body.ColumnDefinitions.Clear(); $h = [Math]::Max(200, $w.ActualHeight * 0.5); $hint = ''; $foot.Foreground = '#9aa3ad'
  switch ($state.screen) {
    'start' { $head.Text = 'DER KRIEG IM NORDEN'; $body.ColumnDefinitions.Add((New-Object Windows.Controls.ColumnDefinition)); $sp = Panel 0 $false; $sp.VerticalAlignment = 'Center'
      for ($i = 0; $i -lt $menu.Count; $i++) { $sp.Children.Add((Text $menu[$i] 36 $(if ($i -eq $state.row) { '#ffffff' } else { '#7d8792' }))) | Out-Null }
      $hint = "Team: $(@($slotNames | ForEach-Object { Shown-Name $_ }) -join ' · ')`n▲ ▼  wählen      A  bestätigen      B  Beenden" }
    'team' { $head.Text = 'WÄHLE DEINE GEFÄHRTEN'
      for ($i = 0; $i -lt 3; $i++) { $s = $slotNames[$i]; $d = $slots[$s]; $body.ColumnDefinitions.Add((New-Object Windows.Controls.ColumnDefinition)); $active = $i -eq $state.slot; $sp = Panel $i $active
        $who = switch ($team[$s].mode) { 'standard' { $d.hero } 'preset' { $d.preset } default { $team[$s].name } }
        $own = if ($team[$s].mode -eq 'hero') { Own $s | Where-Object { $_.name -eq $who } | Select-Object -First 1 }
        $sp.Children.Add((Text $d.title 24 '#9aa3ad')) | Out-Null
        $sp.Children.Add((Picture $(if ($team[$s].mode -eq 'race') { "races\$who" } elseif ($own) { Hero-Pictures $own } else { $who }) ($h * 1.16) $true $s)) | Out-Null
        Line $sp $(if ($team[$s].mode -eq 'race') { Shown-Name $s } else { $who }) $active 38
        $sp.Children.Add((Text $(switch ($team[$s].mode) { 'preset' { 'Legende' } 'hero' { "$(Volk-Of $s $own.race) · $($own.origin)" } 'race' { "$(Volk-Of $s $who)" + $(if ($raceInfo[$s][$who].legend) { ' · Legende' }) + $(if (@(Free-Of $s $team[$s]).Count -gt 1) { '   ▲▼ Name' }) } default { "$($d.race) · Standardheld" } }) 22 '#7d8792')) | Out-Null
        $st = (Race-Info $s).stats; $was = $statAt[$s].was   # start values: the figure's own, else those of the slot's hero
        $v = @(); $q = 0; foreach ($k in 'str', 'int', 'agi', 'vit') { $v += $(if ($st -and $null -ne $st.$k) { [int]$st.$k } else { $was[$q] }); $q++ }   # not $i: that is the column counter
        $sp.Children.Add((Text "Stärke $($v[0])   Wille $($v[1])   Geschick $($v[2])   Ausdauer $($v[3])" 19 '#b9a36a')) | Out-Null
        $all = @(Choices $s); $at = 0; for ($n = 0; $n -lt $all.Count; $n++) { if ($all[$n].mode -eq $team[$s].mode -and $all[$n].name -eq $team[$s].name) { $at = $n } }
        $sp.Children.Add((Text "$($at + 1) / $($all.Count)" 18 '#5d6670')) | Out-Null }
      $hint = 'LB / RB  Platz      ◄ ►  Held wählen      A / START  Spielen      B  Zurück' }
    'heroes' { $head.Text = 'EIGENE HELDEN'
      if (-not $heroes.Count) { $body.ColumnDefinitions.Add((New-Object Windows.Controls.ColumnDefinition)); $sp = Panel 0 $false; $sp.VerticalAlignment = 'Center'
        $sp.Children.Add((Text 'Noch keine eigenen Helden. X erstellt einen.' 30 '#9aa3ad')) | Out-Null; $hint = 'X  neuen Helden erstellen      B  Zurück' }
      else {
        $state.pick = [Math]::Max(0, [Math]::Min($state.pick, $heroes.Count - 1)); $o = $heroes[$state.pick]
        0..1 | ForEach-Object { $body.ColumnDefinitions.Add((New-Object Windows.Controls.ColumnDefinition)) }
        $left = Panel 0 $false; $left.Children.Add((Text "$($slots[$o.slot].title) · $(Volk-Of $o.slot $o.race)" 24 '#9aa3ad')) | Out-Null
        $left.Children.Add((Picture (Hero-Pictures $o) ($h * 1.15) $false $o.slot)) | Out-Null
        $sp = Panel 1 $true
        $show = [int][Math]::Max(3, [Math]::Floor(($w.ActualHeight - 340) / 90))   # as many as fit, the list scrolls with the selection
        $first = [int][Math]::Max(0, [Math]::Min($state.pick - [Math]::Floor($show / 2), $heroes.Count - $show))
        if ($first -gt 0) { $sp.Children.Add((Text '▲' 18 '#5d6670')) | Out-Null }
        for ($r = $first; $r -lt [Math]::Min($heroes.Count, $first + $show); $r++) { $e = $heroes[$r]
          Line $sp $e.name ($r -eq $state.pick) 30
          $sp.Children.Add((Text "$($slots[$e.slot].title) · $(Volk-Of $e.slot $e.race) · $($e.origin)" 18 '#7d8792')) | Out-Null }
        if ($first + $show -lt $heroes.Count) { $sp.Children.Add((Text '▼' 18 '#5d6670')) | Out-Null }
        $hint = '▲ ▼  wählen      A  bearbeiten      X  neuen Helden erstellen      Y  löschen      B  Zurück'
        if ($state.confirm) { $hint = 'Wirklich löschen?  A Ja / B Nein'; $foot.Foreground = '#ffffff' } } }
    'create' { $head.Text = $(if ($state.edit) { 'HELDEN BEARBEITEN' } else { 'NEUEN HELDEN ERSTELLEN' }); $n = $state.new; $d = $slots[$n.slot]; $rows = @(CreateRows); $k = $rows[$state.row]
      0..1 | ForEach-Object { $body.ColumnDefinitions.Add((New-Object Windows.Controls.ColumnDefinition)) }
      $left = Panel 0 $false; $left.Children.Add((Text $(if ($n.look.Contains("$k")) { "$($labels[$k]) $($n.look[$k] + 1)" } else { "$($d.title) · $(Volk-Of $n.slot $n.race)" }) 24 '#9aa3ad')) | Out-Null
      $left.Children.Add((Picture $(if ($n.race -ne $d.race) { "races\$($n.race)", $d.hero } elseif ($n.look.Contains("$k")) { "$($n.slot)\$k-$($n.look[$k])", $d.hero } else { $d.hero }) ($h * 1.15) $false $n.slot)) | Out-Null
      $sp = Panel 1 $true
      for ($r = 0; $r -lt $rows.Count; $r++) { $x = $rows[$r]
        $t = switch ($x) { 'slot' { "Klasse:   $($d.title)" + $(if ($state.edit) { '  (fest)' }) } 'volk' { "Volk:   $(Volk-Of $n.slot $n.race)" } 'race' { "Vorlage:   $($n.race)" } 'name' { "Name:   $($n.name)" } 'origin' { "Herkunft:   $($n.origin)" } 'save' { 'Speichern' } default { '{0}:   {1} / {2}' -f $labels[$x], ($n.look[$x] + 1), $d.looks[$x] } }
        if ($x -eq 'save') { $sp.Children.Add((Text $t 30 $(if ($r -eq $state.row) { '#d8b45a' } else { '#7d8792' }))) | Out-Null } else { Line $sp $t ($r -eq $state.row) } }
      $hint = '▲ ▼  Zeile      ◄ ►  ändern      A  Speichern      B  Abbrechen      (Name auch per Tastatur)' }
  }
  $foot.Text = if ($state.msg) { $state.msg } else { $hint }
  if ($state.warn) { $foot.Foreground = '#ff5a4a'; $foot.Text = "$($state.warn)`n$hint" }
}
function Cycle($list, $current, $step) { $list = @($list); $list[([Math]::Max(0, [array]::IndexOf($list, $current)) + $step + $list.Count) % $list.Count] }
function Start-Team {   # copy the team into the game and start it; an error stays on screen (Press catches it)
  $state.busy = $true; $foot.Foreground = '#d8b45a'; $foot.Text = 'Team wird vorbereitet ...'
  $w.Dispatcher.Invoke([Action]{}, 'Render')   # draw the message before the copy blocks the window
  Save-Team; Apply-Team; $state.proc = Start-Game; $state.play = $true; $w.Hide() }   # hiding ends ShowDialog, see the loop at the end
function Act($a) {
  $state.msg = ''; $state.warn = ''; $step = if ($a -in 'left', 'prev') { -1 } else { 1 }
  switch ($state.screen) {
    'start' { switch ($a) {
        'up' { $state.row = ($state.row + $menu.Count - 1) % $menu.Count } 'down' { $state.row = ($state.row + 1) % $menu.Count }
        'ok' { switch ($state.row) { 0 { $state.screen = 'team'; $state.slot = 0 } 1 { $state.screen = 'heroes'; $state.pick = 0; $state.confirm = $false } 2 { $w.Close() } } }
        'back' { $w.Close() } } }
    'team' { $s = $slotNames[$state.slot]; switch ($a) {
        { $_ -in 'prev', 'next' } { $state.slot = ($state.slot + $step + 3) % 3 }
        { $_ -in 'up', 'down' } { $n = @(if ($team[$s].mode -eq 'race') { Free-Of $s $team[$s] }); if ($n.Count -gt 1) { $team[$s].alias = $n[([array]::IndexOf($n, (Shown-Name $s)) + $(if ($a -eq 'up') { -1 } else { 1 }) + $n.Count) % $n.Count] } }
        { $_ -in 'left', 'right' } { $all = @(Choices $s); $at = 0; for ($n = 0; $n -lt $all.Count; $n++) { if ($all[$n].mode -eq $team[$s].mode -and $all[$n].name -eq $team[$s].name) { $at = $n } }
          $team[$s] = $all[($at + $step + $all.Count) % $all.Count]
          if ($team[$s].mode -eq 'race') { $team[$s].alias = @(Free-Of $s $team[$s])[0] } }
        'ok' { Start-Team; return }
        'back' { Save-Team; $state.screen = 'start'; $state.row = 0 } } }
    'heroes' { if ($state.confirm) { switch ($a) {   # only yes or no
          'ok' { $o = $heroes[$state.pick]; $heroes.Remove($o); Save-Heroes
            if ($team[$o.slot].mode -eq 'hero' -and $team[$o.slot].name -eq $o.name) { $team[$o.slot] = @{ mode = 'standard'; name = '' }; Fix-Team; Save-Team }
            $state.confirm = $false; $state.msg = "$($o.name) gelöscht." }
          'back' { $state.confirm = $false } } }
      else { switch ($a) {
          'up' { if ($heroes.Count) { $state.pick = ($state.pick + $heroes.Count - 1) % $heroes.Count } } 'down' { if ($heroes.Count) { $state.pick = ($state.pick + 1) % $heroes.Count } }
          'ok' { if ($heroes.Count) { $state.edit = $heroes[$state.pick]; $state.new = Copy-Hero $state.edit; $state.screen = 'create'; $state.row = 1 } }
          'new' { $state.edit = $null; $state.new = New-Hero $slotNames[0]; $state.screen = 'create'; $state.row = 0 }
          'del' { if ($heroes.Count) { $state.confirm = $true } }
          'back' { $state.screen = 'start'; $state.row = 1 } } } }
    'create' { $n = $state.new; $rows = @(CreateRows); $k = $rows[$state.row]; switch ($a) {
        'up' { $state.row = ($state.row + $rows.Count - 1) % $rows.Count } 'down' { $state.row = ($state.row + 1) % $rows.Count }
        { $_ -in 'left', 'right' } { switch ($k) {
            'slot' { if ($state.edit) { $state.msg = 'Die Klasse bleibt beim Bearbeiten.' } else { $state.new = New-Hero (Cycle $slotNames $n.slot $step) } }
            'volk' { $n.race = @(Bodies $n.slot (Cycle (Volks $n.slot) (Volk-Of $n.slot $n.race) $step))[0]; $n.origin = @(Origins $n)[0]; if (-not $state.edit) { $n.name = @(Free-Names $n $null)[0] } }
            'race' { $n.race = Cycle (Bodies $n.slot (Volk-Of $n.slot $n.race)) $n.race $step; if (-not $state.edit) { $n.name = @(Free-Names $n $null)[0] } }
            'name' { $n.name = Cycle (Free-Names $n $state.edit) $n.name $step } 'origin' { $n.origin = Cycle (Origins $n) $n.origin $step } 'save' { }
            default { $max = $slots[$n.slot].looks[$k]; $n.look[$k] = ($n.look[$k] + $step + $max) % $max } } }
        'ok' { $n.name = "$($n.name)".Trim()
          if (-not $n.name) { $state.msg = 'Der Held braucht einen Namen.' }
          elseif (Name-Taken $n.name $state.edit) { $state.msg = "Den Namen $($n.name) gibt es schon." }
          else { $copy = @{}; foreach ($x in @($n.look.Keys)) { $copy[$x] = $n.look[$x] }
            if ($state.edit) { $o = $state.edit; $old = $o.name; $o.name = $n.name; $o.race = $n.race; $o.origin = $n.origin; $o.look = $copy; Save-Heroes
              if ($team[$o.slot].mode -eq 'hero' -and $team[$o.slot].name -eq $old) { $team[$o.slot].name = $n.name }
              $state.msg = "$($n.name) ist gespeichert." }
            else { $o = @{ name = $n.name; slot = $n.slot; race = $n.race; origin = $n.origin; look = $copy }; [void]$heroes.Add($o); Save-Heroes
              $team[$n.slot] = @{ mode = 'hero'; name = $n.name }; $state.msg = "$($n.name) ist erstellt und im Team." }
            Fix-Team; Save-Team; $state.pick = $heroes.IndexOf($o); $state.edit = $null; $state.screen = 'heroes' } }
        'back' { $state.edit = $null; $state.screen = 'heroes' } } }
  }
  Render
}
function Show-Error($e) {
  $state.busy = $false; $state.err = "Fehler: $($e.Exception.Message)      B zurück"
  Write-Log "error: $($e.Exception.Message) $($e.InvocationInfo.PositionMessage -replace '\s+', ' ')"
  $foot.Foreground = '#ff5a4a'; $foot.TextWrapping = 'Wrap'; $foot.Text = $state.err }
function Press($a) {   # every key and pad button: an exception is shown instead of closing the window
  if ($state.busy -or $state.play) { return }
  try { if ($state.err) { if ($a -eq 'back') { $state.err = ''; Render }; return }
    Act $a } catch { Show-Error $_ } }
$w.Add_KeyDown({ $key = "$($_.Key)"
  if (-not $state.err -and -not $state.busy -and $state.screen -eq 'create' -and @(CreateRows)[$state.row] -eq 'name') { $n = $state.new   # type a name
    if ($key -match '^[A-Z]$' -and $n.name.Length -lt 16) { $n.name += $(if ($n.name) { $key.ToLower() } else { $key }); Render; return }
    if ($key -eq 'Back') { if ($n.name) { $n.name = $n.name.Substring(0, $n.name.Length - 1) }; Render; return } }
  $a = @{ Q = 'prev'; E = 'next'; Up = 'up'; Down = 'down'; Left = 'left'; Right = 'right'; Return = 'ok'; Escape = 'back'; Delete = 'del'; N = 'new'; Insert = 'new' }[$key]; if ($a) { Press $a } })
# controller: buttons of all four pads, an action fires when a button goes down
$map = @((0x0001, 'up'), (0x0002, 'down'), (0x0004, 'left'), (0x0008, 'right'), (0x0010, 'ok'), (0x1000, 'ok'), (0x0100, 'prev'), (0x0200, 'next'), (0x2000, 'back'), (0x4000, 'new'), (0x8000, 'del'))
$last = @(0, 0, 0, 0); $buf = New-Object byte[] 16
$timer = New-Object Windows.Threading.DispatcherTimer -Property @{ Interval = [TimeSpan]::FromMilliseconds(30) }
$timer.Add_Tick({ if ($state.front) { $state.front = $false; Show-Front }
  for ($i = 0; $i -lt 4; $i++) { if ([HeroEditor.Pad]::XInputGetState($i, $buf) -ne 0) { $last[$i] = 0; continue }
    $now = [BitConverter]::ToUInt16($buf, 4); $x = [BitConverter]::ToInt16($buf, 8); $y = [BitConverter]::ToInt16($buf, 10)
    if ($y -gt 20000) { $now = $now -bor 1 }; if ($y -lt -20000) { $now = $now -bor 2 }; if ($x -lt -20000) { $now = $now -bor 4 }; if ($x -gt 20000) { $now = $now -bor 8 }
    $down = $now -band (-bnot $last[$i]); $last[$i] = $now
    foreach ($m in $map) { if ($down -band $m[0]) { Press $m[1]; break } }
    if ($state.play) { break } } })
$film = New-Object Windows.Threading.DispatcherTimer -Property @{ Interval = [TimeSpan]::FromMilliseconds(110) }
$film.Add_Tick({ foreach ($a in $anim) { $next = $a.at + $a.step; if ($next -lt 0 -or $next -ge $a.frames.Count) { $a.step = -$a.step; $next = $a.at + $a.step }; $a.at = $next; $a.image.Source = Bitmap $a.frames[$next] } })
function Show-Front {   # Windows may refuse the foreground to a process that did not have it: minimise and restore then
  $w.WindowState = 'Maximized'; $null = $w.Activate()
  if (-not [HeroEditor.Pad]::SetForegroundWindow((New-Object Windows.Interop.WindowInteropHelper $w).Handle)) { $w.WindowState = 'Minimized'; $w.WindowState = 'Maximized'; $null = $w.Activate() } }
function Stop-Viewers {   # nothing of the menu keeps drawing while the game has the GPU
  $anim.Clear(); $body.Children.Clear()
  foreach ($v in @($viewers.Values)) { try { if ($v.Parent) { $v.Parent.Child = $null }; Stop-Viewer3D $v } catch { } }
  $viewers.Clear(); [GC]::Collect() }
# menu.up tells start.cmd that the menu was on screen: ending the editor later, however, must not start the game again
$w.Add_Loaded({ $w.Activate(); Render; try { Set-Content -LiteralPath (Join-Path $here 'menu.up') -Value '' } catch { } })
$timer.Start(); $film.Start()
while ($true) {
  $w.ShowDialog() | Out-Null; $timer.Stop(); $film.Stop()   # returns on Beenden (closed) or after a game start (hidden)
  if (-not $state.play) { break }
  Stop-Viewers
  if ($Once -or $NoStart) { break }
  try {
    $ran = Wait-Game $state.proc
    $state.play = $false; $state.busy = $false; $state.proc = $null; $state.screen = 'start'; $state.row = 0; $state.confirm = $false; $state.err = ''; $state.msg = ''
    if ($ran -lt 60) { Write-Log "the game ended after $ran s (-1: it never appeared)"; $state.warn = "Das Spiel wurde unerwartet beendet. Protokoll: $logFile" }
    for ($i = 0; $i -lt 4; $i++) { $last[$i] = 0xFFFF }   # a button still held from the game does not count
    Render; $state.front = $true; $timer.Start(); $film.Start()
  } catch { Write-Log "back to the menu: $($_.Exception.Message)"; $state.play = $false; break }
}
if ($state.play -and $state.proc) { $null = Wait-Game $state.proc }   # -Once: Steam keeps tracking the game
