"""Starter Script Blender (bpy) — Motor Drag Bebek / Ayam Jago (Modular Roblox).

Menghasilkan motor drag bebek gaya Indonesia sesuai standar `MOTOR_CONTRACT.md`:
- 7 part modular terpisah (bukan 1 mesh tunggal):
  Frame_Body, FrontFork_Handlebar, Wheel_Front, Wheel_Rear,
  Swingarm_Rear, Engine_Block, Exhaust_Pipe
- Skala proporsional avatar Roblox R15 (1 stud ≈ 0.28 m)
- Arah depan: -Y (Blender) -> otomatis -Z (Roblox saat FBX export)
- Sisi kanan pengendara (knalpot): -X (Blender) -> +X (Roblox)
- Titik terbawah ban depan & belakang menempel tepat di Z = 0.0

Output (di folder `roblox_assets/`):
- blend/motor_drag_bebek.blend
- exports/motor_drag_bebek.fbx
- exports/motor_drag_bebek.glb
- exports/motor_drag_bebek_meta.json
- previews/motor_drag_bebek.png

Cara menjalankan:
- CLI: blender --background --factory-startup --python-exit-code 1 --python roblox_assets/scripts/starter_motor_drag.py
- GUI Blender: tab Scripting > Open > pilih file ini > klik Run Script.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Iterable, Sequence

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

# ==============================================================================
# KONFIGURASI ASET & DIMENSI (meter)
# ==============================================================================
ASSET_NAME = "motor_drag_bebek"
STUD_TO_METER = 0.28

# Titik penting (koordinat dunia Blender; depan = -Y, kanan = -X, atas = +Z)
WHEEL_RADIUS = 0.295
FRONT_TIRE_HALF_W = 0.031
REAR_TIRE_HALF_W = 0.036

FRONT_AXLE = Vector((0.0, -0.66, WHEEL_RADIUS))
REAR_AXLE = Vector((0.0, 0.68, WHEEL_RADIUS))
STEERING_PIVOT = Vector((0.0, -0.40, 0.78))
SWINGARM_PIVOT = Vector((0.0, 0.16, 0.34))
ENGINE_ORIGIN = Vector((0.0, -0.05, 0.34))
EXHAUST_ORIGIN = Vector((-0.045, -0.175, 0.41))
EXHAUST_TIP_WORLD = Vector((-0.205, 0.735, 0.405))
SEAT_POINT_WORLD = Vector((0.0, 0.29, 0.785))
HEADLIGHT_POS_WORLD = Vector((0.0, -0.495, 0.745))
TAILLIGHT_POS_WORLD = Vector((0.0, 0.855, 0.82))
GRIP_LEFT_WORLD = Vector((0.285, -0.35, 0.805))
GRIP_RIGHT_WORLD = Vector((-0.285, -0.35, 0.805))


# ==============================================================================
# UTILITAS PATH, SCENE, MATERIAL (KOMPATIBEL BLENDER 3.x / 4.x / 5.x)
# ==============================================================================
def resolve_assets_dir() -> Path:
    if "__file__" in globals():
        return Path(__file__).resolve().parent.parent
    return Path.cwd() / "roblox_assets"


def ensure_dirs(base_dir: Path) -> dict[str, Path]:
    paths = {
        "blend": base_dir / "blend",
        "exports": base_dir / "exports",
        "previews": base_dir / "previews",
    }
    for path in paths.values():
        path.mkdir(parents=True, exist_ok=True)
    return paths


def get_or_create_collection(name: str) -> bpy.types.Collection:
    coll = bpy.data.collections.get(name)
    if coll is None:
        coll = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(coll)
    return coll


def set_bsdf_input(bsdf: bpy.types.ShaderNode, names: Sequence[str], value) -> None:
    for name in names:
        sock = bsdf.inputs.get(name)
        if sock is not None:
            sock.default_value = value
            return


def make_material(
    name: str,
    color: tuple[float, float, float, float],
    metallic: float = 0.0,
    roughness: float = 0.4,
    coat: float = 0.0,
    emission_color: tuple[float, float, float, float] | None = None,
    emission_strength: float = 0.0,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    if mat.node_tree is None:
        mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is None:
        nt.nodes.clear()
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    set_bsdf_input(bsdf, ("Base Color",), color)
    set_bsdf_input(bsdf, ("Metallic",), metallic)
    set_bsdf_input(bsdf, ("Roughness",), roughness)
    set_bsdf_input(bsdf, ("Coat Weight", "Clearcoat"), coat)
    set_bsdf_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.08)
    if emission_color is not None and emission_strength > 0.0:
        set_bsdf_input(bsdf, ("Emission Color", "Emission"), emission_color)
        set_bsdf_input(bsdf, ("Emission Strength",), emission_strength)
    return mat


def build_palette() -> dict[str, bpy.types.Material]:
    return {
        "blue": make_material("Mat_Body_ElectricBlue", (0.04, 0.25, 0.85, 1.0), metallic=0.55, roughness=0.20, coat=0.75),
        "black_matte": make_material("Mat_Frame_BlackMatte", (0.045, 0.047, 0.052, 1.0), metallic=0.20, roughness=0.55),
        "rubber": make_material("Mat_Tire_Rubber", (0.032, 0.032, 0.035, 1.0), metallic=0.0, roughness=0.82),
        "seat": make_material("Mat_Seat_Alcantara", (0.055, 0.055, 0.062, 1.0), metallic=0.0, roughness=0.88),
        "gold": make_material("Mat_Alloy_Gold", (0.85, 0.62, 0.16, 1.0), metallic=0.92, roughness=0.24),
        "chrome": make_material("Mat_Chrome", (0.88, 0.90, 0.94, 1.0), metallic=1.0, roughness=0.12),
        "silver": make_material("Mat_Engine_Silver", (0.64, 0.66, 0.69, 1.0), metallic=0.86, roughness=0.32),
        "stainless": make_material("Mat_Exhaust_Stainless", (0.76, 0.72, 0.66, 1.0), metallic=0.96, roughness=0.22),
        "titanium_blue": make_material("Mat_Exhaust_BlueTip", (0.14, 0.36, 0.86, 1.0), metallic=0.96, roughness=0.18),
        "dark_metal": make_material("Mat_Radiator_Dark", (0.09, 0.095, 0.105, 1.0), metallic=0.65, roughness=0.45),
        "taillight": make_material(
            "Mat_Taillight_Red",
            (0.95, 0.08, 0.08, 1.0),
            roughness=0.15,
            emission_color=(1.0, 0.1, 0.08, 1.0),
            emission_strength=4.0,
        ),
        "headlight": make_material(
            "Mat_Headlight_Clear",
            (0.85, 0.93, 1.0, 1.0),
            roughness=0.12,
            emission_color=(0.9, 0.96, 1.0, 1.0),
            emission_strength=1.5,
        ),
    }


# ==============================================================================
# HELPER GEOMETRI BMESH (TANPA `bpy.ops.mesh.*` AGAR STABIL HEADLESS)
# ==============================================================================
class MeshPartBuilder:
    """Merakit beberapa bentuk geometri & material ke dalam satu objek modular."""

    def __init__(self, name: str, origin: Vector, collection: bpy.types.Collection) -> None:
        self.name = name
        self.origin = origin.copy()
        self.collection = collection
        self.bm = bmesh.new()
        self.materials: list[bpy.types.Material] = []
        self._mat_index: dict[str, int] = {}

    def _slot(self, mat: bpy.types.Material) -> int:
        if mat.name not in self._mat_index:
            self._mat_index[mat.name] = len(self.materials)
            self.materials.append(mat)
        return self._mat_index[mat.name]

    def _to_local(self, pt: Vector | Sequence[float]) -> Vector:
        return Vector(pt) - self.origin

    def _mark_faces(self, faces: Iterable[bmesh.types.BMFace], mat_idx: int, smooth: bool) -> None:
        for face in faces:
            face.material_index = mat_idx
            face.smooth = smooth

    def add_box(
        self,
        center: Sequence[float],
        size: Sequence[float],
        mat: bpy.types.Material,
        rot_euler: tuple[float, float, float] = (0.0, 0.0, 0.0),
        bevel: float = 0.0,
        smooth: bool = False,
    ) -> None:
        temp = bmesh.new()
        bmesh.ops.create_cube(temp, size=1.0)
        sx, sy, sz = size
        scale_mat = Matrix.Diagonal((sx, sy, sz, 1.0))
        bmesh.ops.transform(temp, matrix=scale_mat, verts=temp.verts)
        if bevel > 0.0:
            bmesh.ops.bevel(
                temp,
                geom=list(temp.edges),
                offset=min(bevel, min(sx, sy, sz) * 0.35),
                segments=2,
                affect="EDGES",
                clamp_overlap=True,
            )
        rot_mat = Euler(rot_euler, "XYZ").to_matrix().to_4x4()
        trans_mat = Matrix.Translation(self._to_local(center))
        bmesh.ops.transform(temp, matrix=trans_mat @ rot_mat, verts=temp.verts)
        self._merge(temp, mat, smooth=smooth)

    def add_tube_between(
        self,
        p1: Sequence[float],
        p2: Sequence[float],
        r1: float,
        r2: float | None,
        mat: bpy.types.Material,
        segments: int = 12,
        cap: bool = True,
        smooth: bool = True,
    ) -> None:
        radius2 = r1 if r2 is None else r2
        self.add_polyline_tube([p1, p2], [r1, radius2], mat, segments=segments, cap=cap, smooth=smooth)

    def add_polyline_tube(
        self,
        points: Sequence[Sequence[float]],
        radii: Sequence[float],
        mat: bpy.types.Material,
        segments: int = 12,
        cap: bool = True,
        smooth: bool = True,
    ) -> None:
        if len(points) < 2 or len(points) != len(radii):
            raise ValueError("Jumlah points dan radii harus >= 2 dan sama panjang.")

        pts = [self._to_local(p) for p in points]
        rings: list[list[bmesh.types.BMVert]] = []
        prev_n: Vector | None = None
        mat_idx = self._slot(mat)

        for idx, pt in enumerate(pts):
            if idx == 0:
                tangent = pts[1] - pts[0]
            elif idx == len(pts) - 1:
                tangent = pts[-1] - pts[-2]
            else:
                tangent = (pts[idx] - pts[idx - 1]).normalized() + (pts[idx + 1] - pts[idx]).normalized()
            if tangent.length < 1e-6:
                tangent = Vector((0.0, 1.0, 0.0))
            tangent.normalize()

            if prev_n is None:
                ref = Vector((0.0, 0.0, 1.0)) if abs(tangent.z) < 0.9 else Vector((1.0, 0.0, 0.0))
                normal = ref.cross(tangent).normalized()
            else:
                normal = prev_n - tangent * prev_n.dot(tangent)
                if normal.length < 1e-5:
                    ref = Vector((1.0, 0.0, 0.0)) if abs(tangent.x) < 0.9 else Vector((0.0, 1.0, 0.0))
                    normal = ref.cross(tangent)
                normal.normalize()
            binormal = tangent.cross(normal).normalized()
            prev_n = normal

            radius = radii[idx]
            ring: list[bmesh.types.BMVert] = []
            for s in range(segments):
                angle = (2.0 * math.pi * s) / segments
                offset = normal * (math.cos(angle) * radius) + binormal * (math.sin(angle) * radius)
                ring.append(self.bm.verts.new(pt + offset))
            rings.append(ring)

        new_faces: list[bmesh.types.BMFace] = []
        for r_idx in range(len(rings) - 1):
            a = rings[r_idx]
            b = rings[r_idx + 1]
            for s in range(segments):
                sn = (s + 1) % segments
                new_faces.append(self.bm.faces.new((a[s], a[sn], b[sn], b[s])))

        if cap:
            cap_start = self.bm.faces.new(list(reversed(rings[0])))
            cap_end = self.bm.faces.new(rings[-1])
            cap_start.material_index = mat_idx
            cap_end.material_index = mat_idx
            cap_start.smooth = False
            cap_end.smooth = False

        self._mark_faces(new_faces, mat_idx, smooth)

    def add_lathe_x(
        self,
        center: Sequence[float],
        profile_xr: Sequence[tuple[float, float]],
        mat: bpy.types.Material,
        segments: int = 32,
        closed: bool = True,
        smooth: bool = True,
    ) -> None:
        """Putar profil (offset_x, radius) mengelilingi sumbu X (cocok untuk ban, velg, cakram)."""
        c = self._to_local(center)
        mat_idx = self._slot(mat)
        rings: list[list[bmesh.types.BMVert]] = []
        for x_off, radius in profile_xr:
            ring: list[bmesh.types.BMVert] = []
            for s in range(segments):
                theta = (2.0 * math.pi * s) / segments
                pos = Vector((c.x + x_off, c.y + math.cos(theta) * radius, c.z + math.sin(theta) * radius))
                ring.append(self.bm.verts.new(pos))
            rings.append(ring)

        n_prof = len(rings)
        ring_count = n_prof if closed else n_prof - 1
        new_faces: list[bmesh.types.BMFace] = []
        for i in range(ring_count):
            a = rings[i]
            b = rings[(i + 1) % n_prof]
            for s in range(segments):
                sn = (s + 1) % segments
                new_faces.append(self.bm.faces.new((a[s], b[s], b[sn], a[sn])))
        self._mark_faces(new_faces, mat_idx, smooth)

    def add_arc_strip(
        self,
        center: Sequence[float],
        radius: float,
        thickness: float,
        half_width: float,
        ang_start_deg: float,
        ang_end_deg: float,
        mat: bpy.types.Material,
        steps: int = 10,
        smooth: bool = True,
    ) -> None:
        """Buat spakbor / arc melingkar di bidang Y-Z di atas roda (0° = -Y depan, 90° = +Z atas)."""
        c = self._to_local(center)
        mat_idx = self._slot(mat)
        outer_r = radius + thickness
        inner_r = radius
        sections: list[tuple[bmesh.types.BMVert, ...]] = []
        for i in range(steps + 1):
            t = i / steps
            ang = math.radians(ang_start_deg + (ang_end_deg - ang_start_deg) * t)
            ny = -math.cos(ang)
            nz = math.sin(ang)
            # Profil lengkung tipis (lebar tengah agak turun di pinggir)
            w = half_width * (1.0 - 0.14 * abs(t - 0.5) * 2.0)
            v0 = self.bm.verts.new((c.x - w, c.y + ny * inner_r, c.z + nz * inner_r))
            v1 = self.bm.verts.new((c.x - w, c.y + ny * outer_r, c.z + nz * outer_r))
            v2 = self.bm.verts.new((c.x + w, c.y + ny * outer_r, c.z + nz * outer_r))
            v3 = self.bm.verts.new((c.x + w, c.y + ny * inner_r, c.z + nz * inner_r))
            sections.append((v0, v1, v2, v3))

        new_faces: list[bmesh.types.BMFace] = []
        for i in range(steps):
            a = sections[i]
            b = sections[i + 1]
            for k in range(4):
                kn = (k + 1) % 4
                new_faces.append(self.bm.faces.new((a[k], b[k], b[kn], a[kn])))
        new_faces.append(self.bm.faces.new((sections[0][3], sections[0][2], sections[0][1], sections[0][0])))
        new_faces.append(self.bm.faces.new((sections[-1][0], sections[-1][1], sections[-1][2], sections[-1][3])))
        self._mark_faces(new_faces, mat_idx, smooth)

    def add_extruded_side_panel(
        self,
        poly_yz: Sequence[tuple[float, float]],
        x_center: float,
        thickness: float,
        mat: bpy.types.Material,
        smooth: bool = False,
    ) -> None:
        """Buat fairing/panel bodi dari siluet 2D (y, z) yang diekstrusi sepanjang X."""
        half_t = thickness * 0.5
        left_verts = [self.bm.verts.new(self._to_local((x_center - half_t, y, z))) for y, z in poly_yz]
        right_verts = [self.bm.verts.new(self._to_local((x_center + half_t, y, z))) for y, z in poly_yz]
        mat_idx = self._slot(mat)
        n = len(poly_yz)
        faces = [
            self.bm.faces.new(list(reversed(left_verts))),
            self.bm.faces.new(right_verts),
        ]
        for i in range(n):
            j = (i + 1) % n
            faces.append(self.bm.faces.new((left_verts[i], left_verts[j], right_verts[j], right_verts[i])))
        self._mark_faces(faces, mat_idx, smooth)

    def _merge(self, temp: bmesh.types.BMesh, mat: bpy.types.Material, smooth: bool) -> None:
        mat_idx = self._slot(mat)
        vmap: dict[bmesh.types.BMVert, bmesh.types.BMVert] = {}
        for v in temp.verts:
            vmap[v] = self.bm.verts.new(v.co)
        for f in temp.faces:
            nf = self.bm.faces.new([vmap[v] for v in f.verts])
            nf.material_index = mat_idx
            nf.smooth = smooth
        temp.free()

    def build(self) -> bpy.types.Object:
        bmesh.ops.recalc_face_normals(self.bm, faces=list(self.bm.faces))
        mesh = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        mesh.update()
        for mat in self.materials:
            mesh.materials.append(mat)
        obj = bpy.data.objects.new(self.name, mesh)
        obj.location = self.origin
        self.collection.objects.link(obj)
        return obj


# ==============================================================================
# PEMBANGUN 7 PART MODULAR MOTOR DRAG BEBEK / AYAM JAGO
# ==============================================================================
def build_spoked_wheel(
    name: str,
    axle: Vector,
    tire_half_w: float,
    mats: dict[str, bpy.types.Material],
    coll: bpy.types.Collection,
    add_brake_disc: bool = False,
    add_sprocket: bool = False,
) -> bpy.types.Object:
    builder = MeshPartBuilder(name, axle, coll)
    r_outer = WHEEL_RADIUS
    r_rim_outer = 0.228
    r_rim_inner = 0.205
    rim_half_w = tire_half_w * 0.78

    # Profil ban drag ramping (outer tepat di r_outer agar Z minimum = 0.0)
    tire_prof = [
        (-rim_half_w, r_rim_outer),
        (-tire_half_w, r_outer - 0.032),
        (-tire_half_w * 0.86, r_outer - 0.008),
        (-tire_half_w * 0.35, r_outer),
        (tire_half_w * 0.35, r_outer),
        (tire_half_w * 0.86, r_outer - 0.008),
        (tire_half_w, r_outer - 0.032),
        (rim_half_w, r_rim_outer),
        (rim_half_w * 0.85, r_rim_outer - 0.006),
        (-rim_half_w * 0.85, r_rim_outer - 0.006),
    ]
    builder.add_lathe_x(axle, tire_prof, mats["rubber"], segments=32, closed=True, smooth=True)

    # Velg jari-jari emas (gold alloy rim)
    rim_prof = [
        (-rim_half_w * 0.98, r_rim_outer + 0.002),
        (-rim_half_w * 0.98, r_rim_inner),
        (rim_half_w * 0.98, r_rim_inner),
        (rim_half_w * 0.98, r_rim_outer + 0.002),
        (rim_half_w * 0.72, r_rim_outer + 0.002),
        (rim_half_w * 0.72, r_rim_inner + 0.010),
        (-rim_half_w * 0.72, r_rim_inner + 0.010),
        (-rim_half_w * 0.72, r_rim_outer + 0.002),
    ]
    builder.add_lathe_x(axle, rim_prof, mats["gold"], segments=32, closed=True, smooth=True)

    # Tromol / hub tengah
    hub_half_w = 0.048
    builder.add_tube_between(
        axle + Vector((-hub_half_w, 0.0, 0.0)),
        axle + Vector((hub_half_w, 0.0, 0.0)),
        0.048,
        0.048,
        mats["silver"],
        segments=16,
    )
    # Baut as tengah
    builder.add_tube_between(
        axle + Vector((-hub_half_w - 0.025, 0.0, 0.0)),
        axle + Vector((hub_half_w + 0.025, 0.0, 0.0)),
        0.013,
        0.013,
        mats["chrome"],
        segments=10,
    )

    # 16 jari-jari silang kiri & kanan
    spoke_count = 16
    for i in range(spoke_count):
        side = -1.0 if i % 2 == 0 else 1.0
        a_hub = (2.0 * math.pi * i) / spoke_count
        a_rim = a_hub + side * 0.22
        p_hub = axle + Vector((side * 0.036, math.cos(a_hub) * 0.042, math.sin(a_hub) * 0.042))
        p_rim = axle + Vector((side * 0.006, math.cos(a_rim) * (r_rim_inner + 0.004), math.sin(a_rim) * (r_rim_inner + 0.004)))
        builder.add_tube_between(p_hub, p_rim, 0.0032, 0.0032, mats["chrome"], segments=6, cap=False)

    # Piringan cakram kanan (-X)
    if add_brake_disc:
        disc_x = -0.056
        disc_prof = [
            (disc_x - 0.003, 0.052),
            (disc_x - 0.003, 0.118),
            (disc_x + 0.003, 0.118),
            (disc_x + 0.003, 0.052),
        ]
        builder.add_lathe_x(axle, disc_prof, mats["chrome"], segments=24, closed=True, smooth=False)

    # Gear belakang emas kiri (+X)
    if add_sprocket:
        sp_x = 0.058
        sp_prof = [
            (sp_x - 0.004, 0.042),
            (sp_x - 0.004, 0.095),
            (sp_x + 0.004, 0.095),
            (sp_x + 0.004, 0.042),
        ]
        builder.add_lathe_x(axle, sp_prof, mats["gold"], segments=20, closed=True, smooth=False)

    return builder.build()


def build_frame_body(mats: dict[str, bpy.types.Material], coll: bpy.types.Collection) -> bpy.types.Object:
    b = MeshPartBuilder("Frame_Body", Vector((0.0, 0.0, 0.0)), coll)

    # Steering neck (poros kemudi)
    neck_top = STEERING_PIVOT + Vector((0.0, 0.02, 0.04))
    neck_bot = STEERING_PIVOT + Vector((0.0, -0.06, -0.14))
    b.add_tube_between(neck_top, neck_bot, 0.026, 0.026, mats["black_matte"], segments=12)

    # Rangka utama twin-tube ayam jago (matte black)
    for side in (-1.0, 1.0):
        sx = side * 0.048
        b.add_polyline_tube(
            [
                (sx * 0.5, -0.39, 0.77),
                (sx * 1.1, -0.18, 0.65),
                (sx * 1.4, 0.14, 0.56),
                (sx * 1.5, 0.16, 0.34),
            ],
            [0.017, 0.017, 0.016, 0.018],
            mats["black_matte"],
            segments=10,
        )
        # Palang bawah ke dudukan mesin
        b.add_polyline_tube(
            [
                (sx * 0.6, -0.44, 0.66),
                (sx * 1.25, -0.26, 0.44),
                (sx * 1.4, -0.08, 0.25),
                (sx * 1.5, 0.16, 0.31),
            ],
            [0.016, 0.016, 0.015, 0.017],
            mats["black_matte"],
            segments=10,
        )
        # Subframe jok menanjak khas drag
        b.add_polyline_tube(
            [
                (sx * 1.35, 0.12, 0.56),
                (sx * 1.35, 0.44, 0.70),
                (sx * 0.95, 0.79, 0.80),
            ],
            [0.014, 0.013, 0.012],
            mats["black_matte"],
            segments=8,
        )
        # Penyangga subframe diagonal
        b.add_tube_between(
            (sx * 1.45, 0.16, 0.34),
            (sx * 1.32, 0.48, 0.70),
            0.011,
            0.011,
            mats["black_matte"],
            segments=8,
        )

    # Shroud / sayap rangka depan biru metalik (melindungi radiator)
    shroud_yz = [(-0.41, 0.74), (-0.19, 0.69), (-0.09, 0.63), (-0.28, 0.60), (-0.36, 0.52), (-0.43, 0.64)]
    for side in (-1.0, 1.0):
        b.add_extruded_side_panel(shroud_yz, side * 0.082, 0.022, mats["blue"], smooth=False)

    # Cover atas tangki ramping
    b.add_box((0.0, -0.19, 0.695), (0.115, 0.36, 0.065), mats["blue"], rot_euler=(-0.18, 0.0, 0.0), bevel=0.012, smooth=True)

    # Fairing samping buntut meruncing ke belakang
    tail_yz = [(0.14, 0.59), (0.50, 0.71), (0.85, 0.84), (0.88, 0.81), (0.62, 0.67), (0.20, 0.56)]
    for side in (-1.0, 1.0):
        b.add_extruded_side_panel(tail_yz, side * 0.080, 0.022, mats["blue"], smooth=False)
    # Penutup ekor atas
    b.add_box((0.0, 0.71, 0.79), (0.135, 0.30, 0.045), mats["blue"], rot_euler=(0.24, 0.0, 0.0), bevel=0.010, smooth=True)

    # Jok drag tipis & datar
    b.add_box((0.0, 0.31, 0.735), (0.142, 0.58, 0.062), mats["seat"], rot_euler=(0.14, 0.0, 0.0), bevel=0.018, smooth=True)
    # Bantalan belakang kecil di jok
    b.add_box((0.0, 0.57, 0.78), (0.132, 0.14, 0.045), mats["seat"], rot_euler=(0.28, 0.0, 0.0), bevel=0.012, smooth=True)

    # Lampu rem LED belakang
    b.add_box(TAILLIGHT_POS_WORLD, (0.092, 0.022, 0.024), mats["taillight"], rot_euler=(0.24, 0.0, 0.0), bevel=0.004)

    # Footpeg racing aluminium kiri & kanan
    for side in (-1.0, 1.0):
        b.add_box((side * 0.125, 0.28, 0.33), (0.020, 0.12, 0.045), mats["silver"], bevel=0.004)
        b.add_tube_between((side * 0.125, 0.31, 0.315), (side * 0.215, 0.31, 0.315), 0.010, 0.009, mats["silver"], segments=8)

    return b.build()


def build_front_fork_handlebar(mats: dict[str, bpy.types.Material], coll: bpy.types.Collection) -> bpy.types.Object:
    b = MeshPartBuilder("FrontFork_Handlebar", STEERING_PIVOT, coll)

    fork_x = 0.088
    # Tabung shock depan kiri & kanan (atas chrome, bawah hitam matte)
    for side in (-1.0, 1.0):
        fx = side * fork_x
        top = Vector((fx, -0.42, 0.79))
        mid = top.lerp(Vector((fx, FRONT_AXLE.y, FRONT_AXLE.z)), 0.48)
        bot = Vector((fx, FRONT_AXLE.y, FRONT_AXLE.z))
        b.add_tube_between(top, mid, 0.018, 0.018, mats["chrome"], segments=12)
        b.add_tube_between(mid, bot, 0.024, 0.021, mats["black_matte"], segments=12)
        # Bracket as roda
        b.add_box((fx, FRONT_AXLE.y, FRONT_AXLE.z), (0.032, 0.056, 0.056), mats["black_matte"], bevel=0.006)

    # Segitiga atas & bawah (triple clamp)
    b.add_box((0.0, -0.415, 0.785), (0.21, 0.075, 0.024), mats["silver"], rot_euler=(-0.48, 0.0, 0.0), bevel=0.005)
    b.add_box((0.0, -0.475, 0.655), (0.21, 0.068, 0.028), mats["black_matte"], rot_euler=(-0.48, 0.0, 0.0), bevel=0.005)

    # Spakbor depan ramping biru metalik
    b.add_arc_strip(FRONT_AXLE, WHEEL_RADIUS + 0.022, 0.018, 0.056, 52.0, 128.0, mats["blue"], steps=10, smooth=True)

    # Batok / plat nomor drag depan biru metalik + lensa lampu tipis
    b.add_box((0.0, -0.485, 0.735), (0.145, 0.024, 0.165), mats["blue"], rot_euler=(-0.46, 0.0, 0.0), bevel=0.008, smooth=True)
    b.add_box(HEADLIGHT_POS_WORLD, (0.088, 0.014, 0.042), mats["headlight"], rot_euler=(-0.46, 0.0, 0.0), bevel=0.003)

    # Stang jepit rendah (clip-on handlebars) + handgrip + tuas rem
    for side in (-1.0, 1.0):
        clamp = Vector((side * 0.095, -0.41, 0.795))
        bar_end = Vector((side * 0.305, -0.34, 0.805))
        grip_start = clamp.lerp(bar_end, 0.45)
        b.add_tube_between(clamp, bar_end, 0.012, 0.011, mats["silver"], segments=10)
        b.add_tube_between(grip_start, bar_end, 0.016, 0.015, mats["rubber"], segments=10)
        # Tuas rem / kopling
        lever_p1 = grip_start + Vector((side * 0.015, -0.042, 0.002))
        lever_p2 = bar_end + Vector((side * -0.025, -0.046, -0.004))
        b.add_tube_between(lever_p1, lever_p2, 0.005, 0.004, mats["chrome"], segments=6)

    # Master rem depan di kanan (-X)
    b.add_box((-0.145, -0.405, 0.822), (0.030, 0.026, 0.030), mats["dark_metal"], bevel=0.004)
    # Indikator RPM mini di tengah stang
    b.add_box((0.0, -0.435, 0.822), (0.092, 0.040, 0.022), mats["dark_metal"], rot_euler=(-0.6, 0.0, 0.0), bevel=0.004)

    return b.build()


def build_swingarm_rear(mats: dict[str, bpy.types.Material], coll: bpy.types.Collection) -> bpy.types.Object:
    b = MeshPartBuilder("Swingarm_Rear", SWINGARM_PIVOT, coll)

    # Lengan ayun kotak aluminium hitam kanan & kiri
    for side in (-1.0, 1.0):
        sx = side * 0.095
        b.add_box(
            (sx, (SWINGARM_PIVOT.y + REAR_AXLE.y) * 0.5, (SWINGARM_PIVOT.z + REAR_AXLE.z) * 0.5),
            (0.028, 0.56, 0.048),
            mats["black_matte"],
            rot_euler=(0.086, 0.0, 0.0),
            bevel=0.005,
        )
        # Bracket as belakang
        b.add_box((sx, REAR_AXLE.y, REAR_AXLE.z), (0.034, 0.068, 0.062), mats["silver"], bevel=0.004)

        # Dual shock belakang tabung emas (piggyback)
        shock_bot = Vector((side * 0.112, 0.555, 0.345))
        shock_top = Vector((side * 0.106, 0.445, 0.695))
        b.add_tube_between(shock_bot, shock_top, 0.011, 0.011, mats["chrome"], segments=8)
        spring_a = shock_bot.lerp(shock_top, 0.16)
        spring_b = shock_bot.lerp(shock_top, 0.82)
        b.add_tube_between(spring_a, spring_b, 0.024, 0.024, mats["gold"], segments=12)
        # Tabung reservoir emas di bagian atas shock
        res_center = shock_top + Vector((side * 0.018, 0.048, -0.055))
        b.add_tube_between(
            res_center + Vector((0.0, -0.01, -0.045)),
            res_center + Vector((0.0, 0.01, 0.045)),
            0.017,
            0.017,
            mats["gold"],
            segments=10,
        )

    # Palang penghubung depan swingarm
    b.add_box((0.0, 0.24, 0.335), (0.19, 0.065, 0.042), mats["black_matte"], bevel=0.005)

    # Rantai emas tipis sisi kiri (+X)
    b.add_box((0.060, 0.42, 0.370), (0.012, 0.54, 0.014), mats["gold"], rot_euler=(0.06, 0.0, 0.0))
    b.add_box((0.060, 0.42, 0.235), (0.012, 0.54, 0.014), mats["gold"], rot_euler=(-0.10, 0.0, 0.0))

    return b.build()


def build_engine_block(mats: dict[str, bpy.types.Material], coll: bpy.types.Collection) -> bpy.types.Object:
    b = MeshPartBuilder("Engine_Block", ENGINE_ORIGIN, coll)

    # Crankcase bawah
    b.add_box((0.0, -0.02, 0.315), (0.175, 0.27, 0.165), mats["silver"], bevel=0.018, smooth=True)
    # Bak kopling kanan (-X)
    b.add_tube_between((-0.08, -0.04, 0.305), (-0.118, -0.04, 0.305), 0.082, 0.075, mats["silver"], segments=18)
    # Bak magnet kiri (+X)
    b.add_tube_between((0.08, -0.05, 0.305), (0.112, -0.05, 0.305), 0.074, 0.068, mats["silver"], segments=16)

    # Blok silinder miring ke depan (-Y) + sirip pendingin
    b.add_box((0.0, -0.145, 0.455), (0.125, 0.125, 0.175), mats["silver"], rot_euler=(0.32, 0.0, 0.0), bevel=0.010, smooth=True)
    for fin_i in range(4):
        z_fin = 0.415 + fin_i * 0.025
        y_fin = -0.132 - fin_i * 0.009
        b.add_box((0.0, y_fin, z_fin), (0.148, 0.142, 0.008), mats["silver"], rot_euler=(0.32, 0.0, 0.0))
    # Kepala silinder (head cover)
    b.add_box((0.0, -0.178, 0.556), (0.138, 0.130, 0.055), mats["dark_metal"], rot_euler=(0.32, 0.0, 0.0), bevel=0.010, smooth=True)

    # Radiator di depan blok silinder
    b.add_box((0.0, -0.315, 0.455), (0.195, 0.036, 0.145), mats["dark_metal"], rot_euler=(0.24, 0.0, 0.0), bevel=0.004)
    for side in (-1.0, 1.0):
        b.add_box((side * 0.098, -0.315, 0.455), (0.024, 0.044, 0.152), mats["silver"], rot_euler=(0.24, 0.0, 0.0), bevel=0.005)

    # Karburator / intake di belakang silinder
    b.add_tube_between((0.0, -0.05, 0.505), (0.0, 0.06, 0.515), 0.024, 0.028, mats["chrome"], segments=12)

    return b.build()


def build_exhaust_pipe(mats: dict[str, bpy.types.Material], coll: bpy.types.Collection) -> bpy.types.Object:
    b = MeshPartBuilder("Exhaust_Pipe", EXHAUST_ORIGIN, coll)

    # Leher knalpot racing stainless di sisi kanan (-X), diberi jarak bersih dari shock belakang
    header_pts = [
        EXHAUST_ORIGIN,
        (-0.072, -0.225, 0.305),
        (-0.105, -0.195, 0.185),
        (-0.145, -0.020, 0.172),
        (-0.172, 0.180, 0.215),
        (-0.186, 0.355, 0.270),
    ]
    header_radii = [0.018, 0.019, 0.020, 0.022, 0.025, 0.028]
    b.add_polyline_tube(header_pts, header_radii, mats["stainless"], segments=14, cap=True, smooth=True)

    # Tabung silencer racing stainless
    silencer_pts = [
        (-0.186, 0.350, 0.270),
        (-0.200, 0.665, 0.382),
    ]
    b.add_polyline_tube(silencer_pts, [0.036, 0.043], mats["stainless"], segments=16, cap=True, smooth=True)

    # Moncong ujung heat-tinted titanium blue
    tip_pts = [
        (-0.200, 0.660, 0.380),
        EXHAUST_TIP_WORLD,
    ]
    b.add_polyline_tube(tip_pts, [0.038, 0.022], mats["titanium_blue"], segments=16, cap=True, smooth=True)

    # Klem silencer
    b.add_tube_between((-0.195, 0.545, 0.339), (-0.197, 0.575, 0.350), 0.044, 0.044, mats["black_matte"], segments=16)

    return b.build()


# ==============================================================================
# STUDIO PREVIEW, VALIDASI & EXPORT
# ==============================================================================
def setup_studio_and_render(preview_path: Path, target_center: Vector) -> None:
    scene = bpy.context.scene
    studio_coll = get_or_create_collection("Studio_Preview")

    # Lantai studio tepat di bawah ban (tanpa z-fighting)
    floor_bm = bmesh.new()
    bmesh.ops.create_grid(floor_bm, x_segments=1, y_segments=1, size=6.0)
    bmesh.ops.transform(floor_bm, matrix=Matrix.Translation((0.0, 0.0, -0.001)), verts=floor_bm.verts)
    floor_mesh = bpy.data.meshes.new("Studio_Floor")
    floor_bm.to_mesh(floor_mesh)
    floor_bm.free()
    floor_obj = bpy.data.objects.new("Studio_Floor", floor_mesh)
    floor_obj.data.materials.append(make_material("Mat_Studio_Floor", (0.09, 0.095, 0.105, 1.0), roughness=0.72))
    studio_coll.objects.link(floor_obj)

    # Background gelap bersih
    world = bpy.data.worlds.new("Studio_World")
    scene.world = world
    if world.node_tree is None:
        world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg is not None:
        bg.inputs["Color"].default_value = (0.055, 0.058, 0.068, 1.0)
        bg.inputs["Strength"].default_value = 0.85

    # Lighting 3-titik
    def add_area_light(name: str, loc: tuple[float, float, float], energy: float, size: float, color=(1.0, 1.0, 1.0)) -> None:
        ldata = bpy.data.lights.new(name=name, type="AREA")
        ldata.energy = energy
        ldata.size = size
        ldata.color = color
        lobj = bpy.data.objects.new(name, ldata)
        lobj.location = loc
        direction = target_center - lobj.location
        lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        studio_coll.objects.link(lobj)

    add_area_light("Key_Light", (-2.6, -2.2, 2.8), 260.0, 2.2, (1.0, 0.98, 0.95))
    add_area_light("Fill_Light", (2.8, -1.6, 1.8), 110.0, 2.6, (0.86, 0.92, 1.0))
    add_area_light("Rim_Light", (1.2, 2.8, 2.2), 180.0, 2.0, (0.95, 0.98, 1.0))

    # Kamera 3/4 samping kanan (-X) agar knalpot, mesin, radiator & kedua ban jelas terlihat
    cam_data = bpy.data.cameras.new("Preview_Camera")
    cam_data.lens = 48.0
    cam_obj = bpy.data.objects.new("Preview_Camera", cam_data)
    cam_obj.location = (-2.35, -1.78, 1.02)
    cam_dir = target_center - cam_obj.location
    cam_obj.rotation_euler = cam_dir.to_track_quat("-Z", "Y").to_euler()
    studio_coll.objects.link(cam_obj)
    scene.camera = cam_obj

    # Pilih render engine yang tersedia di versi Blender ini (3.x / 4.x / 5.x)
    available_engines = {item.identifier for item in scene.render.bl_rna.properties["engine"].enum_items}
    for candidate in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT", "CYCLES"):
        if candidate in available_engines:
            scene.render.engine = candidate
            break
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(preview_path)
    try:
        bpy.ops.render.render(write_still=True)
    except RuntimeError as exc:
        print(f"[WARN] Render preview dilewati: {exc}")


def blender_to_roblox_stud(pt: Vector) -> dict[str, float]:
    """Konversi posisi Blender (X kanan=-X, Y belakang=+Y, Z atas=+Z) ke stud Roblox."""
    return {
        "x": round(-pt.x / STUD_TO_METER, 3),
        "y": round(pt.z / STUD_TO_METER, 3),
        "z": round(pt.y / STUD_TO_METER, 3),
    }


def compute_stats(objs: Sequence[bpy.types.Object]) -> dict:
    bpy.context.view_layer.update()
    per_part: dict[str, int] = {}
    xs, ys, zs = [], [], []
    for obj in objs:
        mesh = obj.data
        mesh.calc_loop_triangles()
        per_part[obj.name] = len(mesh.loop_triangles)
        for corner in obj.bound_box:
            wc = obj.matrix_world @ Vector(corner)
            xs.append(wc.x)
            ys.append(wc.y)
            zs.append(wc.z)
    dims_m = {
        "width_x": round(max(xs) - min(xs), 3),
        "length_y": round(max(ys) - min(ys), 3),
        "height_z": round(max(zs) - min(zs), 3),
        "min_z": round(min(zs), 4),
    }
    dims_stud = {
        "width": round(dims_m["width_x"] / STUD_TO_METER, 2),
        "length": round(dims_m["length_y"] / STUD_TO_METER, 2),
        "height": round(dims_m["height_z"] / STUD_TO_METER, 2),
    }
    return {
        "triangles_per_part": per_part,
        "total_triangles": sum(per_part.values()),
        "max_part_triangles": max(per_part.values()) if per_part else 0,
        "dimensions_meters": dims_m,
        "dimensions_studs": dims_stud,
    }


def export_assets(objs: Sequence[bpy.types.Object], paths: dict[str, Path], stats: dict) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objs:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]

    fbx_path = paths["exports"] / f"{ASSET_NAME}.fbx"
    bpy.ops.export_scene.fbx(
        filepath=str(fbx_path),
        use_selection=True,
        object_types={"MESH"},
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_ALL",
        axis_forward="-Z",
        axis_up="Y",
        bake_space_transform=False,
        mesh_smooth_type="FACE",
        use_mesh_modifiers=True,
    )

    glb_path = paths["exports"] / f"{ASSET_NAME}.glb"
    if hasattr(bpy.ops.export_scene, "gltf"):
        try:
            bpy.ops.export_scene.gltf(
                filepath=str(glb_path),
                use_selection=True,
                export_format="GLB",
                export_yup=True,
            )
        except RuntimeError as exc:
            print(f"[WARN] Export GLB dilewati: {exc}")

    attachments_blender = {
        "SeatPoint": SEAT_POINT_WORLD,
        "SteeringPivot": STEERING_PIVOT,
        "SwingarmPivot": SWINGARM_PIVOT,
        "FrontAxle": FRONT_AXLE,
        "RearAxle": REAR_AXLE,
        "ExhaustOrigin": EXHAUST_ORIGIN,
        "ExhaustTip": EXHAUST_TIP_WORLD,
        "HeadlightPos": HEADLIGHT_POS_WORLD,
        "TaillightPos": TAILLIGHT_POS_WORLD,
        "GripLeft": GRIP_LEFT_WORLD,
        "GripRight": GRIP_RIGHT_WORLD,
    }
    meta = {
        "asset_name": ASSET_NAME,
        "display_name": "Motor Drag Bebek / Ayam Jago",
        "files": {
            "blend": f"blend/{ASSET_NAME}.blend",
            "fbx": f"exports/{ASSET_NAME}.fbx",
            "glb": f"exports/{ASSET_NAME}.glb",
            "preview": f"previews/{ASSET_NAME}.png",
        },
        "stats": stats,
        "attachments_blender_m": {
            k: {"x": round(v.x, 4), "y": round(v.y, 4), "z": round(v.z, 4)}
            for k, v in attachments_blender.items()
        },
        "attachments_roblox_stud": {
            k: blender_to_roblox_stud(v) for k, v in attachments_blender.items()
        },
    }
    meta_path = paths["exports"] / f"{ASSET_NAME}_meta.json"
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")


def reset_scene() -> None:
    if bpy.app.background:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        return
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for datablock_group in (
        bpy.data.meshes,
        bpy.data.materials,
        bpy.data.lights,
        bpy.data.cameras,
        bpy.data.worlds,
    ):
        for item in list(datablock_group):
            if item.users == 0:
                datablock_group.remove(item)
    for coll in list(bpy.data.collections):
        bpy.data.collections.remove(coll)


def main() -> None:
    reset_scene()
    paths = ensure_dirs(resolve_assets_dir())
    mats = build_palette()
    bike_coll = get_or_create_collection("Bike_Export")

    parts = [
        build_frame_body(mats, bike_coll),
        build_front_fork_handlebar(mats, bike_coll),
        build_spoked_wheel("Wheel_Front", FRONT_AXLE, FRONT_TIRE_HALF_W, mats, bike_coll, add_brake_disc=True),
        build_spoked_wheel("Wheel_Rear", REAR_AXLE, REAR_TIRE_HALF_W, mats, bike_coll, add_sprocket=True),
        build_swingarm_rear(mats, bike_coll),
        build_engine_block(mats, bike_coll),
        build_exhaust_pipe(mats, bike_coll),
    ]

    stats = compute_stats(parts)
    if stats["max_part_triangles"] > 10000:
        raise RuntimeError(f"Ada MeshPart melebihi batas 10.000 triangles Roblox: {stats['triangles_per_part']}")

    export_assets(parts, paths, stats)
    setup_studio_and_render(paths["previews"] / f"{ASSET_NAME}.png", Vector((0.0, 0.02, 0.48)))

    blend_path = paths["blend"] / f"{ASSET_NAME}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))

    print("\n=== MOTOR DRAG BEBEK SELESAI ===")
    print(f"Total triangles : {stats['total_triangles']} (max per part: {stats['max_part_triangles']})")
    print(f"Per part        : {stats['triangles_per_part']}")
    print(f"Dimensi (meter) : {stats['dimensions_meters']}")
    print(f"Dimensi (stud)  : {stats['dimensions_studs']}")
    print(f"FBX             : {paths['exports'] / f'{ASSET_NAME}.fbx'}")
    print(f"Preview PNG     : {paths['previews'] / f'{ASSET_NAME}.png'}")


if __name__ == "__main__":
    main()
