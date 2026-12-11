# ==============================================================
# Smart 2FA Manager (Gui)
# https://github.com/smartlegionlab/smart-2fa-manager-desktop
# Copyright (c) 2026, Alexander Suvorov. All rights reserved.
# License: BSD 3-Clause
# ==============================================================
import html
from typing import Optional

from PyQt5.QtWidgets import QWidget

from core import __version__
from core.ui.documents import DocumentDialog, MarkdownDocument
from core.ui.theme import ThemeManager

APP_NAME = "Smart 2FA Manager"
APP_DESCRIPTION = "Offline TOTP manager with a local GPG-encrypted secret store."
AUTHOR = "Alexander Suvorov"
AUTHOR_URL = "https://github.com/smartlegionlab"
REPO_URL = "https://github.com/smartlegionlab/smart-2fa-manager-desktop"
LICENSE_NAME = "BSD 3-Clause"
LICENSE_URL = f"{REPO_URL}/blob/master/LICENSE"
DISCLAIMER_URL = f"{REPO_URL}/blob/master/DISCLAIMER.md"
SITE_URL = "https://smartlegionlab.github.io/projects/smart-2fa-manager-desktop.html"

HELP_TEXT = """# Overview

Smart 2FA Manager is a desktop client for time-based one-time passwords (TOTP,
RFC 6238). Secrets are kept in a local file encrypted with GPG symmetric
encryption; the code values are produced by `oathtool`. The application does not
open network connections at any point.

# Quick start

- On first start, set a master password. It is not stored anywhere.
- Add a service: enter a name and the base32 secret shown by the provider.
- The code column refreshes automatically on every new 30 second window.
- Copy the code with the row button, `Ctrl+C` or the code dialog.
- `Edit` changes the name, the secret or both. Renaming keeps the secret.
- Lock the storage with `Ctrl+L` when leaving the computer.

# Storage

| Path | Content |
|------|---------|
| `~/.2fa/secrets.gpg` | Encrypted secret store, mode `600` |
| `~/.2fa/backups/` | Encrypted backups, mode `600` |
| `~/.2fa` | Working directory, mode `700` |

The store is a plain text list of `service:secret` lines encrypted with
`gpg --symmetric --cipher-algo AES256`. The container carries the standard GPG
symmetric key packet with an iterated and salted S2K specifier and an
encrypted data packet protected with an MDC. Nothing in the file is specific to
this application, so any GPG implementation that supports AES256 and the
standard passphrase mode can open it.

The passphrase is delivered to GPG through the standard input stream
(`--passphrase-fd 0 --pinentry-mode loopback`). It never appears in the process
argument list, and no external pinentry agent is started.

# Compatibility with other clients

The same `~/.2fa/secrets.gpg` file is used by the bash, Python CLI and Android
versions of the ecosystem. All of them call the same GPG operation with the
same options, therefore a store created by one client opens in all the others
without conversion.

| Client | Repository |
|--------|------------|
| Bash | github.com/smartlegionlab/smart-2fa-manager-bash |
| Python CLI | github.com/smartlegionlab/smart-2fa-manager-cli |
| Android | github.com/smartlegionlab/smart-2fa-manager-android |

Removing the desktop application never removes `~/.2fa`. The uninstaller only
deletes user data with the explicit `--purge-data` flag, because the same
directory belongs to the other clients as well.

# Backups

- `Backup` writes a copy of the current store into `~/.2fa/backups/` with a
  timestamp in the file name, encrypted with the same master password.
- Backups are never modified in place; the newest file is listed first in the
  backup window.
- `Restore` decrypts a selected backup with the password typed in the dialog
  and rewrites `~/.2fa/secrets.gpg`. A different password is allowed: the store
  is re-encrypted with it.
- Deleting a backup file is permanent and does not touch the active store.

# QR codes

The QR dialog renders `otpauth://totp/<service>?secret=<secret>&issuer=Smart2FA`
using `qrencode`. If `qrencode` is not installed, the dialog shows the same URI
as text so it can be copied or entered manually into any authenticator.

# System dependencies

| Package | Purpose | Where it comes from |
|---------|---------|---------------------|
| `gpg` | Symmetric encryption and decryption of the store | Distribution package manager |
| `oathtool` | TOTP generation per RFC 6238 | Distribution package manager |
| `qrencode` | Optional, QR code rendering | Distribution package manager |
| `PyQt5` | Graphical interface | Python virtual environment |

`gpg`, `oathtool` and `qrencode` are standalone programs invoked as child
processes. They cannot be installed inside the Python environment without
breaking the file format shared with the other clients, therefore the installer
checks them with the distribution package manager and installs PyQt5 into a
virtual environment under `~/.local/share/smart-2fa-manager/venv`.

# Keyboard shortcuts

| Shortcut | Action |
|----------|--------|
| `Ctrl+N` | Add service |
| `Ctrl+R` or `F5` | Refresh all codes |
| `Ctrl+C` | Copy the code of the selected row |
| `Ctrl+G` | Open the code dialog |
| `Ctrl+Q` | Show the QR code |
| `Del` | Delete the selected service |
| `Ctrl+B` | Backups |
| `Ctrl+Shift+R` | Restore from a backup |
| `Ctrl+L` | Lock the storage |
| `Ctrl+E` | Exit |
| `Ctrl+/` | This help |
| `F1` | About |

# Daily use

- `Edit` opens the same dialog as `Add service`. The name field is editable, so a
  service can be renamed without losing its secret. A name that already belongs
  to another service is rejected.
- Names follow one rule everywhere: lower case with underscores instead of
  spaces. The desktop, bash, Python CLI and Android clients share it, so a
  renamed service stays portable.
- Names are normalized to lower case with underscores instead of spaces, the
  same rule as the other clients of the ecosystem.
- `Refresh now` regenerates every code immediately; it is not required, because
  the codes are regenerated on every window boundary anyway.
- The `Backup` window lists the encrypted backups with creation time and size
  and allows deleting obsolete files.

# Troubleshooting

- `Wrong password or corrupted storage` means GPG rejected the passphrase. A
  forgotten master password cannot be recovered; restore a backup instead.
- `Failed to generate code` means `oathtool` is missing or the secret is not a
  valid base32 string.
- If the application does not appear in the menu after `install.sh`, run
  `update-desktop-database ~/.local/share/applications` in a terminal.
- On GNOME the desktop shortcut must be trusted once: right click the file and
  choose `Allow Launching`.
"""


