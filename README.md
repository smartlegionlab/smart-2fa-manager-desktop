# Smart 2FA Manager (Desktop)

**Offline, independent TOTP 2FA manager for Linux with graphical interface.**

[![GitHub top language](https://img.shields.io/github/languages/top/smartlegionlab/smart-2fa-manager-desktop)](https://github.com/smartlegionlab/smart-2fa-manager-desktop)
[![GitHub license](https://img.shields.io/github/license/smartlegionlab/smart-2fa-manager-desktop)](https://github.com/smartlegionlab/smart-2fa-manager-desktop/blob/master/LICENSE)
[![GitHub release](https://img.shields.io/github/v/release/smartlegionlab/smart-2fa-manager-desktop)](https://github.com/smartlegionlab/smart-2fa-manager-desktop/)
[![GitHub stars](https://img.shields.io/github/stars/smartlegionlab/smart-2fa-manager-desktop?style=social)](https://github.com/smartlegionlab/smart-2fa-manager-desktop/stargazers)
[![GitHub forks](https://img.shields.io/github/forks/smartlegionlab/smart-2fa-manager-desktop?style=social)](https://github.com/smartlegionlab/smart-2fa-manager-desktop/network/members)

No cloud, no phone required. Secrets are stored locally, codes are generated
offline, backups are encrypted, and secrets can be exported to Google
Authenticator or any other RFC 6238 client through QR codes.

**By using this software, you agree to the full disclaimer terms.**

Software provided "AS IS" without warranty. You assume all risks. See
[DISCLAIMER.md](DISCLAIMER.md).

## Interface

![Main Interface](https://github.com/smartlegionlab/smart-2fa-manager-desktop/raw/master/data/images/logo.png?v=1.4.1)

## Architecture

| Layer        | Module                           | Responsibility                                                   |
|--------------|----------------------------------|------------------------------------------------------------------|
| Entry point  | `app.py`                         | Creates `QApplication`, applies the theme, opens the main window |
| Window       | `core/main_window.py`            | Services table, code window timer, menu, shortcuts               |
| Secrets      | `core/managers/totp_manager.py`  | GPG store, backups, `oathtool` invocation                        |
| Unlock guard | `core/managers/unlock_guard.py`  | Failed-attempt counter, cooldown, persisted state                |
| Desktop      | `core/managers/desktop_entry.py` | `.desktop` files, launcher command, icon path                    |
| Theme        | `core/ui/theme.py`               | Palette, stylesheet, light/dark/system modes                     |
| Widgets      | `core/ui/widgets.py`             | Buttons, statistics bar, section headers                         |
| Icon         | `core/ui/icons.py`               | Vector icon rendered with `QPainter` at any size                 |
| Documents    | `core/ui/documents.py`           | Markdown to HTML renderer, document dialog                       |
| Dialogs      | `core/dialogs/`                  | Init, unlock, add, code, QR, backup, restore, desktop entry      |

## Installation

### System dependencies

| Package                   | Purpose                                           | Installed by                            |
|---------------------------|---------------------------------------------------|-----------------------------------------|
| `gpg` (GnuPG)             | Encryption and decryption of `~/.2fa/secrets.gpg` | Distribution package manager            |
| `oathtool` (OATH Toolkit) | TOTP generation per RFC 6238                      | Distribution package manager            |
| `qrencode`                | QR code rendering, optional                       | Distribution package manager            |
| `PyQt5`                   | Graphical interface                               | `install.sh` into a virtual environment |

```bash
# Arch Linux
sudo pacman -S gnupg oath-toolkit qrencode

# Debian/Ubuntu
sudo apt install gpg oathtool qrencode

# Fedora/RHEL
sudo dnf install gnupg2 oathtool qrencode
```

`gpg`, `oathtool` and `qrencode` are standalone executables invoked as child
processes. They are not Python packages and cannot be installed into a virtual
environment. Qt itself is installed into the virtual environment, so the system
Python does not need PyQt5.

### Installer

Requirements: `python3` 3.9 or newer, `git` or `curl`, and a Linux desktop with
`.desktop` support.

#### One-command install

```bash
curl -fsSL https://raw.githubusercontent.com/smartlegionlab/smart-2fa-manager-desktop/master/install.sh | bash
```

#### Install from a cloned repository

```bash
git clone https://github.com/smartlegionlab/smart-2fa-manager-desktop.git
cd smart-2fa-manager-desktop
./install.sh
```

Both forms run the same steps. The cloned checkout installs from the local copy;
the piped form downloads the script and clones the repository into a temporary
directory that is removed after installation.

The installer performs these steps:

1. Checks `python3` (3.9 or newer) and the system programs listed above.
2. Copies the application, including `data/icons/icon.png`, to
   `~/.local/share/smart-2fa-manager`.
3. Creates a virtual environment in `~/.local/share/smart-2fa-manager/venv`
   and installs `requirements.txt` into it.
4. Writes the launcher `~/.local/bin/smart-2fa-manager`.
5. Writes the menu entry `~/.local/share/applications/smart-2fa-manager.desktop`
   with `Icon` pointing to the shipped `data/icons/icon.png` and `Path` set to
   the installation directory. A generated PNG is used when the shipped file is
   missing, and the system theme icon is used as a last resort.
6. Optionally creates a desktop shortcut when
   `SMART_2FA_CREATE_DESKTOP_SHORTCUT=1` is set before the run.

#### Desktop shortcut (opt-in)

By default no Desktop shortcut is created. To create one during a piped install,
pass `SMART_2FA_CREATE_DESKTOP_SHORTCUT=1` to **bash**, which is on the right side
of the pipeline:

```bash
curl -fsSL https://raw.githubusercontent.com/smartlegionlab/smart-2fa-manager-desktop/master/install.sh | SMART_2FA_CREATE_DESKTOP_SHORTCUT=1 bash
```

Or export the variable first and run the normal installer:

```bash
export SMART_2FA_CREATE_DESKTOP_SHORTCUT=1
curl -fsSL https://raw.githubusercontent.com/smartlegionlab/smart-2fa-manager-desktop/master/install.sh | bash
```

For a local checkout:

```bash
SMART_2FA_CREATE_DESKTOP_SHORTCUT=1 ./install.sh
```

> **Note:** `SMART_2FA_CREATE_DESKTOP_SHORTCUT=1 curl ... | bash` does **not**
> work. In a shell pipeline an environment variable prefix applies to the command
> on the left side of the pipe, so it reaches `curl`, not `bash`. Pass it to
> `bash` directly or export it beforehand.

Start the application with `smart-2fa-manager` or from the application menu.

### Manual run without the installer

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
QT_QPA_PLATFORM=offscreen .venv/bin/python -m core.managers.install .   # optional icon and menu entry
.venv/bin/python app.py
```

### Uninstall

From a cloned repository:

```bash
./uninstall.sh                # removes the application, launcher, menu entry and desktop shortcut
./uninstall.sh --purge-data   # additionally removes ~/.2fa
```

After a piped install the local script is not available, so use the published
copy:

```bash
curl -fsSL https://raw.githubusercontent.com/smartlegionlab/smart-2fa-manager-desktop/master/uninstall.sh | bash

curl -fsSL https://raw.githubusercontent.com/smartlegionlab/smart-2fa-manager-desktop/master/uninstall.sh | bash -s -- --purge-data --yes
```

The secret store `~/.2fa` is shared with the bash, Python CLI and Android
clients, so `--purge-data` requires the word `DELETE` typed in the terminal.
Pass `--yes` to skip the confirmation in a scripted run. The `--yes` flag is
required in the piped form because a prompt cannot read from the pipeline.

## Usage

1. On first start, set a master password. It is not stored on disk.
2. Add a service: enter a name and the base32 secret, or paste a complete
   `otpauth://` URI into the secret field.
3. The code column refreshes automatically on every new 30 second window.
4. Use the row buttons, `Ctrl+C` or the code dialog to copy a code. Copied
   values are removed from the clipboard after 30 seconds.
5. `Edit` changes the name, the secret or both. Renaming keeps the secret.
6. `Lock` (`Ctrl+L`) clears the decrypted secrets from memory.
7. Three wrong master passwords close the application. The next attempts are
   blocked for 60 seconds after the third failure.

### Commands

| Button        | Description                                                       |
|---------------|-------------------------------------------------------------------|
| `Add service` | Add a new TOTP service                                            |
| `Refresh now` | Regenerate all codes immediately                                  |
| `Lock`        | Clear the decrypted store from memory                             |
| `Backup`      | Open the backup window: create, list and delete encrypted backups |
| `Restore`     | Restore the store from an encrypted backup                        |

### Table actions

| Button   | Description                                              |
|----------|----------------------------------------------------------|
| `Copy`   | Copy the current code to the clipboard                   |
| `Code`   | Show the code in a dialog with the remaining window time |
| `QR`     | Show the `otpauth` QR code and URI                       |
| `Edit`   | Change the name and the secret of the selected service   |
| `Delete` | Remove the service from the store                        |

### Service names

Names are normalized to lower case, spaces become underscores. This is the same
rule used by the bash, Python CLI and Android clients, so a renamed service stays
portable between them. A rename keeps the secret and is rejected when the target
name already exists. Colons and control characters are rejected because the
storage format uses `service:secret` lines. A colon inside an `otpauth://` label
(`Google:user@example.com`) is converted to an underscore.

### Keyboard shortcuts

| Shortcut       | Action                            |
|----------------|-----------------------------------|
| `Ctrl+N`       | Add service                       |
| `Ctrl+R`, `F5` | Refresh all codes                 |
| `Ctrl+C`       | Copy the code of the selected row |
| `Ctrl+G`       | Open the code dialog              |
| `Ctrl+Q`       | Show the QR code                  |
| `Del`          | Delete the selected service       |
| `Ctrl+B`       | Backups                           |
| `Ctrl+Shift+R` | Restore from a backup             |
| `Ctrl+L`       | Lock the storage                  |
| `Ctrl+E`       | Exit                              |
| `Ctrl+/`       | Help                              |
| `F1`           | About                             |

## Desktop integration

`File -> Desktop Integration` writes and removes `.desktop` files from inside
the application:

- **Application menu**: `~/.local/share/applications/smart-2fa-manager.desktop`
- **Desktop**: `<desktop directory>/smart-2fa-manager.desktop`
- `Exec` runs the Python interpreter of the current process followed by the
  entry point of the running copy, both in quotes. In a checkout this is
  `.venv/bin/python /path/to/project/app.py`. The virtual environment
  interpreter is written as is: its symbolic link is not resolved to the system
  Python.
- `Icon` points to `data/icons/icon.png` of the running copy. The installed
  icon, a generated PNG and the system theme icon are fallbacks in that order.
- `Path` sets the working directory to the root of the running copy: the project
  root for a checkout and `~/.local/share/smart-2fa-manager` for an installed
  copy. The process no longer depends on the directory chosen by the desktop
  environment.
- Creating an entry overwrites an existing file with the same name, so stale or
  broken shortcuts can be recreated directly from this dialog.
- Every file created this way contains `X-Smart-2FA-Manager-Generated=true` and
  is removed by `uninstall.sh`.
- After the menu entry is written, the application runs
  `update-desktop-database` when the tool is available.
- On GNOME the desktop shortcut must be trusted once: right click the file and
  choose `Allow Launching`. The file mode is `755`.

## Storage

```
~/.2fa/
├── secrets.gpg                    # encrypted store, mode 600
├── .unlock_attempts               # failed-attempt state, mode 600, removed on success
└── backups/
    └── secrets.2026-04-06_14-30-00.gpg   # encrypted backup, mode 600
```

The directory `~/.2fa` has mode `700`, the files have mode `600`. These modes
are re-applied at application start for existing files as well.

### Storage format

The plaintext content is a sorted list of `service:secret` lines:

```
aws:JBSWY3DPEHPK3PXP
github:GEZDGNBVGY3TQOJQ
```

The file is produced by the equivalent of the command below. At runtime the
application writes to a temporary file in the same directory with mode `600` and
renames it over the target, so a failure never truncates the previous store:

```bash
gpg --batch --yes --pinentry-mode loopback --passphrase-fd 0 \
    --no-tty --symmetric --cipher-algo AES256 \
    --output ~/.2fa/secrets.gpg
```

The result is a standard OpenPGP container: a symmetric key packet with an
iterated and salted S2K specifier and an AES256 encrypted data packet protected
with an MDC. The format does not depend on this application. A store created by
the desktop client opens in the bash, Python CLI and Android clients of the
ecosystem, and vice versa, without conversion.

The passphrase is written to the standard input of `gpg`
(`--passphrase-fd 0`) and never appears in the process argument list, so it
cannot be read from `/proc/<pid>/cmdline` by other local processes. The
`--pinentry-mode loopback` option prevents `gpg` from starting an external
pinentry agent in a graphical session.

## How it works

- Codes are generated by `oathtool --totp -b -`: HMAC-based TOTP per RFC 6238,
  30 second period, 6 digits, base32 secret. The secret is written to standard
  input and does not appear in the process argument list.
- A `QTimer` with a 250 ms interval updates only the countdown. Codes are
  regenerated once per 30 second window, not on every tick.
- Every change of the service list rewrites the whole encrypted store.
- Backups are immutable files with a timestamp in the name. Restore decrypts a
  selected backup and re-encrypts the store with the password typed in the
  dialog, which allows a password change by restoring with a new one.
- No network connection is opened at any point.

## Security notes

- The master password is not written to disk. It is kept in memory for the
  lifetime of the unlocked window and cleared on lock and on exit.
- The decrypted store exists in memory only while the window is unlocked.
- `~/.2fa` is created with mode `700`; `secrets.gpg`, backups and the
  failed-attempt state are written with mode `600`.
- The passphrase is passed through a pipe, not through the argument list. TOTP
  secrets are passed to `oathtool` and `qrencode` through standard input for the
  same reason.
- Every change of `secrets.gpg` is written to a temporary file and moved into
  place atomically. A failed encryption does not destroy the previous store.
- Three wrong master passwords close the application. The failure count and the
  timestamp are stored in `~/.2fa/.unlock_attempts`; a new attempt is refused
  for 60 seconds after the third failure. The state is removed after a
  successful unlock.
- Clipboard content is cleared automatically after 30 seconds if it still holds
  the value copied by the application. Clipboard managers may keep their own
  history, so treat the clipboard as public.
- The attempt limit protects only the graphical interface. A local copy of
  `secrets.gpg` can be attacked offline, so use a long master password and full
  disk encryption.
- A forgotten master password cannot be recovered. Keep an encrypted backup in
  a separate location.

## Ecosystem

- **Bash:** [smart-2fa-manager-bash](https://github.com/smartlegionlab/smart-2fa-manager-bash)
- **Python CLI:** [smart-2fa-manager-cli](https://github.com/smartlegionlab/smart-2fa-manager-cli)
- **Android:** [smart-2fa-manager-android](https://github.com/smartlegionlab/smart-2fa-manager-android)

Migration between the clients requires no conversion: point the client at the
existing `~/.2fa/secrets.gpg` and enter the same master password.

## Requirements

- Linux with a desktop environment that supports `.desktop` files
- Python 3.9 or newer
- PyQt5 5.15 (installed into the virtual environment)
- GnuPG 2.x
- OATH Toolkit (`oathtool`)
- qrencode (optional)

## Author and repository

- **Author:** [@smartlegionlab](https://github.com/smartlegionlab/)
- **Repository:** [smartlegionlab/smart-2fa-manager-desktop](https://github.com/smartlegionlab/smart-2fa-manager-desktop)
- **License:** [BSD 3-Clause](LICENSE)
