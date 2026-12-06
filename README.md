# 3D Print Design for Claude

**Describe it, sketch it or photograph it, and get a print-ready STL back. Claude looks at every render before you do.**

A community [Claude](https://claude.ai) plugin that turns an idea, a napkin sketch or a reference photo into print-ready STL/3MF files for FDM printers. Claude writes the model as parametric Python, renders it, reviews the renders against your reference, runs printability checks, and only then shows you the result. It can also put your maker's mark on the part, and it can tune a Bambu Studio / OrcaSlicer project to print faster or use less filament.

![Example: contact sheet of a tapered planter, with renders and a wall cross-section](docs/example_planter_sheet.png)

## Why this exists

Ask a general-purpose AI chatbot to model a functional part and you usually get code written blind: the model is never rendered, never measured and never checked, and it shows on the print bed. This plugin enforces a designer's workflow instead:

1. **Spec first.** A dimension table in mm with every assumption marked, before any code is written.
2. **Blockout, then detail.** Claude renders the model at each stage, checks it against your reference, fixes it, and only then asks for your OK.
3. **Printability gates.** Watertight mesh, wall thickness (5th percentile), overhangs, build volume fit and bed contact. A file is never delivered if the checks fail.
4. **Honest about limits.** For organic sculpts (dragons, faces), Claude says up front that code will look crude and suggests an image-to-3D tool for that part.

## What you get per design

| File | What it is |
|---|---|
| `{slug}_plain.stl` | The model |
| `{slug}_label.stl` | The same geometry with your engraved or embossed maker's mark (optional) |
| `{slug}.3mf` | Multi-body file for multicolor or multi-part prints, so your slicer can assign filaments per part |
| `{slug}_sheet.png` | Contact sheet: iso, front, side and bottom views plus a cross-section |
| `{slug}.py` | The parametric script. Change a number, rebuild. |
| `{slug}_print-notes.md` | Orientation, supports, clearances, walls, check results, and what was simplified |

## Install

### Claude Code

```bash
claude plugin marketplace add soumikpaul-lab/claude-3d-print-design
claude plugin install 3d-print-design@claude-3d-print-design
```

Or, inside a session: `/plugin marketplace add soumikpaul-lab/claude-3d-print-design`, then `/plugin install 3d-print-design@claude-3d-print-design`.

The skill triggers on its own when you talk about 3D printing. You can also call it directly with `/3d-print-design:print-design`.

### Claude apps (claude.ai, desktop)

Zip the skill folder `plugins/3d-print-design/skills/print-design/` and upload it as a skill in your Claude settings. It needs code execution, because it installs Python packages and renders models in Claude's sandbox.

## Try it

> "A tapered planter, 100 mm across the top, 90 mm tall, one drainage hole, with 'Maple & Moss' engraved underneath."

> "Here's a photo of a cable organizer I like. Make one that holds 5 USB-C cables and fits on my A1 mini."

> "This .3mf takes 6 hours. Make it faster without making it ugly."

## Defaults (all adjustable)

- **Printer:** asks once per session. Without an answer it assumes a Bambu Lab P1S (256 mm cube), 0.4 mm nozzle, PLA. It includes build volumes for common Bambu and Prusa printers and takes any custom size.
- **Walls:** decorative 1.6 mm or more, planters 2.0-2.4 mm, water-holding 2.4 mm or more, floors 2.4 mm or more.
- **Overhangs:** 45 degrees or less. It picks an orientation and uses chamfers to avoid supports.
- **Print-in-place clearances:** 0.3 mm sliding, 0.15-0.2 mm press fit, 0.4 mm loose.
- **Label:** your text and font (Montserrat Bold if you have no preference), 4 mm or larger, engraved 0.4 mm deep, never embossed on the underside.

## Repository layout

```
.claude-plugin/marketplace.json            # marketplace catalog
plugins/3d-print-design/
  .claude-plugin/plugin.json               # plugin manifest
  skills/print-design/
    SKILL.md                               # the workflow and rules Claude follows
    scripts/print3d_helpers.py             # tested build + check helpers (bpy, trimesh)
    examples/tapered_planter.py            # runnable end-to-end example
```

Run the example yourself (Python 3.11+):

```bash
pip install bpy trimesh manifold3d shapely rtree matplotlib pillow
mkdir -p ~/print3d/fonts && curl -sSL -o ~/print3d/fonts/Montserrat-Bold.ttf \
  https://raw.githubusercontent.com/JulietaUla/Montserrat/master/fonts/ttf/Montserrat-Bold.ttf
python plugins/3d-print-design/skills/print-design/examples/tapered_planter.py --mark "Your Mark"
```

## Standing on the shoulders of giants

This plugin is a humble attempt at using AI to build 3D models. It isn't a replacement for the tools that got there first, and it owes a lot to them:

- **[MakerWorld](https://makerworld.com)** by Bambu Lab, home to a huge library of community designs. Its [MakerLab](https://makerworld.com/en/makerlab) puts AI tools such as Image-to-3D and PrintMon Maker one click away from the slicer.
- **[Meshy](https://www.meshy.ai)**, whose text-to-3D and image-to-3D models turn a prompt or a photo into a textured model in about a minute, and now power Image-to-3D inside MakerLab too.
- **[Tripo](https://www.tripo3d.ai)** and **[Hunyuan3D](https://github.com/Tencent-Hunyuan/Hunyuan3D-2)**, image-to-3D generators that handle organic shapes far better than code ever will.
- **The open-source projects underneath:** [Blender](https://www.blender.org), [trimesh](https://github.com/mikedh/trimesh), [manifold3d](https://github.com/elalish/manifold), [build123d](https://github.com/gumyr/build123d) and the [Montserrat](https://github.com/JulietaUla/Montserrat) font.
- **Every designer** who shares models on MakerWorld, Printables and Thingiverse.

Generative tools sculpt; this plugin tries to engineer. If you want a dragon, use them. If you want a planter with a 2.4 mm wall and a drainage hole that lines up with your saucer, code-first modeling earns its keep. They work well together: for organic subjects, the skill recommends an image-to-3D generator and then builds the functional base, label and checks around that mesh.

## Maintainers

| Name | GitHub | Role |
|---|---|---|
| Soumik Paul | [@soumikpaul-lab](https://github.com/soumikpaul-lab) | Creator and maintainer |

## Contributing

Printed something and learned a lesson? A tolerance that was too tight, a printer profile we're missing, a slicer trick? That's exactly what this repo wants. See [CONTRIBUTING.md](CONTRIBUTING.md). All changes go through pull requests, and `main` is protected.

Please read the [Code of Conduct](CODE_OF_CONDUCT.md) before taking part.

## License

[MIT](LICENSE) © 2026 Soumik Paul. The optional default label font, Montserrat, is licensed separately under the SIL Open Font License and is downloaded at run time, not bundled.
