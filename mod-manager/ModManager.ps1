# Mod Manager for The Lord of the Rings: War in the North - Legacy Edition.
# Switches file mods on and off, keeps the game's own files in one backup store and puts them back.
#
#   ModManager.ps1 list                      every mod in the library and its state
#   ModManager.ps1 enable  NAME [NAME ...]   switch mods on (in the order given) and apply
#   ModManager.ps1 disable NAME [NAME ...]   switch mods off and apply
#   ModManager.ps1 apply                     make the game folder match the list (after changing a mod's files)
#   ModManager.ps1 off                       switch every mod off: the game's own files are back
#   ModManager.ps1 verify                    compare the game folder with what the manager wrote
#   ModManager.ps1 adopt NAME [-From DIR]    take over a mod that was copied in by hand or by an older script
#   ModManager.ps1 menu                      a small text menu
#   ModManager.ps1 set NAME [NAME ...]       exactly these mods on, all others off, and apply (used by the installer)
#   ModManager.ps1 json                      the list as JSON (used by the installer)
#
# The library is the folder above this script (..\), the game is ..\..\LORWIN; -Library and -Game override.
# A mod is a folder of the library that holds the files as they lie in the game folder (res\..., dxgi.dll ...):
#   - a folder with a mod.json: { "title": "...", "about": "...", "root": "sub\folder", "order": 50 }
#     ("root" is the part that mirrors the game folder, default "."; lower "order" is applied first)
#   - or a folder that has a "res" folder itself, or exactly one sub folder with a "res" folder.
# When two mods bring the same file, the one applied later wins; switching it off gives the file back to
# the earlier mod. A file of the game is copied to _manager\original\ the first time a mod replaces it.
# The manager never touches a file that was changed by something else since it wrote it (it says so).
# It does not run installers and does not patch the program file.

