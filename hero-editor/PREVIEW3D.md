# preview3d: live 3D figure preview for the hero menu

Shows a figure of *The Lord of the Rings: War in the North - Legacy Edition* (Steam build 25804416)
as a turning, textured 3D model inside the WPF hero menu, instead of a screenshot.

| File | Runs on | Does |
|---|---|---|
| `export3d.py` | the player's PC (embedded Python, standard library only) or any Python 3 | one `.s2.mdl` + its textures -> preview package |
| `Viewer3D.ps1` | PowerShell 5.1 + WPF | package -> WPF element with the turning figure |
| `render.py` | development only (needs PIL) | software picture of a package with the camera and lights of the viewer |

No game data is shipped. A package is made on the player's machine from their own game files.
`work/` (test models, textures, packages) is ignored by git and must stay out of the public repository.

## Usage

Export (1.4 to 6.5 s per figure with the idle loop in the test VM, Python 3.14 embedded; 0.2 to
1.5 s without `--anim`):

    python.exe -I export3d.py export <figure>\...\tattoo_00.s2.mdl <out>\<Name> ^
        --res <game>\res ^
        --skl  <game>\res\characters\players\female_skeleton\skeleton\_bin\pc64\skeleton.s2.skl ^
        --anim <game>\res\characters\players\elf_female\animations\character_select\_bin\pc64\character_select.s2.anim

    python.exe -I export3d.py hero <folder of one hero look> <out>\<Name> --res <game>\res --skl ... --anim ...

- `--res` may be given several times; the first root that has a texture wins.
- `--skl`: the skeleton the model is bound to. For a figure of the hero editor that is the skeleton
  of the slot, and `--anim` is the `character_select` set of the same slot:
  mage `female_skeleton` + `elf_female`, ranger `male_skeleton` + `human_male`, warrior `dwarf` + `dwarf`.
- `--anim`: the figure stands in the idle pose of the game's hero selection (clip
  `character_select_idle_1`, 10 s) and `--frames 40` key poses of the loop go into `figure.w3a`
  (`--frames 1`: the pose alone, no file). Only the bones of the body follow the clip
  (`--bones all`: every bone that has a track). Skirts and capes hang on bones the game moves by
  simulation, so: a figure in a robe keeps its legs nearly still (`--legs auto`, or 0..1 by hand),
  a figure with wide sleeves keeps its arms down at the sides, and hanging cloth is pulled plumb.
- `--arms 55` without `--anim`: the old stiff stance, bind pose with the arms lowered.
- A model that is not bound to the given skeleton (more than 28 % of its vertices far from their
  bones) is exported in its bind pose with a message, instead of being torn apart.
- `--add MODEL`: draw further models of the same skeleton with the figure.
- `hero FOLDER`: FOLDER is laid out like the game (`FOLDER\res\characters\players\<race>\figure\...`,
  `FOLDER\res\equipment\armor\<set>\<piece>_00\...`), as `hero-editor\vanilla\<slot>` and
  `hero-editor\presets\<Name>` are. Takes the body (first skin), the armour set with the most
  pieces, the first hair, beard and eyes; `FOLDER\res` is searched first for textures. Of the body
  only one of the two skins (with / without hood shadow) is kept and the underclothes
  (`*_clothes_*` texture without skin) are left out when armour is worn. Hair and beard textures
  `*_d-t-s` (brightness in red, opacity in green) are coloured with one fixed brown, the hair colour
  the player chose is not read.
- `--skip 9,13` / `--only ...`: leave mesh slots out / keep only these.
- `--max-size 1024`: largest texture side.
- `export3d.py info MODEL` lists slots, materials and the texture that would be used.

Viewer:

    . .\Viewer3D.ps1
    $v = New-Viewer3D -Package 'C:\...\pkg\Arwen' -Width 600 -Height 900 -Background 'C:\...\bg.jpg'
    $panel.Children.Add($v) | Out-Null
    Set-Viewer3DPackage $v 'C:\...\pkg\Ork'   # other figure, same element (45 to 190 ms)
    Stop-Viewer3D $v                            # stop the timer; Start-Viewer3D $v starts it again

Options of `New-Viewer3D`: `-SecondsPerTurn 16` (0 = no turning), `-Yaw 25`, `-Zoom 1.0`, `-OffsetY 0`,
`-Fps 30`, `-Brightness 1.0`, `-NoIdle` (do not play `figure.w3a`), `-NoStart`.
`Set-Viewer3DLight $v 1.5` sets the light by hand (the package carries a hint, see below). `Set-Viewer3DAngle $v 40` sets a fixed angle, `Save-Viewer3DPicture $v file.png`
renders the element offscreen. The element stops its timer when it leaves the window and goes on when
it is put back.

