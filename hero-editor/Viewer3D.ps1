# Viewer3D.ps1 - live 3D preview of a figure package made by export3d.py.
# PowerShell 5.1 + WPF. Dot-source it, then:
#
#   $v = New-Viewer3D -Package 'C:\...\pkg\Arwen' -Width 600 -Height 900 -Background 'C:\...\bg.jpg'
#   $someGrid.Children.Add($v) | Out-Null
#   Set-Viewer3DPackage $v 'C:\...\pkg\Ork'      # show another figure in the same element
#   Stop-Viewer3D $v                               # stop turning and the idle loop (before the element is thrown away)
#   Start-Viewer3D $v                              # turn again
#
# The element is a Grid: background picture, soft vignette, Viewport3D. The figure turns about its
# vertical axis; the lights stand still. This file is plain ASCII on purpose.

Add-Type -AssemblyName PresentationCore, PresentationFramework, WindowsBase

# Idle loop: figure.w3a holds key poses; a small compiled helper blends them into the meshes on every
# tick (a PowerShell loop over thousands of vertices would be far too slow). If it cannot be compiled
# the figure simply stands in its first pose.
if (-not ('W3DAnim' -as [type])) {
    try {
        Add-Type -ReferencedAssemblies PresentationCore, WindowsBase, System.Xaml -TypeDefinition @'
using System;
using System.IO;
using System.Windows.Media.Media3D;
public class W3DAnim
{
    public int Frames;
    public double Seconds;
    float unit;
    short[][] data;
    MeshGeometry3D[] geos;

    // slots and geos: the meshes of the figure in the order they were built. null if the file does not fit.
    public static W3DAnim Load(string path, int[] slots, MeshGeometry3D[] geos)
    {
        byte[] d = File.ReadAllBytes(path);
        if (d.Length < 24 || d[0] != 'W' || d[1] != '3' || d[2] != 'D' || d[3] != 'A' || BitConverter.ToUInt32(d, 4) != 1) return null;
        W3DAnim a = new W3DAnim();
        a.Frames = (int)BitConverter.ToUInt32(d, 8);
        a.Seconds = BitConverter.ToSingle(d, 12);
        int count = (int)BitConverter.ToUInt32(d, 16);
        a.unit = BitConverter.ToSingle(d, 20);
        if (a.Frames < 2 || a.Seconds <= 0) return null;
        a.data = new short[slots.Length][];
        a.geos = geos;
        long o = 24 + 8L * count;
        int found = 0;
        for (int k = 0; k < count; k++)
        {
            int slot = (int)BitConverter.ToUInt32(d, 24 + 8 * k);
            int n = (int)BitConverter.ToUInt32(d, 28 + 8 * k);
            long bytes = 6L * n * a.Frames;
            if (o + bytes > d.Length) return null;
            int at = Array.IndexOf(slots, slot);
            if (at >= 0)
            {
                if (geos[at].Positions.Count != n) return null;
                a.data[at] = new short[3 * n * a.Frames];
                Buffer.BlockCopy(d, (int)o, a.data[at], 0, (int)bytes);
                found++;
            }
            o += bytes;
        }
        return found == slots.Length ? a : null;
    }

    // phase 0..1 of the loop
    public void Apply(double phase)
    {
        phase -= Math.Floor(phase);
        double f = phase * Frames;
        int a = (int)f % Frames, b = (a + 1) % Frames;
        float t = (float)(f - Math.Floor(f));
        t = t * t * (3 - 2 * t);
        for (int k = 0; k < geos.Length; k++)
        {
            short[] d = data[k];
            int n = d.Length / (3 * Frames), oa = a * n * 3, ob = b * n * 3;
            Point3DCollection pts = new Point3DCollection(n);
            for (int i = 0; i < n * 3; i += 3)
            {
                pts.Add(new Point3D(
                    (d[oa + i] + (d[ob + i] - d[oa + i]) * t) * unit,
                    (d[oa + i + 1] + (d[ob + i + 1] - d[oa + i + 1]) * t) * unit,
                    (d[oa + i + 2] + (d[ob + i + 2] - d[oa + i + 2]) * t) * unit));
            }
            pts.Freeze();
            geos[k].Positions = pts;
        }
    }
}
'@
    } catch { }
}

