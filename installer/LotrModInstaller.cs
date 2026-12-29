// LOTR Mod Package installer: a small front end for the mod package of
// "The Lord of the Rings: War in the North - Legacy Edition".
// It finds the game, loads the package (Hero Editor, Mod Manager, tools) from the repository,
// shows the mods of the library and switches them on and off through ModManager.ps1,
// which keeps the game's own files in a backup store.
// Build: build.cmd (the C# compiler that ships with Windows, .NET Framework 4.x; C# 5 only).

using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Web.Script.Serialization;
using System.Windows.Forms;
using Microsoft.Win32;

[assembly: System.Reflection.AssemblyTitle("LOTR Mod Package")]
[assembly: System.Reflection.AssemblyProduct("LOTR Mod Package")]
[assembly: System.Reflection.AssemblyVersion("0.2.0.0")]

static class Info
{
    public const string Version = "0.2.0";
    public const string Repo = "weisser-dev/lotr-mod-package";
    public const string Branch = "main";
    public static string RepoUrl { get { return "https://github.com/" + Repo; } }
    public static string RawUrl(string path) { return "https://raw.githubusercontent.com/" + Repo + "/" + Branch + "/" + path; }
    public static string ZipUrl { get { return RepoUrl + "/archive/refs/heads/" + Branch + ".zip"; } }
    // the folders of the repository that are copied into the mod library
    public static readonly string[] PackageFolders = { "hero-editor", "mod-manager", "tools" };
}

class ModRow
{
    public string Name, Title, About;
    public bool On;
    public int Files, InGame;
    public override string ToString()
    {
        string t = Title == Name ? Name : Title + "  (" + Name + ")";
        return t + "   -   " + Files + " Dateien";
    }
}

class LinkRow
{
    public string Name, Url, Why;
    public override string ToString() { return Name; }
}

class MainForm : Form
{
    TextBox gameBox, logBox;
    Label versionLabel, packageLabel, linkWhy;
    CheckedListBox modList;
    ListBox linkList;
    Button applyButton, offButton, installButton, addZipButton, addFolderButton, refreshButton, openLinkButton, editorButton, browseButton;
    bool busy;

    string GameDir { get { return gameBox.Text.Trim(); } }
    string LibraryDir { get { return GameDir.Length == 0 ? "" : Path.Combine(Path.GetDirectoryName(GameDir.TrimEnd('\\')), "LORWIN-mods"); } }
    string ManagerScript { get { return Path.Combine(LibraryDir, "mod-manager", "ModManager.ps1"); } }

