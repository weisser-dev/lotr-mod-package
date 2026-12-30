# WitnWeapons.ps1 - another look for the start weapons of the team (PowerShell port of ui-work/startweapons.py).
# An item gets the look of another item: column "graphic" in named_weapon_data.s2.stf, the cell (place and length of the
# text) is copied, the file keeps its size. Damage, name and requirements stay. race.json of a figure:
#   "weapons": { "w2_001": "axe2_orc_barbed", "xb_001": "xbow_orc_spiked" }
# Other start items (Set-StartItems): the block start_loot in loottable.s2.sdf, one node per hero with the items of a NEW game:
#   "startItems": { "right": "s1_002", "left": "sh_006", "ranged": "xb_001" }     (each entry optional)
# Items without a level requirement: s1_002 sword, w1_005 axe, s2_001 2h sword, sh_006 shield, st_001 staff.
# Dot-source it from HeroEditor.ps1 (needs Write-Log and Write-Whole).
$WitnSlotItems = @{ warrior = 'w2_001', 'xb_001', 'cinematic_axe', 's1_002', 'w1_005'; mage = 'st_003', 'cinematic_staff'; ranger = 's2_002', 'bw_002', 'cinematic_sword' }
# look -> model folder below res\equipment\weapons (from gamedata\items\loottable.s2.sdf, build 25804416), for the 3D preview
$WitnLookModels = @{}
foreach ($pair in (-split @'
bow_hum01=bows/bow_bow_02-ranger_gen_1 bow_hum_banded=bows/bow_bow_03-banded_gen_1 bow_hum_long=bows/bow_bow_04-long_gen_1
bow_hum_short=bows/bow_bow_05-short_gen_1 bow_hum_horn=bows/bow_bow_06-horn_gen_1 bow_hum_rohan=bows/bow_bow_16-rohan_gen_1
bow_elf_hunting=bows/bow_bow_01-hunting_elf_1 bow_elf_long=bows/bow_bow_07-long_elf_1 bow_elf_rcurv=bows/bow_bow_08-rcurv_elf_1
bow_elf_arwen=bows/bow_bow_12-arwen_elf_1 bow_elf_army1=bows/bow_bow_13-army_elf_1 bow_elf_army2=bows/bow_bow_13-army_elf_2
bow_elf_mwood=bows/bow_bow_14-mwood_elf_1 bow_elf_lorien=bows/bow_bow_15-lorien_elf_1 bow_dwf_rcurv=bows/bow_bow_09-rcurv_dwf_1
bow_orc_bladed=bows/bow_bow_10-blad_orc_1 bow_orc_rcurv=bows/bow_bow_11-rcurv_orc_1 xbow_hum01=xbows/xbow_xbow_01-single_gen_1
xbow_hum02=xbows/xbow_xbow_01-single_gen_2 xbow_hum03=xbows/xbow_xbow_01-single_gen_3 xbow_dwf01=xbows/xbow_xbow_02-med_dwf_1
xbow_orc_spiked=xbows/xbow_xbow_orc_mordor_1 stf_hum01=staff_staff_01-med_gen_1 stf_hum02=staff_staff_01-med_gen_2 stf_hum03=staff_staff_01-med_gen_3
stf_elf_prong=staff_staff_03-pronged_elf_1 stf_elf_shaped=staff_staff_05-flanged_elf_1 stf_elf_winged=staff_staff_04-winged_elf_1
stf_elf_hooked=staff_staff_02-hooked_elf_1 stf_orc_bladed=staff_staff_10-bladed_orc_1 stf_orc_skull=staff_staff_06-skull_orc_1
stf_orc_flanged=staff_staff_07-flanged_orc_1 stf_orc_spiked=staff_staff_08-spiked_orc_1 stf_orc_ring=staff_staff_09-ring_orc_1
stf_orc_jaw=staff_staff_11-jaw_orc_1 stf_elf_twist=staff_staff_12-twist_elf_1 stf_hum_horse=staff_staff_13-horse_gen_1
stf_dwf_red=staff_staff_20-red_dwf_1 stf_dwf_blue=staff_staff_21-blue_dwf_1 stf_dwf_gold=staff_staff_22-gold-dwf_1
stf_elf_epic=staff_staff_24-gold_elf_1 ham1_hum01=1hw_hmr_01-med_gen_1 ham1_hum02=1hw_hmr_01-med_gen_2 ham1_hum03=1hw_hmr_01-med_gen_3
ham1_hum_pick=1hw_hmr_05-pick_gen_1 ham1_elf_hand=1hw_hmr_06-hand_elf_1 ham1_orc_riveted=1hw_hmr_02-riveted_orc_1 ham1_orc_maul=1hw_hmr_03-maul_orc_1
ham1_orc_sledge=1hw_hmr_04-sledge_orc_1 mace1_hum_flanged1=1hw_mace_01-flanged_gen_1 mace1_hum_cudgel1=1hw_mace_04-cudgel_gen_1
mace1_hum_club=1hw_club_01-med_gen_1 mace1_hum_winged=1hw_mace_05-winged_gen_1 mace1_hum_scal=1hw_mace_06-scalloped_gen_1
mace1_hum_flanged2=1hw_mace_07-flanged_gen_1 mace1_hum_spiked=1hw_mace_08-spiked_gen_1 mace1_hum_cudgel2=1hw_mace_09-cudgel_gen_1
mace1_dwf_flanged=1hw_mace_13-flanged_dwf_1 mace1_dwf_solid=1hw_mace_14-solid_dwf_1 mace1_elf_hooked=1hw_mace_10-hooked_elf_1
mace1_elf_flanged=1hw_mace_11-flanged_elf_1 mace1_elf_carved=1hw_mace_12-carved_elf_1 mace1_orc_pine=1hw_mace_15-spiked_orc_1
axe1_hum_wood=1hw_axe_06-wood_gen_1 axe1_hum_spiked=1hw_axe_07-spiked_gen_1 axe1_hum_leaf=1hw_axe_08-leaf_gen_1
axe1_hum_hooked=1hw_axe_09-hooked_gen_1 axe1_dwf_med=1hw_axe_05-med_dwf_2 axe1_dwf_hook=1hw_axe_14-hook_dwf_1 axe1_dwf_spike=1hw_axe_15-spik_dwf_1
axe1_dwf_hawk=1hw_axe_16-hawk_dwf_1 axe1_dwf_engraved=1hw_axe_17-hors_gen_1 axe1_dwf_battle1=1hw_axe_11-battle_dwf_1
axe1_dwf_battle2=1hw_axe_11-battle_dwf_2 axe1_elf_swift1=1hw_axe_10-swift_elf_1 axe1_elf_bearded1=1hw_axe_10-swift_elf_2
axe1_orc_wicked1=1hw_axe_12-wicked_orc_1 axe1_orc_wicked2=1hw_axe_12-wicked_orc_2 axe1_hum_undead=1hw_axe_undead_1 axe1_hum01=1hw_axe_02-deadly_gen_1
swd1_hum01=1hw_sword_01-med_gen_1 swd1_hum03=1hw_sword_02-long_gen_1 swd1_hum_needle=1hw_sword_07-needle_gen_1 swd1_hum_gen=1hw_sword_08-med_gen_1
swd1_hum_leaf=1hw_sword_14-leaf_gen_1 swd1_hum_spey=1hw_sword_13-spey_gen_1 swd1_hum_cutlass=1hw_sword_11-cutlass_gen_1
swd1_hum_ornate=1hw_sword_10-ornate_gen_1 swd1_hum_blunt=1hw_sword_09-blunt_gen_1 swd1_hum_dirk=1hw_sword_12-dirk_gen_1
swd1_hum_bmir=1hw_sword_24-bmir_gen_1 swd1_hum_dthor=1hw_sword_25-dthor_gen_1 swd1_hum_sabre=1hw_sword_26-lin_gen_1
swd1_hum_eomr=1hw_sword_27-omr_gen_1 swd1_hum_eowyn=1hw_sword_28-eowyn_gen_1 swd1_hum_fimr=1hw_sword_29-fmir_gen_1
swd1_hum_gondor=1hw_sword_30-gon_gen_1 swd1_hum_isildur=1hw_sword_32-isi_gen_1 swd1_hum_rohan=1hw_sword_33-rohan_gen_1
swd1_hum_thden=1hw_sword_34-thden_g_1 swd1_hum_royal=1hw_sword_04-royal_gen_1 swd1_hum_royalwing=1hw_sword_04-royal_gen_2
swd1_elf01=1hw_sword_06-curved_elf_2 swd1_elf_sabre=1hw_sword_15-sabre_elf_1 swd1_elf_knife=1hw_sword_17-knife_elf_1
swd1_elf_long=1hw_sword_16-long_elf_1 swd1_elf_arw=1hw_sword_23-arw_elf_1 swd1_elf_haldir=1hw_sword_31-haldi_elf_1
swd1_dwf_broad=1hw_sword_18-broad_dwf_1 swd1_dwf_short=1hw_sword_19-short_dwf_1 swd1_orc_hooked=1hw_sword_20-hooked_orc_1
swd1_orc_falch=1hw_sword_21-falchion_orc_1 swd1_hum04=1hw_sword_03-broad_gen_1 swd1_sting=sting swd1_orc_goblin=1hw_sword_goblin_1
swd2_humDK=2hs_sword_01-med_gen_2 swd2_hum01=2hs_sword_05-long_undead_1 swd2_hum_rohan=2hs_sword_11-rohan_gen_2
swd2_hum_claym=2hs_sword_12-claymore_gen_2 swd2_humAragorn=2hs_sword_02-bas_gen_1 swd2_hum_flamb=2hs_sword_13-flamberge_gen_2
swd2_hum_bast=2hs_sword_02-bas_gen_2 swd2_elfScimitar=2hs_sword_04-great_elf_2 swd2_elf_war1=2hs_sword_10-war_elf_2
swd2_elf_war2=2hs_sword_10-war_elf_3 swd2_dwf_great1=2hs_sword_07-great_dwf_1 swd2_dwf_great2=2hs_sword_07-great_dwf_2
swd2_orc_hook=2hs_sword_08-hooked_orc_2 swd2_orc_sabre=2hs_sword_09-sabre_orc_2 swd2_orc_champ=2hs_sword_14-champ_orc_1 swd2_anduril=anduril
swd2_hum_barrow=2hs_sword_barrow_soldier_1 swd2_orc_spike=2hs_sword_orc_mordor_1 swd2_orc_dblspike=2hs_sword_orc_mordor_2
swd2_epic=2hs_sword_32-isi_gen_1 ham2_hum_pick=2hw_hmr_05-pick_gen_1 ham2_hum_brick1=2hw_hmr_01-med_gen_1 ham2_hum_brick2=2hw_hmr_01-med_gen_2
ham2_hum_brick3=2hw_hmr_01-med_gen_3 ham2_dwf_maul=2hw_hmr_01-maul_dwf_1 ham2_elf_hand=2hw_hmr_06-hand_elf_1 ham2_orc_sledge=2hw_hmr_04-sledge_orc_1
ham2_orc_maul=2hw_hmr_03-maul_orc_1 ham2_orc_riveted=2hw_hmr_02-riveted_orc_1 ham2_orc_breaker=2hw_hmr_01_breaker_1 ham2_dwf_ram=2hw_hmr_ram_1
mace2_hum_spiked=2hw_mace_08-spiked_gen_1 mace2_hum_flanged=2hw_mace_07-flanged_gen_1 mace2_hum_cudgel=2hw_mace_09-cudgel_gen_1
mace2_hum_scal=2hw_mace_06-scalloped_gen_1 mace2_hum_winged=2hw_mace_05-winged_gen_1 mace2_hum_spiked2=2hw_mace_10-spiked_gen_1
mace2_hum_flanged2=2hw_mace_11-flan_gen_1 mace2_hum_club=2hw_mace_12-club_gen_1 mace2_hum_baton=2hw_mace_13-baton_gen_1
mace2_hum_flanged3=2hw_mace_01-flanged_gen_1 mace2_hum_cudgel2=2hw_mace_04-cudgel_gen_1 mace2_hum_club2=2hw_club_01-med_gen_1
mace2_dwf_flange=2hw_mace_02-flanged_dwf_1 mace2_dwf_solid=2hw_mace_14-solid_dwf_1 mace2_dwf_flange2=2hw_mace_13-flanged_dwf_1
mace2_dwf_tabbed=2hw_mace_01-tabbd_dwf_1 mace2_dwf_club=2hw_mace_03-club_dwf_1 mace2_dwf_oval=2hw_mace_05-oval_dwf_1
mace2_dwf01=2hw_mace_04-great_dwf_2 mace2_elf_carved=2hw_mace_12-carved_elf_1 mace2_elf_hooked=2hw_mace_10-hooked_elf_1
mace2_elf_flanged=2hw_mace_11-flanged_elf_1 mace2_elf_winged=2hw_mace_06-win_elf_1 mace2_elf_crown=2hw_mace_07-cro_elf_1
mace2_elf_spike=2hw_mace_08-bladed_elf_1 mace2_elf_ball=2hw_mace_09-bal_elf_1 mace2_orc_pine=2hw_mace_15-spiked_orc_1
mace2_orc_flanged=2hw_mace_14-fla_orc_1 mace2_orc_toothed=2hw_mace_15-toothed_orc_1 mace2_orc_spikebat=2hw_mace_16-spiked_orc_1
mace2_orc_jaw=2hw_mace_17-jaw_orc_1 mace2_orc_chained=2hw_mace_18-chained_orc_1 axe2_hum_hooked=2hw_axe_09-hooked_gen_1
axe2_hum_leaf=2hw_axe_08-leaf_gen_1 axe2_hum_spiked=2hw_axe_07-spiked_gen_1 axe2_hum_wood=2hw_axe_06-wood_gen_1 axe2_dwf_broad1=2hw_axe_03-broad_dwf_1
axe2_dwf_broad2=2hw_axe_03-broad_dwf_2 axe2_dwf_halberd1=2hw_axe_05-halberd_gen_1 axe2_dwf_halberd2=2hw_axe_05-halberd_gen_2
axe2_dwf01=2hw_axe_02-long_dwf_2 axe2_dwf_battle1=2hw_axe_11-battle_dwf_1 axe2_dwf_battle2=2hw_axe_11-battle_dwf_2
axe2_dwf_double1=2hw_axe_04-double_dwf_1 axe2_dwf_double2=2hw_axe_04-double_dwf_2 axe2_dwf_med=2hw_axe_05-med_dwf_2
axe2_dwf_hook=2hw_axe_14-hook_dwf_1 axe2_dwf_spike=2hw_axe_15-spik_dwf_1 axe2_dwf_hawk=2hw_axe_16-hawk_dwf_1 axe2_dwf_engraved=2hw_axe_17-hors_gen_1
axe2_dwf_gimli=2hw_axe_08-gimli_dwf_1 axe2_dwf_spike2=2hw_axe_09-wal_dwf_1 axe2_dwf_double3=2hw_axe_11-double_dwf_1
axe2_elf_swift1=2hw_axe_10-swift_elf_1 axe2_elf_bearded1=2hw_axe_10-swift_elf_2 axe2_elf_bearded2=2hw_axe_06-swift_elf_1
axe2_elf_swift2=2hw_axe_06-swift_elf_2 axe2_orc_wicked1=2hw_axe_12-wicked_orc_1 axe2_orc_wicked2=2hw_axe_12-wicked_orc_2
axe2_orc_barbed=2hw_axe_07-barbed_orc_2
'@)) { $k, $v = $pair.Split('='); $WitnLookModels[$k] = $v }

$WitnItemModels = @{ s1_002 = '1hw_sword_07-needle_gen_1'; w1_005 = '1hw_axe_12-wicked_orc_2'; sh_006 = 'shield_shield_24-rohan_gen_1' }   # start items with their own look
function Preview-Weapons($slot, $weapons, $items = $null) {   # --weapon values of export3d.py for a figure on this slot; just the class = its usual start weapons
  if (-not $weapons -and -not $items) { return $slot }
  $hands = @()   # per hand: item, bone, model when the item keeps its look
  switch ($slot) {
    'warrior' { $hands = , @('w2_001', 'r', '2hw_axe_02-long_dwf_2') }
    'mage' { $hands = , @('st_003', 'r', 'staff_staff_01-med_gen_1') }
    'ranger' { $hands = @('s2_002', 'r', '2hs_sword_02-bas_gen_1'), @('bw_002', 'l', 'bows/bow_bow_02-ranger_gen_1') } }
  $known = 0
  if ($slot -eq 'warrior' -and $items) {
    if ($items.right -and $WitnItemModels["$($items.right)"]) { $hands = , @("$($items.right)", 'r', $WitnItemModels["$($items.right)"]); $known++ }
    if ($items.left -and $WitnItemModels["$($items.left)"]) { $hands += , @("$($items.left)", 'shield', $WitnItemModels["$($items.left)"]); $known++ } }
  $list = @(foreach ($h in $hands) { $model = $h[2]; $look = "$($weapons.($h[0]))"
      if ($look -and $WitnLookModels[$look]) { $model = $WitnLookModels[$look]; $known++ }
      "equipment/weapons/$model@$($h[1])" })
  if ($known) { $list } else { $slot }
}

function Get-WitnHash([byte[]]$bytes) { $sha = [Security.Cryptography.SHA1]::Create(); try { [BitConverter]::ToString($sha.ComputeHash($bytes)) } finally { $sha.Dispose() } }
# .stf: pointers count from byte 0x80; a text cell is pointer (8 bytes) + length (8 bytes)
function Get-StfText([byte[]]$d, [int]$o) {
  $p = 0x80 + [BitConverter]::ToInt32($d, $o); $n = [BitConverter]::ToInt32($d, $o + 8)
  $end = [Array]::IndexOf($d, [byte]0, $p, $n); if ($end -ge 0) { $n = $end - $p }
  [Text.Encoding]::UTF8.GetString($d, $p, $n)
}
function Set-StfLooks([byte[]]$d, [hashtable]$looks) {   # changes $d in place, returns what was done
  $cols = [BitConverter]::ToInt32($d, 0x80 + 0x28); $colAt = [BitConverter]::ToInt32($d, 0x80 + 0x20); $g = -1
  for ($i = 0; $i -lt $cols; $i++) { if ((Get-StfText $d (0x80 + $colAt + 24 * $i)) -ceq 'graphic') { $g = $i; break } }
  if ($g -lt 0) { throw 'named_weapon_data: no column graphic' }
  $count = [BitConverter]::ToInt32($d, 0x80 + 0x38); $rowAt = [BitConverter]::ToInt32($d, 0x80 + 0x30); $rows = @{}; $have = @{}
  for ($i = 0; $i -lt $count; $i++) {
    $first = 0x80 + [BitConverter]::ToInt32($d, 0x80 + $rowAt + 16 * $i); $cell = $first + 16 * $g   # cell 0 = item id
    $rows[(Get-StfText $d $first)] = $cell; $t = Get-StfText $d $cell
    if (-not $have.ContainsKey($t)) { $c = New-Object byte[] 16; [Array]::Copy($d, $cell, $c, 0, 16); $have[$t] = $c } }
  foreach ($item in $looks.Keys) { $look = "$($looks[$item])"
    if (-not $rows.ContainsKey($item) -or -not $have.ContainsKey($look)) { Write-Log "start weapons: unknown item or look: $item=$look"; continue }
    [Array]::Copy($have[$look], 0, $d, $rows[$item], 16); "$item=$look" }
}

# Changes one game file from its kept original. -Orig: folder for the original; -Change: block that gets the bytes of the original,
# returns @{ data = bytes; done = what was done }, or $null for "the original, please".
function Set-FromOriginal {
  param([string]$Game, [string]$Orig, [string]$Rel, [string]$What, [scriptblock]$Change)
  $live = Join-Path $Game $Rel; $keep = Join-Path $Orig $Rel; $mine = "$keep.written"   # hashes of everything we wrote
  if (-not (Test-Path -LiteralPath $live)) { return "${What}: no $(Split-Path -Leaf $Rel) in the game" }
  $data = [IO.File]::ReadAllBytes($live); $now = Get-WitnHash $data
  $ours = @(if (Test-Path -LiteralPath $mine) { Get-Content -LiteralPath $mine })
  # a file that is neither the kept one nor one of ours came from a mod or a game update: it is the new original
  if ($ours -notcontains $now) {
    if (-not (Test-Path -LiteralPath $keep) -or (Get-WitnHash ([IO.File]::ReadAllBytes($keep))) -ne $now) { Write-Whole $keep $data; Write-Log "${What}: original of $(Split-Path -Leaf $Rel) kept" } }
  if (-not (Test-Path -LiteralPath $keep)) { throw "${What}: $(Split-Path -Leaf $Rel) is changed and its original is missing ($keep)" }
  $data = [IO.File]::ReadAllBytes($keep); $done = @(); $problem = $null
  try { $r = & $Change $data; if ($r) { $data = $r.data; $done = @($r.done) } }
  catch { $problem = $_.Exception.Message; $data = [IO.File]::ReadAllBytes($keep); $done = @() }   # then the original, never the items of an earlier team
  $new = Get-WitnHash $data; $text = "unchanged $($done -join ' ')"
  if ($new -ne $now) {
    if ($done.Count) { Add-Content -LiteralPath $mine -Value $new }   # before the move, so a broken run is still recognised
    Write-Whole $live $data; $text = $(if ($done.Count) { $done -join ' ' } else { 'original' }) }
  if ($problem) { $text = "$problem -> $text" }
  "${What}: $text"
}

function Set-StartWeapons {   # -Looks @{ item = look }; empty = the original table
  param([string]$Game, [string]$Orig, [hashtable]$Looks = @{})
  Set-FromOriginal $Game $Orig 'res\gamedata\items\_bin\pc64\named_weapon_data.s2.stf' 'start weapons' {
    param($d) if ($Looks.Count) { $did = @(Set-StfLooks $d $Looks); @{ data = $d; done = $did } } }
}

# start_loot: per hero one child per item, the item is the child's name ("iw=w2_001"), below it autoequip and quantity.
# Right hand and ranged weapon: the child gets another name of the value table. A name the file does not have is written over one of the
# same length that only the replaced child or one of the demo cheat loadouts (lvlcheat_*_demo) uses.
# Left hand: one child more. A list cannot grow in place, so a copy of the hero's whole list with the new child goes in front of the value
# table (where WitnNames puts its texts, too) and the hero's node points there; gold and potions stay. The file grows by some 700 bytes.
Add-Type -TypeDefinition @'
using System; using System.Collections.Generic; using System.Text;
public static class WitnLoot {
  static readonly string[] Heroes = { "warrior_dwarf", "archer_human_male", "mage_elf_female" };
  class T { public byte[] D; public long Main, At; public uint Count; public Dictionary<int, List<long>> Users = new Dictionary<int, List<long>>(); public Dictionary<int, int> Values = new Dictionary<int, int>(); public Dictionary<uint, int> Texts = new Dictionary<uint, int>(); public Dictionary<string, int> Names = new Dictionary<string, int>(); public Dictionary<long, string> Parent = new Dictionary<long, string>(); public long Start = -1;
    public uint U(long o) { return BitConverter.ToUInt32(D, checked((int)o)); }
    public void P(long o, uint v) { BitConverter.GetBytes(v).CopyTo(D, checked((int)o)); }
    public uint Slot(int i) { if (i < 0 || i >= Count) throw new Exception("loot table: value outside the table"); return U(At + 4L * i); }
    public string Text(int i) { int p = checked((int)(Main + 8 + Slot(i))), e = p; while (D[e] != 0) e++; return Encoding.UTF8.GetString(D, p, e - p); }
    public string Name(long o) { return (U(o + 4) & 0x1000) != 0 ? Text((int)U(o)) : ""; }
    public List<long> Kids(long o) { var r = new List<long>(); if ((U(o + 4) & 1) != 0) { uint x = U(o + 8), n = U(o + 12); for (long i = 0; i < n; i++) r.Add(o + x + 16 * i); } return r; }
    public T(byte[] d) { D = d; if (d.Length < 160 || d[0] != 'p' || d[1] != 'c') throw new Exception("loot table: not an .s2.sdf file");
      Main = U(16); if (Main + U(8) != d.Length) throw new Exception("loot table: unknown layout"); At = Main + U(Main + 8); Count = U(Main + 12);
      if (At + 4L * Count > d.Length) throw new Exception("loot table: value table outside the file");
      var todo = new Stack<long>(); todo.Push(Main + 0x14);
      while (todo.Count > 0) { long o = todo.Pop(); uint kind = U(o + 4);
        if ((kind & 0x1000) != 0) { int k = (int)U(o); List<long> u; if (!Users.TryGetValue(k, out u)) { Users[k] = u = new List<long>(); int c; Texts.TryGetValue(Slot(k), out c); Texts[Slot(k)] = c + 1; string s = Text(k); if (!Names.ContainsKey(s)) Names[s] = k; } u.Add(o); }
        if ((kind & 1) == 0) { int v = (int)U(o + 8), c; Values.TryGetValue(v, out c); Values[v] = c + 1; }
        var kids = Kids(o); string me = Name(o); foreach (long x in kids) { Parent[x] = me; todo.Push(x); }
        if (kids.Count == 3) { bool all = true; for (int i = 0; i < 3; i++) all &= Name(kids[i]) == Heroes[i]; if (all) Start = o; } }
      if (Start < 0) throw new Exception("loot table: no start_loot"); }
    public static uint Crc(string s) { uint c = 0xffffffff; foreach (char ch in s) { c ^= ch; for (int i = 0; i < 8; i++) c = (c & 1) != 0 ? (c >> 1) ^ 0xedb88320 : c >> 1; } return ~c; }
    public float Float(long o, string key) { foreach (long x in Kids(o)) if ((U(x + 4) & 0x1000) != 0 ? Name(x) == key : U(x) == Crc(key)) return BitConverter.ToSingle(D, checked((int)(At + 4L * U(x + 8)))); return -1f; }
  }
  static string Prefix(string id) { if (id.Length != 6 || id[2] != '_') throw new Exception("unknown item id " + id); return (id.StartsWith("sh") ? "ia=" : "iw=") + id; }
  // hero 0 warrior, 1 ranger, 2 mage; items right, left, ranged ("" = leave)
  public static byte[] Patch(byte[] original, int[] hero, string[] right, string[] left, string[] ranged) {
    var t = new T((byte[])original.Clone()); var plan = new List<KeyValuePair<long, string>>(); var given = new List<KeyValuePair<int, string>>();
    for (int h = 0; h < hero.Length; h++) { long melee = -1, shot = -1;
      foreach (long o in t.Kids(t.Kids(t.Start)[hero[h]])) { string n = t.Name(o); if (n.StartsWith("iw=xb_") || n.StartsWith("iw=bw_")) shot = o; else if (n.StartsWith("iw=") && melee < 0) melee = o; }
      if (right[h] != "") { if (melee < 0) throw new Exception("no start weapon in the table"); if (right[h].StartsWith("sh") || right[h].StartsWith("xb") || right[h].StartsWith("bw")) throw new Exception("right: not a melee weapon: " + right[h]); plan.Add(new KeyValuePair<long, string>(melee, Prefix(right[h]))); }
      if (ranged[h] != "") { if (shot < 0 || t.Name(shot).Substring(3, 3) != ranged[h].Substring(0, 3)) throw new Exception("ranged: other type than the ammunition: " + ranged[h]); plan.Add(new KeyValuePair<long, string>(shot, Prefix(ranged[h]))); }
      if (left[h] != "") given.Add(new KeyValuePair<int, string>(hero[h], Prefix(left[h]))); }
    var done = new HashSet<long>(); var want = new HashSet<string>(); foreach (var p in plan) { done.Add(p.Key); want.Add(p.Value); } foreach (var g in given) want.Add(g.Value);
    var free = new List<int>(); var demo = new List<int>();
    foreach (var u in t.Users) { string s = t.Text(u.Key); if (s.Length != 9 || !(s.StartsWith("iw=") || s.StartsWith("ia=")) || want.Contains(s) || t.Texts[t.Slot(u.Key)] != 1) continue;
      if (u.Value.TrueForAll(o => done.Contains(o))) free.Add(u.Key); else if (u.Value.TrueForAll(o => t.Parent[o].StartsWith("lvlcheat_") && t.Parent[o].EndsWith("_demo"))) demo.Add(u.Key); }
    free.Sort(); demo.Sort(); demo.Sort((a, b) => { int c = (t.Text(a).StartsWith("ia=") ? 0 : 1) - (t.Text(b).StartsWith("ia=") ? 0 : 1); return c != 0 ? c : a - b; }); free.AddRange(demo);
    foreach (var p in plan) t.P(p.Key, (uint)Key(t, free, p.Value));
    foreach (var g in given) { int k = Key(t, free, g.Value); t = new T(Add(t, t.Kids(t.Start)[g.Key], (uint)k)); }
    new T(t.D); return t.D; }
  static int Key(T t, List<int> free, string name) { int k; if (t.Names.TryGetValue(name, out k)) return k;
    if (free.Count == 0) throw new Exception("no room for " + name); k = free[0]; free.RemoveAt(0); Encoding.ASCII.GetBytes(name).CopyTo(t.D, checked((int)(t.Main + 8 + t.Slot(k)))); t.Names[name] = k; return k; }
  // the file with a new list of children for the node "hero": the old ones and, behind the last equipped one, a child named by slot k
  static byte[] Add(T t, long hero, uint k) { var kids = t.Kids(hero); int at = -1; for (int i = 0; i < kids.Count; i++) if (t.Float(kids[i], "autoequip") == 1f && t.Float(kids[i], "quantity") == 1f) at = i;
    if (at < 0) throw new Exception("loot table: no equipped start item"); kids.Insert(at + 1, kids[at]);   // the copy brings autoequip 1 and quantity 1
    var b = new List<byte>(); Copy(t, kids, b); Set(b, 16 * (at + 1), k); while (b.Count % 16 != 0) b.Add(0);
    var r = new byte[t.D.Length + b.Count]; Array.Copy(t.D, 0, r, 0, t.At); b.CopyTo(r, checked((int)t.At)); Array.Copy(t.D, t.At, r, t.At + b.Count, t.D.Length - t.At);
    Put(r, hero + 8, (uint)(t.At - hero)); Put(r, hero + 12, (uint)kids.Count); Put(r, 8, (uint)(r.Length - t.Main)); Put(r, t.Main + 8, (uint)(t.At - t.Main + b.Count)); return r; }
  static void Put(byte[] d, long o, uint v) { BitConverter.GetBytes(v).CopyTo(d, checked((int)o)); }
  static void Copy(T t, List<long> nodes, List<byte> b) { int first = b.Count; b.AddRange(new byte[16 * nodes.Count]);
    for (int i = 0; i < nodes.Count; i++) { int o = first + 16 * i; for (int j = 0; j < 16; j++) b[o + j] = t.D[nodes[i] + j]; var kids = t.Kids(nodes[i]); if (kids.Count > 0) { Set(b, o + 8, (uint)(b.Count - o)); Copy(t, kids, b); } } }
  static void Set(List<byte> b, int o, uint v) { var x = BitConverter.GetBytes(v); for (int j = 0; j < 4; j++) b[o + j] = x[j]; }
  public static string Show(byte[] d, int hero) { var t = new T(d); var r = new List<string>(); foreach (long o in t.Kids(t.Kids(t.Start)[hero])) r.Add(t.Name(o)); return string.Join(" ", r.ToArray()); }
}
'@

function Set-StartItems {   # -Items @{ warrior = @{ right; left; ranged }; ... }; empty = the original table. Counts for new games only.
  param([string]$Game, [string]$Orig, [hashtable]$Items = @{})
  $rel = 'res\gamedata\items\_bin\pc64\loottable.s2.sdf'; $order = 'warrior', 'ranger', 'mage'
  if (-not $Items.Count -and -not (Test-Path -LiteralPath (Join-Path $Orig "$rel.written"))) { return $null }   # never touched
  Set-FromOriginal $Game $Orig $rel 'start items' {
    param($d) if (-not $Items.Count) { return }
    $n = @(0..2 | Where-Object { $Items[$order[$_]] }); $hand = @{}
    foreach ($k in 'right', 'left', 'ranged') { $hand[$k] = [string[]]@(foreach ($i in $n) { "$($Items[$order[$i]].$k)" }) }
    $new = [WitnLoot]::Patch($d, [int[]]$n, $hand.right, $hand.left, $hand.ranged)
    @{ data = $new; done = @(foreach ($i in $n) { "$($order[$i]): $([WitnLoot]::Show($new, $i))" }) } }
}