function Read-Viewer3DPackage {
    # Parses figure.w3d. Returns a hashtable: Name, Bounds (6 doubles: xmin xmax ymin ymax zmin zmax,
    # y up) and Meshes (Slot, Mode, Texture, P, N, T, I as the text that the WPF Parse methods read).
    param([Parameter(Mandatory = $true)][string]$Package)
    $dir = $Package
    if (Test-Path -LiteralPath $Package -PathType Leaf) { $dir = Split-Path -Parent $Package }
    $file = Join-Path $dir 'figure.w3d'
    if (-not (Test-Path -LiteralPath $file)) { throw "Viewer3D: no figure.w3d in $dir" }
    $lines = [System.IO.File]::ReadAllLines($file)
    if ($lines.Length -lt 3 -or -not $lines[0].StartsWith('W3D ')) { throw "Viewer3D: $file is not a figure package" }
    $inv = [System.Globalization.CultureInfo]::InvariantCulture
    $pkg = @{ Dir = $dir; Name = ''; Light = 1.0; Bounds = $null; Meshes = New-Object System.Collections.ArrayList }
    $cur = $null
    foreach ($line in $lines) {
        $sp = $line.IndexOf(' ')
        if ($sp -lt 1) { continue }
        $tag = $line.Substring(0, $sp)
        $rest = $line.Substring($sp + 1)
        switch ($tag) {
            'name' { $pkg.Name = $rest }
            'light' { $pkg.Light = [double]::Parse($rest, $inv) }
            'bounds' {
                $pkg.Bounds = @($rest.Split(' ') | ForEach-Object { [double]::Parse($_, $inv) })
            }
            'mesh' {
                $f = $rest.Split(' ', 5)
                $cur = @{ Slot = [int]$f[0]; Mode = $f[3]; Texture = $f[4]; P = ''; N = ''; T = ''; I = '' }
                if ($cur.Texture -eq '-') { $cur.Texture = $null }
                [void]$pkg.Meshes.Add($cur)
            }
            'P' { $cur.P = $rest }
            'N' { $cur.N = $rest }
            'T' { $cur.T = $rest }
            'I' { $cur.I = $rest }
        }
    }
    if ($null -eq $pkg.Bounds -or $pkg.Meshes.Count -eq 0) { throw "Viewer3D: $file holds no mesh" }
    return $pkg
}

function New-Viewer3DFigure {
    # Model3DGroup of one package, plus its bounds, light hint and idle loop (if it has one).
    param([Parameter(Mandatory = $true)][string]$Package, [switch]$NoIdle)
    $pkg = Read-Viewer3DPackage $Package
    $animFile = Join-Path $pkg.Dir 'figure.w3a'
    $moving = (-not $NoIdle) -and ('W3DAnim' -as [type]) -and (Test-Path -LiteralPath $animFile)
    $geos = New-Object System.Collections.Generic.List[System.Windows.Media.Media3D.MeshGeometry3D]
    $slots = New-Object System.Collections.Generic.List[int]
    $group = New-Object System.Windows.Media.Media3D.Model3DGroup
    $materials = @{}
    $plain = New-Object System.Windows.Media.Media3D.DiffuseMaterial (New-Object System.Windows.Media.SolidColorBrush ([System.Windows.Media.Color]::FromRgb(110, 104, 98)))
    $plain.Freeze()
    foreach ($m in $pkg.Meshes) {
        $geo = New-Object System.Windows.Media.Media3D.MeshGeometry3D
        $geo.Positions = [System.Windows.Media.Media3D.Point3DCollection]::Parse($m.P)
        $geo.Normals = [System.Windows.Media.Media3D.Vector3DCollection]::Parse($m.N)
        $geo.TextureCoordinates = [System.Windows.Media.PointCollection]::Parse($m.T)
        $geo.TriangleIndices = [System.Windows.Media.Int32Collection]::Parse($m.I)
        if (-not $moving) { $geo.Freeze() }
        $geos.Add($geo); $slots.Add($m.Slot)
        $mat = $plain
        if ($m.Texture) {
            if (-not $materials.ContainsKey($m.Texture)) {
                $materials[$m.Texture] = $plain
                $path = Join-Path $pkg.Dir $m.Texture
                if (Test-Path -LiteralPath $path) {
                    try {
                        $stream = [System.IO.File]::OpenRead($path)
                        try {
                            $bmp = New-Object System.Windows.Media.Imaging.BitmapImage
                            $bmp.BeginInit()
                            $bmp.CacheOption = [System.Windows.Media.Imaging.BitmapCacheOption]::OnLoad
                            $bmp.StreamSource = $stream
                            $bmp.EndInit()
                            $bmp.Freeze()
                        } finally { $stream.Dispose() }
                        $brush = New-Object System.Windows.Media.ImageBrush $bmp
                        # texture coordinates are absolute and may leave 0..1 (tiling)
                        $brush.ViewportUnits = [System.Windows.Media.BrushMappingMode]::Absolute
                        $brush.Viewport = New-Object System.Windows.Rect 0, 0, 1, 1
                        $brush.TileMode = [System.Windows.Media.TileMode]::Tile
                        $brush.Stretch = [System.Windows.Media.Stretch]::Fill
                        [System.Windows.Media.RenderOptions]::SetCachingHint($brush, [System.Windows.Media.CachingHint]::Cache)
                        [System.Windows.Media.RenderOptions]::SetBitmapScalingMode($brush, [System.Windows.Media.BitmapScalingMode]::Linear)
                        $brush.Freeze()
                        $dm = New-Object System.Windows.Media.Media3D.DiffuseMaterial $brush
                        $dm.Freeze()
                        $materials[$m.Texture] = $dm
                    } catch { }
                }
            }
            $mat = $materials[$m.Texture]
        }
        $gm = New-Object System.Windows.Media.Media3D.GeometryModel3D $geo, $mat
        $gm.BackMaterial = $mat          # hair, capes and cloth edges are single sheets
        if (-not $moving) { $gm.Freeze() }
        $group.Children.Add($gm)
    }
    $anim = $null
    if ($moving) {
        try { $anim = [W3DAnim]::Load($animFile, $slots.ToArray(), $geos.ToArray()) } catch { $anim = $null }
    }
    if (-not $anim) { $group.Freeze() }
    return @{ Model = $group; Bounds = $pkg.Bounds; Name = $pkg.Name; Light = $pkg.Light; Anim = $anim }
}

