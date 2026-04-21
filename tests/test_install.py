"""Unit tests for install.py — the one-click installer.

Only the platform-path logic and the file-copy step are pure Python; the
shelf-button registration runs in Maya and is covered manually.
"""

from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
INSTALL_PATH = REPO / "install.py"


def _load_install():
    """Import ``install.py`` as a module named ``install_module``."""
    spec = importlib.util.spec_from_file_location("install_module", INSTALL_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def install_mod():
    return _load_install()


class TestFindMayaScriptsDir:
    def test_respects_maya_app_dir_env(self, monkeypatch, tmp_path, install_mod):
        monkeypatch.setenv("MAYA_APP_DIR", str(tmp_path))
        result = install_mod.find_maya_scripts_dir()
        assert result == tmp_path / "scripts"

    def test_macos_default(self, monkeypatch, install_mod):
        monkeypatch.delenv("MAYA_APP_DIR", raising=False)
        monkeypatch.setattr(install_mod.sys, "platform", "darwin")
        result = install_mod.find_maya_scripts_dir()
        assert result == Path.home() / "Library" / "Preferences" / "Autodesk" / "maya" / "scripts"

    def test_windows_default(self, monkeypatch, install_mod):
        monkeypatch.delenv("MAYA_APP_DIR", raising=False)
        monkeypatch.setattr(install_mod.sys, "platform", "win32")
        result = install_mod.find_maya_scripts_dir()
        assert result == Path.home() / "Documents" / "maya" / "scripts"

    def test_linux_default(self, monkeypatch, install_mod):
        monkeypatch.delenv("MAYA_APP_DIR", raising=False)
        monkeypatch.setattr(install_mod.sys, "platform", "linux")
        result = install_mod.find_maya_scripts_dir()
        assert result == Path.home() / "maya" / "scripts"


class TestCopyPackage:
    def test_copies_fresh(self, tmp_path, install_mod):
        source = tmp_path / "ribbon_rig"
        (source / "core").mkdir(parents=True)
        (source / "__init__.py").write_text("x = 1")
        (source / "core" / "__init__.py").write_text("y = 2")

        target = tmp_path / "scripts"
        dest = install_mod.copy_package(source, target)

        assert dest == target / "ribbon_rig"
        assert dest.is_dir()
        assert (dest / "__init__.py").read_text() == "x = 1"
        assert (dest / "core" / "__init__.py").read_text() == "y = 2"

    def test_replaces_existing(self, tmp_path, install_mod):
        source = tmp_path / "ribbon_rig"
        source.mkdir()
        (source / "__init__.py").write_text("new")

        target = tmp_path / "scripts"
        (target / "ribbon_rig").mkdir(parents=True)
        (target / "ribbon_rig" / "stale_file.py").write_text("old")
        (target / "ribbon_rig" / "__init__.py").write_text("old")

        dest = install_mod.copy_package(source, target)
        assert (dest / "__init__.py").read_text() == "new"
        assert not (dest / "stale_file.py").exists()

    def test_ignores_pycache(self, tmp_path, install_mod):
        source = tmp_path / "ribbon_rig"
        source.mkdir()
        (source / "__init__.py").write_text("")
        (source / "__pycache__").mkdir()
        (source / "__pycache__" / "stale.pyc").write_bytes(b"bytes")

        target = tmp_path / "scripts"
        dest = install_mod.copy_package(source, target)
        assert not (dest / "__pycache__").exists()


class TestMainStub:
    def test_main_handles_missing_source(self, monkeypatch, tmp_path, install_mod, capsys):
        monkeypatch.setattr(install_mod, "__file__", str(tmp_path / "install.py"))
        rc = install_mod.main()
        assert rc == 1
        err = capsys.readouterr().err
        assert "source package not found" in err