    public MainForm()
    {
        Text = "LOTR Mod Package  " + Info.Version;
        ClientSize = new Size(880, 640);
        MinimumSize = new Size(760, 560);
        StartPosition = FormStartPosition.CenterScreen;
        Font = new Font("Segoe UI", 9.5f);
        BackColor = Color.FromArgb(24, 26, 32);
        ForeColor = Color.FromArgb(225, 222, 210);

        Label title = new Label();
        title.Text = "Der Krieg im Norden  -  Mod-Paket";
        title.Font = new Font("Georgia", 16f, FontStyle.Bold);
        title.ForeColor = Color.FromArgb(214, 170, 82);
        title.SetBounds(16, 10, 560, 32);
        Controls.Add(title);

        versionLabel = MakeLabel("Installer " + Info.Version + "   -   neueste Version: wird abgefragt ...", 18, 46, 560);
        packageLabel = MakeLabel("", 18, 66, 560);

        LinkLabel repo = new LinkLabel();
        repo.Text = "github.com/" + Info.Repo;
        repo.LinkColor = Color.FromArgb(120, 170, 230);
        repo.SetBounds(600, 18, 264, 20);
        repo.Anchor = AnchorStyles.Top | AnchorStyles.Right;
        repo.TextAlign = ContentAlignment.MiddleRight;
        repo.LinkClicked += delegate { OpenUrl(Info.RepoUrl); };
        Controls.Add(repo);

        MakeLabel("Spielordner (LORWIN):", 18, 98, 160);
        gameBox = new TextBox();
        gameBox.SetBounds(180, 95, 560, 24);
        gameBox.Anchor = AnchorStyles.Top | AnchorStyles.Left | AnchorStyles.Right;
        gameBox.Leave += delegate { Reload(); };
        Controls.Add(gameBox);
        browseButton = MakeButton("Suchen ...", 750, 93, 114);
        browseButton.Anchor = AnchorStyles.Top | AnchorStyles.Right;
        browseButton.Click += delegate { Browse(); };

        installButton = MakeButton("Paket laden / aktualisieren", 18, 130, 230);
        installButton.Click += delegate { RunAsync(InstallPackage); };
        editorButton = MakeButton("Hero Editor starten", 258, 130, 170);
        editorButton.Click += delegate { StartEditor(); };
        refreshButton = MakeButton("Neu einlesen", 438, 130, 120);
        refreshButton.Click += delegate { Reload(); };

        MakeLabel("Mods in der Bibliothek (Haken = aktiv):", 18, 172, 400);
        modList = new CheckedListBox();
        modList.SetBounds(18, 194, 520, 220);
        modList.Anchor = AnchorStyles.Top | AnchorStyles.Left | AnchorStyles.Right;
        modList.CheckOnClick = true;
        modList.BackColor = Color.FromArgb(34, 37, 45);
        modList.ForeColor = ForeColor;
        modList.BorderStyle = BorderStyle.FixedSingle;
        Controls.Add(modList);

        applyButton = MakeButton("Anwenden (mit Backup)", 18, 422, 190);
        applyButton.Click += delegate { RunAsync(ApplyMods); };
        offButton = MakeButton("Alle Mods aus", 216, 422, 130);
        offButton.Click += delegate { RunAsync(AllOff); };
        addZipButton = MakeButton("Mod aus ZIP ...", 354, 422, 120);
        addZipButton.Click += delegate { AddFromZip(); };
        addFolderButton = MakeButton("aus Ordner ...", 482, 422, 110);
        addFolderButton.Click += delegate { AddFromFolder(); };
        foreach (Button b in new Button[] { applyButton, offButton, addZipButton, addFolderButton }) b.Anchor = AnchorStyles.Top | AnchorStyles.Left;

        Label ll = MakeLabel("Mods zum Herunterladen (Seite des Autors):", 552, 172, 312);
        ll.Anchor = AnchorStyles.Top | AnchorStyles.Right;
        linkList = new ListBox();
        linkList.SetBounds(552, 194, 312, 148);
        linkList.Anchor = AnchorStyles.Top | AnchorStyles.Right;
        linkList.BackColor = modList.BackColor;
        linkList.ForeColor = ForeColor;
        linkList.BorderStyle = BorderStyle.FixedSingle;
        linkList.SelectedIndexChanged += delegate { LinkRow r = linkList.SelectedItem as LinkRow; linkWhy.Text = r == null ? "" : r.Why; };
        linkList.DoubleClick += delegate { OpenSelectedLink(); };
        Controls.Add(linkList);
        linkWhy = MakeLabel("", 552, 346, 312);
        linkWhy.Height = 44;
        linkWhy.Anchor = AnchorStyles.Top | AnchorStyles.Right;
        linkWhy.ForeColor = Color.FromArgb(160, 160, 150);
        openLinkButton = MakeButton("Seite öffnen", 552, 392, 130);
        openLinkButton.Anchor = AnchorStyles.Top | AnchorStyles.Right;
        openLinkButton.Click += delegate { OpenSelectedLink(); };

        logBox = new TextBox();
        logBox.Multiline = true;
        logBox.ReadOnly = true;
        logBox.ScrollBars = ScrollBars.Vertical;
        logBox.SetBounds(18, 462, 846, 162);
        logBox.Anchor = AnchorStyles.Top | AnchorStyles.Bottom | AnchorStyles.Left | AnchorStyles.Right;
        logBox.BackColor = Color.FromArgb(16, 17, 21);
        logBox.ForeColor = Color.FromArgb(190, 195, 185);
        logBox.Font = new Font("Consolas", 9f);
        logBox.BorderStyle = BorderStyle.FixedSingle;
        Controls.Add(logBox);

        Shown += delegate
        {
            gameBox.Text = FindGame();
            if (GameDir.Length == 0) Log("Spielordner nicht gefunden. Bitte oben eintragen oder mit \"Suchen\" wählen.");
            Reload();
            Thread t = new Thread(CheckLatest); t.IsBackground = true; t.Start();
        };
    }

    Label MakeLabel(string text, int x, int y, int w)
    {
        Label l = new Label(); l.Text = text; l.SetBounds(x, y, w, 20); Controls.Add(l); return l;
    }

    Button MakeButton(string text, int x, int y, int w)
    {
        Button b = new Button(); b.Text = text; b.SetBounds(x, y, w, 30);
        b.FlatStyle = FlatStyle.Flat; b.BackColor = Color.FromArgb(48, 52, 64); b.ForeColor = ForeColor;
        b.FlatAppearance.BorderColor = Color.FromArgb(90, 80, 50);
        Controls.Add(b); return b;
    }

