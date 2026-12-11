# ==============================================================
# Smart 2FA Manager (Gui)
# https://github.com/smartlegionlab/smart-2fa-manager-desktop
# Copyright (c) 2026, Alexander Suvorov. All rights reserved.
# License: BSD 3-Clause
# ==============================================================
import sys
from pathlib import Path
from typing import List, Optional

from PyQt5.QtGui import QGuiApplication

from core.managers import desktop_entry


def install(target_dir: Path) -> int:
    application = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])
    application.setApplicationName("Smart 2FA Manager")

    target = Path(target_dir).expanduser().resolve()
    target.mkdir(parents=True, exist_ok=True)

    from core.ui.icons import write_icon_file

    icon_target = target / "icon.png"
    if not write_icon_file(icon_target, 512):
        print(f"error: cannot write {icon_target}", file=sys.stderr)
        return 1
    icon_target.chmod(0o644)

    created = []
    if desktop_entry.create_menu_entry():
        created.append(str(desktop_entry.menu_entry_path()))
    else:
        print(f"error: cannot write {desktop_entry.menu_entry_path()}", file=sys.stderr)

    for item in created:
        print(f"created: {item}")
    print(f"icon: {icon_target}")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if len(arguments) != 1:
        print("usage: python3 -m core.managers.install <target-dir>", file=sys.stderr)
        return 2
    if not desktop_entry.is_supported():
        print("error: desktop integration requires Linux", file=sys.stderr)
        return 1
    return install(Path(arguments[0]))


if __name__ == "__main__":
    sys.exit(main())
