# ==============================================================
# Smart 2FA Manager (Gui)
# https://github.com/smartlegionlab/smart-2fa-manager-desktop
# Copyright (c) 2026, Alexander Suvorov. All rights reserved.
# License: BSD 3-Clause
# ==============================================================
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List

APP_ID = "smart-2fa-manager"
APP_NAME = "Smart 2FA Manager"
APP_COMMENT = "Offline TOTP manager with a local encrypted store"
APP_CATEGORIES = "Utility;Security;"
GENERATED_FIELD = "X-Smart-2FA-Manager-Generated"
ICON_THEME_NAME = "smart-2fa-manager"


def is_supported() -> bool:
    return sys.platform.startswith("linux")


def applications_dir() -> Path:
    return Path.home() / ".local" / "share" / "applications"


def data_dir() -> Path:
    return Path.home() / ".local" / "share" / APP_ID


def menu_entry_path() -> Path:
    return applications_dir() / f"{APP_ID}.desktop"


def installed_icon_path() -> Path:
    return data_dir() / "icon.png"


def desktop_dir() -> Path:
    override = os.environ.get("XDG_DESKTOP_DIR")
    if override:
        return Path(override).expanduser()
    tool = shutil.which("xdg-user-dir")
    if tool:
        try:
            result = subprocess.run(
                [tool, "DESKTOP"],
                check=False,
                timeout=3,
                capture_output=True,
                text=True,
            )
            value = (result.stdout or "").strip()
            if value and value != str(Path.home()):
                return Path(value)
        except (OSError, subprocess.SubprocessError):
            pass
    return Path.home() / "Desktop"


def desktop_entry_path() -> Path:
    return desktop_dir() / f"{APP_ID}.desktop"


def project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def icon_path() -> str:
    installed = installed_icon_path()
    if installed.exists():
        return str(installed)
    source = project_root() / "data" / "icons" / "icon.png"
    if source.exists():
        return str(source)
    return ICON_THEME_NAME


def launcher_command() -> str:
    executable = Path(sys.executable).resolve()
    script = Path(sys.argv[0]).expanduser()
    try:
        script = script.resolve()
    except OSError:
        pass
    if script.suffix == ".py" and script.exists():
        return f"{executable} {script}"
    if script.name == APP_ID and script.exists():
        return str(script)
    return f"{executable} -m core"


def render_entry(exec_command: str, icon: str, hidden: bool = False) -> str:
    lines: List[str] = [
        "[Desktop Entry]",
        f"{GENERATED_FIELD}=true",
        "Type=Application",
        "Version=1.0",
        f"Name={APP_NAME}",
        f"Comment={APP_COMMENT}",
        f"Exec={exec_command}",
        f"Icon={icon}",
        "Terminal=false",
        "StartupNotify=true",
        f"Categories={APP_CATEGORIES}",
        "Keywords=2fa;totp;otp;authenticator;security;",
    ]
    if hidden:
        lines.append("NoDisplay=true")
    return "\n".join(lines) + "\n"


def write_entry(target: Path, exec_command: str, icon: str,
                hidden: bool = False) -> bool:
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(render_entry(exec_command, icon, hidden), encoding="utf-8")
        os.chmod(target, 0o755)
    except OSError:
        return False
    return True


def create_menu_entry() -> bool:
    return write_entry(menu_entry_path(), launcher_command(), icon_path())


def create_desktop_shortcut() -> bool:
    return write_entry(desktop_entry_path(), launcher_command(), icon_path())


def remove_entry(target: Path) -> bool:
    try:
        target.unlink()
    except OSError:
        return False
    return True


def refresh_menu_cache() -> None:
    tool = shutil.which("update-desktop-database")
    if not tool:
        return
    try:
        subprocess.run(
            [tool, str(applications_dir())],
            check=False,
            timeout=5,
            capture_output=True,
        )
    except (OSError, subprocess.SubprocessError):
        pass


def existing_entries() -> List[Path]:
    found: List[Path] = []
    for candidate in (menu_entry_path(), desktop_entry_path()):
        if candidate.exists():
            found.append(candidate)
    return found
