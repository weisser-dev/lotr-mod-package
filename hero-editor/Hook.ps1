# Puts the Hero Editor in front of the game: sets (or with -Remove clears) the Steam launch option of app 2523770.
# Steam is closed for the change and started again. A copy of the settings file is kept next to it.
param([switch]$Remove)
$ErrorActionPreference = 'Stop'; $here = Split-Path -Parent $MyInvocation.MyCommand.Path
$steam = (Get-ItemProperty 'HKCU:\Software\Valve\Steam').SteamExe -replace '/', '\'
$files = @(Get-ChildItem (Join-Path (Split-Path $steam) 'userdata\*\config\localconfig.vdf')); if ($files.Count -ne 1) { throw "expected one Steam user, found $($files.Count)" }
if (Get-Process witn -ErrorAction SilentlyContinue) { throw 'close the game first' }
$was = [bool](Get-Process steam -ErrorAction SilentlyContinue)
if ($was) { & $steam -shutdown; for ($i = 0; $i -lt 40 -and (Get-Process steam -ErrorAction SilentlyContinue); $i++) { Start-Sleep 1 }; if (Get-Process steam -ErrorAction SilentlyContinue) { throw 'Steam did not close' } }
$f = $files[0].FullName; $t = [IO.File]::ReadAllText($f); $copy = "$f.before-hero-editor"; if (-not (Test-Path $copy)) { [IO.File]::WriteAllText($copy, $t) }
$m = [regex]::Match($t, '"2523770"(\s*)\{'); if (-not $m.Success) { throw 'game entry not found in the Steam settings' }
$end = $t.IndexOf('}', $m.Index); $depth = 1; $p = $m.Index + $m.Length; while ($depth -gt 0) { $c = $t[$p]; if ($c -eq '"') { $p = $t.IndexOf('"', $p + 1) } elseif ($c -eq '{') { $depth++ } elseif ($c -eq '}') { $depth-- }; $p++ }
$block = $t.Substring($m.Index, $p - $m.Index) -replace '(?m)^\s*"LaunchOptions"\s+"(?:[^"\\]|\\.)*"\r?\n', ''
if (-not $Remove) { $value = ('"{0}" %command%' -f (Join-Path $here 'start.cmd')).Replace('\', '\\').Replace('"', '\"')
  $block = $block.Insert($m.Length, $m.Groups[1].Value + "`t" + '"LaunchOptions"' + "`t`t" + '"' + $value + '"') }
[IO.File]::WriteAllText($f, $t.Substring(0, $m.Index) + $block + $t.Substring($p))
if ($was) { Start-Process $steam -ArgumentList '-silent' }
"launch option " + $(if ($Remove) { 'removed' } else { 'set' })
