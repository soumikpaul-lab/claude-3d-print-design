---
name: print-design
description: Design print-ready STL/3MF files for FDM 3D printers from an idea, sketch or photo - parametric code, rendered self-review, printability checks, optional maker's-mark label - and tune Bambu Studio / OrcaSlicer .3mf settings for print time and filament.
license: MIT
---

# 3D print design

Use this skill for any 3D print design, and for tuning a slicer project (.3mf) for print time or filament use.

It turns an idea, sketch or reference photo into print-ready files. The models are written as parametric Python code, rendered and checked here, and only delivered once they pass. If the user wants a maker's mark (a shop name, a signature, a logo word), it delivers two versions: plain, and labeled with their text in their chosen font.

AI-made models usually look bad because the code gets written blind. This skill never shows the user a model it hasn't rendered and looked at itself.

## 0. Printer profile and setup (once per session)

**Ask once** for printer, nozzle, material, and whether they have a multi-material unit (AMS, MMU, etc.). If they don't say, assume **Bambu Lab P1S, 0.4 mm nozzle, PLA, single filament**, and state that assumption in the spec.

| Printer | Build volume (mm) | Notes |
|---|---|---|
| Bambu Lab P1S / P1P / X1C / A1 | 256 x 256 x 256 | AMS optional (up to 4 filaments per unit) |
| Bambu Lab A1 mini | 180 x 180 x 180 | |
| Prusa MK4 / MK4S | 250 x 210 x 220 | MMU3 optional |
| Prusa MINI+ | 180 x 180 x 180 | |
| Anything else | ask the user | pass it as `build=(x, y, z)` to `check_mesh` |

Keep a 4 mm margin inside the build volume. Write the profile into the spec so every later stage uses the same numbers.

```bash
pip install --break-system-packages -q bpy trimesh manifold3d shapely rtree matplotlib pillow
mkdir -p ~/print3d/fonts
cp <this skill's directory>/scripts/print3d_helpers.py ~/print3d/
```

