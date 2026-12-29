# Hero Editor for The Lord of the Rings: War in the North - Legacy Edition.
# A start menu in front of the game: create own heroes, choose the team of three (original hero, preset or own hero), play.
# Controller: stick or d-pad to move, A or START confirm, B back, Y delete an own hero. Keyboard: arrows, Enter, Esc, Del.
# Usage: HeroEditor.ps1 [-Game <folder of witn.exe>] [-Apply] [-NoStart] [game command of Steam ...]
[CmdletBinding(PositionalBinding = $false)]   # the words Steam passes must all land in $Command
param([string]$Game, [switch]$Apply, [switch]$NoStart, [Parameter(ValueFromRemainingArguments)]$Command)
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
$slots = [ordered]@{
  warrior = @{ title = 'Krieger'; race = 'Zwerg';  hero = 'Farin';   preset = 'Gimli';   def = 'dwarf_male';       looks = [ordered]@{ Skin = 5; Hair = 6; HairColor = 5; FacialHair = 6; Eyes = 8 }; origins = 'Erebor', 'Eisenberge', 'Blaue Berge', 'Nordinbad', 'Graue Berge'; names = 'Borin', 'Thorgrim', 'Hadrin', 'Kargan', 'Durak', 'Brunar', 'Skorri', 'Uldrik' }
  mage    = @{ title = 'Magier';  race = 'Elbin';  hero = 'Andriel'; preset = 'Gandalf'; def = 'elf_female_mage';  looks = [ordered]@{ Skin = 5; Hair = 7; HairColor = 8; Eyes = 8 }; origins = 'Bruchtal', 'Düsterwald', 'Lórien', 'Graue Anfurten', 'Lindon'; names = 'Elyra', 'Sindael', 'Mirwen', 'Thaliel', 'Nimriel', 'Aerlin', 'Ilvane', 'Morgath' }
  ranger  = @{ title = 'Waldläufer'; race = 'Mensch'; hero = 'Eradan'; preset = 'Aragorn'; def = 'human_male_scout'; looks = [ordered]@{ Skin = 5; Hair = 6; HairColor = 8; FacialHair = 6; Eyes = 8 }; origins = 'Dúnedain des Nordens', 'Bree', 'Gondor', 'Rohan', 'Thal', 'Angmar'; names = 'Aldric', 'Corwin', 'Theron', 'Maelor', 'Garrick', 'Draven', 'Varek', 'Rhogar' }
}
$labels = @{ Skin = 'Gesicht'; Hair = 'Frisur'; HairColor = 'Haarfarbe'; FacialHair = 'Bart'; Eyes = 'Augen' }
$modes = 'standard', 'preset', 'race', 'hero'   # race: a ready hero with one of the bodies in races\<slot>\
$races = @{}   # per slot: the original race first, then every folder in races\<slot>\ (a body made of files of the game)
foreach ($s in $slots.Keys) { $races[$s] = @($slots[$s].race) + @(Get-ChildItem (Join-Path $here "races\$s") -Directory -ErrorAction SilentlyContinue | ForEach-Object Name) }

# ---- own heroes and team: load, save
$heroes = New-Object Collections.ArrayList
if (Test-Path $heroFile) { $list = Get-Content $heroFile -Raw -Encoding UTF8 | ConvertFrom-Json   # PowerShell 5 hands an array over as one object: loop over the variable
  foreach ($h in $list) {
    if (-not $h.name -or -not $slots.Contains("$($h.slot)")) { continue }
    $look = @{}; foreach ($k in $slots[$h.slot].looks.Keys) { $n = $h.look.$k; $look[$k] = if ($n -is [int] -and $n -ge 0 -and $n -lt $slots[$h.slot].looks[$k]) { $n } else { 0 } }
    [void]$heroes.Add(@{ name = "$($h.name)"; slot = "$($h.slot)"; race = $(if ($h.race -in $races[$h.slot]) { "$($h.race)" } else { $slots[$h.slot].race }); origin = $(if ($h.origin -in $slots[$h.slot].origins) { "$($h.origin)" } else { $slots[$h.slot].origins[0] }); look = $look }) } }
