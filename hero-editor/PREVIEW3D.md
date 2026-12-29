# preview3d: live 3D figure preview for the hero menu

Shows a figure of *The Lord of the Rings: War in the North - Legacy Edition* (Steam build 25804416)
as a turning, textured 3D model inside the WPF hero menu, instead of a screenshot.

| File | Runs on | Does |
|---|---|---|
| `export3d.py` | the player's PC (embedded Python, standard library only) or any Python 3 | one `.s2.mdl` + its textures -> preview package |
| `Viewer3D.ps1` | PowerShell 5.1 + WPF | package -> WPF element with the turning figure |
| `render.py` | development only (needs PIL) | software picture of a package with the camera and lights of the viewer (`--ref-height 2.25` frames like the hero editor) |

No game data is shipped. A package is made on the player's machine from their own game files.
`work/` (test models, textures, packages) is ignored by git and must stay out of the public repository;
so must `work-weapons/` (weapon models, check packages), which no ignore rule names yet.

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
- `--weapon MODEL[@BONE[@OPTIONS]]` (needs `--skl`; may be given several times; `export` and `hero`):
  the figure holds a weapon. It is a stiff mesh on one bone and follows that bone through the idle
  loop; in the package it is one more mesh (slot numbers go on after those of the figure), so the
  viewer needs no change. Without the option the output is byte for byte what it was before.
  - `MODEL`: a `.s2.mdl` file, or a path below one of the `--res` roots with or without the
    `\_bin\pc64\<name>.s2.mdl` / `\0\_bin\pc64\0.s2.mdl` tail (`equipment\weapons\2hw_axe_02-long_dwf_2`,
    `characters\enemies\weapons\orc_uruk_bow_01`), or `auto` = the start weapons of the hero class
    that `--anim` / `--skl` belong to (`warrior`, `ranger`, `mage` name the class outright):
    warrior `2hw_axe_02-long_dwf_2` in both hands, ranger `2hs_sword_02-bas_gen_1` right +
    `bows\bow_bow_02-ranger_gen_1` left, mage `staff_staff_01-med_gen_1` right. `auto@r` / `auto@l`
    keep only the weapon of that hand.
  - `BONE`: `r` = `bone_r_weapon` (default), `l` = `bone_l_weapon`, `shield` = `bone_shield`, any
    bone name of the skeleton, or `#crc32` for a bone whose name is not known.
  - `OPTIONS`, comma separated: `flip` (half a turn about the long axis: edge / bow string to the
    other side), `turn` (end over end: point where the pommel was), `shift=0.26` (metres along the
    long axis towards the point), `scale=0.8`, `lay` (on a back bone: along the bone's y axis, flat
    on its x axis), `skl=FILE` (MODEL is a figure that carries the weapon as a mesh on that bone of
    its own skeleton FILE: only the meshes on that bone are taken), `slots=5,7` (only these slots).
  - A model that is missing or cannot be read is reported and left out; the figure is still made.
  - The `bounds` line and the light hint are taken from the figure alone, so a figure is shown
    at the same size and brightness with and without a weapon.
  - A figure with wide sleeves keeps its arms down: its weapon keeps the direction and height the
    clip gives it (a staff still stands on the ground) and is moved sideways to the hand.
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
- A mesh can have several parts (u16 at +56, 20-byte part records at +16 ->), each with its own
  bone list and geometry (dwarf_captain, dwarf_noble, gimli, silanna). The exporter joins them: one
  bone list, the bone indices of the later parts shifted (in a private copy of the data).
- Cloth buffers (format ends in 1, e.g. 0x00601111 with 48 bytes, 0x0860d111 with 76): float3
  position without the float 0, float3 normal, tangent, UV, no bone bytes. Their weights are
  16-byte records of the mesh (+32 ->: 4 u8 bone index, 4 x 0, 4 u8 weight, 4 more bytes). The
  exporter rewrites such a buffer as ordinary skinned vertices, so cloth follows the pose by its
  weights (no simulation). Before 2026-12-29 these buffers were read with the wrong normal and UV
  offsets and moved with the hips.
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

The clip records start at the offset in the u32 at main+0 (0x18 in most files; 384 to 6728 in
28 of the 180 sets on the host, e.g. `human_male\1hw`, `2hs`, `dw`, `generic`), and the track count
at +0x20 of a record is a u16 (the two bytes behind it are not always 0, `human_male\bow`). The
reader goes by both since 2026-12-29; the 152 sets it read before give the same result.

### Weapons

- Weapon bones of the three hero skeletons: `bone_r_weapon` (child of `Bip01 R Hand`),
  `bone_l_weapon` (child of `Bip01 L Hand`), `bone_shield` (child of `Bip01 L ForeArm`). The x axis
  of a weapon bone runs along the weapon (point at +x), its y axis along the edge. Measured on
  Agandaur (`characters\npc\agandaur`), who carries his sword as mesh slot 5 on `bone_r_weapon` of
  his own skeleton: in the space of that bone the sword lies at x -0.36..1.71, y -0.20..0.21,
  z -0.04..0.03.