- `scripts/print3d_helpers.py` (in this skill's directory) is the tested helper library. Copy it as-is and use its functions rather than rewriting them.
- **Label font (only if the user wants a label):** use the font they name. If they have no preference, default to Montserrat Bold (SIL Open Font License):
  ```bash
  curl -sSL -o ~/print3d/fonts/Montserrat-Bold.ttf \
    https://raw.githubusercontent.com/JulietaUla/Montserrat/master/fonts/ttf/Montserrat-Bold.ttf
  file ~/print3d/fonts/Montserrat-Bold.ttf   # must say "TrueType Font data"
  ```
  If the download fails, ask the user to attach the .ttf/.otf. **Never silently swap in a different font** from the one agreed.
- For precise mechanical or print-in-place parts, also `pip install --break-system-packages build123d` (see tool choice).

## 1. Choose the right tool before modeling

| Design type | Tool | Why |
|---|---|---|
| Pots, vases, saucers, lamp shades, anything round | bpy + `revolve_profile` | a 2D wall profile revolved = exact walls, clean mesh |
| Boxes, organizers, brackets, hinges, snap fits, threads, print-in-place | build123d (export STL, then `add_label` in bpy or a build123d text cut) | exact fillets, shells, clearances |
| Decorative surface detail (ribs, facets, patterns) on a pot | bpy: revolve the base, then Array/Boolean/Displace | non-destructive, parametric |
| Truly organic subjects (animals, dragons, faces, figurines) | **Say up front** that code will look crude. Recommend an image-to-3D generator (e.g. Tripo, Meshy, Hunyuan3D) for the organic part, then use this skill to clean it up, add the functional base and label, and run checks. | Code can't sculpt convincingly |

For mixed pieces (an organic figure on a functional planter), build the functional part here and boolean-union the imported organic mesh.

## 2. Workflow: stage gates, with the user's OK at each one

**Optional concept sketch.** If the user wants to see the idea before any modeling, draw a quick 2D side view inline (SVG) with dimension callouts, and a magnified inset for any fine feature (rib profile, thread, texture). Iterate on the sketch until they like it, then carry its numbers into the spec.

**Stage A: Spec (no code yet).** Restate the idea in 1-2 sentences, then give a table of parts and dimensions in mm: overall H/W/D, wall, floor, drainage, rim, label (text, font, face, mode, or "none"), print orientation, colors, printer profile. Mark every assumption. If the reference has no scale, ask for ONE real dimension. If it shows only one side, ask for, or state an assumption about, the hidden sides. With a photo, measure proportions from it (pixel ratios of height:width, top:bottom diameter) instead of guessing.

**Stage B: Blockout.** Primary shapes only, correct proportions, no details. Render with `render_views` + `contact_sheet`, **look at the sheet yourself**, compare against the reference (silhouette, proportions, taper), fix, re-render. Only then show the user the sheet and ask "proportions right?".

**Stage C: Detail.** Fillets/chamfers, texture, drainage, joints, print-in-place features. Re-render, self-review, fix, show.

**Stage D: Label + checks + export.** Build the plain version (and the labeled one, if wanted), run `check_mesh` on each, render, cross-section, deliver.

If the user says "just do it", run A-D without stopping but still self-review the renders at every stage, and list the assumptions at the top of the reply.

### Self-review checklist (every render)
- Silhouette matches the reference from front and side? Taper and proportions?
- Anything floating, intersecting wrongly, or missing (holes, rims)?
- Cross-section: even walls, real floor, no sealed hidden cavities?
- Label (if any): readable in the bottom/back view (crop it with `label_closeup`), not on a front or top face? For underside labels, prove it isn't mirrored with `label_from_below`; the bottom render's camera can show it rotated, which is fine.
- Do decorative fillets, chamfers and details actually read at full size? Check a zoomed crop. Radii below roughly 8% of the part's smallest overall dimension usually look sharp; if so, enlarge them before showing.
- Would this print in the planned orientation without supports?

If any answer is wrong, fix it before showing anything. Iterate up to 3 times; if it's still wrong, show the best version and say exactly what's off.

## 3. Modeling rules

- One script per design, `{slug}.py`, all dimensions as named parameters in a dict at the top. Function `build(label: bool)` returns the final object(s).
- Start every build with `reset_scene_mm()` (1 unit = 1 mm). Model at real scale.
- Prefer profiles + revolve, primitives + modifiers, and booleans over hand-placed vertices.
- Name objects by part (body, rim, lid, peg_1).
- Use `boolean()` (EXACT solver, then `clean()`), never raw boolean modifiers left unapplied. Booleans on coplanar faces fail: always overshoot cutters by >= 0.5 mm.
- Revolve profiles: an open polyline from (0, 0) on the axis, round the outside, back over the rim, down the inside, to (0, floor). Add a 0.5-1 mm chamfer at the base outer edge (elephant-foot relief) and a rounded or flat rim at least as thick as the wall.
- Rounding an outer edge of a shell: round the matching inner edge concentrically (inner radius = outer radius - wall) so the wall keeps its thickness through the curve.
- Dense surface relief (ribs, flutes, knurls, facets, hundreds of repeats): build the mesh directly as a parametric surface (e.g. displace the outer profile along its normal, column by column around the axis) instead of hundreds of booleans. Fade relief into curves with a cosine ramp, and keep the ramp within the overhang limit.
- Edges where a part meets the bed: keep radii small (2-3 mm). A large rounded bed edge overhangs the first layers and reduces bed contact.

## 4. Print rules (defaults for a 0.4 mm nozzle and PLA; adjust to the profile)

1. **Printability:** watertight, consistent winding, one body per intended part, fits the build volume with a 4 mm margin.
2. **Walls:** multiples of line width. Decorative >= 1.6 mm; planters 2.0-2.4 mm; water-holding >= 2.4 mm. Floors >= 2.4 mm. `min_wall` in `check_mesh` = the design's target minimum.
3. **Overhangs:** <= 45 degrees. Use chamfers instead of horizontal ceilings; choose orientation to avoid supports. List any unavoidable support areas.
4. **Print-in-place clearances (defaults until the user measures their own):** sliding/hinge 0.3 mm, press fit 0.15-0.2 mm, loose fit 0.4 mm. Hinge pins >= 3 mm diameter.
5. **Drainage (planters):** default one 6-8 mm hole, or 3 x 5 mm; ask if the pot sits in a saucer.
6. **Splits/assembly:** if a part exceeds the build volume, or splitting cuts filament changes, split it and add registration features (pegs + sockets with 0.2 mm clearance, dovetails, or a 2 mm locating lip) so it joins by hand without guesswork.
7. **Multicolor:** STL can't carry color. Build each color as a separate body and also deliver `{slug}.3mf` via `export_3mf` so the slicer can assign filaments per part. Prefer color changes by layer height (flat bands) over interleaved colors, since they need the fewest swaps. Without a multi-material unit, plan color changes as manual filament swaps at layer heights and list them.
8. **Surface relief (ribs, fins, knurls, raised text):** on a 0.4 mm nozzle, keep features and gaps >= 1.0 mm wide (about 2.5 line widths) for crisp results. Around 0.5 mm, features merge into a texture; say so before going that fine. Scale these numbers with nozzle size.
9. **Weight:** on shells, pots and boxes, wall thickness drives filament use, not infill. When weight matters, quote each wall option as solid volume x density (PLA about 1.24 g/cm3, PETG about 1.27 g/cm3).

## 5. Label rules (only when the user wants a label)

- Text: whatever the user chose (shop name, signature, initials), in the agreed font loaded from the file. Pass it as `text=` to `add_label`; there is no default text.
- Subtle: never on a front or top face unless the user asks. Preference order: underside, then back face, then lower back edge. Keep it away from joints, hinges, drainage holes and the outer 3 mm of the bed contact edge.
- `mode="engrave"` (recessed, default): curved, thin or handled surfaces, and the underside. Depth 0.4 mm (minimum 0.3).
- `mode="emboss"` (raised 0.3-0.4 mm): only large flat back faces. **Never emboss on the underside**: it would lift the part off the bed.
- Size >= 4 mm (stroke must be >= 0.4 mm to print). Check the text fits within the face with >= 3 mm margin. Blender's `size` is the em size (cap height is about 0.7 x size), so measure the placed label's extents and scale it to make good use of the face. Long text may need a smaller size or two lines; check legibility again.
- Underside labels are placed to read correctly when looking at the bottom of the part. Confirm with `label_from_below`.
- The plain and labeled versions must have identical geometry apart from the label. Build both from the same `build(label)` function.

## 6. Checks and deliverables

Run `check_mesh` (with the profile's `build=` volume) on every STL. A design is only deliverable when `PASS` is True. Report `wall_p05_mm` (`wall_min_mm` is often tiny at sharp edges and is informational). A small `overhang_area_mm2` on labeled versions comes from the letters (tiny bridges) and is fine.

Surface relief thinner than the wall (ribs, fins, text) makes `wall_p05_mm` measure across the relief, not the shell. In that case set `min_wall` to the smallest intended feature width, confirm the shell separately with `shell_thickness` (measured from the smooth side), and report both numbers and why.

Deliver to the user:
- `{slug}_plain.stl`, plus `{slug}_label.stl` if labeled (+ `{slug}.3mf` if multicolor or multi-part)
- `{slug}_sheet.png`: contact sheet of iso/front/side/bottom + section
- `{slug}.py`: the script
- `{slug}_print-notes.md`: printer profile, orientation, supports (or "none"), filament changes, split parts and how they join, clearances used, wall/floor thickness, check results table, and what was simplified versus the reference.

Never say a print will work unless the checks passed; even then, say they passed rather than promising it will print.

## 7. Slicer settings: print time and filament (Bambu Studio / OrcaSlicer .3mf)

When the user shares a .3mf, or asks how to print faster or use less filament:

1. Unzip it into its own folder. For Bambu Studio and OrcaSlicer projects, read `Metadata/project_settings.config` (JSON: process, printer and filament settings), `Metadata/model_settings.config` (each object's `extruder` = the filament slot it prints with) and `Metadata/plate_N.json` (layer height of the *last* slice, which may be stale; ask the user to re-slice before comparing times). Note how many plates there are, and ask whether the time shown is for one plate or all. For other slicers, find their settings file in the archive (PrusaSlicer stores it under `Metadata/` too) and apply the same checks.
2. Check, roughly in order of impact:
   - **Filament on each object's slot.** Is it the material they mean to print (not a PETG slot for a PLA print)? What is its max volumetric speed? Generic profiles often cap flow at about 12 mm3/s, which silently caps every speed (max speed = flow / (layer height x line width)). Recommend the spool's own profile, or a user copy of the generic PLA profile at about 18 mm3/s on a hotend that supports it (back off to 15 if inner walls look rough).
   - **Corner-heavy outlines** (ribs, gears, text, fine detail): acceleration sets the speed on short segments, not the speed setting. On CoreXY machines raise outer wall acceleration (e.g. 5,000 to 10,000 mm/s2); bed-slingers need lower values. Texture hides ringing.
   - **Walls vs designed thickness.** Classic walls on a thick wall leave a gap-fill strip of short moves. Arachne with enough loops fills it with continuous lines.
   - **Layer height:** 0.24 mm for speed (0.4 nozzle). Vertical features look the same; curves and slopes show more stepping.
   - **Brim** (none on large flat bases) and printing one plate at a time.
3. **Filament use:** infill only fills thick solid regions, so on thin-walled parts it barely matters. Compare the model's solid weight (volume x density) with the slicer's weight to see how solid it already is, then offer design changes (wall thickness, relief depth) with the grams each saves.
4. You can't slice here: give a time range as an estimate and ask the user to re-slice for the real figure.
5. **Spiral vase mode** prints one line, so the wall equals the line width (about 0.45-0.8 mm on a 0.4 nozzle). For a thicker wall in vase mode, model a 0.1 mm slit through the wall (at the back) so the single path traces the outside and the inside as a fused double wall. Make the wall about 2 line widths thick, and set bottom shell layers to cover the whole floor.

## 8. Lessons learned

After the user prints something, ask what happened. When they report a problem (warping, a tolerance too tight, illegible text, supports needed), state the rule change for next time and offer to update their copy of this skill so it sticks. If the lesson would help everyone, suggest they share it upstream as an issue or pull request at https://github.com/soumikpaul-lab/claude-3d-print-design.

## 9. Example (tested): tapered planter, drainage, engraved base label

See `examples/tapered_planter.py` in this skill's directory for the full, runnable version (build, export, checks, renders, contact sheet).

```python
import sys, os; sys.path.insert(0, os.path.expanduser("~/print3d"))
import bpy, print3d_helpers as h
FONT = os.path.expanduser("~/print3d/fonts/Montserrat-Bold.ttf")
MARK = "Your Maker Mark"       # the user's label text
P = dict(r_bot=40, r_top=50, h=90, wall=2.0, floor=3.0, hole=6, chamfer=1.0)

def build(label):
    h.reset_scene_mm()
    r0, r1, H, w, f, c = (P[k] for k in ("r_bot","r_top","h","wall","floor","chamfer"))
    prof = [(0,0), (r0-c,0), (r0,c), (r1,H), (r1-w,H), (r0-w+(r1-r0)*f/H, f), (0,f)]
    body = h.revolve_profile(prof, "planter")
    bpy.ops.mesh.primitive_cylinder_add(radius=P["hole"]/2, depth=20)
    h.boolean(body, bpy.context.active_object)
    if label:
        h.add_label(body, FONT, text=MARK, size=4.5, depth=0.4,
                    mode="engrave", face="bottom", offset=(0, -20))
    return body
```