function Save-Heroes { ConvertTo-Json @($heroes) -Depth 4 | Set-Content $heroFile -Encoding UTF8 }
function Own($s) { @($heroes | Where-Object { $_.slot -eq $s }) }
$team = @{}
foreach ($s in $slots.Keys) { $team[$s] = @{ mode = 'standard'; name = '' } }
if (Test-Path $cfgFile) {
  $j = Get-Content $cfgFile -Raw -Encoding UTF8 | ConvertFrom-Json
  foreach ($s in $slots.Keys) { if ($j.$s -and $j.$s.mode -in $modes) { $team[$s].mode = $j.$s.mode; $team[$s].name = $(if ($j.$s.mode -in 'hero', 'race') { "$($j.$s.name)" } else { '' }) }
    if ($team[$s].mode -eq 'race' -and $team[$s].name -notin @($races[$s] | Select-Object -Skip 1)) { $team[$s] = @{ mode = 'standard'; name = '' } }
    if ($team[$s].mode -eq 'hero' -and -not (Own $s | Where-Object { $_.name -eq $team[$s].name })) { $team[$s] = @{ mode = 'standard'; name = '' } } }
}
function Save-Team { $team | ConvertTo-Json -Depth 4 | Set-Content $cfgFile -Encoding UTF8 }

