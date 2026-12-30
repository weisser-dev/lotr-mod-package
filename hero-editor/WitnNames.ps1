# WitnNames.ps1 - hero names in all texts of "War in the North: Legacy Edition". Same rules and same output as names.py,
# for PCs without Python. Dot-source it, then:
#   Set-WitnNames -Game DIR -Orig DIR -Names @{warrior='Bolg'; mage='Arwen'; ranger='Azog'} [-Titles @{warrior='...'}]
#   Set-WitnNames -Game DIR -Orig DIR -Names @{}            (= restore)
# Returns one line; files that had to be skipped are listed in $WitnNameErrors. See names.py for how it works.
Add-Type -TypeDefinition @'
using System; using System.Collections.Generic; using System.IO; using System.Text; using System.Text.RegularExpressions;
public static class WitnNames {
  static readonly byte[] Magic = Encoding.ASCII.GetBytes("WITNNAME");
  static readonly string[] Heroes = { "warrior", "mage", "ranger" }, Old = { "Farin", "Andriel", "Eradan" };
  static readonly Regex Word = new Regex(@"\b(Farin|Andriel|Eradan)(s|a|ie|em|owi)?\b", RegexOptions.CultureInvariant);
  static readonly Dictionary<string, string> NameRows = new Dictionary<string, string> {
    {"character_name_dwarf","0"},{"character_name_elf","1"},{"character_name_human","2"},{"farin","0-"},{"andriel","1-"},{"eradan","2-"} };
  static readonly Dictionary<string, int> TitleRows = new Dictionary<string, int> { {"champion_erebor",0},{"loremaster_rivendell",1},{"dunedain_ranger",2} };
  static readonly string[][] Entity = { new[]{"dwarf_male","ally_defender","warrior_dwarf_male"}, new[]{"elf_female_mage","ally_mage","mage_elf_female"}, new[]{"human_male_scout","ally_archer","archer_human_male"} };
  static uint U(byte[] b, long o) { return BitConverter.ToUInt32(b, checked((int)o)); }
  static void P(byte[] b, long o, uint v) { BitConverter.GetBytes(v).CopyTo(b, checked((int)o)); }
  class Sdf {
    public byte[] D; public uint Main, Toff, Count, At; public List<int> Slots = new List<int>(); public Dictionary<int, string> Row = new Dictionary<int, string>(); public HashSet<int> Used = new HashSet<int>();
    public Sdf(byte[] d) { D = d; if (d.Length < 160 || d[0] != 'p' || d[1] != 'c' || d[2] != 0 || d[3] != 0) throw new Exception("not an .s2.sdf file");
      Main = U(d, 16); if (Main + U(d, 8) != d.Length) throw new Exception("unknown layout");
      Toff = U(d, Main + 8); Count = U(d, Main + 12); At = Main + Toff; if (At + 4L * Count > d.Length) throw new Exception("value table outside the file"); }
    public uint Slot(int i) { return U(D, At + 4L * i); }
    public string Key(uint i) { int p = checked((int)(Main + Slot((int)i) + 8)), e = p; while (D[e] != 0) e++; return Encoding.UTF8.GetString(D, p, e - p); }
    public string Wide(int i) { uint v = Slot(i); if (v == 0) return ""; int p = checked((int)(Main + v)), e = p;
      while (D[e] != 0 || D[e + 1] != 0) { e += 2; if (e >= At) throw new Exception("text without end"); } return Encoding.Unicode.GetString(D, p, e - p); }
    public Sdf Cells() { var todo = new Stack<KeyValuePair<long, string>>(); todo.Push(new KeyValuePair<long, string>(Main + 0x14, ""));
      while (todo.Count > 0) { var t = todo.Pop(); long o = t.Key; uint k = U(D, o), kind = U(D, o + 4), x = U(D, o + 8), n = U(D, o + 12);
        if ((kind & 0x1000) != 0) Used.Add((int)k);
        if ((kind & 1) != 0) { string name = (kind & 0x1000) != 0 ? Key(k) : t.Value; for (long i = 0; i < n; i++) todo.Push(new KeyValuePair<long, string>(o + x + 16 * i, name)); }
        else { Used.Add((int)x); if ((kind & 0x400) != 0) { if (!Row.ContainsKey((int)x)) Slots.Add((int)x); Row[(int)x] = t.Value; } } }
      return this; } }
  static int FindBlock(Sdf s) { for (long p = (long)s.At - Magic.Length; p >= s.Main; p--) { int k = 0; while (k < Magic.Length && s.D[p + k] == Magic[k]) k++; if (k == Magic.Length) return (int)p; } return -1; }
  public static byte[] Strip(byte[] data) { var s = new Sdf(data); int p = FindBlock(s); if (p < 0) return data;
    uint toff = U(data, p + 8), size = U(data, p + 12), n = U(data, p + 16); if (s.Main + toff != p || toff + size != s.Toff) throw new Exception("damaged name block");
    var d = (byte[])data.Clone(); for (int i = 0; i < n; i++) P(d, s.At + 4L * U(data, p + 20 + 8 * i), U(data, p + 24 + 8 * i));
    var r = new byte[d.Length - size]; Array.Copy(d, 0, r, 0, p); Array.Copy(d, p + size, r, p, d.Length - p - size);
    P(r, 8, (uint)r.Length - s.Main); P(r, s.Main + 8, toff); return r; }
  static string Renamed(string text, string row, int entity, string[] names, string[] titles) {
    if (entity >= 0 && (row == "DefaultPlayerName" || row == Old[entity])) return names[entity] ?? text;
    string f; if (NameRows.TryGetValue(row, out f)) { string n = names[f[0] - '0']; return n == null ? text : f.Length > 1 ? "- " + n + " -" : n; }
    int h; if (TitleRows.TryGetValue(row, out h)) return titles[h] ?? text;
    return Word.Replace(text, m => { string n = names[Array.IndexOf(Old, m.Groups[1].Value)]; if (n == null) return m.Value;
      if (m.Groups[2].Value == "s") return n + ("s\u00dfxz".IndexOf(char.ToLowerInvariant(n[n.Length - 1])) >= 0 ? "\u2019" : "s"); return n; }); }
  public static byte[] Build(byte[] data, string path, string[] names, string[] titles, ref int changed) {
    var s = new Sdf(data).Cells(); string file = Path.GetFileName(path).Replace(".s2.sdf", ""); int entity = path.Contains("/entitydefs/") ? Array.FindIndex(Entity, e => Array.IndexOf(e, file) >= 0) : -1;
    var texts = new Dictionary<int, string>(); var order = new List<string>();
    foreach (int slot in s.Slots) { string old = s.Wide(slot), t = Renamed(old, s.Row[slot], entity, names, titles); if (t != old) { texts[slot] = t; order.Add(t); } }
    if (texts.Count == 0) return data; if (s.Toff % 4 != 0) throw new Exception("value table not aligned");
    var keys = new List<int>(texts.Keys); keys.Sort(); var patch = new List<int>();
    foreach (int slot in keys) { patch.Add(slot); if (!s.Used.Contains(slot + 1) && slot + 1 < s.Count && s.Slot(slot + 1) == s.Slot(slot)) patch.Add(slot + 1); }
    var m = new MemoryStream(); m.Write(new byte[28 + 8 * patch.Count], 0, 28 + 8 * patch.Count); var where = new Dictionary<string, uint>();
    foreach (string t in order) { if (where.ContainsKey(t)) continue; where[t] = s.Toff + (uint)m.Length; var u = Encoding.Unicode.GetBytes(t); m.Write(u, 0, u.Length); m.Write(new byte[2], 0, 2); while (m.Length % 4 != 0) m.WriteByte(0); }
    m.Write(new byte[8], 0, 8); while (m.Length % 16 != 0) m.WriteByte(0); var block = m.ToArray();
    Magic.CopyTo(block, 0); P(block, 8, s.Toff); P(block, 12, (uint)block.Length); P(block, 16, (uint)patch.Count);
    var d = (byte[])data.Clone(); for (int i = 0; i < patch.Count; i++) { int slot = patch[i]; P(block, 20 + 8 * i, (uint)slot); P(block, 24 + 8 * i, s.Slot(slot)); P(d, s.At + 4L * slot, where[texts[texts.ContainsKey(slot) ? slot : slot - 1]]); }
    var r = new byte[d.Length + block.Length]; Array.Copy(d, 0, r, 0, s.At); block.CopyTo(r, s.At); Array.Copy(d, s.At, r, s.At + block.Length, d.Length - s.At);
    P(r, 8, (uint)r.Length - s.Main); P(r, s.Main + 8, s.Toff + (uint)block.Length); changed += texts.Count; return r; }
  static bool Untouched(byte[] data, int[] want) { var s = new Sdf(data).Cells(); var n = new int[3];
    foreach (int slot in s.Slots) { var seen = new HashSet<int>(); foreach (Match m in Word.Matches(s.Wide(slot))) if (seen.Add(Array.IndexOf(Old, m.Groups[1].Value))) n[Array.IndexOf(Old, m.Groups[1].Value)]++; }
    for (int i = 0; i < 3; i++) if (n[i] < want[i] * 0.8) return false; return true; }
  static void Save(string p, byte[] d) { Directory.CreateDirectory(Path.GetDirectoryName(p));
    for (int n = 1; ; n++) { try { File.WriteAllBytes(p + ".new", d); if (File.Exists(p)) File.Delete(p); File.Move(p + ".new", p); return; }
      catch (Exception e) { if (n >= 5 || !(e is IOException || e is UnauthorizedAccessException)) throw; System.Threading.Thread.Sleep(100 * n); } } }   // held for a moment by a virus scan
  public static string Run(string game, string orig, string[] files, string[] names, string[] titles, List<string> errors) { for (int i = 0; i < 3; i++) { if (names[i] == "") names[i] = null; if (titles[i] == "") titles[i] = null; } int written = 0, same = 0, cells = 0; long read = 0, save = 0, worst = 0; string slow = ""; var all = System.Diagnostics.Stopwatch.StartNew();
    foreach (string line in files) { var f = line.Split('|'); string path = f[0], live = Path.Combine(game, path.Replace('/', '\\')), keep = Path.Combine(orig, path.Replace('/', '\\')); var want = new[] { int.Parse(f[1]), int.Parse(f[2]), int.Parse(f[3]) };
      long from = all.ElapsedMilliseconds;
      try { var before = File.ReadAllBytes(live); read += all.ElapsedMilliseconds - from; var data = Strip(before);
        if (Untouched(data, want)) { if (!File.Exists(keep)) Save(keep, data); }
        else { data = File.Exists(keep) ? Strip(File.ReadAllBytes(keep)) : null; if (data == null || !Untouched(data, want)) throw new Exception("was renamed by another tool and ORIG has no untouched copy"); }
        data = Build(data, path, names, titles, ref cells); new Sdf(data).Cells();
        bool eq = data.Length == before.Length; for (int i = 0; eq && i < data.Length; i++) eq = data[i] == before[i];
        if (eq) same++; else { long s0 = all.ElapsedMilliseconds; Save(live, data); save += all.ElapsedMilliseconds - s0; written++; } }
      catch (Exception e) { errors.Add(path + " - " + e.Message); }
      if (all.ElapsedMilliseconds - from > worst) { worst = all.ElapsedMilliseconds - from; slow = Path.GetFileName(path); } }
    return written + " files written, " + same + " unchanged, " + errors.Count + " skipped, " + cells + " text cells renamed (" + all.ElapsedMilliseconds + " ms: read " + read + ", write " + save + "; slowest " + slow + " " + worst + ")"; } }
