# Hero Editor for The Lord of the Rings: War in the North - Legacy Edition.
# A start menu in front of the game: choose the team of three (original hero, preset or own hero), then play.
# Controller: LB/RB hero, up/down row, left/right value, START play, B quit. Keyboard: Q/E, arrows, Enter, Esc.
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
$defs = 'res\entities\entitydefs\players\_bin\pc64'
$slots = [ordered]@{
  warrior = @{ title = 'Krieger'; race = 'Zwerg';  hero = 'Farin';   preset = 'Gimli';   def = 'dwarf_male';       looks = [ordered]@{ Skin = 5; Hair = 6; HairColor = 5; FacialHair = 6; Eyes = 10 } }
  mage    = @{ title = 'Magier';  race = 'Elbin';  hero = 'Andriel'; preset = 'Gandalf'; def = 'elf_female_mage';  looks = [ordered]@{ Skin = 5; Hair = 7; HairColor = 8; Eyes = 8 } }
  ranger  = @{ title = 'Waldläufer'; race = 'Mensch'; hero = 'Eradan'; preset = 'Aragorn'; def = 'human_male_scout'; looks = [ordered]@{ Skin = 5; Hair = 6; HairColor = 8; FacialHair = 6; Eyes = 8 } }
}
$labels = @{ Skin = 'Gesicht'; Hair = 'Frisur'; HairColor = 'Haarfarbe'; FacialHair = 'Bart'; Eyes = 'Augen' }
$modes = 'standard', 'preset', 'custom'
$races = @{}   # per slot: the original race first, then every folder in races\<slot>\ (a body made of files of the game)
foreach ($s in $slots.Keys) { $races[$s] = @($slots[$s].race) + @(Get-ChildItem (Join-Path $here "races\$s") -Directory -ErrorAction SilentlyContinue | ForEach-Object Name) }

