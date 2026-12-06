"""Tapered planter with a drainage hole and an engraved maker's mark on the base.

Run:  python tapered_planter.py --mark "Your Maker Mark" --out out
Needs: print3d_helpers.py in ~/print3d (or next to this file's ../scripts),
       a label font in ~/print3d/fonts (see SKILL.md section 0).
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.expanduser("~/print3d"))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))

import bpy  # noqa: E402
import print3d_helpers as h  # noqa: E402

P = dict(r_bot=40, r_top=50, h=90, wall=2.0, floor=3.0, hole=6, chamfer=1.0)


def build(label, mark, font):
    h.reset_scene_mm()
    r0, r1, H, w, f, c = (P[k] for k in ("r_bot", "r_top", "h", "wall", "floor", "chamfer"))
    prof = [(0, 0), (r0 - c, 0), (r0, c), (r1, H), (r1 - w, H),
            (r0 - w + (r1 - r0) * f / H, f), (0, f)]
    body = h.revolve_profile(prof, "planter")
    bpy.ops.mesh.primitive_cylinder_add(radius=P["hole"] / 2, depth=20)
    h.boolean(body, bpy.context.active_object)
    if label:
        h.add_label(body, font, text=mark, size=4.5, depth=0.4,
                    mode="engrave", face="bottom", offset=(0, -20))
    return body


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mark", default="Your Maker Mark")
    ap.add_argument("--font", default=os.path.expanduser("~/print3d/fonts/Montserrat-Bold.ttf"))
    ap.add_argument("--out", default="out")
    ap.add_argument("--build", default="256,256,256", help="printer build volume x,y,z in mm")
    a = ap.parse_args()
    vol = tuple(float(v) for v in a.build.split(","))

    stls = {}
    for label in (False, True):
        b = build(label, a.mark, a.font)
        kind = "label" if label else "plain"
        stls[kind] = h.export_stl([b], os.path.join(a.out, f"planter_{kind}.stl"))
    pngs = h.render_views(os.path.join(a.out, "renders"), "planter")  # labeled scene

    ok = True
    for kind, path in stls.items():
        print(f"\n{kind}:")
        rep = h.check_mesh(path, build=vol, min_wall=P["wall"] * 0.9)
        ok &= rep["PASS"]
    sec = h.section_png(stls["plain"], os.path.join(a.out, "planter_section.png"))
    h.label_from_below(stls["label"], os.path.join(a.out, "planter_label_from_below.png"))
    pick = [p for p in pngs if any(v in p for v in ("iso", "front", "side", "bottom"))]
    h.contact_sheet(pick + [sec], os.path.join(a.out, "planter_sheet.png"))
    print("\nALL PASS" if ok else "\nCHECKS FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