    void Log(string line)
    {
        if (InvokeRequired) { BeginInvoke(new Action<string>(Log), line); return; }
        logBox.AppendText(DateTime.Now.ToString("HH:mm:ss") + "  " + line + Environment.NewLine);
    }

    static void OpenUrl(string url)
    {
        // only web addresses are opened, never a path from a downloaded list
        if (url != null && (url.StartsWith("https://") || url.StartsWith("http://"))) Process.Start(new ProcessStartInfo(url) { UseShellExecute = true });
    }

    void OpenSelectedLink() { LinkRow r = linkList.SelectedItem as LinkRow; if (r != null) OpenUrl(r.Url); }

    // ---- finding the game -------------------------------------------------------------------------

    static bool IsGame(string dir) { return dir.Length > 0 && Directory.Exists(Path.Combine(dir, "res")) && Directory.Exists(dir); }

    static string FindGame()
    {
        List<string> libs = new List<string>();
        try
        {
            string steam = Registry.GetValue(@"HKEY_CURRENT_USER\Software\Valve\Steam", "SteamPath", null) as string;
            if (steam == null) steam = Registry.GetValue(@"HKEY_LOCAL_MACHINE\SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath", null) as string;
            if (steam != null)
            {
                steam = steam.Replace('/', '\\');
                libs.Add(steam);
                string vdf = Path.Combine(steam, "steamapps", "libraryfolders.vdf");
                if (File.Exists(vdf))
                    foreach (Match m in Regex.Matches(File.ReadAllText(vdf), "\"path\"\\s+\"([^\"]+)\""))
                        libs.Add(m.Groups[1].Value.Replace("\\\\", "\\"));
            }
        }
        catch { }
        foreach (string lib in libs)
        {
            string g = Path.Combine(lib, "steamapps", "common", "LORWIN");
            if (IsGame(g)) return g;
        }
        return "";
    }

    void Browse()
    {
        using (FolderBrowserDialog d = new FolderBrowserDialog())
        {
            d.Description = "Ordner des Spiels wählen (steamapps\\common\\LORWIN)";
            if (d.ShowDialog(this) == DialogResult.OK) { gameBox.Text = d.SelectedPath; Reload(); }
        }
    }

    // ---- talking to ModManager.ps1 ----------------------------------------------------------------

    string RunManager(string args, out int code)
    {
        ProcessStartInfo p = new ProcessStartInfo("powershell.exe",
            "-NoProfile -ExecutionPolicy Bypass -File \"" + ManagerScript + "\" " + args + " -Game \"" + GameDir + "\" -Library \"" + LibraryDir + "\"");
        p.UseShellExecute = false; p.CreateNoWindow = true; p.RedirectStandardOutput = true; p.RedirectStandardError = true;
        p.StandardOutputEncoding = Encoding.UTF8;
        using (Process pr = Process.Start(p))
        {
            string err = null;
            Thread et = new Thread(delegate () { err = pr.StandardError.ReadToEnd(); }); et.Start();
            string o = pr.StandardOutput.ReadToEnd();
            pr.WaitForExit(); et.Join();
            code = pr.ExitCode;
            if (!string.IsNullOrEmpty(err)) { code = code == 0 ? 1 : code; o += Environment.NewLine + FirstLine(err); }
            return o;
        }
    }

    static string FirstLine(string s)
    {
        foreach (string l in s.Split('\n')) { string t = l.Trim(); if (t.Length > 0) return t; }
        return "";
    }

    static string Quote(string name) { return "\"" + name.Replace("\"", "") + "\""; }