# ---- team: load, save
$team = @{}
foreach ($s in $slots.Keys) { $team[$s] = @{ mode = 'standard'; name = ''; race = $slots[$s].race; look = @{} }; foreach ($k in $slots[$s].looks.Keys) { $team[$s].look[$k] = 0 } }
if (Test-Path $cfgFile) {
  $j = Get-Content $cfgFile -Raw -Encoding UTF8 | ConvertFrom-Json
  foreach ($s in $slots.Keys) { if ($j.$s) { if ($j.$s.mode -in $modes) { $team[$s].mode = $j.$s.mode }; if ($j.$s.race -in $races[$s]) { $team[$s].race = $j.$s.race }
      foreach ($k in $slots[$s].looks.Keys) { $n = $j.$s.look.$k; if ($n -is [int] -and $n -ge 0 -and $n -lt $slots[$s].looks[$k]) { $team[$s].look[$k] = $n } } } }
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

function Apply-Team {
  if (Get-Process witn -ErrorAction SilentlyContinue) { throw 'Das Spiel läuft noch.' }
  foreach ($s in $slots.Keys) {
    $src = Join-Path $vanilla $s; if (-not (Test-Path $src)) { throw "Originaldateien fehlen: $src (Setup.ps1 ausführen)" }
    $files = Get-ChildItem $src -Recurse -File | ForEach-Object { $_.FullName.Substring($src.Length + 1) }
    $pre = Join-Path $presets $slots[$s].preset
    foreach ($r in $files) { $from = Join-Path $src $r
      if ($team[$s].mode -eq 'preset' -and (Test-Path -LiteralPath (Join-Path $pre $r))) { $from = Join-Path $pre $r }
      Copy-Item -LiteralPath $from (Join-Path $Game $r) -Force -ErrorAction Stop }
    $def = "$defs\$($slots[$s].def).s2.sdf"
    if ($team[$s].mode -eq 'custom') { Set-Look (Join-Path $src $def) (Join-Path $Game $def) $team[$s].look
      $body = Join-Path $here "races\$s\$($team[$s].race)"
      if (Test-Path $body) { foreach ($f in Get-ChildItem $body -Recurse -File) { $r = $f.FullName.Substring($body.Length + 1)
          if ($files -notcontains $r) { throw "races\$s\$($team[$s].race): $r is not a file of this hero" }
          Copy-Item -LiteralPath $f.FullName (Join-Path $Game $r) -Force -ErrorAction Stop } } }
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
$head = Text 'WÄHLE DEINE GEFÄHRTEN' 44 '#d8b45a'; $head.Margin = '0,40,0,10'; $root.Children.Add($head) | Out-Null
$cols = New-Object Windows.Controls.Grid; [Windows.Controls.Grid]::SetRow($cols, 1); $root.Children.Add($cols) | Out-Null
$foot = Text '' 22 '#9aa3ad'; $foot.Margin = '0,10,0,36'; [Windows.Controls.Grid]::SetRow($foot, 2); $root.Children.Add($foot) | Out-Null
$panels = @{}; $c = 0
foreach ($s in $slots.Keys) { $cols.ColumnDefinitions.Add((New-Object Windows.Controls.ColumnDefinition))
  $bd = New-Object Windows.Controls.Border -Property @{ Margin = '24'; Padding = '18'; BorderThickness = '2'; CornerRadius = '6'; Background = '#14181d' }
  $sp = New-Object Windows.Controls.StackPanel; $bd.Child = $sp; [Windows.Controls.Grid]::SetColumn($bd, $c++); $cols.Children.Add($bd) | Out-Null; $panels[$s] = @{ border = $bd; stack = $sp } }
$state = @{ slot = 0; row = 0; msg = '' }
function Rows($s) { $r = @('mode'); if ($team[$s].mode -eq 'custom') { if ($races[$s].Count -gt 1) { $r += 'race' }; $r += @($slots[$s].looks.Keys) }; $r }
function Render {
  $names = @($slots.Keys)
  for ($i = 0; $i -lt 3; $i++) { $s = $names[$i]; $p = $panels[$s]; $d = $slots[$s]; $active = $i -eq $state.slot
    $p.border.BorderBrush = if ($active) { '#d8b45a' } else { '#2a3038' }; $p.stack.Children.Clear()
    $who = switch ($team[$s].mode) { 'standard' { $d.hero } 'preset' { $d.preset } default { 'Eigener Held' } }
    $p.stack.Children.Add((Text $d.title 24 '#9aa3ad')) | Out-Null; $p.stack.Children.Add((Text $who 40 '#f0e6c8')) | Out-Null
    $p.stack.Children.Add((Text $(switch ($team[$s].mode) { 'preset' { 'Legende' } 'custom' { $team[$s].race } default { $d.race } }) 22 '#7d8792')) | Out-Null
    $rows = @(Rows $s)
    for ($r = 0; $r -lt $rows.Count; $r++) { $k = $rows[$r]
      $t = if ($k -eq 'mode') { 'Held:   ' + @{ standard = 'Original'; preset = 'Preset'; custom = 'Selbst erstellt' }[$team[$s].mode] } elseif ($k -eq 'race') { "Rasse:   $($team[$s].race)" } else { '{0}:   {1} / {2}' -f $labels[$k], ($team[$s].look[$k] + 1), $d.looks[$k] }
      $sel = $active -and $r -eq $state.row
      $p.stack.Children.Add((Text $(if ($sel) { "◄   $t   ►" } else { $t }) 26 $(if ($sel) { '#ffffff' } else { '#9aa3ad' }))) | Out-Null } }
  $foot.Text = if ($state.msg) { $state.msg } else { 'LB / RB  Held wechseln      ▲ ▼  Zeile      ◄ ►  ändern      START  Spielen      B  Beenden' }
}
function Act($a) {
  $names = @($slots.Keys); $s = $names[$state.slot]; $rows = @(Rows $s); $state.msg = ''
  switch ($a) {
    'prev' { $state.slot = ($state.slot + 2) % 3; $state.row = 0 }
    'next' { $state.slot = ($state.slot + 1) % 3; $state.row = 0 }
    'up' { $state.row = ($state.row + $rows.Count - 1) % $rows.Count }
    'down' { $state.row = ($state.row + 1) % $rows.Count }
    { $_ -in 'left', 'right' } { $step = if ($a -eq 'left') { -1 } else { 1 }; $k = $rows[$state.row]
      if ($k -eq 'mode') { $team[$s].mode = $modes[([array]::IndexOf($modes, $team[$s].mode) + $step + 3) % 3] }
      elseif ($k -eq 'race') { $n = $races[$s].Count; $team[$s].race = $races[$s][([array]::IndexOf($races[$s], $team[$s].race) + $step + $n) % $n] }
      else { $n = $slots[$s].looks[$k]; $team[$s].look[$k] = ($team[$s].look[$k] + $step + $n) % $n } }
    'play' { $ok = $false; try { Save-Team; Apply-Team; $ok = $true } catch { $state.msg = "Fehler: $($_.Exception.Message)" }; if ($ok) { $state.play = $true; $w.Close() } }
    'quit' { Save-Team; $w.Close() }
  }
  Render
}
$w.Add_KeyDown({ $a = @{ Q = 'prev'; E = 'next'; Up = 'up'; Down = 'down'; Left = 'left'; Right = 'right'; Return = 'play'; Escape = 'quit' }["$($_.Key)"]; if ($a) { Act $a } })
# controller: buttons of all four pads, an action fires when a button goes down
$map = @((0x0001, 'up'), (0x0002, 'down'), (0x0004, 'left'), (0x0008, 'right'), (0x0010, 'play'), (0x0100, 'prev'), (0x0200, 'next'), (0x2000, 'quit'))
$last = @(0, 0, 0, 0); $buf = New-Object byte[] 16
$timer = New-Object Windows.Threading.DispatcherTimer -Property @{ Interval = [TimeSpan]::FromMilliseconds(30) }
$timer.Add_Tick({ for ($i = 0; $i -lt 4; $i++) { if ([HeroEditor.Pad]::XInputGetState($i, $buf) -ne 0) { $last[$i] = 0; continue }
    $now = [BitConverter]::ToUInt16($buf, 4); $x = [BitConverter]::ToInt16($buf, 8); $y = [BitConverter]::ToInt16($buf, 10)
    if ($y -gt 20000) { $now = $now -bor 1 }; if ($y -lt -20000) { $now = $now -bor 2 }; if ($x -lt -20000) { $now = $now -bor 4 }; if ($x -gt 20000) { $now = $now -bor 8 }
    $down = $now -band (-bnot $last[$i]); $last[$i] = $now
    foreach ($m in $map) { if ($down -band $m[0]) { Act $m[1]; break } } } })
$timer.Start(); Render; $w.Add_Loaded({ $w.Activate() }); $w.ShowDialog() | Out-Null; $timer.Stop()
if ($state.play) { Start-Game }