- Weapon models (`equipment\weapons\<name>\0\_bin\pc64\0.s2.mdl`, enemy ones in
  `characters\enemies\weapons\<name>\...`): one unskinned mesh, no hard points, no skeleton
  (bows and crossbows are skinned to `bows\skeleton` / `xbows\skeleton` for the string). Swords,
  axes, staffs and bows lie along z with the grip at the origin (pommel at z = -0.3, point or head
  at +z; a staff -1.1..1.1), edge / axe blade / bow string along x, flat side y. So
  bone (x, y, z) = model (z, x, y). `bone_l_weapon` mirrors the right bone (in the mage clip both
  are at the same place, turned half round the weapon), so on it the exporter turns the weapon
  half round by itself. Crossbows lie along x instead (bow at -0.8, stock at +0.3, z up).
  `characters\enemies\weapons\agandaur_sword` is a 12-triangle box without texture, not the sword.
- What `character_select_idle_1` is made for (place of the weapon bones in the clip): warrior:
  `bone_r_weapon` points across the body to the left and a little down, `bone_l_weapon` lies 0.55 m
  further along the same line in the left hand = one two-handed weapon. Ranger: `bone_r_weapon`
  points down and forward (sword point 0.2 m above the ground), the left hand is a fist and
  `bone_l_weapon` lies level in it = sword right, bow left. Mage: both weapon bones are at one
  place 0.25 m below the right hand and point straight up = a staff standing on the ground.
- Start weapons (`gamedata\items\loottable.s2.sdf`, `start_loot`): `warrior_dwarf` `iw=w2_001` +
  `iw=xb_001` (40 bolts), `archer_human_male` `iw=s2_002` + `iw=bw_002` (40 arrows),
  `mage_elf_female` `iw=st_003`. `named_weapon_data.s2.stf` gives these codes the appearance names
  `axe2_dwf01`, `xbow_dwf01`, `swd2_humAragorn`, `bow_hum01`, `stf_elf_prong` (strings are stored
  once and referenced by offset from byte 128). The table that turns an appearance name into a
  model folder was not found (not in `gamedata`, `entities`, `witn.exe` as plain text). The models
  of `--weapon auto` are picked by the looks of new heroes in the game (`hero-editor\previews`:
  Farin's axe has the grooved square shaft of `2hw_axe_02-long_dwf_2`, Andriel's staff is plain,
  Eradan's sword is slim) and by name.
- Weapons on the back (not drawn by `auto`): outside the hero selection the game hangs the bow or
  crossbow behind the right shoulder. The hero skeletons have unnamed bones on `Bip01 Spine2` for
  that (crc32 `9db349d4` right, `04ba186e` left in dwarf and human; `04ba186e` alone in the elf);
  their x axis points out of the back. `--weapon equipment\weapons\bows\bow_bow_02-ranger_gen_1@#9db349d4@lay`
  puts a bow there upright behind the right shoulder, as the game's inventory picture shows it,
  but the exact turn the game uses on these bones is a guess, and none was found for a crossbow.

### Skeleton `.s2.skl`

As in `NOTES.md` (104-byte bones from main+0x48: 3x4 inverse bind matrix, name crc32 at +88, parent
u16 at +96). The arm pose turns `Bip01 L/R UpperArm` about the front/back axis through the shoulder
until the arm points `--arms` degrees below the horizontal and bends the forearm 12 degrees; linear
blend skinning with the weights of the vertex. Cloth that is bound to an arm bone but lies more than
7 to 16 cm from the arm axis on one side (sleeves) is turned about the arm until it hangs down.

## What is left out, known limits

- Weapons only with `--weapon`; which weapon a saved hero really carries is not read. A weapon is
  not fitted to the figure: the left hand of a short weapon in the warrior clip closes around
  the blade, a bow can cut into bulky thigh armour (Uruk), and next to a figure whose arms hang
  (wide sleeves) the staff stands at the open hand. A weapon longer than the hand is high goes
  below the floor (Agandaur's sword, point down: 0.4 m, as deep as his cape).
- No cloth simulation: skirt, cape and hair bones do not move, meshes the game simulates without
  bone weights go along with the hips, so a cape can cut into a moving arm or leg a little.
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
- `weapons-heroes.jpg`: Andriel, Eradan, Farin exported in the VM with `hero ... --weapon auto`
  (frames 0, 0, 20, 30 of the loop, framed like the hero editor: `render.py --ref-height 2.25`).
  `weapons-dark-auto.jpg`: Ork, Uruk, Agandaur with `--weapon auto`. `weapons-dark-own.jpg`: Ork
  with `2hw_axe_07-barbed_orc_1`, Uruk with `2hs_sword_08-hooked_orc_2` + `bow_bow_11-rcurv_orc_1@l`,
  Agandaur with his own sword (`characters\npc\agandaur@r@skl=...,turn,shift=0.26`).
  `weapons-other.jpg`: Agandaur with `staff_staff_08-spiked_orc_1`, Uruk with the bow on the back,
  Arwen (arms held down) with the staff.
- `wpf-scene-hittest.jpg`: what the camera of the real WPF viewer sees (ray hit test per 5 px cell,
  coloured with the texel at the hit; magenta = see-through texel, black square = shadow quad).