function Set-Viewer3DPackage {
    # Shows another figure in an existing viewer and frames it head to toe.
    param([Parameter(Mandatory = $true)]$Viewer, [Parameter(Mandatory = $true)][string]$Package)
    $s = $Viewer.Tag
    $fig = New-Viewer3DFigure $Package -NoIdle:$s.NoIdle
    $b = $fig.Bounds
    $cx = ($b[0] + $b[1]) / 2; $cz = ($b[4] + $b[5]) / 2
    $height = [Math]::Max(0.2, $b[3] - $b[2])
    # widest reach from the turning axis, so nothing leaves the picture while it turns
    $reach = [Math]::Sqrt([Math]::Pow(($b[1] - $b[0]) / 2, 2) + [Math]::Pow(($b[5] - $b[4]) / 2, 2))
    $aspect = $s.Width / $s.Height
    $hfov = $s.Camera.FieldOfView * [Math]::PI / 180
    $tanH = [Math]::Tan($hfov / 2)
    $tanV = $tanH / $aspect
    $dist = [Math]::Max(($height / 2) * 1.10 / $tanV, $reach * 1.02 / $tanH) / $s.Zoom + $reach * 0.3
    $midY = $b[2] + $height / 2 + $s.OffsetY * $height
    if ($s.RefHeight -gt 0) {
        # same scale for every figure: the picture always shows RefHeight metres above the figure's feet,
        # so a hobbit stands small next to an Uruk and all stand on the same floor line
        $height = $s.RefHeight
        $dist = ($height / 2) * 1.10 / $tanV / $s.Zoom + 0.25
        $midY = $b[2] + $height / 2 + $s.OffsetY * $height
    }
    $s.Camera.Position = New-Object System.Windows.Media.Media3D.Point3D 0, ($midY + $height * 0.04), $dist
    $look = New-Object System.Windows.Media.Media3D.Vector3D 0, (-$height * 0.04), (-$dist)
    $s.Camera.LookDirection = $look
    $s.Camera.NearPlaneDistance = [Math]::Max(0.05, $dist - $reach - 1)
    $s.Camera.FarPlaneDistance = $dist + $reach + 5
    # move the figure so that its turning axis is the y axis
    $s.Center.OffsetX = -$cx; $s.Center.OffsetZ = -$cz
    # soft shadow under the feet
    $r = [Math]::Max(0.35, $reach * 0.75)
    $y = $b[2] + 0.004
    $pts = New-Object System.Windows.Media.Media3D.Point3DCollection
    foreach ($p in @(@(-1, 1), @(1, 1), @(1, -1), @(-1, -1))) {
        $pts.Add((New-Object System.Windows.Media.Media3D.Point3D ($p[0] * $r), $y, ($p[1] * $r)))
    }
    $s.Shadow.Positions = $pts
    $s.Holder.Children.Clear()
    $s.Holder.Children.Add($fig.Model)
    $s.Name = $fig.Name
    $s.Package = $Package
    $s.Anim = $fig.Anim
    Set-Viewer3DLight $Viewer ($fig.Light * $s.Brightness)
    if ($s.Wanted) { Start-Viewer3D $Viewer }
}