'@
$WitnNameFiles = @(
  "res/cinematics/directors/athe/s02_sila/_bin/pc64/athe_s02_sila.s2.sdf|0|0|14",
  "res/cinematics/directors/crndm/100_intro/_bin/pc64/crndm_100_intro.s2.sdf|7|0|7",
  "res/cinematics/directors/crndm/280_aftermath/_bin/pc64/crndm_280_aftermath.s2.sdf|7|0|0",
  "res/cinematics/directors/crndm/285_nobele/_bin/pc64/crndm_285_nobele.s2.sdf|7|0|0",
  "res/cinematics/directors/elfs/s02_gloi/_bin/pc64/elfs_s02_gloi.s2.sdf|21|21|21",
  "res/cinematics/directors/fore/s01_grof/_bin/pc64/fore_s01_grof.s2.sdf|7|0|0",
  "res/cinematics/directors/gori/s01_gori/_bin/pc64/gori_s01_gori.s2.sdf|14|0|0",
  "res/cinematics/directors/m005/pre_luin/_bin/pc64/m005_pre_luin.s2.sdf|0|0|7",
  "res/cinematics/directors/m005/s01_halb/_bin/pc64/m005_s01_halb.s2.sdf|0|0|14",
  "res/cinematics/directors/m012/s01_bele/_bin/pc64/m012_s01_bele.s2.sdf|28|28|28",
  "res/cinematics/directors/m014/s01_elro/_bin/pc64/m014_s01_elro.s2.sdf|15|14|7",
  "res/cinematics/directors/m045/pos_hado/_bin/pc64/m045_pos_hado.s2.sdf|7|0|7",
  "res/cinematics/directors/m120/s01_bele/_bin/pc64/m120_s01_bele.s2.sdf|7|7|7",
  "res/cinematics/directors/m125/s01_ella/_bin/pc64/m125_s01_ella.s2.sdf|7|7|7",
  "res/cinematics/directors/m135/s01_angm/_bin/pc64/m135_s01_angm.s2.sdf|7|7|7",
  "res/cinematics/directors/m135/s01_bilb/_bin/pc64/m135_s01_bilb.s2.sdf|7|7|7",
  "res/cinematics/directors/m135/s01_frod/_bin/pc64/m135_s01_frod.s2.sdf|7|7|7",
  "res/cinematics/directors/m135/s01_lego/_bin/pc64/m135_s01_lego.s2.sdf|27|21|14",
  "res/cinematics/directors/m145/s01_arag/_bin/pc64/m145_s01_arag.s2.sdf|0|0|7",
  "res/cinematics/directors/m150/pos_halb/_bin/pc64/m150_pos_halb.s2.sdf|13|7|28",
  "res/cinematics/directors/m155/pos_dmal/_bin/pc64/m155_pos_dmal.s2.sdf|0|0|7",
  "res/cinematics/directors/m235/s01_elrd/_bin/pc64/m235_s01_elrd.s2.sdf|7|7|14",
  "res/cinematics/directors/m295/pos_elau/_bin/pc64/m295_pos_elau.s2.sdf|0|7|0",
  "res/cinematics/directors/m295/pos_gand/_bin/pc64/m295_pos_gand.s2.sdf|14|21|21",
  "res/cinematics/directors/m295/pos_gloi/_bin/pc64/m295_pos_gloi.s2.sdf|28|21|14",
  "res/cinematics/directors/m300/pos_arag/_bin/pc64/m300_pos_arag.s2.sdf|14|21|21",
  "res/cinematics/directors/m300/s01_arwe/_bin/pc64/m300_s01_arwe.s2.sdf|21|21|21",
  "res/cinematics/directors/m300/s01_giml/_bin/pc64/m300_s01_giml.s2.sdf|70|14|7",
  "res/cinematics/directors/m355/s01_ella/_bin/pc64/m355_s01_ella.s2.sdf|7|7|7",
  "res/cinematics/directors/m440/s01_gwai/_bin/pc64/m440_s01_gwai.s2.sdf|7|7|7",
  "res/cinematics/directors/m445/pos_elrd/_bin/pc64/m445_pos_elrd.s2.sdf|7|14|7",
  "res/cinematics/directors/m445/pos_halb/_bin/pc64/m445_pos_halb.s2.sdf|0|7|7",
  "res/cinematics/directors/m445/s01_bilb/_bin/pc64/m445_s01_bilb.s2.sdf|7|7|7",
  "res/cinematics/directors/m450/pos_angm/_bin/pc64/m450_pos_angm.s2.sdf|7|7|7",
  "res/cinematics/directors/m450/pos_bilb/_bin/pc64/m450_pos_bilb.s2.sdf|21|20|22",
  "res/cinematics/directors/m455/pos_arwe/_bin/pc64/m455_pos_arwe.s2.sdf|28|21|21",
  "res/cinematics/directors/m455/pos_elrd/_bin/pc64/m455_pos_elrd.s2.sdf|35|14|7",
  "res/cinematics/directors/m465/s01_gori/_bin/pc64/m465_s01_gori.s2.sdf|21|7|7",
  "res/cinematics/directors/m500/pos_anar/_bin/pc64/m500_pos_anar.s2.sdf|0|42|0",
  "res/cinematics/directors/m585/s01_nord/_bin/pc64/m585_s01_nord.s2.sdf|14|7|0",
  "res/cinematics/directors/m595/pos_buri/_bin/pc64/m595_pos_buri.s2.sdf|7|0|0",
  "res/cinematics/directors/m595/pos_gloi/_bin/pc64/m595_pos_gloi.s2.sdf|21|7|7",
  "res/cinematics/directors/m600/pos_bele/_bin/pc64/m600_pos_bele.s2.sdf|0|0|6",
  "res/cinematics/directors/m600/pos_bilb/_bin/pc64/m600_pos_bilb.s2.sdf|28|27|29",
  "res/cinematics/directors/m600/pos_elrd/_bin/pc64/m600_pos_elrd.s2.sdf|7|14|14",
  "res/cinematics/directors/m700/pos_bele/_bin/pc64/m700_pos_bele.s2.sdf|0|0|6",
  "res/cinematics/directors/m750/pos_arwe/_bin/pc64/m750_pos_arwe.s2.sdf|21|21|21",
  "res/cinematics/directors/m750/pos_bilb/_bin/pc64/m750_pos_bilb.s2.sdf|28|27|29",
  "res/cinematics/directors/m750/pos_elrd/_bin/pc64/m750_pos_elrd.s2.sdf|7|14|14",
  "res/cinematics/directors/m900/pos_elrd/_bin/pc64/m900_pos_elrd.s2.sdf|0|7|0",
  "res/cinematics/directors/m900/pos_urgo/_bin/pc64/m900_pos_urgo.s2.sdf|21|22|20",
  "res/cinematics/directors/m910/pos_bele/_bin/pc64/m910_pos_bele.s2.sdf|7|7|7",
  "res/cinematics/directors/m915/s01_nord/_bin/pc64/m915_s01_nord.s2.sdf|0|6|7",
  "res/cinematics/directors/m920/pos_bilb/_bin/pc64/m920_pos_bilb.s2.sdf|7|7|7",
  "res/cinematics/directors/miru/s01_arwe/_bin/pc64/miru_s01_arwe.s2.sdf|14|14|14",
  "res/cinematics/directors/miru/s02_arwe/_bin/pc64/miru_s02_arwe.s2.sdf|21|14|14",
  "res/cinematics/directors/miss/pos_luin/_bin/pc64/miss_pos_luin.s2.sdf|7|7|7",
  "res/cinematics/directors/miss/s05_luin/_bin/pc64/miss_s05_luin.s2.sdf|0|0|7",
  "res/cinematics/directors/miss/s07_luin/_bin/pc64/miss_s07_luin.s2.sdf|0|0|7",
  "res/cinematics/directors/nrdnbd/280_bele-fall/_bin/pc64/nrdnbd_280_bele-fall.s2.sdf|7|7|0",
  "res/cinematics/directors/resc/pos_glor/_bin/pc64/resc_pos_glor.s2.sdf|7|0|7",
  "res/cinematics/directors/resc/s03_glor/_bin/pc64/resc_s03_glor.s2.sdf|21|21|21",
  "res/cinematics/directors/true/s01_arwe/_bin/pc64/true_s01_arwe.s2.sdf|21|14|14",
  "res/cinematics/directors/true/s02_arwe/_bin/pc64/true_s02_arwe.s2.sdf|14|14|14",
  "res/cinematics/directors/true/s03_angm/_bin/pc64/true_s03_angm.s2.sdf|7|7|7",
  "res/cinematics/directors/true/s03_arwe/_bin/pc64/true_s03_arwe.s2.sdf|14|14|14",
  "res/cinematics/directors/wood/s01_glor/_bin/pc64/wood_s01_glor.s2.sdf|7|7|7",
  "res/cinematics/directors/work/s02_buri/_bin/pc64/work_s02_buri.s2.sdf|7|0|0",
  "res/entities/entitydefs/allies/archer/_bin/pc64/ally_archer.s2.sdf|0|0|14",
  "res/entities/entitydefs/allies/defender/_bin/pc64/ally_defender.s2.sdf|14|0|0",
  "res/entities/entitydefs/allies/mage/_bin/pc64/ally_mage.s2.sdf|0|14|0",
  "res/entities/entitydefs/players/_bin/pc64/dwarf_male.s2.sdf|14|0|0",
  "res/entities/entitydefs/players/_bin/pc64/elf_female_mage.s2.sdf|0|14|0",
  "res/entities/entitydefs/players/_bin/pc64/human_male_scout.s2.sdf|0|0|14",
  "res/entities/entitydefs/players_character_select/_bin/pc64/archer_human_male.s2.sdf|0|0|7",
  "res/entities/entitydefs/players_character_select/_bin/pc64/mage_elf_female.s2.sdf|0|7|0",
  "res/entities/entitydefs/players_character_select/_bin/pc64/warrior_dwarf_male.s2.sdf|7|0|0",
  "res/gamedata/_bin/pc64/callouts_barrowdowns.s2.sdf|13|7|19",
  "res/gamedata/_bin/pc64/callouts_generic.s2.sdf|54|35|42",
  "res/gamedata/platform/_bin/pc64/gui_tables.s2.sdf|49|56|57",
  "res/gamedata/platform/files/pc/_bin/pc64/gui_tables.s2.sdf|49|56|57",
  "res/gui/frontend/_bin/pc64/frontend_hd.s2.sdf|7|7|7",
  "res/video/cinematics/intro/_bin/pc64/trixie_igopen_cin_uncomp_052711.s2.sdf|19|40|42"
)
function Set-WitnNames([string]$Game, [string]$Orig, [hashtable]$Names = @{}, [hashtable]$Titles = @{}) {
  $n = foreach ($s in 'warrior', 'mage', 'ranger') { "$($Names[$s])".Trim() }     # empty = keep the original
  $t = foreach ($s in 'warrior', 'mage', 'ranger') { "$($Titles[$s])".Trim() }
  $script:WitnNameErrors = New-Object 'System.Collections.Generic.List[string]'
  [WitnNames]::Run($Game, $Orig, [string[]]$WitnNameFiles, [string[]]$n, [string[]]$t, $script:WitnNameErrors)
}
