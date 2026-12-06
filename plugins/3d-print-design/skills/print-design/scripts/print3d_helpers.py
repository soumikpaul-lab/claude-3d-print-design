"""print3d_helpers.py - helpers for designing print-ready 3D models with code.

Part of the 3d-print-design Claude plugin (MIT License).
https://github.com/soumikpaul-lab/claude-3d-print-design

Build side (bpy, Blender >= 4.2 or `pip install bpy`):
    reset_scene_mm, revolve_profile, shell_solidify, boolean, clean,
    apply_all, add_label, export_stl, render_views
Check side (trimesh/PIL, no Blender needed):
    check_mesh, shell_thickness, section_png, export_3mf, contact_sheet,
    label_closeup, label_from_below
"""
import math
import os

# ----------------------------------------------------------------- build (bpy)

def reset_scene_mm():
    """Empty scene, units = millimetres (1 Blender unit = 1 mm)."""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.unit_settings.system = 'METRIC'
    s.unit_settings.scale_length = 0.001
    s.unit_settings.length_unit = 'MILLIMETERS'
    return s


def _activate(obj):
    import bpy
    for o in bpy.context.scene.objects:
        if o is not None:
            o.select_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def apply_all(obj):
    """Apply every modifier and all transforms."""
    import bpy
    _activate(obj)
    for m in list(obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return obj


def revolve_profile(points, name="body", segments=128):
    """Revolve an (r, z) wall profile around the Z axis into a solid.

    points: list of (radius_mm, z_mm) going round the cross-section of the
    wall, as an OPEN polyline that starts and ends on the axis (r == 0),
    e.g. (0,0) -> outer bottom -> outer top -> inner top -> inner floor ->
    (0, floor). For a ring with no axis points, the loop is closed for you.
    Best tool for pots, vases, saucers, lamp shades.
    """
    import bmesh
    import bpy
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    vs = [bm.verts.new((r, 0.0, z)) for r, z in points]
    es = [bm.edges.new((vs[i], vs[i + 1])) for i in range(len(vs) - 1)]
    if points[0][0] > 1e-6 or points[-1][0] > 1e-6:
        es.append(bm.edges.new((vs[-1], vs[0])))  # ring: close the loop
    bmesh.ops.spin(bm, geom=vs + es, cent=(0, 0, 0), axis=(0, 0, 1),
                   angle=2 * math.pi, steps=segments, use_merge=True,
                   use_duplicate=False)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    return obj


def shell_solidify(obj, thickness, offset=-1.0):
    """Give an open surface a wall (Solidify), applied."""
    import bpy
    m = obj.modifiers.new("solidify", 'SOLIDIFY')
    m.thickness = thickness
    m.offset = offset
    m.use_even_offset = True
    return apply_all(obj)


def boolean(target, cutter, op='DIFFERENCE', keep_cutter=False):
    """Exact boolean, applied. op: DIFFERENCE | UNION | INTERSECT."""
    import bpy
    m = target.modifiers.new("bool", 'BOOLEAN')
    m.operation = op
    m.solver = 'EXACT'
    m.object = cutter
    apply_all(target)
    if not keep_cutter:
        bpy.data.objects.remove(cutter, do_unlink=True)
    return clean(target)


def clean(obj, dist=0.001):
    """Merge near-duplicate verts (exact booleans leave micro-slivers that
    break watertightness once STL rounds to float32), drop degenerate faces,
    triangulate, fix normals."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=dist)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=dist)
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method='BEAUTY',
                          ngon_method='BEAUTY')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return obj


def add_label(obj, font_path, text, size=5.0,
              depth=0.4, mode="engrave", face="bottom", offset=(0.0, 0.0)):
    """Engrave (recess) or emboss (raise) a text label (maker's mark) on obj.

    text: the label text the user chose, e.g. their shop or maker name.

    face: 'bottom' (z-min plane; reads correctly when looking at the
          underside) or 'back' (+Y face; reads correctly from behind).
    offset: (x, y) on the bottom face, or (x, z) on the back face, in mm.
    size: cap height-ish in mm; >= 4 mm for 0.4 mm nozzle legibility.
    depth: >= 0.3 mm.
    """
    import bpy
    if not os.path.isfile(font_path):
        raise FileNotFoundError(f"Font not found: {font_path} - do not fall back")
    font = bpy.data.fonts.load(font_path)
    cu = bpy.data.curves.new("label", 'FONT')
    cu.body = text
    cu.font = font
    cu.size = size
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    # text is 0.2 mm thicker than depth so the boolean overshoots cleanly
    cu.extrude = (depth + 0.2) / 2
    txt = bpy.data.objects.new("label", cu)
    bpy.context.collection.objects.link(txt)
    _activate(txt)
    bpy.ops.object.convert(target='MESH')
    txt = bpy.context.view_layer.objects.active

    xs = [v.co for v in obj.data.vertices]
    zmin = min(v.z for v in xs)
    ymax = max(v.y for v in xs)
    t = depth + 0.2  # total text thickness after extrude
    if face == "bottom":
        txt.rotation_euler = (0, math.pi, 0)  # mirrored, reads right when flipped
        if mode == "engrave":
            z = zmin + depth - t / 2
        else:
            z = zmin - depth + t / 2
        txt.location = (offset[0], offset[1], z)
    elif face == "back":
        txt.rotation_euler = (math.pi / 2, 0, math.pi)
        if mode == "engrave":
            y = ymax - depth + t / 2
        else:
            y = ymax + depth - t / 2
        txt.location = (offset[0], y, offset[1])
    else:
        raise ValueError("face must be 'bottom' or 'back'")
    apply_all(txt)
    boolean(obj, txt, 'DIFFERENCE' if mode == "engrave" else 'UNION')
    return obj


def export_stl(objs, path):
    """Binary STL of the given objects (transforms already applied)."""
    import bpy
    names = {o.name for o in objs}
    for o in bpy.context.scene.objects:
        if o is not None:
            o.select_set(o.name in names)
    bpy.context.view_layer.objects.active = objs[0]
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True,
                          ascii_format=False, apply_modifiers=True,
                          global_scale=1.0)
    return path


def render_views(out_dir, prefix="view", res=900):
    """Render front / back / side / top / iso / bottom PNGs with Workbench.

    Returns list of PNG paths. LOOK AT EVERY ONE before going further.
    """
    import bpy
    from mathutils import Vector
    s = bpy.context.scene
    meshes = [o for o in s.objects if o.type == 'MESH']
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    centre = (lo + hi) / 2
    span = max((hi - lo).length, 1.0)

    s.render.engine = 'BLENDER_WORKBENCH'
    s.display.shading.light = 'STUDIO'
    s.display.shading.color_type = 'SINGLE'
    s.display.shading.single_color = (0.55, 0.75, 0.55)
    s.display.shading.show_cavity = True
    s.display.shading.show_object_outline = True
    s.render.resolution_x = s.render.resolution_y = res
    s.render.film_transparent = False
    if s.world is None:
        s.world = bpy.data.worlds.new("w")

    cam_data = bpy.data.cameras.new("cam")
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = span * 1.15
    cam_data.clip_end = span * 20
    cam = bpy.data.objects.new("cam", cam_data)
    s.collection.objects.link(cam)
    s.camera = cam

    d = span * 3
    views = {
        "front": Vector((0, -d, 0)),
        "back": Vector((0, d, 0)),
        "side": Vector((d, 0, 0)),
        "top": Vector((0, -0.001 * d, d)),
        "bottom": Vector((0, -0.001 * d, -d)),
        "iso": Vector((d, -d, d * 0.8)).normalized() * d,
    }
    os.makedirs(out_dir, exist_ok=True)
    paths = []
    for name, off in views.items():
        cam.location = centre + off
        direction = centre - cam.location
        cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        p = os.path.join(out_dir, f"{prefix}_{name}.png")
        s.render.filepath = p
        bpy.ops.render.render(write_still=True)
        paths.append(p)
    bpy.data.objects.remove(cam, do_unlink=True)
    return paths

# --------------------------------------------------------------- check (trimesh)

def check_mesh(stl_path, build=(256, 256, 256), min_wall=1.2,
               overhang_deg=45.0, wall_samples=3000):
    """Printability report for one STL. Returns dict; prints a summary.

    PASS requires: watertight, consistent winding, positive volume, fits the
    build volume, and wall-thickness 5th percentile >= min_wall.
    Overhang area is reported (not failed) - review it against orientation.
    """
    import numpy as np
    import trimesh
    m = trimesh.load_mesh(stl_path)
    rep = {"file": os.path.basename(stl_path)}
    rep["watertight"] = bool(m.is_watertight)
    rep["winding_consistent"] = bool(m.is_winding_consistent)
    rep["volume_cm3"] = round(float(m.volume) / 1000, 2)
    ext = m.extents
    rep["size_mm"] = [round(float(v), 2) for v in ext]
    rep["fits_build"] = bool(all(e <= b - 4 for e, b in zip(ext, build)))
    rep["bodies"] = len(m.split(only_watertight=False))

    # overhangs: downward faces steeper than limit, excluding the bed plane
    zmin = m.bounds[0][2]
    n = m.face_normals
    cz = m.triangles_center[:, 2]
    limit = -math.cos(math.radians(overhang_deg))
    down = (n[:, 2] < limit) & (cz > zmin + 0.3)
    rep["overhang_area_mm2"] = round(float(m.area_faces[down].sum()), 1)
    rep["bed_contact_area_mm2"] = round(
        float(m.area_faces[(n[:, 2] < -0.99) & (cz <= zmin + 0.05)].sum()), 1)

    # wall thickness: ray from just inside each sampled surface point inward
    pts, fid = trimesh.sample.sample_surface(m, wall_samples, seed=1)
    dirs = -m.face_normals[fid]
    origins = pts + dirs * 0.01
    locs, idx_ray, _ = m.ray.intersects_location(origins, dirs, multiple_hits=False)
    if len(idx_ray):
        t = np.linalg.norm(locs - origins[idx_ray], axis=1)
        rep["wall_p05_mm"] = round(float(np.percentile(t, 5)), 2)
        rep["wall_min_mm"] = round(float(t.min()), 2)
    else:
        rep["wall_p05_mm"] = rep["wall_min_mm"] = None
    rep["thin_walls"] = rep["wall_p05_mm"] is not None and rep["wall_p05_mm"] < min_wall

    rep["PASS"] = (rep["watertight"] and rep["winding_consistent"]
                   and m.volume > 0 and rep["fits_build"] and not rep["thin_walls"])
    for k, v in rep.items():
        print(f"  {k:22s} {v}")
    return rep


def section_png(stl_path, out_png, plane="xz"):
    """Cross-section through the centre - shows wall thickness & floor."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import trimesh
    m = trimesh.load_mesh(stl_path)
    c = m.bounds.mean(axis=0)
    normal = {"xz": [0, 1, 0], "yz": [1, 0, 0], "xy": [0, 0, 1]}[plane]
    sec = m.section(plane_origin=c, plane_normal=normal)
    fig, ax = plt.subplots(figsize=(6, 6))
    if sec is not None:
        for e in sec.discrete:
            a = {"xz": (0, 2), "yz": (1, 2), "xy": (0, 1)}[plane]
            ax.fill(e[:, a[0]], e[:, a[1]], color="#7fb27f", edgecolor="k", lw=0.8)
    ax.set_aspect("equal")
    ax.grid(True, lw=0.3)
    ax.set_title(f"{os.path.basename(stl_path)} - {plane} section (mm)")
    fig.savefig(out_png, dpi=120, bbox_inches="tight")
    plt.close(fig)
    return out_png


def export_3mf(parts, out_path):
    """Multi-body 3MF, one object per colour/part, so Bambu Studio can
    assign filaments. parts: {"name": "path/to/part.stl", ...}"""
    import trimesh
    scene = trimesh.Scene()
    for name, p in parts.items():
        scene.add_geometry(trimesh.load_mesh(p), node_name=name, geom_name=name)
    scene.export(out_path)
    return out_path


def contact_sheet(pngs, out_png, tile=420):
    """Tile render/section PNGs side by side for one-glance review."""
    from PIL import Image
    ims = [Image.open(p).convert("RGB").resize((tile, tile)) for p in pngs]
    sheet = Image.new("RGB", (tile * len(ims), tile), "white")
    for i, im in enumerate(ims):
        sheet.paste(im, (i * tile, 0))
    sheet.save(out_png)
    return out_png


def label_closeup(png, out_png, box):
    """Crop+enlarge a render region (x0,y0,x1,y1 px) to check label legibility."""
    from PIL import Image
    im = Image.open(png).crop(box)
    im.resize((im.width * 2, im.height * 2)).save(out_png)
    return out_png


def shell_thickness(stl_path, select, samples=20000):
    """Wall thickness measured only from surface points chosen by
    select(points, normals) -> bool mask, with rays cast inward through the
    solid. Use it when surface relief (ribs, fins, text) makes check_mesh's
    wall numbers measure the relief instead of the shell. Example for a pot,
    measuring from the inner faces that look toward the Z axis:
        select = lambda p, n: (p[:, 2] > floor + 0.1) & (
            (n[:, 0] * p[:, 0] + n[:, 1] * p[:, 1]) < 0)
    Returns dict(min, p05, median) in mm."""
    import numpy as np
    import trimesh
    m = trimesh.load_mesh(stl_path)
    pts, fid = trimesh.sample.sample_surface(m, samples, seed=2)
    n = m.face_normals[fid]
    keep = select(pts, n)
    o, d = pts[keep] - n[keep] * 0.01, -n[keep]
    locs, ir, _ = m.ray.intersects_location(o, d, multiple_hits=False)
    t = np.linalg.norm(locs - o[ir], axis=1)
    out = dict(min=round(float(t.min()), 2),
               p05=round(float(np.percentile(t, 5)), 2),
               median=round(float(np.median(t)), 2))
    print("  shell thickness", out)
    return out


def label_from_below(stl_path, out_png, depth=0.4):
    """Plot an underside engraving as seen when looking at the bottom of the
    part. Renders can show it rotated (fine); this proves it is not mirrored."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    import trimesh
    m = trimesh.load_mesh(stl_path)
    zmin = m.bounds[0][2]
    c, n = m.triangles_center, m.face_normals
    sel = (np.abs(c[:, 2] - (zmin + depth)) < 0.05) & (n[:, 2] < -0.9)
    fig, ax = plt.subplots(figsize=(10, 2))
    for tri in m.triangles[sel]:
        ax.fill(-tri[:, 0], tri[:, 1], color="k")
    ax.set_aspect("equal")
    ax.axis("off")
    fig.savefig(out_png, dpi=110, bbox_inches="tight")
    plt.close(fig)
    return out_png