function Start-Viewer3D {
    param([Parameter(Mandatory = $true)]$Viewer)
    $s = $Viewer.Tag
    $s.Wanted = $true
    if ($s.Seconds -le 0 -and -not $s.Anim) { return }
    $s.Watch.Restart()
    $s.Last = 0.0; $s.Prev = 0.0
    $s.Timer.Start()
}

function Stop-Viewer3D {
    # Stops the turning. Call it before dropping the element, otherwise the timer keeps it alive.
    param([Parameter(Mandatory = $true)]$Viewer)
    $Viewer.Tag.Wanted = $false
    $Viewer.Tag.Timer.Stop()
}

function Set-Viewer3DLight {
    # Sets the lights; Gain 1 = normal, 2 = twice as bright (for figures with dark textures; the
    # exporter writes a hint into the package). WPF cuts a light colour off at white, so a stronger
    # light is made of several equal lights from the same direction.
    param([Parameter(Mandatory = $true)]$Viewer, [double]$Gain = 1.0)
    $M3 = 'System.Windows.Media.Media3D'
    $Gain = [Math]::Max(0.2, [Math]::Min(4.0, $Gain))
    $g = $Viewer.Tag.Lights
    $g.Children.Clear()
    # colour (r g b), direction the light travels (x right, y up, z towards the camera); $null = ambient
    $set = @(
        @(96, 92, 92, $null),                      # ambient: the dark textures of the game stay readable
        @(255, 238, 212, @(0.60, -0.45, -0.70)),   # key: warm, from the front left, a little above
        @(70, 84, 110, @(-0.85, -0.10, -0.40)),    # fill: cool, from the right
        @(150, 132, 120, @(-0.45, -0.30, 0.85)),   # rim: soft, from behind on the right
        @(46, 40, 36, @(0.0, 0.80, -0.60))         # bounce from the ground, lifts faces under hoods
    )
    foreach ($l in $set) {
        $parts = [int][Math]::Ceiling([Math]::Max($l[0], [Math]::Max($l[1], $l[2])) * $Gain / 255.0)
        if ($parts -lt 1) { $parts = 1 }
        $c = [System.Windows.Media.Color]::FromRgb(
            [byte][Math]::Min(255, [Math]::Round($l[0] * $Gain / $parts)),
            [byte][Math]::Min(255, [Math]::Round($l[1] * $Gain / $parts)),
            [byte][Math]::Min(255, [Math]::Round($l[2] * $Gain / $parts)))
        for ($i = 0; $i -lt $parts; $i++) {
            if ($null -eq $l[3]) { $g.Children.Add((New-Object "$M3.AmbientLight" $c)) }
            else { $g.Children.Add((New-Object "$M3.DirectionalLight" $c, (New-Object "$M3.Vector3D" $l[3][0], $l[3][1], $l[3][2]))) }
        }
    }
    $Viewer.Tag.Light = $Gain
}

function Set-Viewer3DAngle {
    # Turns the figure to a fixed angle in degrees (0 = faces the camera).
    param([Parameter(Mandatory = $true)]$Viewer, [double]$Degrees)
    $Viewer.Tag.Spin.Angle = $Degrees
}