# ---- hero definition: the default look of a new hero
function Set-Look([string]$source, [string]$target, $look) {
  $b = [IO.File]::ReadAllBytes($source); $base = [BitConverter]::ToUInt32($b, 16)
  if ($base + [BitConverter]::ToUInt32($b, 8) -ne $b.Length) { throw "unknown layout: $source" }
  $l1 = [Text.Encoding]::GetEncoding(28591); $t = $l1.GetString($b)
  foreach ($key in $look.Keys) {
    $name = if ($key -eq 'Skin') { 'ind0' } else { $key }; $hits = @(); $at = $base
    while (($at = $t.IndexOf("$name`0", $at + 1, [StringComparison]::Ordinal)) -gt 0) {
      if ($t[$at - 1] -match '[A-Za-z]') { continue }
      $ptr = $l1.GetString([BitConverter]::GetBytes([uint32]($at - $base - 8))); $i = $base - 1
      while (($i = $t.IndexOf($ptr, $i + 1, [StringComparison]::Ordinal)) -gt 0) {
        if (($i - $base) % 4) { continue }
        $ok = $true; if ($key -ne 'Skin') { foreach ($n in 0..11) { $f = [BitConverter]::ToSingle($b, $i + 4 + 4 * $n); if ($f -lt 0 -or $f -ge 64 -or $f -ne [math]::Floor($f)) { $ok = $false } } }
        if ($ok) { $hits += $i + 4 } } }
    if ($hits.Count -ne 1) { throw "$key`: $($hits.Count) places in $source, expected 1" }
    [BitConverter]::GetBytes([single]$look[$key]).CopyTo($b, $hits[0])
  }
  [IO.File]::WriteAllBytes($target, $b)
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
function Set-Armour($s, $fixed, $step) {
  # Fixed look ("fixed": true in race.json): every armour model of this body type is replaced by the hero's own
  # small eye model, so equipped pieces count with their values but the figure always looks the same.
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
    foreach ($f in $models) { Copy-Item -LiteralPath $eyes.FullName $f.FullName -Force -ErrorAction Stop } }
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
function Apply-Team {
  if (Get-Process witn -ErrorAction SilentlyContinue) { throw 'Das Spiel läuft noch.' }
  foreach ($s in $slots.Keys) {
    $src = Join-Path $vanilla $s; if (-not (Test-Path $src)) { throw "Originaldateien fehlen: $src (Setup.ps1 ausführen)" }
    $files = Get-ChildItem $src -Recurse -File | ForEach-Object { $_.FullName.Substring($src.Length + 1) }
    $fixed = [bool](Race-Info $s).fixed; Set-Armour $s $fixed 'before'
    $pre = Join-Path $presets $slots[$s].preset
    foreach ($r in $files) { $from = Join-Path $src $r
      if ($team[$s].mode -eq 'preset' -and (Test-Path -LiteralPath (Join-Path $pre $r))) { $from = Join-Path $pre $r }
      Copy-Item -LiteralPath $from (Join-Path $Game $r) -Force -ErrorAction Stop }
    $def = "$defs\$($slots[$s].def).s2.sdf"
    if ($team[$s].mode -eq 'race') { $look = @{}; foreach ($k in $slots[$s].looks.Keys) { $look[$k] = 0 }; $h = @{ race = $team[$s].name; look = $look } }
    if ($team[$s].mode -eq 'hero') { $h = Own $s | Where-Object { $_.name -eq $team[$s].name } | Select-Object -First 1
      if (-not $h) { throw "Held nicht gefunden: $($team[$s].name)" } }
    if ($team[$s].mode -in 'hero', 'race') {
      $body = Join-Path $here "races\$s\$($h.race)"; $look = @{}; foreach ($k in $h.look.Keys) { $look[$k] = $h.look[$k] }
      $info = Join-Path $body 'race.json'   # optional: looks this body forces, e.g. a number without a model hides the hero's own hair
      if (Test-Path $info) { $forced = (Get-Content $info -Raw -Encoding UTF8 | ConvertFrom-Json).look; foreach ($k in @($look.Keys)) { if ($null -ne $forced.$k) { $look[$k] = [int]$forced.$k } } }
      Set-Look (Join-Path $src $def) (Join-Path $Game $def) $look
      Set-Stats $s (Join-Path $Game $def) (Race-Info $s).stats
      if (Test-Path $body) { foreach ($f in Get-ChildItem $body -Recurse -File -Exclude race.json, race.off) { $r = $f.FullName.Substring($body.Length + 1)
          if ($files -notcontains $r) { throw "races\$s\$($h.race): $r is not a file of this hero" }
          Copy-Item -LiteralPath $f.FullName (Join-Path $Game $r) -Force -ErrorAction Stop } } }
    Set-Armour $s $fixed 'after'
  }
}
function Start-Game {   # with the command Steam passed: run it and stay until the game ends, so Steam keeps tracking it
  if ($NoStart) { return }
  if (-not $Command) { Start-Process 'steam://rungameid/2523770'; return }
  $run = @{ FilePath = $Command[0]; WorkingDirectory = (Split-Path -Parent $Command[0]); Wait = $true }; $rest = @($Command | Select-Object -Skip 1); if ($rest) { $run.ArgumentList = $rest }
  Start-Process @run }
if ($Apply) { Apply-Team; Start-Game; 'team applied'; return }

# ---- window
Add-Type -AssemblyName PresentationFramework, PresentationCore, WindowsBase
Add-Type -Namespace HeroEditor -Name Pad -MemberDefinition '[DllImport("xinput1_4.dll")] public static extern int XInputGetState(int index, byte[] state);'
$w = New-Object Windows.Window -Property @{ WindowStyle = 'None'; WindowState = 'Maximized'; Topmost = $true; Background = '#0b0d10'; Title = 'Hero Editor'; FontFamily = 'Georgia' }
$root = New-Object Windows.Controls.Grid; $w.Content = $root
0..2 | ForEach-Object { $root.RowDefinitions.Add((New-Object Windows.Controls.RowDefinition -Property @{ Height = @('Auto', '*', 'Auto')[$_] })) }
function Text($text, $size, $color) { New-Object Windows.Controls.TextBlock -Property @{ Text = $text; FontSize = $size; Foreground = $color; TextAlignment = 'Center'; Margin = '0,6,0,6' } }
$imgCache = @{}; $anim = New-Object Collections.ArrayList   # pictures on screen that play a frame sequence
function Bitmap($f) { if (-not $imgCache[$f]) { $bmp = New-Object Windows.Media.Imaging.BitmapImage; $bmp.BeginInit(); $bmp.CacheOption = 'OnLoad'; $bmp.UriSource = [Uri]$f; $bmp.EndInit(); $bmp.Freeze(); $imgCache[$f] = $bmp }; $imgCache[$f] }
function Picture([string[]]$names, $height, $fill = $false) {
  # The first that exists: a folder <name>\ with frames (played back and forth) or <name>.jpg; else an empty frame.
  # $fill: use the full width and show the upper part of the picture.
  $box = New-Object Windows.Controls.Border -Property @{ Height = $height; Margin = '0,8,0,8'; Background = '#0e1115'; CornerRadius = '4'; ClipToBounds = $true }
  foreach ($n in $names) { $frames = @(Get-ChildItem (Join-Path $pics $n) -Filter *.jpg -ErrorAction SilentlyContinue | Sort-Object Name | ForEach-Object FullName)
    if (-not $frames) { $f = Join-Path $pics "$n.jpg"; if (Test-Path -LiteralPath $f) { $frames = @($f) } }
    if (-not $frames) { continue }
    $img = New-Object Windows.Controls.Image -Property @{ Source = (Bitmap $frames[0]); Stretch = $(if ($fill) { 'UniformToFill' } else { 'Uniform' }); VerticalAlignment = $(if ($fill) { 'Top' } else { 'Center' }) }
    if ($frames.Count -gt 1) { [void]$anim.Add(@{ image = $img; frames = $frames; at = 0; step = 1 }) }
    $box.Child = $img; return $box }
  $box.Child = Text 'kein Vorschaubild' 18 '#3a424c'; $box.Child.VerticalAlignment = 'Center'; $box }
$head = Text '' 44 '#d8b45a'; $head.Margin = '0,34,0,6'; $root.Children.Add($head) | Out-Null
$body = New-Object Windows.Controls.Grid; [Windows.Controls.Grid]::SetRow($body, 1); $root.Children.Add($body) | Out-Null
$foot = Text '' 22 '#9aa3ad'; $foot.Margin = '0,8,0,30'; [Windows.Controls.Grid]::SetRow($foot, 2); $root.Children.Add($foot) | Out-Null
$state = @{ screen = 'start'; row = 0; slot = 0; msg = ''; new = $null; del = '' }
$slotNames = @($slots.Keys); $menu = 'Spielen', 'Neuen Helden erstellen', 'Beenden'
function Choices($s) { @(@{ mode = 'standard'; name = '' }, @{ mode = 'preset'; name = '' }) + @($races[$s] | Select-Object -Skip 1 | ForEach-Object { @{ mode = 'race'; name = $_ } }) + @(Own $s | ForEach-Object { @{ mode = 'hero'; name = $_.name } }) }
function New-Hero($s) { $look = [ordered]@{}; foreach ($k in $slots[$s].looks.Keys) { $look[$k] = 0 }
  $free = @($slots[$s].names | Where-Object { $n = $_; -not ($heroes | Where-Object { $_.name -eq $n }) }); @{ slot = $s; race = $slots[$s].race; origin = $slots[$s].origins[0]; look = $look; name = $(if ($free) { $free[0] } else { "Held $($heroes.Count + 1)" }) } }
function CreateRows { $h = $state.new; $r = @('slot'); if ($races[$h.slot].Count -gt 1) { $r += 'race' }; $r + 'name' + 'origin' + @($slots[$h.slot].looks.Keys) + 'save' }
function Panel($column, $active) { $bd = New-Object Windows.Controls.Border -Property @{ Margin = '24,12,24,12'; Padding = '18'; BorderThickness = '2'; CornerRadius = '6'; Background = '#14181d'; BorderBrush = $(if ($active) { '#d8b45a' } else { '#2a3038' }) }
  $sp = New-Object Windows.Controls.StackPanel; $bd.Child = $sp; [Windows.Controls.Grid]::SetColumn($bd, $column); $body.Children.Add($bd) | Out-Null; $sp }
function Line($sp, $t, $sel, $size = 26) { $sp.Children.Add((Text $(if ($sel) { "◄   $t   ►" } else { $t }) $size $(if ($sel) { '#ffffff' } else { '#9aa3ad' }))) | Out-Null }
function Render {
  $anim.Clear(); $body.Children.Clear(); $body.ColumnDefinitions.Clear(); $h = [Math]::Max(200, $w.ActualHeight * 0.5); $hint = ''
  switch ($state.screen) {
    'start' { $head.Text = 'DER KRIEG IM NORDEN'; $body.ColumnDefinitions.Add((New-Object Windows.Controls.ColumnDefinition)); $sp = Panel 0 $false; $sp.VerticalAlignment = 'Center'
      for ($i = 0; $i -lt $menu.Count; $i++) { $sp.Children.Add((Text $menu[$i] 36 $(if ($i -eq $state.row) { '#ffffff' } else { '#7d8792' }))) | Out-Null }
      $sp.Children.Add((Text "Eigene Helden: $($heroes.Count)" 20 '#5d6670')) | Out-Null; $hint = '▲ ▼  wählen      A  bestätigen      B  Beenden' }
    'team' { $head.Text = 'WÄHLE DEINE GEFÄHRTEN'
      for ($i = 0; $i -lt 3; $i++) { $s = $slotNames[$i]; $d = $slots[$s]; $body.ColumnDefinitions.Add((New-Object Windows.Controls.ColumnDefinition)); $active = $i -eq $state.slot; $sp = Panel $i $active
        $who = switch ($team[$s].mode) { 'standard' { $d.hero } 'preset' { $d.preset } default { $team[$s].name } }
        $own = if ($team[$s].mode -eq 'hero') { Own $s | Where-Object { $_.name -eq $who } | Select-Object -First 1 }
        $sp.Children.Add((Text $d.title 24 '#9aa3ad')) | Out-Null
        $sp.Children.Add((Picture $(if ($team[$s].mode -eq 'race') { "races\$who" } elseif ($own) { "heroes\$who", "$s\Hair-$($own.look.Hair)", "$s\Skin-$($own.look.Skin)", $d.hero } else { $who }) ($h * 1.16) $true)) | Out-Null
        Line $sp $who $active 38
        $sp.Children.Add((Text $(switch ($team[$s].mode) { 'preset' { 'Legende' } 'hero' { "$($own.race) · $($own.origin)" } 'race' { 'Fremdes Volk' } default { $d.race } }) 22 '#7d8792')) | Out-Null
        $all = @(Choices $s); $at = 0; for ($n = 0; $n -lt $all.Count; $n++) { if ($all[$n].mode -eq $team[$s].mode -and $all[$n].name -eq $team[$s].name) { $at = $n } }
        $sp.Children.Add((Text "$($at + 1) / $($all.Count)" 18 '#5d6670')) | Out-Null }
      $hint = 'LB / RB  Platz      ◄ ►  Held wählen      START  Spielen      Y  eigenen Helden löschen      B  Zurück' }
    'create' { $head.Text = 'NEUEN HELDEN ERSTELLEN'; $n = $state.new; $d = $slots[$n.slot]; $rows = @(CreateRows); $k = $rows[$state.row]
      0..1 | ForEach-Object { $body.ColumnDefinitions.Add((New-Object Windows.Controls.ColumnDefinition)) }
      $left = Panel 0 $false; $left.Children.Add((Text $(if ($n.look.Contains("$k")) { "$($labels[$k]) $($n.look[$k] + 1)" } else { "$($d.title) · $($n.race)" }) 24 '#9aa3ad')) | Out-Null
      $left.Children.Add((Picture $(if ($n.look.Contains("$k")) { "$($n.slot)\$k-$($n.look[$k])", $d.hero } else { $d.hero }) ($h * 1.15))) | Out-Null
      $sp = Panel 1 $true
      for ($r = 0; $r -lt $rows.Count; $r++) { $x = $rows[$r]
        $t = switch ($x) { 'slot' { "Klasse:   $($d.title)" } 'race' { "Rasse:   $($n.race)" } 'name' { "Name:   $($n.name)" } 'origin' { "Herkunft:   $($n.origin)" } 'save' { 'Speichern' } default { '{0}:   {1} / {2}' -f $labels[$x], ($n.look[$x] + 1), $d.looks[$x] } }
        if ($x -eq 'save') { $sp.Children.Add((Text $t 30 $(if ($r -eq $state.row) { '#d8b45a' } else { '#7d8792' }))) | Out-Null } else { Line $sp $t ($r -eq $state.row) } }
      $hint = '▲ ▼  Zeile      ◄ ►  ändern      A  Speichern      B  Abbrechen      (Name auch per Tastatur)' }
  }
  $foot.Text = if ($state.msg) { $state.msg } else { $hint }
}
function Cycle($list, $current, $step) { $list = @($list); $list[([Math]::Max(0, [array]::IndexOf($list, $current)) + $step + $list.Count) % $list.Count] }
function Act($a) {
  $state.msg = ''; if ($a -ne 'del') { $state.del = '' }; $step = if ($a -in 'left', 'prev') { -1 } else { 1 }
  switch ($state.screen) {
    'start' { switch ($a) {
        'up' { $state.row = ($state.row + $menu.Count - 1) % $menu.Count } 'down' { $state.row = ($state.row + 1) % $menu.Count }
        'ok' { switch ($state.row) { 0 { $state.screen = 'team'; $state.slot = 0 } 1 { $state.screen = 'create'; $state.new = New-Hero $slotNames[0]; $state.row = 0 } 2 { $w.Close() } } }
        'back' { $w.Close() } } }
    'team' { $s = $slotNames[$state.slot]; switch ($a) {
        { $_ -in 'prev', 'next' } { $state.slot = ($state.slot + $step + 3) % 3 }
        { $_ -in 'left', 'right', 'up', 'down' } { $all = @(Choices $s); $at = 0; for ($n = 0; $n -lt $all.Count; $n++) { if ($all[$n].mode -eq $team[$s].mode -and $all[$n].name -eq $team[$s].name) { $at = $n } }
          if ($a -in 'up') { $step = -1 }; $team[$s] = $all[($at + $step + $all.Count) % $all.Count] }
        'del' { if ($team[$s].mode -ne 'hero') { $state.msg = 'Nur eigene Helden lassen sich löschen.' }
          elseif ($state.del -ne $team[$s].name) { $state.del = $team[$s].name; $state.msg = "$($state.del) wirklich löschen? Noch einmal Y drücken." }
          else { $gone = $heroes | Where-Object { $_.name -eq $state.del -and $_.slot -eq $s } | Select-Object -First 1; $heroes.Remove($gone); Save-Heroes; $team[$s] = @{ mode = 'standard'; name = '' }; Save-Team; $state.msg = "$($state.del) gelöscht."; $state.del = '' } }
        'ok' { $ok = $false; try { Save-Team; Apply-Team; $ok = $true } catch { $state.msg = "Fehler: $($_.Exception.Message)" }; if ($ok) { $state.play = $true; $w.Close() } }
        'back' { Save-Team; $state.screen = 'start'; $state.row = 0 } } }
    'create' { $n = $state.new; $rows = @(CreateRows); $k = $rows[$state.row]; switch ($a) {
        'up' { $state.row = ($state.row + $rows.Count - 1) % $rows.Count } 'down' { $state.row = ($state.row + 1) % $rows.Count }
        { $_ -in 'left', 'right' } { switch ($k) {
            'slot' { $state.new = New-Hero (Cycle $slotNames $n.slot $step) } 'race' { $n.race = Cycle $races[$n.slot] $n.race $step }
            'name' { $n.name = Cycle $slots[$n.slot].names $n.name $step } 'origin' { $n.origin = Cycle $slots[$n.slot].origins $n.origin $step } 'save' { }
            default { $max = $slots[$n.slot].looks[$k]; $n.look[$k] = ($n.look[$k] + $step + $max) % $max } } }
        'ok' { $n.name = $n.name.Trim()
          if (-not $n.name) { $state.msg = 'Der Held braucht einen Namen.' }
          elseif (($heroes | Where-Object { $_.name -eq $n.name }) -or ($slots.Values | Where-Object { $_.hero -eq $n.name -or $_.preset -eq $n.name })) { $state.msg = "Den Namen $($n.name) gibt es schon." }
          else { $copy = @{}; foreach ($x in @($n.look.Keys)) { $copy[$x] = $n.look[$x] }; [void]$heroes.Add(@{ name = $n.name; slot = $n.slot; race = $n.race; origin = $n.origin; look = $copy }); Save-Heroes; $team[$n.slot] = @{ mode = 'hero'; name = $n.name }; Save-Team
            $state.screen = 'team'; $state.slot = [array]::IndexOf($slotNames, $n.slot); $state.msg = "$($n.name) ist erstellt und im Team." } }
        'back' { $state.screen = 'start'; $state.row = 1 } } }
  }
  Render
}
$w.Add_KeyDown({ $key = "$($_.Key)"
  if ($state.screen -eq 'create' -and @(CreateRows)[$state.row] -eq 'name') { $n = $state.new   # type a name
    if ($key -match '^[A-Z]$' -and $n.name.Length -lt 16) { $n.name += $(if ($n.name) { $key.ToLower() } else { $key }); Render; return }
    if ($key -eq 'Back') { if ($n.name) { $n.name = $n.name.Substring(0, $n.name.Length - 1) }; Render; return } }
  $a = @{ Q = 'prev'; E = 'next'; Up = 'up'; Down = 'down'; Left = 'left'; Right = 'right'; Return = 'ok'; Escape = 'back'; Delete = 'del' }[$key]; if ($a) { Act $a } })
# controller: buttons of all four pads, an action fires when a button goes down
$map = @((0x0001, 'up'), (0x0002, 'down'), (0x0004, 'left'), (0x0008, 'right'), (0x0010, 'ok'), (0x1000, 'ok'), (0x0100, 'prev'), (0x0200, 'next'), (0x2000, 'back'), (0x8000, 'del'))
$last = @(0, 0, 0, 0); $buf = New-Object byte[] 16
$timer = New-Object Windows.Threading.DispatcherTimer -Property @{ Interval = [TimeSpan]::FromMilliseconds(30) }
$timer.Add_Tick({ for ($i = 0; $i -lt 4; $i++) { if ([HeroEditor.Pad]::XInputGetState($i, $buf) -ne 0) { $last[$i] = 0; continue }
    $now = [BitConverter]::ToUInt16($buf, 4); $x = [BitConverter]::ToInt16($buf, 8); $y = [BitConverter]::ToInt16($buf, 10)
    if ($y -gt 20000) { $now = $now -bor 1 }; if ($y -lt -20000) { $now = $now -bor 2 }; if ($x -lt -20000) { $now = $now -bor 4 }; if ($x -gt 20000) { $now = $now -bor 8 }
    $down = $now -band (-bnot $last[$i]); $last[$i] = $now
    foreach ($m in $map) { if ($down -band $m[0]) { Act $m[1]; break } } } })
$film = New-Object Windows.Threading.DispatcherTimer -Property @{ Interval = [TimeSpan]::FromMilliseconds(110) }
$film.Add_Tick({ foreach ($a in $anim) { $next = $a.at + $a.step; if ($next -lt 0 -or $next -ge $a.frames.Count) { $a.step = -$a.step; $next = $a.at + $a.step }; $a.at = $next; $a.image.Source = Bitmap $a.frames[$next] } })
$timer.Start(); $film.Start(); $w.Add_Loaded({ $w.Activate(); Render }); $w.ShowDialog() | Out-Null; $timer.Stop(); $film.Stop()
if ($state.play) { Start-Game }