## Package format

`figure.w3d`, ASCII text:

    W3D 1
    name <text>
    light <factor>         optional: 1 = normal, up to 2 for figures with dark textures
    bounds xmin xmax ymin ymax zmin zmax
    mesh <slot> <vertices> <triangles> <opaque|cutout|blend> <texture file or ->
    P x,y,z x,y,z ...      positions, metres
    N x,y,z ...            normals
    T u,v u,v ...          texture coordinates (0,0 = top left; may leave 0..1 = tiling)
    I a b c a b c ...      triangles, counter-clockwise seen from outside

Axes: y up, the figure looks along +z (game: z up, looks along -y; converted as x, z, -y). The four
lists are exactly what `Point3DCollection.Parse`, `Vector3DCollection.Parse`, `PointCollection.Parse`
and `Int32Collection.Parse` read, so loading needs no loop in PowerShell. Meshes are stored in drawing
order: solid ones first, then those with see-through texels from the inside out. Textures are PNG next
to the file (RGB, or RGBA with straight alpha).

## Formats decoded

### Model `.s2.mdl` (additions to `race/meshtool.py`)

- File header: `pc`, u32 at 12 = 12 if a resource table follows, u32 at 16 / 20 = start / size of main.
- Resource table at 128: u64 16, u64 count, then 48 bytes per entry: u64 name offset, u64 name
  length + 1, u64 path offset, u64 path length + 1, u32 kind (0x0e texture, 0x17 animation set,
  0x1a skeleton), 12 more bytes. Offsets count from 128. A texture file is
  `res\<path>\_bin\pc64\<name>.s2.tex`.
- Texture table: main+0x3c -> 32 bytes per texture, count u16 at main+0x66: +8 u32 number in the
  resource table, +16 u32 kind (0 = file, 1 = made by the engine, 3 = cube map).
- Material table: main+0x24 -> 96 bytes per material, count u16 at main+0x6a: +0x14 -> list of
  8-byte entries (u32 sampler state, u16 shader stage, u16 number in the texture table), +0x46 u16
  length of that list, +0x28 u32 flags (0x01 / 0x81, meaning unknown), +0x50 u32 shader number.
- Mesh record (84 bytes): +28 -> u32 material number. (+16 bone list, +68 vertex buffer as before.)
- Vertex: float3 position +0, float 0, float3 normal +16, then if format & 0x100 float3 tangent +
  float sign, then if format & 0x1000 float2 texture coordinates. So UV is at +28 (stride 44) or +44
  (strides 60, 68, 88); buffers without 0x1000 (stride 36: eye reflection shells) have none. Plain
  floats, no half floats. The first UV pair is the one of the colour map.
- Which texture of a material is the colour map is not stored as a role; the stage numbers depend on
  the shader. The exporter goes by name: `<x>_d` (also `_d_00`), preferring the figure's own folder
  over `textures_common` and skipping detail/noise maps. Opacity comes from the alpha of the colour
  map, or from a separate map of the same material: `<x>_cutout` (torn cloth) or `<x>_t` (hair, fur);
  their green channel is used.

### Texture `.s2.tex`

128-byte file header (`pc`, float version, u32 size of the rest), then at 128: +12 u8 format code,
+20 u16 width, +22 u16 height, +28 u16 mip levels, +32 u32 -> table of (u32 size, u32 offset) per
level, offsets from 128. Pixel data is raw DXT blocks. The exporter tells the kind by the size of
level 0: 8 bytes per block = DXT1 (1-bit alpha), 16 = DXT5, 4 bytes per texel = BGRA. Seen and
decoded in the test set (79 textures): format code 0 = DXT1 and 1 = DXT5 only; the BGRA path is untested. It takes the first level that is not larger
than `--max-size`; a texture without levels is thinned out by whole blocks.

`figure.w3a` (optional, the idle loop), little endian: `W3DA`, u32 1, u32 frames, float seconds of
the loop, u32 meshes, float unit; per mesh u32 slot, u32 vertices; then per mesh, per frame, per
vertex 3 int16 (x y z = value * unit, same axes as `figure.w3d`). Frame 0 is the pose of
`figure.w3d`, the last frame leads back into the first. The viewer blends two neighbouring frames on
every tick with a small C# helper (`Add-Type`, compiled once per PowerShell session); normals stay
those of frame 0. Without the file, or if the helper cannot be compiled, the figure stands still in
the pose of `figure.w3d`. Readers that do not know `light` or `figure.w3a` ignore them.

