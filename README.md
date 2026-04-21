# Maya Ribbon Rig Tool

A Python tool for Autodesk Maya (2022–2024) that generates production-grade ribbon rigs for spines, necks, tails, tentacles, wings, fingers, cloth strips and facial rigs (lips, eyelids, cheeks).

Implements the pattern from antCGi's "Rigging in Maya Part 18 — Ribbons" tutorial and extends it with a PySide2 UI, selection-driven builds, twist distribution, stretch/squash, and volume preservation.

## Features

| Area | Status |
|------|--------|
| Parametric ribbon (NURBS plane + follicles + bind joints) | Phase 2 |
| 3 control-joint system with skinCluster | Phase 3 |
| PySide2 dockable UI + shelf installer | Phase 4 |
| Stretch / squash with master attribute | Phase 5 |
| Twist distribution (uniform / root-biased / tip-biased) | Phase 5 |
| Volume preservation (inverse-sqrt cross-section scaling) | Phase 6 |
| Build from selection (outer + inner edge loops, joint chain) | Phase 7 |
| Closed-loop ribbons (mouth / eyelid rings) | Phase 7 |
| Space switching, FK/IK blend, control-ratio | Phase 8 |

## Requirements

- Autodesk Maya 2022, 2023, or 2024 (Python 3, PySide2)
- No external pip dependencies — everything uses Maya's bundled Python

## Install

```bash
# One-time install (run from a terminal with mayapy on PATH, or drag-drop install.py into Maya)
mayapy install.py
```

The installer copies `ribbon_rig/` to your user `MAYA_APP_DIR/scripts/` folder and adds a shelf button.

## Usage (from Maya Script Editor)

```python
from ribbon_rig.ui import main_window
main_window.show()
```

Or call the API directly:

```python
from ribbon_rig.core.ribbon_surface import build_parametric_surface
from ribbon_rig.core.follicle_system import create_follicles
from ribbon_rig.core.joint_chain import create_bind_joints

surface = build_parametric_surface(name="spine", divisions=8)
follicles = create_follicles(surface, u_count=8)
joints = create_bind_joints(follicles, name="spine")
```

## Project layout

```
ribbon_rig/
  core/        # rig-building primitives (surface, follicles, joints, controls, stretch, twist, volume)
  ui/          # PySide2 UI (main window + per-tab widgets)
  utils/       # naming, control-shape data, maya helpers, selection validation
  config/      # default parameters
tests/         # pytest suite (runs under mayapy for full integration; pure-Python parts run under python3)
scripts/       # launchers
install.py     # one-click installer
```

## Testing

Pure-Python unit tests (naming, control-shape data, validation logic):

```bash
python3 -m pytest tests/
```

Full integration tests (require Maya):

```bash
mayapy -m pytest tests/
```

## License

MIT.
