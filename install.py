"""One-click installer for the Maya Ribbon Rig Tool.

Run from a terminal with ``mayapy install.py`` or drag-drop this file into the
Maya viewport. The installer will:

1. Locate the user's ``MAYA_APP_DIR/scripts`` directory
2. Copy the ``ribbon_rig/`` package there
3. Register a shelf button on the ``Custom`` shelf

Phase 4 fills out the shelf-button logic. For Phase 1 this is a stub that
validates paths and prints what it *would* do.
"""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path


def find_maya_scripts_dir() -> Path:
    """Return the user's ``MAYA_APP_DIR/scripts`` directory, platform-aware."""
    env = os.environ.get("MAYA_APP_DIR")
    if env:
        return Path(env).expanduser() / "scripts"

    home = Path.home()
    if sys.platform == "darwin":
        return home / "Library" / "Preferences" / "Autodesk" / "maya" / "scripts"
    if sys.platform.startswith("win"):
        return home / "Documents" / "maya" / "scripts"
    return home / "maya" / "scripts"


def copy_package(source: Path, target_dir: Path) -> Path:
    """Copy ``ribbon_rig`` into ``target_dir``, replacing any existing copy."""
    target_dir.mkdir(parents=True, exist_ok=True)
    destination = target_dir / source.name
    if destination.exists():
        shutil.rmtree(destination)
    shutil.copytree(source, destination, ignore=shutil.ignore_patterns("__pycache__"))
    return destination


def onMayaDroppedPythonFile(*_args, **_kwargs):  # noqa: N802 - Maya callback name
    """Entry point Maya calls when this file is drag-dropped into the viewport."""
    main()


def main() -> int:
    here = Path(__file__).resolve().parent
    source = here / "ribbon_rig"
    if not source.is_dir():
        print(f"[ribbon_rig] source package not found at {source}", file=sys.stderr)
        return 1

    scripts_dir = find_maya_scripts_dir()
    print(f"[ribbon_rig] target scripts dir: {scripts_dir}")
    installed = copy_package(source, scripts_dir)
    print(f"[ribbon_rig] installed at: {installed}")

    try:
        from maya import cmds  # type: ignore
    except ImportError:
        print("[ribbon_rig] maya.cmds not available; skipping shelf button registration.")
        print("[ribbon_rig] Run `from ribbon_rig.ui import main_window; main_window.show()` inside Maya.")
        return 0

    _install_shelf_button(cmds)
    print("[ribbon_rig] shelf button added to 'Custom' shelf. Enjoy!")
    return 0


def _install_shelf_button(cmds) -> None:  # pragma: no cover - requires Maya
    """Add a shelf button to the Custom shelf.

    Skips cleanly if the button already exists so re-installing is idempotent.
    """
    shelf = "Custom"
    if not cmds.shelfLayout(shelf, exists=True):
        # Parent under the main shelf layout if the Custom shelf is missing.
        top_shelf = cmds.melGlobals("-q", "gShelfTopLevel") if hasattr(cmds, "melGlobals") else "ShelfLayout"
        cmds.shelfLayout(shelf, parent=top_shelf)

    button_label = "RibbonRig"
    annotation = "Launch the Ribbon Rig Tool"
    command = (
        "from ribbon_rig.ui import main_window\n"
        "main_window.show()"
    )

    # Is the button already present?
    existing = cmds.shelfLayout(shelf, query=True, childArray=True) or []
    for child in existing:
        if cmds.objectTypeUI(child) == "shelfButton":
            if cmds.shelfButton(child, query=True, label=True) == button_label:
                cmds.shelfButton(child, edit=True, command=command, annotation=annotation)
                return

    cmds.shelfButton(
        parent=shelf,
        label=button_label,
        annotation=annotation,
        image="commandButton.png",
        command=command,
        sourceType="python",
    )


if __name__ == "__main__":
    sys.exit(main())