    void Reload()
    {
        modList.Items.Clear(); linkList.Items.Clear(); linkWhy.Text = "";
        bool game = IsGame(GameDir);
        bool have = game && File.Exists(ManagerScript);
        applyButton.Enabled = offButton.Enabled = addZipButton.Enabled = addFolderButton.Enabled = have;
        editorButton.Enabled = game && File.Exists(Path.Combine(LibraryDir, "hero-editor", "start.cmd"));
        installButton.Enabled = game;
        packageLabel.Text = !game ? "Kein Spielordner gewählt." : "Paket in der Bibliothek: " + InstalledVersion() + "   (" + LibraryDir + ")";
        if (!have) return;
        int code;
        string json = RunManager("json", out code);
        try
        {
            int at = json.IndexOf('[');
            object[] rows = new JavaScriptSerializer().Deserialize<object[]>(at < 0 ? "[]" : json.Substring(at));
            foreach (object o in rows)
            {
                Dictionary<string, object> d = (Dictionary<string, object>)o;
                ModRow r = new ModRow();
                r.Name = (string)d["Name"]; r.Title = (string)d["Title"]; r.About = d["About"] as string;
                r.On = (bool)d["On"]; r.Files = Convert.ToInt32(d["Files"]); r.InGame = Convert.ToInt32(d["InGame"]);
                modList.Items.Add(r, r.On);
            }
        }
        catch (Exception e) { Log("Liste der Mods nicht lesbar: " + e.Message + " | " + FirstLine(json)); }
        string links = Path.Combine(LibraryDir, "mod-manager", "mods.json");
        if (File.Exists(links))
        {
            try
            {
                foreach (object o in new JavaScriptSerializer().Deserialize<object[]>(File.ReadAllText(links, Encoding.UTF8)))
                {
                    Dictionary<string, object> d = (Dictionary<string, object>)o;
                    LinkRow r = new LinkRow(); r.Name = d["name"] as string; r.Url = d["url"] as string; r.Why = d.ContainsKey("why") ? d["why"] as string : "";
                    linkList.Items.Add(r);
                }
            }
            catch (Exception e) { Log("mods.json nicht lesbar: " + e.Message); }
        }
    }

    string InstalledVersion()
    {
        string f = Path.Combine(LibraryDir, "_manager", "package-version.txt");
        return File.Exists(f) ? File.ReadAllText(f).Trim() : "noch nicht geladen";
    }

    void RunAsync(Action work)
    {
        if (busy) return;
        busy = true; UseWaitCursor = true;
        Thread t = new Thread(delegate ()
        {
            try { work(); }
            catch (Exception e) { Log("FEHLER: " + e.Message); }
            BeginInvoke(new Action(delegate { busy = false; UseWaitCursor = false; Reload(); }));
        });
        t.IsBackground = true; t.Start();
    }

    void LogOutput(string o) { foreach (string l in o.Split('\n')) { string t = l.TrimEnd(); if (t.Length > 0) Log(t); } }

    void ApplyMods()
    {
        StringBuilder names = new StringBuilder();
        Invoke(new Action(delegate { foreach (object o in modList.CheckedItems) names.Append(' ').Append(Quote(((ModRow)o).Name)); }));
        int code;
        Log(names.Length == 0 ? "Alle Mods werden ausgeschaltet ..." : "Mods werden angewendet ...");
        LogOutput(RunManager(names.Length == 0 ? "off" : "set" + names, out code));
    }

    void AllOff() { int code; Log("Alle Mods aus, Originaldateien werden zurückgelegt ..."); LogOutput(RunManager("off", out code)); }

    // ---- loading the package from the repository -----------------------------------------------------

    static string Download(string url)
    {
        ServicePointManager.SecurityProtocol = (SecurityProtocolType)3072;   // TLS 1.2
        using (WebClient w = new WebClient()) { w.Headers.Add("User-Agent", "lotr-mod-package-installer"); w.Encoding = Encoding.UTF8; return w.DownloadString(url); }
    }

    static string ReadVersion(string json)
    {
        Match m = Regex.Match(json, "\"version\"\\s*:\\s*\"([^\"]+)\"");
        return m.Success ? m.Groups[1].Value : "?";
    }

    void CheckLatest()
    {
        string text;
        try
        {
            string v = ReadVersion(Download(Info.RawUrl("version.json")));
            text = "Installer " + Info.Version + "   -   neueste Version im Repo: " + v + (v == Info.Version ? "" : "   (neuer Installer unter Releases)");
        }
        catch (Exception e) { text = "Installer " + Info.Version + "   -   Repo nicht erreichbar (" + e.Message + ")"; }
        try { BeginInvoke(new Action(delegate { versionLabel.Text = text; })); } catch { }
    }

