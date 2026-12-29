# WitnLobby.ps1 - a still picture of the own team in the lobby instead of the video with Farin, Andriel and Eradan
# (PowerShell port of ui-work/lobby.py). Dot-source it from HeroEditor.ps1 (needs Write-Log and Write-Whole).
#   New-LobbyBitmap $figures $backgroundFile          figures: @{ name; package; picture }: warrior, mage, ranger
#   Set-LobbyPicture -Game DIR -Orig DIR -Bitmap $b   1920 x 1080; -Bitmap $null restores the video

Add-Type -TypeDefinition @'
public static class WitnPixels {
  public static void Opaque(byte[] p) { for (int i = 3; i < p.Length; i += 4) p[i] = 255; }
  // left, top, right, bottom of the pixels that are nearly opaque (the shadow under a figure is not); null if none
  public static int[] Bounds(byte[] p, int width, int height) {
    int left = width, top = height, right = -1, bottom = -1;
    for (int y = 0; y < height; y++) for (int x = 0; x < width; x++) if (p[4 * (y * width + x) + 3] > 200) {
      if (x < left) left = x; if (x > right) right = x; if (y < top) top = y; bottom = y; }
    return right < 0 ? null : new int[] { left, top, right, bottom }; } }
'@

$WitnLobbySdf = 'res\gui\frontend\_bin\pc64\frontend_background.s2.sdf'
$WitnLobbyTexture = 'gui\misc\lobby_team'   # as the scene names it; its file: res\<folder>\_bin\pc64\<name>.s2.tex

function Set-Bytes([byte[]]$d, [int]$at, [byte[]]$value) { [Array]::Copy($value, 0, $d, $at, $value.Length) }

# .s2.tex, uncompressed, 4 bytes per pixel written as given (the game shows them as B, G, R, A), one mip level. Head of 128 bytes, then "main": head, at +128 the size on the screen (the
# screen is 1280 x 720), pixels at +136, zeros up to a multiple of 128, and as the LAST 8 bytes the mip table (size, place).
function ConvertTo-LobbyTex([byte[]]$px, [int]$width = 1920, [int]$height = 1080) {
  if ($px.Length -ne $width * $height * 4) { throw 'lobby: wrong number of pixels' }
  $table = (136 + $px.Length + 127) -band (-bnot 127)   # place of the mip table, counted from main (file offset 128)
  $d = New-Object byte[] (128 + $table + 8)
  Set-Bytes $d 0 ([BitConverter]::GetBytes([uint32]0x6370)); Set-Bytes $d 4 ([BitConverter]::GetBytes([single]1.05))
  $i = 8; foreach ($v in ($table + 8), 8, 128, 136) { Set-Bytes $d $i ([BitConverter]::GetBytes([uint32]$v)); $i += 4 }
  $m = 128   # main
  $i = $m; foreach ($v in 0, 0, 32, 4, 64) { Set-Bytes $d $i ([BitConverter]::GetBytes([uint32]$v)); $i += 4 }
  Set-Bytes $d ($m + 20) ([BitConverter]::GetBytes([uint16]$width)); Set-Bytes $d ($m + 22) ([BitConverter]::GetBytes([uint16]$height))
  Set-Bytes $d ($m + 24) ([BitConverter]::GetBytes([uint32]0x40001)); Set-Bytes $d ($m + 28) ([BitConverter]::GetBytes([uint32]1))
  $i = $m + 32; foreach ($v in $table, 0, 0, 128) { Set-Bytes $d $i ([BitConverter]::GetBytes([uint32]$v)); $i += 4 }
  Set-Bytes $d ($m + 96) ([BitConverter]::GetBytes([uint32]($width * 4)))
  Set-Bytes $d ($m + 128) ([BitConverter]::GetBytes([uint32]1280)); Set-Bytes $d ($m + 132) ([BitConverter]::GetBytes([uint32]720))
  [Array]::Copy($px, 0, $d, $m + 136, $px.Length)
  Set-Bytes $d ($m + $table) ([BitConverter]::GetBytes([uint32]$px.Length)); Set-Bytes $d ($m + $table + 4) ([BitConverter]::GetBytes([uint32]136))
  , $d
}