Light: ambient (96,92,92), key from the front left (255,238,212), cool fill from the right
(70,84,110), soft rim from behind (150,132,120), a little bounce from below (46,40,36). All are
multiplied by the `light` factor of the package: the exporter measures the mean brightness of the
textures and asks for more light when it is below 62 of 255 (at most 2.0; Agandaur 1.98, Schwarzer
Reiter 2.0, Arwen 1.0). `render.py` uses the same numbers.

### Animation `.s2.anim`

128-byte `pc` header, main at the offset in u32 at 16. main+0x10: u32 clip count; from main+0x18 one
48-byte record per clip: u32 -> name, float seconds, u32 -> track table, float, 16 bytes 0, u32 track
count. Track table: 20 bytes per bone: u32 -> data, u32 0, u32 crc32 of the bone name (lower case),
u32 (not a reliable bone number), u16 0, u16 kind. kind bits: 0x20 one rotation, 0x04 rotation keys,
0x08 one position, 0x01 position keys (0x10 / 0x02 are not read; such a bone keeps its bind pose).
Data, unaligned: with keys: u32 n, n-1 u16 key times (first key at 0, 0xffff = end of the clip);
with a position: float range; then the one position, the one rotation, the position keys, the
rotation keys. Position: 3 u16, value = (u / 32767.5 - 1) * range, relative to the parent bone.
Rotation: u64, three 21-bit fields x y z = n / 2^20 - 1, top bit = w negative, w from the unit
length. Checked against the bind pose with `rada.s2.anim` (positions exact, rotations equal).
The root bone keeps its bind place, and the whole clip is turned about the vertical so that the hips
face the front on average (the clip stands at an angle in the selection screen).

### Skeleton `.s2.skl`

As in `NOTES.md` (104-byte bones from main+0x48: 3x4 inverse bind matrix, name crc32 at +88, parent
u16 at +96). The arm pose turns `Bip01 L/R UpperArm` about the front/back axis through the shoulder
until the arm points `--arms` degrees below the horizontal and bends the forearm 12 degrees; linear
blend skinning with the weights of the vertex. Cloth that is bound to an arm bone but lies more than
7 to 16 cm from the arm axis on one side (sleeves) is turned about the arm until it hangs down.

## What is left out, known limits

- No weapon in the hand (the idle clip is made for one: one forearm is raised). No cloth
  simulation: skirt, cape and hair bones do not move, meshes the game simulates without bone weights
  go along with the hips, so a cape can cut into a moving arm or leg a little.
- Figures with wide sleeves (Arwen, Elrond, Gandalf) do not play the arms of the idle clip.
- Colour map only: no normal, specular or detail maps, no skin tint / mask shaders. Figures look
  flatter than in the game and some skin is paler (Uruk).
- Meshes without a colour map (eye reflection shells) are not drawn.
- Only the highest detail level; meshes emptied by `meshtool.py hide` are skipped. For an untouched
  enemy model only the first group (whole body) plus ungrouped slots are kept.
- The game hides some body slots depending on the equipment (see NOTES.md); the exporter does not
  know that rule. Use `--skip` if a figure shows a part the game hides.
- WPF has no alpha test and no depth sorting: see-through texels still fill the depth buffer. The
  drawing order (inside out) and dropping fully see-through triangles hide most of it; thin gaps can
  show at overlapping fringes of hair or capes from some angles.
- Heroes (`hero`): a fixed look only. Which armour pieces, which face / hair variant and which
  colours (`Skin`, `HairColor`) the player has are not read; the slot hiding rule of the game is
  replaced by the underclothes rule above.
- WPF 3D does not render in session 0 (guest agent, SYSTEM): `RenderTargetBitmap` leaves every
  Viewport3D empty there, also a single red triangle, while 2D content is drawn. The viewer was
  checked there by building the scene, running the timer and ray hit tests against the real WPF
  scene (`shots/wpf-scene-hittest.jpg`), not by a rendered picture.

## Proof pictures (`shots/`)

- `<Figure>.jpg`: four turns of the package exported on the host, drawn by `render.py`.
- `<Figure>.jpg` show frames 0, 10, 20, 30 of the idle loop.
- `all-figures-vm-export.jpg`: the 20 figures of `races\` exported in the VM with the embedded Python
  (frame 12 of the loop; Gloin is not bound to the dwarf skeleton yet and stays in its bind pose).
- `heroes-vm-export.jpg`: Andriel, Eradan, Farin (`vanilla\<slot>`) and Gandalf, Aragorn, Gimli
  (`presets\<Name>`) exported in the VM with `hero`, three turns each.
- `wpf-scene-hittest.jpg`: what the camera of the real WPF viewer sees (ray hit test per 5 px cell,
  coloured with the texel at the hit; magenta = see-through texel, black square = shadow quad).