    void InstallPackage()
    {
        if (Process.GetProcessesByName("witn").Length > 0) { Log("Das Spiel läuft. Bitte zuerst beenden."); return; }
        string tmp = Path.Combine(Path.GetTempPath(), "lotr-mod-package-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(tmp);
        try
        {
            string zip = Path.Combine(tmp, "package.zip");
            Log("Lade " + Info.ZipUrl + " ...");
            ServicePointManager.SecurityProtocol = (SecurityProtocolType)3072;
            using (WebClient w = new WebClient()) { w.Headers.Add("User-Agent", "lotr-mod-package-installer"); w.DownloadFile(Info.ZipUrl, zip); }
            string outDir = Path.Combine(tmp, "x");
            ZipFile.ExtractToDirectory(zip, outDir);
            string[] roots = Directory.GetDirectories(outDir);
            if (roots.Length != 1) throw new Exception("Unerwarteter Aufbau des Archivs.");
            Directory.CreateDirectory(LibraryDir);
            int n = 0;
            foreach (string folder in Info.PackageFolders)
            {
                string src = Path.Combine(roots[0], folder);
                if (Directory.Exists(src)) n += CopyTree(src, Path.Combine(LibraryDir, folder));
            }
            string vf = Path.Combine(roots[0], "version.json");
            string v = File.Exists(vf) ? ReadVersion(File.ReadAllText(vf)) : "?";
            Directory.CreateDirectory(Path.Combine(LibraryDir, "_manager"));
            File.WriteAllText(Path.Combine(LibraryDir, "_manager", "package-version.txt"), v);
            Log("Paket " + v + " geladen: " + n + " Dateien nach " + LibraryDir + ". Eigene Helden, Figuren und Mods bleiben unberührt.");
        }
        finally { try { Directory.Delete(tmp, true); } catch { } }
    }

    static int CopyTree(string from, string to)
    {
        int n = 0;
        Directory.CreateDirectory(to);
        foreach (string f in Directory.GetFiles(from)) { File.Copy(f, Path.Combine(to, Path.GetFileName(f)), true); n++; }
        foreach (string d in Directory.GetDirectories(from)) n += CopyTree(d, Path.Combine(to, Path.GetFileName(d)));
        return n;
    }

    void StartEditor()
    {
        string cmd = Path.Combine(LibraryDir, "hero-editor", "start.cmd");
        if (File.Exists(cmd)) Process.Start(new ProcessStartInfo(cmd) { WorkingDirectory = Path.GetDirectoryName(cmd), UseShellExecute = true });
    }

    // ---- adding a downloaded mod to the library ------------------------------------------------------

    static string SafeName(string s)
    {
        string n = Regex.Replace(Path.GetFileNameWithoutExtension(s).ToLowerInvariant(), "[^a-z0-9]+", "-").Trim('-');
        return n.Length == 0 ? "mod" : (n.Length > 40 ? n.Substring(0, 40).Trim('-') : n);
    }

    void AddFromZip()
    {
        using (OpenFileDialog d = new OpenFileDialog())
        {
            d.Filter = "ZIP-Archiv|*.zip"; d.Title = "Heruntergeladenes Mod-Archiv wählen";
            if (d.ShowDialog(this) != DialogResult.OK) return;
            string file = d.FileName;
            RunAsync(delegate
            {
                string target = FreeFolder(SafeName(file));
                string full = Path.GetFullPath(target) + Path.DirectorySeparatorChar;
                using (ZipArchive z = ZipFile.OpenRead(file))
                    foreach (ZipArchiveEntry e in z.Entries)
                    {
                        // an entry must stay inside the new mod folder
                        string dest = Path.GetFullPath(Path.Combine(target, e.FullName));
                        if (!dest.StartsWith(full, StringComparison.OrdinalIgnoreCase)) throw new Exception("Archiv enthält einen Pfad außerhalb des Zielordners: " + e.FullName);
                        if (e.FullName.EndsWith("/") || e.FullName.EndsWith("\\")) { Directory.CreateDirectory(dest); continue; }
                        Directory.CreateDirectory(Path.GetDirectoryName(dest));
                        e.ExtractToFile(dest, true);
                    }
                Log("Mod entpackt nach " + target + ". Er erscheint in der Liste, wenn er einen Ordner \"res\" enthält (oder eine mod.json).");
            });
        }
    }

    void AddFromFolder()
    {
        using (FolderBrowserDialog d = new FolderBrowserDialog())
        {
            d.Description = "Ordner des Mods wählen (enthält \"res\" oder einen Unterordner mit \"res\")";
            if (d.ShowDialog(this) != DialogResult.OK) return;
            string src = d.SelectedPath;
            RunAsync(delegate
            {
                string target = FreeFolder(SafeName(src));
                int n = CopyTree(src, target);
                Log("Mod kopiert: " + n + " Dateien nach " + target + ".");
            });
        }
    }

    string FreeFolder(string name)
    {
        string t = Path.Combine(LibraryDir, name);
        for (int i = 2; Directory.Exists(t); i++) t = Path.Combine(LibraryDir, name + "-" + i);
        return t;
    }

    [STAThread]
    static void Main()
    {
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        Application.Run(new MainForm());
    }
}
