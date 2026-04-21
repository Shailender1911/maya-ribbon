"""Convenience launcher — run inside Maya's Script Editor or via ``mayapy``.

Usage inside Maya::

    exec(open("/path/to/maya-ribbon-rig-tool/scripts/launch.py").read())
"""

from __future__ import annotations

import sys
from pathlib import Path


def _add_repo_to_path() -> None:
    repo = Path(__file__).resolve().parent.parent
    if str(repo) not in sys.path:
        sys.path.insert(0, str(repo))


def main() -> None:
    _add_repo_to_path()
    from ribbon_rig.ui import main_window  # imported after sys.path adjust

    main_window.show()


if __name__ == "__main__":
    main()