# 'original' = the unchanged scene, 'ours' = already patched, 'unknown' = another game version or another mod
function Test-LobbyOriginal([byte[]]$d) {
  if ($d.Length -lt 0x1440 -or $d[0] -ne 0x70 -or $d[1] -ne 0x63) { return $false }
  foreach ($o in 0x12d8, 0x1364, 0x13d4, 0x1414) {   # scale of "BlackCover" in the scene LoopingLobbyVid
    $i = 0; foreach ($v in 40.21875, 40.21875, 1) { if ([BitConverter]::ToSingle($d, $o + $i) -ne $v) { return $false }; $i += 4 } }
  foreach ($o in 0x12e4, 0x1374, 0x13e4, 0x1424) {   # its colour: see-through
    $i = 0; foreach ($v in 1, 1, 1, 0) { if ([BitConverter]::ToSingle($d, $o + $i) -ne $v) { return $false }; $i += 4 } }
  $true
}
function Get-LobbySceneKind([byte[]]$d, [string]$texture = $WitnLobbyTexture) {
  if (Test-LobbyOriginal $d) { return 'original' }
  $name = $texture.Substring($texture.LastIndexOf('\') + 1)
  if ([Text.Encoding]::GetEncoding(28591).GetString($d).Contains("$name`0")) { return 'ours' }
  'unknown'
}

# the black cover of the lobby scene becomes the picture
function ConvertTo-LobbyScene([byte[]]$data, [string]$texture = $WitnLobbyTexture, $depth = $null) {
  $cut = $texture.LastIndexOf('\'); $folder = $texture.Substring(0, $cut); $name = $texture.Substring($cut + 1)
  if ((Get-LobbySceneKind $data $texture) -ne 'original') { throw 'lobby: the scene file is not the expected original' }
  $d = [byte[]]$data.Clone()
  foreach ($o in 0x12d8, 0x1364, 0x13d4, 0x1414) { $i = 0; foreach ($v in 1, 1, 1) { Set-Bytes $d ($o + $i) ([BitConverter]::GetBytes([single]$v)); $i += 4 } }
  foreach ($o in 0x12e4, 0x1374, 0x13e4, 0x1424) { Set-Bytes $d ($o + 12) ([BitConverter]::GetBytes([single]1)) }
  foreach ($o in 0x12cc, 0x1358, 0x13c8, 0x1408) {   # place (0, 0, 1); the video lies at depth 0.5
    if ([BitConverter]::ToSingle($data, $o) -ne 0 -or [BitConverter]::ToSingle($data, $o + 4) -ne 0 -or [BitConverter]::ToSingle($data, $o + 8) -ne 1) { throw 'lobby: unexpected layout (place of the cover)' }
    if ($null -ne $depth) { Set-Bytes $d ($o + 8) ([BitConverter]::GetBytes([single]$depth)) } }
  # own size of the element, times scale = size on the screen
  if ([BitConverter]::ToSingle($data, 0x1328) -ne 32 -or [BitConverter]::ToSingle($data, 0x132c) -ne 32) { throw 'lobby: unexpected layout (size of the cover)' }
  Set-Bytes $d 0x1328 ([BitConverter]::GetBytes([single]1280)); Set-Bytes $d 0x132c ([BitConverter]::GetBytes([single]720))
  $main = [BitConverter]::ToInt32($data, 16); $toff = [BitConverter]::ToInt32($data, $main + 8); $at = $main + $toff
  $slot = [int][Math]::Floor((0x1318 - $at) / 4)
  if ($slot -lt 0) { throw 'lobby: unexpected layout' }
  foreach ($want in @($slot, 'black'), @(($slot + 1), 'gui\misc')) {   # the two strings the cover points to: texture name, folder
    $p = $main + [BitConverter]::ToInt32($data, $at + 4 * $want[0]) + 8
    if ([Text.Encoding]::ASCII.GetString($data, $p, $want[1].Length + 1) -cne "$($want[1])`0") { throw "lobby: unexpected layout (no text `"$($want[1])`")" } }
  # both are written as new strings (8 zero bytes before each) in front of the value table
  $new = New-Object Collections.Generic.List[byte]; $i = $slot
  foreach ($text in $name, $folder) {
    Set-Bytes $d ($at + 4 * $i) ([BitConverter]::GetBytes([uint32]($toff + $new.Count))); $i++
    $new.AddRange((New-Object byte[] 8)); $new.AddRange([Text.Encoding]::ASCII.GetBytes($text)); $new.Add(0)
    while ($new.Count % 4) { $new.Add(0) } }
  $new.AddRange((New-Object byte[] 8)); while ($new.Count % 16) { $new.Add(0) }
  # list of the resources this file needs: a third entry, the two textures sorted by their full path
  if ($main -ne 0x180 -or [BitConverter]::ToInt64($data, 0x80) -ne 16 -or [BitConverter]::ToInt64($data, 0x88) -ne 2) { throw 'lobby: unexpected resource list' }
  $mine = @($name, $folder, 14, 2); $black = @('black', 'gui\misc', 14, 2)
  if ([string]::CompareOrdinal($texture, 'gui\misc\black') -lt 0) { $first = $mine; $second = $black } else { $first = $black; $second = $mine }
  $refs = $first, $second, @('frontend_bg', 'video\frontend_bg', 24, 4)
  $base = 16 + 48 * $refs.Count; $texts = New-Object Collections.Generic.List[byte]
  $head = New-Object byte[] $base
  Set-Bytes $head 0 ([BitConverter]::GetBytes([int64]16)); Set-Bytes $head 8 ([BitConverter]::GetBytes([int64]$refs.Count))
  $entry = 16
  foreach ($r in $refs) {
    $where = @()
    foreach ($text in $r[0], $r[1]) { $where += $base + $texts.Count
      $texts.AddRange([Text.Encoding]::ASCII.GetBytes($text)); $texts.Add(0); while ($texts.Count % 4) { $texts.Add(0) } }
    $i = $entry; foreach ($v in $where[0], ($r[0].Length + 1), $where[1], ($r[1].Length + 1)) { Set-Bytes $head $i ([BitConverter]::GetBytes([int64]$v)); $i += 8 }
    Set-Bytes $head ($entry + 32) ([BitConverter]::GetBytes([uint32]$r[2])); Set-Bytes $head ($entry + 36) ([BitConverter]::GetBytes([uint32]$r[3]))
    $entry += 48 }
  $list = New-Object byte[] (($base + $texts.Count + 127) -band (-bnot 127))   # main starts on such a boundary
  Set-Bytes $list 0 $head; Set-Bytes $list $base $texts.ToArray()
  # head of the file up to the list, the list, then main with the new strings before its value table
  $start = 0x80 + $list.Length
  $out = New-Object byte[] ($start + $data.Length - $main + $new.Count)
  [Array]::Copy($d, 0, $out, 0, 0x80); Set-Bytes $out 0x80 $list
  [Array]::Copy($d, $main, $out, $start, $toff)
  Set-Bytes $out ($start + $toff) $new.ToArray()
  [Array]::Copy($d, $at, $out, $start + $toff + $new.Count, $d.Length - $at)
  Set-Bytes $out 8 ([BitConverter]::GetBytes([uint32]($out.Length - $start)))
  Set-Bytes $out 16 ([BitConverter]::GetBytes([uint32]$start))
  Set-Bytes $out ($start + 8) ([BitConverter]::GetBytes([uint32]($toff + $new.Count)))
  , $out
}

function Set-LobbyPicture {
  param([string]$Game, [string]$Orig, $Bitmap, [string]$Texture = $WitnLobbyTexture, $Depth = $null)   # restore with the -Texture used before
  $cut = $Texture.LastIndexOf('\'); $rel = "res\$($Texture.Substring(0, $cut))\_bin\pc64\$($Texture.Substring($cut + 1)).s2.tex"
  $live = Join-Path $Game $WitnLobbySdf; $keep = Join-Path $Orig $WitnLobbySdf; $tex = Join-Path $Game $rel
  $own = $Texture -eq $WitnLobbyTexture; $texKeep = Join-Path $Orig $rel   # another texture name may be a file of the game
  if (-not (Test-Path -LiteralPath $live)) { Write-Log 'lobby: no lobby scene in the game'; return }
  $data = [IO.File]::ReadAllBytes($live); $kind = Get-LobbySceneKind $data $Texture
  if ($null -eq $Bitmap) {   # back to the video; the .tex stays as long as the scene asks for it
    if ($kind -eq 'ours') {
      if (-not (Test-Path -LiteralPath $keep)) { throw "lobby: the original scene is missing ($keep)" }
      Write-Whole $live ([IO.File]::ReadAllBytes($keep)); Write-Log 'lobby: video restored' }
    if ($own) { if (Test-Path -LiteralPath $tex) { Remove-Item -LiteralPath $tex -Force } }
    elseif (Test-Path -LiteralPath $texKeep) { Write-Whole $tex ([IO.File]::ReadAllBytes($texKeep)) }
    return }
  if ($Bitmap.Width -ne 1920 -or $Bitmap.Height -ne 1080) { throw 'lobby: the picture must be 1920 x 1080' }
  if ($kind -eq 'original') { Write-Whole $keep $data }   # always the newest original of the game
  elseif ($kind -ne 'ours' -or -not (Test-Path -LiteralPath $keep)) { Write-Log "lobby: the lobby scene is $kind and no original fits, left alone"; return }
  $scene = ConvertTo-LobbyScene ([IO.File]::ReadAllBytes($keep)) $Texture $Depth
  if (-not $own -and (Test-Path -LiteralPath $tex) -and -not (Test-Path -LiteralPath $texKeep)) { Write-Whole $texKeep ([IO.File]::ReadAllBytes($tex)) }
  $px = Get-BitmapBytes $Bitmap   # B, G, R, A: the order the game reads, so nothing is swapped
  [WitnPixels]::Opaque($px)
  Write-Whole $tex (ConvertTo-LobbyTex $px)   # picture first: the scene must never ask for a missing file
  Write-Whole $live $scene
  Write-Log 'lobby: team picture written'
}

function Get-BitmapBytes($bitmap) {   # B, G, R, A, row by row from the top
  $rect = New-Object Drawing.Rectangle 0, 0, $bitmap.Width, $bitmap.Height
  $lock = $bitmap.LockBits($rect, [Drawing.Imaging.ImageLockMode]::ReadOnly, [Drawing.Imaging.PixelFormat]::Format32bppArgb)
  try { $px = New-Object byte[] ($bitmap.Width * $bitmap.Height * 4); [Runtime.InteropServices.Marshal]::Copy($lock.Scan0, $px, 0, $px.Length) } finally { $bitmap.UnlockBits($lock) }
  , $px
}

# a figure of the 3D package (Viewer3D.ps1), alone on a see-through ground, same scale for all
function Get-LobbyRender([string]$package, [int]$width, [int]$height) {
  if (-not (Get-Command New-Viewer3D -ErrorAction SilentlyContinue)) { . (Join-Path $PSScriptRoot 'Viewer3D.ps1') }   # -Apply: no menu
  $v = New-Viewer3D -Package $package -Width $width -Height $height -RefHeight 2.9 -SecondsPerTurn 0 -Yaw 0 -Brightness 1.5 -NoIdle -NoStart
  $v.Background = $null
  foreach ($c in $v.Children) { if ($c -isnot [Windows.Controls.Viewport3D]) { $c.Visibility = 'Collapsed' } }
  $tmp = Join-Path ([IO.Path]::GetTempPath()) "witn-lobby-$PID.png"
  try {
    Save-Viewer3DPicture $v $tmp
    $bytes = [IO.File]::ReadAllBytes($tmp)
    $ms = New-Object IO.MemoryStream (, $bytes)   # stays open as long as the picture is used
    [Drawing.Image]::FromStream($ms)
  } finally { Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue }
}

# The game draws names, titles and hints itself, so the picture holds only the three figures, standing together like
# the heroes of the original video: mage in the middle at the back, feet at 80 % of the height, heads below 10 %.
function New-LobbyBitmap($figures, [string]$background) {
  Add-Type -AssemblyName System.Drawing, PresentationFramework, PresentationCore, WindowsBase
  $bmp = New-Object Drawing.Bitmap 1920, 1080, ([Drawing.Imaging.PixelFormat]::Format32bppArgb)
  $g = [Drawing.Graphics]::FromImage($bmp); $loaded = @()
  try {
    $g.SmoothingMode = 'AntiAlias'; $g.InterpolationMode = 'HighQualityBicubic'; $g.PixelOffsetMode = 'HighQuality'
    $done = $false
    if ($background -and (Test-Path -LiteralPath $background)) { try {
        $img = [Drawing.Image]::FromFile($background)
        try { $f = [Math]::Max(1920 / $img.Width, 1080 / $img.Height); $bw = [int][Math]::Ceiling($img.Width * $f); $bh = [int][Math]::Ceiling($img.Height * $f)
          $g.DrawImage($img, [int]((1920 - $bw) / 2), [int]((1080 - $bh) / 2), $bw, $bh) } finally { $img.Dispose() }
        $dark = New-Object Drawing.SolidBrush ([Drawing.Color]::FromArgb(165, 0, 0, 0)); $g.FillRectangle($dark, 0, 0, 1920, 1080); $dark.Dispose()
        $done = $true
      } catch { Write-Log "lobby: background: $($_.Exception.Message)" } }
    if (-not $done) {   # dark from top to bottom, a faint warm glow behind the group
      $all = New-Object Drawing.Rectangle 0, 0, 1920, 1080
      $sky = New-Object Drawing.Drawing2D.LinearGradientBrush $all, ([Drawing.Color]::FromArgb(255, 7, 8, 11)), ([Drawing.Color]::FromArgb(255, 28, 23, 20)), ([Drawing.Drawing2D.LinearGradientMode]::Vertical)
      $g.FillRectangle($sky, $all); $sky.Dispose()
      $oval = New-Object Drawing.Drawing2D.GraphicsPath; $oval.AddEllipse(130, -40, 1540, 1100)
      $glow = New-Object Drawing.Drawing2D.PathGradientBrush $oval
      $glow.CenterColor = [Drawing.Color]::FromArgb(70, 168, 112, 56); $glow.SurroundColors = [Drawing.Color[]]@([Drawing.Color]::FromArgb(0, 168, 112, 56))
      $g.FillPath($glow, $oval); $glow.Dispose(); $oval.Dispose() }
    # load all first: the 3D figures share one scale, taken from the tallest of them
    $centre = 576, 902, 1210; $col = 0; $tallest = 800   # at least 800 pixels (2 m), so small folk stay small
    foreach ($fig in $figures) {
      $one = @{ x = $centre[$col]; col = $col; img = $null; box = $null }; $col++
      if ($fig.package) { try { $one.img = Get-LobbyRender $fig.package 960 1350
            $one.box = [WitnPixels]::Bounds((Get-BitmapBytes $one.img), $one.img.Width, $one.img.Height) } catch { Write-Log "lobby: 3D picture of $($fig.name): $($_.Exception.Message)" } }
      if (-not $one.box) { if ($one.img) { $one.img.Dispose(); $one.img = $null }
        if ($fig.picture) { try { $one.img = [Drawing.Image]::FromFile($fig.picture) } catch { Write-Log "lobby: picture of $($fig.name): $($_.Exception.Message)" } } }
      if (-not $one.img) { Write-Log "lobby: no picture of $($fig.name)"; continue }
      if ($one.box) { $tallest = [Math]::Max($tallest, $one.box[3] - $one.box[1] + 1) }
      $loaded += $one }
    $scale = 756 / $tallest   # feet at 864, the tallest head at 108
    foreach ($one in @($loaded | Where-Object { $_.col -eq 1 }) + @($loaded | Where-Object { $_.col -ne 1 })) {
      $img = $one.img
      if ($one.box) { $pw = $img.Width * $scale; $ph = $img.Height * $scale; $top = 864 - ($one.box[3] + 1) * $scale }
      else { $ph = 756; $pw = $img.Width * 756 / $img.Height; $top = 108 }   # a still picture has its own ground
      $g.DrawImage($img, [single]($one.x - $pw / 2), [single]$top, [single]$pw, [single]$ph) }
  } catch { $bmp.Dispose(); throw } finally { foreach ($one in $loaded) { $one.img.Dispose() }; $g.Dispose() }
  $bmp
}
