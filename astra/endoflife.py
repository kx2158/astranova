# Copyright (c) 2026 AIXENI (aixeni.xyz). All rights reserved. Proprietary, see LICENSE. Copying, modifying or redistributing any part of this file without written permission is prohibited.
# AN-AIXENI-7f3c9e21
"""End of support. AstraNova isn't developed any more. The public edition says so once (a notice you can close with
"Keep using AstraNova") and keeps a big, optional Uninstall button in Settings > About. Nothing is removed unless the
person presses it and confirms; the app keeps working as before."""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from . import services
from .paths import is_public


def shown():
    """True until the one-time notice has been seen (or closed)."""
    return bool(is_public() and not (services.config.get("eol") or {}).get("seen"))


def _win_uninstaller():
    p = Path(sys.executable).resolve().parent / "uninstall.exe"
    return p if p.exists() else None


def _mac_app():
    app = Path(sys.executable).resolve().parents[2]      # .../AstraNova.app/Contents/MacOS/AstraNova
    return app if app.suffix == ".app" else None


def can_uninstall():
    if not (is_public() and getattr(sys, "frozen", False)):
        return False
    if sys.platform == "win32":
        return _win_uninstaller() is not None
    if sys.platform == "darwin":
        return _mac_app() is not None
    return False


def info():
    return {"show": shown(), "can": can_uninstall(), "mac": sys.platform == "darwin"}


def uninstall():
    """Windows: opens AstraNova's own uninstaller (it asks once more, and offers to delete chats and settings).
    Mac: once AstraNova has quit, the app goes to the Trash. Chats and settings stay on the Mac."""
    if not can_uninstall():
        return False
    from . import updater
    if sys.platform == "win32":
        exe = _win_uninstaller()
        base = 0x00000008 | 0x00000200          # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
        for flags in (base | 0x01000000, base):  # try to break away from any job first
            try:
                subprocess.Popen([str(exe), "--uninstall"], creationflags=flags, close_fds=True,
                                 cwd=tempfile.gettempdir())
                updater._state["status"] = "removing"      # a waiting update must not put the app back
                return True
            except OSError:
                continue
        return False
    app = _mac_app()
    q = lambda p: "'" + str(p).replace("'", "'\\''") + "'"   # noqa: E731
    trash = Path.home() / ".Trash" / f"AstraNova-{int(time.time())}.app"
    script = Path(tempfile.gettempdir()) / "astranova-remove.sh"
    script.write_text(
        "#!/bin/sh\n"
        f"while kill -0 {os.getpid()} 2>/dev/null; do sleep 0.5; done\n"
        f"mv {q(app)} {q(trash)} 2>/dev/null || rm -rf {q(app)}\n", encoding="utf-8")
    subprocess.Popen(["/bin/sh", str(script)], start_new_session=True, close_fds=True,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    updater._state["status"] = "removing"
    return True
