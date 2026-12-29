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
FALLBACK_THEME_ICON = "applications-utilities"

# project root for the installed layout: <root>/core/managers/desktop_entry.py
PROJECT_DEPTH = 3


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
    return Path(__file__).resolve().parents[PROJECT_DEPTH - 1]


def entry_point() -> Path:
    return project_root() / "app.py"


def source_icon_path() -> Path:
    return project_root() / "data" / "icons" / "icon.png"


def write_generated_icon(target: Path) -> bool:
    if target.exists():
        return True
    try:
        from core.ui.icons import write_icon_file

        return write_icon_file(target, 512)
    except Exception:
        return False


def icon_path() -> str:
    source = source_icon_path()
    if source.is_file():
        return str(source)
    installed = installed_icon_path()
    if installed.is_file():
        return str(installed)
    if write_generated_icon(installed):
        return str(installed)
    return FALLBACK_THEME_ICON


def interpreter_path() -> str:
    if getattr(sys, "frozen", False) and sys.executable:
        return os.path.abspath(sys.executable)
    if sys.prefix != sys.base_prefix:
        venv_python = Path(sys.prefix) / "bin" / "python"
        if venv_python.exists():
            return str(venv_python)
    if sys.executable:
        return os.path.abspath(sys.executable)
    return "python3"


def quote_argument(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return '"' + escaped + '"'


def launcher_command() -> str:
    python = interpreter_path()
    script = Path(sys.argv[0]).expanduser()
    try:
        script = script.resolve()
    except OSError:
        pass
    if script.name == "app.py" and script.is_file():
        return f"{quote_argument(python)} {quote_argument(str(script))}"
    entry = entry_point()
    if entry.is_file():
        return f"{quote_argument(python)} {quote_argument(str(entry))}"
    return f"{quote_argument(python)} -m core"


def render_entry(exec_command: str, icon: str, hidden: bool = False) -> str:
    lines: List[str] = [
        "[Desktop Entry]",
        f"{GENERATED_FIELD}=true",
        "Type=Application",
        "Version=1.0",
        f"Name={APP_NAME}",
        f"Comment={APP_COMMENT}",
        f"Exec={exec_command}",
        f"Path={project_root()}",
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