function New-Viewer3D {
    # Returns a Grid of Width x Height with the turning figure in front of the background picture.
    #   -Package         folder made by export3d.py (holds figure.w3d and the PNG textures)
    #   -Background      picture file behind the figure (optional; a dark gradient otherwise)
    #   -SecondsPerTurn  one full turn; 0 = stand still
    #   -Yaw             start angle in degrees
    #   -Zoom            1 = head to toe with a small margin, 1.5 = closer
    #   -OffsetY         moves the camera up (+) or down (-), in body heights
    #   -RefHeight       metres shown above the feet, the same for every figure (0 = fit each figure to the picture)
    #   -Fps             steps of the turn per second
    #   -Brightness      factor on the light of every figure (on top of the hint in the package)
    #   -NoIdle          do not play the idle loop (figure.w3a); the figure stands in its first pose
    #   -NoStart         do not start the timer (Start-Viewer3D does it later)
    param(
        [Parameter(Mandatory = $true)][string]$Package,
        [double]$Width = 600,
        [double]$Height = 900,
        [string]$Background,
        [double]$SecondsPerTurn = 16,
        [double]$Yaw = 25,
        [double]$Zoom = 1.0,
        [double]$OffsetY = 0.0,
        [double]$RefHeight = 0.0,
        [int]$Fps = 30,
        [double]$Brightness = 1.0,
        [switch]$NoIdle,
        [switch]$NoStart
    )
    $M3 = 'System.Windows.Media.Media3D'
    $grid = New-Object System.Windows.Controls.Grid
    $grid.Width = $Width; $grid.Height = $Height
    $grid.ClipToBounds = $true
    $grid.IsHitTestVisible = $false
    $grid.Focusable = $false

    if ($Background -and (Test-Path -LiteralPath $Background)) {
        $img = New-Object System.Windows.Controls.Image
        $stream = [System.IO.File]::OpenRead($Background)
        try {
            $bmp = New-Object System.Windows.Media.Imaging.BitmapImage
            $bmp.BeginInit()
            $bmp.CacheOption = [System.Windows.Media.Imaging.BitmapCacheOption]::OnLoad
            $bmp.StreamSource = $stream
            $bmp.EndInit(); $bmp.Freeze()
        } finally { $stream.Dispose() }
        $img.Source = $bmp
        $img.Stretch = [System.Windows.Media.Stretch]::UniformToFill
        $img.HorizontalAlignment = 'Center'; $img.VerticalAlignment = 'Center'
        [void]$grid.Children.Add($img)
    } else {
        $bg = New-Object System.Windows.Media.RadialGradientBrush
        $bg.GradientOrigin = New-Object System.Windows.Point 0.5, 0.38
        $bg.Center = New-Object System.Windows.Point 0.5, 0.45
        $bg.RadiusX = 0.8; $bg.RadiusY = 0.75
        $bg.GradientStops.Add((New-Object System.Windows.Media.GradientStop ([System.Windows.Media.Color]::FromRgb(58, 50, 44)), 0.0))
        $bg.GradientStops.Add((New-Object System.Windows.Media.GradientStop ([System.Windows.Media.Color]::FromRgb(24, 21, 20)), 0.6))
        $bg.GradientStops.Add((New-Object System.Windows.Media.GradientStop ([System.Windows.Media.Color]::FromRgb(8, 7, 7)), 1.0))
        $bg.Freeze()
        $grid.Background = $bg
    }

    # darker towards the edges, also over a background picture
    $vig = New-Object System.Windows.Shapes.Rectangle
    $vb = New-Object System.Windows.Media.RadialGradientBrush
    $vb.RadiusX = 0.85; $vb.RadiusY = 0.8
    $vb.GradientStops.Add((New-Object System.Windows.Media.GradientStop ([System.Windows.Media.Color]::FromArgb(0, 0, 0, 0)), 0.45))
    $vb.GradientStops.Add((New-Object System.Windows.Media.GradientStop ([System.Windows.Media.Color]::FromArgb(150, 0, 0, 0)), 1.0))
    $vb.Freeze()
    $vig.Fill = $vb
    [void]$grid.Children.Add($vig)

    $view = New-Object System.Windows.Controls.Viewport3D
    $view.ClipToBounds = $true
    $camera = New-Object "$M3.PerspectiveCamera"
    $camera.FieldOfView = 28                      # horizontal, degrees: a long lens, little distortion
    $camera.UpDirection = New-Object "$M3.Vector3D" 0, 1, 0
    $view.Camera = $camera

    $scene = New-Object "$M3.Model3DGroup"
    # the lights stand still while the figure turns; Set-Viewer3DLight fills this group
    $lights = New-Object "$M3.Model3DGroup"
    $scene.Children.Add($lights)

    # shadow blob on the ground (drawn first: it is see-through and lies under everything)
    $shadowGeo = New-Object "$M3.MeshGeometry3D"
    $shadowGeo.TextureCoordinates = [System.Windows.Media.PointCollection]::Parse('0,0 1,0 1,1 0,1')
    $shadowGeo.TriangleIndices = [System.Windows.Media.Int32Collection]::Parse('0 1 2 0 2 3')
    $sb = New-Object System.Windows.Media.RadialGradientBrush
    $sb.GradientStops.Add((New-Object System.Windows.Media.GradientStop ([System.Windows.Media.Color]::FromArgb(170, 0, 0, 0)), 0.0))
    $sb.GradientStops.Add((New-Object System.Windows.Media.GradientStop ([System.Windows.Media.Color]::FromArgb(90, 0, 0, 0)), 0.5))
    $sb.GradientStops.Add((New-Object System.Windows.Media.GradientStop ([System.Windows.Media.Color]::FromArgb(0, 0, 0, 0)), 1.0))
    $sb.Freeze()
    $shadowDiff = New-Object "$M3.DiffuseMaterial" $sb
    $scene.Children.Add((New-Object "$M3.GeometryModel3D" $shadowGeo, $shadowDiff))

    # figure: first moved onto the y axis, then turned about it
    $holder = New-Object "$M3.Model3DGroup"
    $center = New-Object "$M3.TranslateTransform3D"
    $spin = New-Object "$M3.AxisAngleRotation3D" (New-Object "$M3.Vector3D" 0, 1, 0), $Yaw
    $tg = New-Object "$M3.Transform3DGroup"
    $tg.Children.Add($center)
    $tg.Children.Add((New-Object "$M3.RotateTransform3D" $spin))
    $holder.Transform = $tg
    $scene.Children.Add($holder)

    $visual = New-Object "$M3.ModelVisual3D"
    $visual.Content = $scene
    $view.Children.Add($visual)
    [void]$grid.Children.Add($view)

    $timer = New-Object System.Windows.Threading.DispatcherTimer
    $timer.Interval = [TimeSpan]::FromMilliseconds([Math]::Max(10, 1000 / [Math]::Max(1, $Fps)))
    $state = @{
        Width = $Width; Height = $Height; Zoom = [Math]::Max(0.2, $Zoom); OffsetY = $OffsetY; RefHeight = $RefHeight
        Camera = $camera; Holder = $holder; Center = $center; Spin = $spin; Shadow = $shadowGeo
        Timer = $timer; Watch = (New-Object System.Diagnostics.Stopwatch); Last = 0.0
        Seconds = $SecondsPerTurn; Name = ''; Package = ''; Wanted = (-not $NoStart)
        Lights = $lights; Light = 1.0; Clock = 0.0; Prev = 0.0; Brightness = [Math]::Max(0.1, $Brightness); Anim = $null; NoIdle = [bool]$NoIdle
    }
    $grid.Tag = $state
    # the angle follows real time, so a busy UI thread slows the picture down but not the turn
    $timer.Tag = $state
    $timer.Add_Tick({
        param($sender, $e)
        $st = $sender.Tag
        $now = $st.Watch.Elapsed.TotalSeconds
        if ($st.Seconds -gt 0) { $st.Spin.Angle = ($st.Spin.Angle + ($now - $st.Last) * 360.0 / $st.Seconds) % 360.0 }
        $st.Last = $now
        if ($st.Anim) { $st.Clock += $now - $st.Prev; $st.Anim.Apply($st.Clock / $st.Anim.Seconds) }
        $st.Prev = $now
    })
    # no turning while the element is not part of a window; it goes on when it is put back
    $grid.Add_Unloaded({ param($sender, $e) if ($sender.Tag) { $sender.Tag.Timer.Stop() } })
    $grid.Add_Loaded({
        param($sender, $e)
        $st = $sender.Tag
        if ($st -and $st.Wanted -and -not $st.Timer.IsEnabled) { $st.Watch.Restart(); $st.Last = 0.0; $st.Prev = 0.0; $st.Timer.Start() }
    })

    Set-Viewer3DPackage $grid $Package      # starts the timer unless -NoStart
    return $grid
}

function Save-Viewer3DPicture {
    # Renders the viewer offscreen (software) to a PNG file. For tests and for still pictures.
    param([Parameter(Mandatory = $true)]$Viewer, [Parameter(Mandatory = $true)][string]$Path)
    $w = [int]$Viewer.Width; $h = [int]$Viewer.Height
    $size = New-Object System.Windows.Size $w, $h
    $Viewer.Measure($size)
    $Viewer.Arrange((New-Object System.Windows.Rect 0, 0, $w, $h))
    $Viewer.UpdateLayout()
    $rtb = New-Object System.Windows.Media.Imaging.RenderTargetBitmap $w, $h, 96, 96, ([System.Windows.Media.PixelFormats]::Pbgra32)
    $rtb.Render($Viewer)
    $enc = New-Object System.Windows.Media.Imaging.PngBitmapEncoder
    $enc.Frames.Add([System.Windows.Media.Imaging.BitmapFrame]::Create($rtb))
    $fs = [System.IO.File]::Create($Path)
    try { $enc.Save($fs) } finally { $fs.Dispose() }
}