param(
    [Parameter(Position = 0)][string]$Command = 'list',
    [Parameter(Position = 1, ValueFromRemainingArguments = $true)][string[]]$Names,
    [string]$Game,
    [string]$Library,
    [string]$From,
    [switch]$Force,
    [switch]$NoGameCheck   # for tests on a copy while the real game runs
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
if (-not $Library) { $Library = Split-Path -Parent $PSScriptRoot }
if (-not $Game) { $Game = Join-Path (Split-Path -Parent $Library) 'LORWIN' }
$script:Lib = (Resolve-Path -LiteralPath $Library).Path
$script:GameDir = (Resolve-Path -LiteralPath $Game).Path
$script:Store = Join-Path $script:Lib '_manager'
$script:Orig = Join-Path $script:Store 'original'
$script:StateFile = Join-Path $script:Store 'state.json'

function Read-MmState {
    # enabled: mod names in the order they were switched on; files: game path -> who wrote it and what was there
    $st = @{ enabled = New-Object System.Collections.ArrayList; files = @{} }
    if (Test-Path -LiteralPath $script:StateFile) {
        $j = Get-Content -LiteralPath $script:StateFile -Raw -Encoding UTF8 | ConvertFrom-Json
        foreach ($n in @($j.enabled)) { if ($n) { [void]$st.enabled.Add([string]$n) } }
        if ($j.files) { foreach ($p in $j.files.PSObject.Properties) { $st.files[$p.Name] = @{ owner = [string]$p.Value.owner; had = [string]$p.Value.had; sig = [string]$p.Value.sig } } }
    }
    return $st
}

function Write-MmState($st) {
    New-Item -ItemType Directory -Force $script:Store | Out-Null
    $files = [ordered]@{}
    foreach ($k in ($st.files.Keys | Sort-Object)) { $files[$k] = [ordered]@{ owner = $st.files[$k].owner; had = $st.files[$k].had; sig = $st.files[$k].sig } }
    $tmp = "$($script:StateFile).tmp"
    ([ordered]@{ enabled = @($st.enabled); files = $files } | ConvertTo-Json -Depth 4) | Set-Content -LiteralPath $tmp -Encoding UTF8
    Move-Item -LiteralPath $tmp -Destination $script:StateFile -Force
}

function Get-MmSig([string]$path) {
    # cheap fingerprint of a file: length and time of the last write
    $f = Get-Item -LiteralPath $path -ErrorAction SilentlyContinue
    if (-not $f) { return '' }
    return "$($f.Length):$($f.LastWriteTimeUtc.Ticks)"
}

function Get-MmMods {
    # every mod of the library: Name, Title, About, Root (full path), Order
    $mods = @()
    foreach ($d in Get-ChildItem -LiteralPath $script:Lib -Directory | Where-Object { $_.Name -notlike '_*' }) {
        $meta = $null; $mf = Join-Path $d.FullName 'mod.json'
        if (Test-Path -LiteralPath $mf) { try { $meta = Get-Content -LiteralPath $mf -Raw -Encoding UTF8 | ConvertFrom-Json } catch { $meta = $null } }
        if ($meta -and $meta.hidden) { continue }
        $root = $null
        if ($meta -and $meta.root) { $root = Join-Path $d.FullName ([string]$meta.root) }
        elseif ($meta) { $root = $d.FullName }
        elseif (Test-Path -LiteralPath (Join-Path $d.FullName 'res')) { $root = $d.FullName }
        else { $sub = @(Get-ChildItem -LiteralPath $d.FullName -Directory | Where-Object { Test-Path -LiteralPath (Join-Path $_.FullName 'res') }); if ($sub.Count -eq 1) { $root = $sub[0].FullName } }
        if (-not $root -or -not (Test-Path -LiteralPath $root)) { continue }
        $mods += [pscustomobject]@{
            Name = $d.Name; Root = (Resolve-Path -LiteralPath $root).Path
            Title = $(if ($meta -and $meta.title) { [string]$meta.title } else { $d.Name })
            About = $(if ($meta -and $meta.about) { [string]$meta.about } else { '' })
            Order = $(if ($meta -and $null -ne $meta.order) { [double]$meta.order } else { 100.0 })
        }
    }
    return $mods
}

function Get-MmFiles($mod) {
    # the mod's files as paths inside the game folder (mod.json and read-me files in the root are not game files)
    $skip = 'mod.json', 'readme.txt', 'readme.md', 'credits.txt', 'license', 'license.txt'
    $root = $mod.Root.TrimEnd('\')
    foreach ($f in Get-ChildItem -LiteralPath $root -Recurse -File) {
        $rel = $f.FullName.Substring($root.Length + 1)
        if ($rel -notmatch '\\' -and $skip -contains $rel.ToLower()) { continue }
        $rel
    }
}

function Test-MmGameRunning { if ($NoGameCheck) { return $false }; return [bool](Get-Process witn -ErrorAction SilentlyContinue) }

function Sync-Mm($st, [switch]$Force) {
    # Makes the game folder match $st.enabled. Returns a list of text lines about what happened.
    if (Test-MmGameRunning) { throw 'The game is running. Close it first.' }
    $log = New-Object System.Collections.ArrayList
    $all = @{}; foreach ($m in Get-MmMods) { $all[$m.Name] = $m }
    foreach ($n in @($st.enabled)) { if (-not $all[$n]) { [void]$log.Add("mod '$n' is no longer in the library: its files are taken out"); [void]$st.enabled.Remove($n) } }
    # later mods win: sort by order, then by the place in the enabled list
    $want = @{}; $i = 0
    foreach ($m in (@($st.enabled) | ForEach-Object { [pscustomobject]@{ Mod = $all[$_]; At = $i++ } } | Sort-Object { $_.Mod.Order }, At)) {
        foreach ($rel in Get-MmFiles $m.Mod) { $want[$rel.ToLower()] = @{ rel = $rel; mod = $m.Mod } }
    }
    $done = @{ put = 0; back = 0; removed = 0; skipped = 0 }
    foreach ($key in @($st.files.Keys)) {
        if ($want.ContainsKey($key.ToLower())) { continue }
        # no mod wants this file any more: the game's own file comes back
        $rec = $st.files[$key]; $dst = Join-Path $script:GameDir $key; $now = Get-MmSig $dst
        if ($now -and $now -ne $rec.sig -and -not $Force) { [void]$log.Add("left alone, changed by something else: $key"); $done.skipped++; continue }
        if ($rec.had -eq 'yes') {
            $src = Join-Path $script:Orig $key
            if (-not (Test-Path -LiteralPath $src)) { [void]$log.Add("original is missing in the store, left alone: $key"); $done.skipped++; continue }
            Copy-Item -LiteralPath $src -Destination $dst -Force; $done.back++
        } elseif ($rec.had -eq 'no') { if ($now) { Remove-Item -LiteralPath $dst -Force }; $done.removed++ }
        else { [void]$log.Add("unknown what was there before, left in the game: $key") }
        $st.files.Remove($key)
    }
    foreach ($w in $want.Values) {
        $rel = $w.rel; $src = Join-Path $w.mod.Root $rel; $dst = Join-Path $script:GameDir $rel
        $rec = $st.files[$rel]; $now = Get-MmSig $dst
        if ($rec) {
            if ($now -and $now -ne $rec.sig -and -not $Force) { [void]$log.Add("left alone, changed by something else: $rel"); $done.skipped++; continue }
            if ($rec.owner -eq $w.mod.Name -and $now -eq (Get-MmSig $src)) { continue }
        } else {
            $rec = @{ owner = ''; had = 'no'; sig = '' }
            if ($now) {
                $keep = Join-Path $script:Orig $rel
                if (-not (Test-Path -LiteralPath $keep)) { New-Item -ItemType Directory -Force (Split-Path $keep) | Out-Null; Copy-Item -LiteralPath $dst -Destination $keep
                    if ((Get-Item -LiteralPath $keep).Length -ne (Get-Item -LiteralPath $dst).Length) { throw "Backup of $rel failed; nothing more was changed." } }
                $rec.had = 'yes'
            }
            $st.files[$rel] = $rec
        }
        New-Item -ItemType Directory -Force (Split-Path $dst) | Out-Null
        Copy-Item -LiteralPath $src -Destination $dst -Force
        $rec.owner = $w.mod.Name; $rec.sig = Get-MmSig $dst; $done.put++
    }
    Write-MmState $st
    [void]$log.Add("applied: $($done.put) files written, $($done.back) originals put back, $($done.removed) added files removed, $($done.skipped) left alone")
    return $log
}

function Get-MmStatus($st) {
    # one object per mod: state on/off, number of files, how many of them the game holds right now
    $owned = @{}; foreach ($k in $st.files.Keys) { $o = $st.files[$k].owner; $owned[$o] = 1 + [int]$owned[$o] }
    foreach ($m in (Get-MmMods | Sort-Object Order, Name)) {
        $files = @(Get-MmFiles $m)
        [pscustomobject]@{ Name = $m.Name; Title = $m.Title; About = $m.About; On = ($st.enabled -contains $m.Name); Files = $files.Count; InGame = [int]$owned[$m.Name] }
    }
}

function Add-MmAdopted($st, [string]$name, [string]$from) {
    # Registers a mod whose files are already in the game. $from: backup folder of the older script
    # (holds files\<game path> = what was there before, and new-files.txt = files the mod added).
    $mod = Get-MmMods | Where-Object { $_.Name -eq $name }
    if (-not $mod) { throw "No mod '$name' in the library." }
    $new = @(); if ($from -and (Test-Path -LiteralPath (Join-Path $from 'new-files.txt'))) { $new = @(Get-Content -LiteralPath (Join-Path $from 'new-files.txt') -Encoding UTF8 | Where-Object { $_ } | ForEach-Object { $_.ToLower() }) }
    $n = 0; $same = 0; $kept = 0
    foreach ($rel in Get-MmFiles $mod) {
        $dst = Join-Path $script:GameDir $rel; $src = Join-Path $mod.Root $rel
        if (-not (Test-Path -LiteralPath $dst)) { continue }
        $n++
        $rec = $st.files[$rel]; if (-not $rec) { $rec = @{ owner = ''; had = 'unknown'; sig = '' }; $st.files[$rel] = $rec
            $keep = Join-Path $script:Orig $rel; $old = $(if ($from) { Join-Path (Join-Path $from 'files') $rel })
            if (Test-Path -LiteralPath $keep) { $rec.had = 'yes' }
            elseif ($old -and (Test-Path -LiteralPath $old)) { New-Item -ItemType Directory -Force (Split-Path $keep) | Out-Null; Copy-Item -LiteralPath $old -Destination $keep; $rec.had = 'yes'; $kept++ }
            elseif ($new -contains $rel.ToLower()) { $rec.had = 'no' } }
        $rec.owner = $name
        # the fingerprint is the game file's only if it is this mod's file; otherwise it counts as changed by something else
        if ((Get-Item -LiteralPath $dst).Length -eq (Get-Item -LiteralPath $src).Length) { $rec.sig = Get-MmSig $dst; $same++ } else { $rec.sig = 'other' }
    }
    if (-not ($st.enabled -contains $name)) { [void]$st.enabled.Add($name) }
    Write-MmState $st
    "adopted $name`: $n files in the game, $same of them are this mod's, $kept originals taken from the old backup"
}

function Show-MmList($st) {
    foreach ($s in Get-MmStatus $st) {
        $mark = $(if ($s.On) { '[on] ' } else { '[off]' })
        $extra = $(if ($s.On -and $s.InGame -ne $s.Files) { "  ($($s.InGame) of $($s.Files) files are this mod's; others belong to a later mod or were left alone)" } else { '' })
        "{0} {1,-28} {2,5} files  {3}{4}" -f $mark, $s.Name, $s.Files, $s.Title, $extra
    }
}

if ($MyInvocation.InvocationName -eq '.') { return }   # dot-sourced: functions only

$st = Read-MmState
switch ($Command.ToLower()) {
    'list' { Show-MmList $st }
    'enable' {
        foreach ($n in $Names) { if (-not (Get-MmMods | Where-Object { $_.Name -eq $n })) { throw "No mod '$n' in the library." }; if (-not ($st.enabled -contains $n)) { [void]$st.enabled.Add($n) } }
        Sync-Mm $st -Force:$Force
    }
    'disable' { foreach ($n in $Names) { [void]$st.enabled.Remove($n) }; Sync-Mm $st -Force:$Force }
    'apply' { Sync-Mm $st -Force:$Force }
    'off' { $st.enabled.Clear(); Sync-Mm $st -Force:$Force }
    'set' {
        $keep = @($st.enabled | Where-Object { $Names -contains $_ })
        $st.enabled.Clear(); foreach ($n in $keep) { [void]$st.enabled.Add($n) }
        foreach ($n in $Names) { if ($n -and -not ($st.enabled -contains $n)) { if (-not (Get-MmMods | Where-Object { $_.Name -eq $n })) { throw "No mod '$n' in the library." }; [void]$st.enabled.Add($n) } }
        Sync-Mm $st -Force:$Force
    }
    'json' { ConvertTo-Json @(Get-MmStatus $st) -Depth 3 }
    'verify' {
        $bad = 0
        foreach ($k in ($st.files.Keys | Sort-Object)) { $now = Get-MmSig (Join-Path $script:GameDir $k); if ($now -ne $st.files[$k].sig) { $bad++; "$(if ($now) { 'changed' } else { 'missing' }): $k  (from $($st.files[$k].owner))" } }
        $store = @(Get-ChildItem -LiteralPath $script:Orig -Recurse -File -ErrorAction SilentlyContinue).Count
        "$($st.files.Count) files written by the manager, $bad differ; $store originals in the store"
    }
    'adopt' { foreach ($n in $Names) { Add-MmAdopted $st $n $From } }
    'menu' {
        while ($true) {
            $rows = @(Get-MmStatus $st); ''; 'Mods (number = switch on/off, a = apply, q = quit):'
            for ($k = 0; $k -lt $rows.Count; $k++) { "{0,3}  {1} {2}" -f ($k + 1), $(if ($st.enabled -contains $rows[$k].Name) { '[on] ' } else { '[off]' }), $rows[$k].Title }
            $in = Read-Host '>'
            if ($in -eq 'q') { break }
            if ($in -eq 'a') { try { Sync-Mm $st } catch { "$_" }; continue }
            $num = 0; if ([int]::TryParse($in, [ref]$num) -and $num -ge 1 -and $num -le $rows.Count) { $n = $rows[$num - 1].Name; if ($st.enabled -contains $n) { [void]$st.enabled.Remove($n) } else { [void]$st.enabled.Add($n) } }
        }
    }
    default { "Unknown command '$Command'. Use: list, enable, disable, set, apply, off, verify, adopt, menu, json." }
}