class AboutContent:

    def about_html(self) -> str:
        colors = ThemeManager.colors()
        author = html.escape(AUTHOR)
        return f"""
        <div style="color: {colors['fg_light']};">
        <h2 style="color: {colors['selection']}; margin-bottom: 4px;">{html.escape(APP_NAME)}</h2>
        <p style="color: {colors['fg_medium']}; margin-top: 0;">
            Version {html.escape(__version__)} | {html.escape(LICENSE_NAME)} license
        </p>
        <p style="color: {colors['fg_light']};">
            {html.escape(APP_DESCRIPTION)} Codes are generated locally by
            <code>oathtool</code> from secrets stored in a GPG-encrypted file shared with
            the bash, Python CLI and Android clients of the same ecosystem.
        </p>
        <h3 style="color: {colors['accent_green']}; font-size: 14px;">Capabilities</h3>
        <ul style="color: {colors['fg_light']};">
            <li>Local TOTP generation for an unlimited number of services</li>
            <li>AES256 GPG symmetric storage in <code>~/.2fa/secrets.gpg</code></li>
            <li>Encrypted backups with restore to a new master password</li>
            <li>QR code export in <code>otpauth</code> format</li>
            <li>Light, dark and system themes</li>
            <li>Desktop entry, launcher and application menu integration</li>
        </ul>
        <h3 style="color: {colors['accent_green']}; font-size: 14px;">Environment</h3>
        <table cellspacing="0" cellpadding="4" width="100%"
               style="border: 1px solid {colors['border']};">
            <tr>
                <td style="color: {colors['fg_medium']}; width: 38%;">Language</td>
                <td style="color: {colors['fg_light']};">Python 3.9 or newer</td>
            </tr>
            <tr>
                <td style="color: {colors['fg_medium']};">Interface</td>
                <td style="color: {colors['fg_light']};">PyQt5 5.15</td>
            </tr>
            <tr>
                <td style="color: {colors['fg_medium']};">Cryptography</td>
                <td style="color: {colors['fg_light']};">GnuPG, AES256 symmetric, S2K iterated and salted</td>
            </tr>
            <tr>
                <td style="color: {colors['fg_medium']};">TOTP</td>
                <td style="color: {colors['fg_light']};">oathtool, RFC 6238, 30 s window, 6 digits</td>
            </tr>
            <tr>
                <td style="color: {colors['fg_medium']};">Network</td>
                <td style="color: {colors['fg_light']};">Not used</td>
            </tr>
            <tr>
                <td style="color: {colors['fg_medium']};">Repository</td>
                <td style="color: {colors['fg_light']};">{html.escape(REPO_URL)}</td>
            </tr>
            <tr>
                <td style="color: {colors['fg_medium']};">Website</td>
                <td style="color: {colors['fg_light']};">
                    <a href="{html.escape(SITE_URL)}"
                       style="color: {colors['selection']};">{html.escape(SITE_URL)}</a>
                </td>
            </tr>
        </table>
        <h3 style="color: {colors['accent_green']}; font-size: 14px;">Author</h3>
        <p style="color: {colors['fg_light']};">
            <a href="{html.escape(AUTHOR_URL)}"
               style="color: {colors['selection']};">{author}</a>
        </p>
        <p style="color: {colors['fg_medium']}; font-size: 11px;">
            The software is distributed as is, without warranty of any kind. See the
            disclaimer in the repository for the complete terms.
        </p>
        </div>
        """


class HelpContent:

    def __init__(self, text: Optional[str] = None) -> None:
        self._text = text if text is not None else HELP_TEXT
        self._html: Optional[str] = None

    def help_html(self) -> str:
        if self._html is None:
            self._html = MarkdownDocument(self._text).to_html()
        return self._html


def about_dialog(parent: Optional[QWidget] = None) -> DocumentDialog:
    return DocumentDialog(
        f"About {APP_NAME}",
        AboutContent().about_html(),
        [
            ("Website", SITE_URL),
            ("Repository", REPO_URL),
            ("Author", AUTHOR_URL),
            ("License", LICENSE_URL),
        ],
        parent,
    )


def help_dialog(parent: Optional[QWidget] = None) -> DocumentDialog:
    return DocumentDialog(
        f"{APP_NAME} Help",
        HelpContent().help_html(),
        [("Repository", REPO_URL), ("Disclaimer", DISCLAIMER_URL)],
        parent,
    )
