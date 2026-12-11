#!/bin/bash
# ==============================================================
# Smart 2FA Manager (Desktop) installer
# https://github.com/smartlegionlab/smart-2fa-manager-desktop
# ==============================================================
set -u

REPO_URL="https://github.com/smartlegionlab/smart-2fa-manager-desktop.git"
APP_ID="smart-2fa-manager"
APP_NAME="Smart 2FA Manager"
INSTALL_DIR="$HOME/.local/share/$APP_ID"
VENV_DIR="$INSTALL_DIR/venv"
BIN_DIR="$HOME/.local/bin"
LAUNCHER="$BIN_DIR/$APP_ID"
APPS_DIR="$HOME/.local/share/applications"
MENU_ENTRY="$APPS_DIR/$APP_ID.desktop"
ICON_FILE="$INSTALL_DIR/icon.png"
STORE_DIR="$HOME/.2fa"

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
BOLD='\033[1m'
NC='\033[0m'

info()  { printf '%b\n' "${GREEN}==>${NC} $*"; }
warn()  { printf '%b\n' "${YELLOW}==>${NC} $*"; }
error() { printf '%b\n' "${RED}==>${NC} $*" >&2; }
step()  { printf '%b\n' "${BOLD}${BLUE}[*]${NC} $*"; }

abort() {
    error "$*"
    exit 1
}

banner() {
    printf '\n'
    printf '%b\n' "${BOLD}${GREEN}==========================================${NC}"
    printf '%b\n' "${BOLD}${GREEN}  $APP_NAME - Installer${NC}"
    printf '%b\n' "${BOLD}${GREEN}==========================================${NC}"
    printf '\n'
}

check_python() {
    step "Checking Python"
    command -v python3 >/dev/null 2>&1 || abort "python3 is not installed"
    local version
    version="$(python3 --version 2>&1)"
    info "Found $version"
    local ok
    ok="$(python3 -c 'import sys; print(1 if sys.version_info >= (3, 9) else 0)')"
    [ "$ok" = "1" ] || abort "Python 3.9 or newer is required"
}

check_runtime() {
    step "Checking system dependencies"
    local missing=()
    for tool in gpg oathtool; do
        if ! command -v "$tool" >/dev/null 2>&1; then
            missing+=("$tool")
        else
            info "$tool found: $(command -v "$tool")"
        fi
    done
    if command -v qrencode >/dev/null 2>&1; then
        info "qrencode found: $(command -v qrencode)"
    else
        warn "qrencode not found, the QR dialog will show the otpauth URI as text"
    fi
    if [ "${#missing[@]}" -gt 0 ]; then
        error "Missing system programs: ${missing[*]}"
        printf '%b\n' "Install them with the distribution package manager:"
        printf '%b\n' "  Arch:          sudo pacman -S gnupg oath-toolkit qrencode"
        printf '%b\n' "  Debian/Ubuntu: sudo apt install gpg oathtool qrencode"
        printf '%b\n' "  Fedora:        sudo dnf install gnupg2 oathtool qrencode"
        printf '%b\n' ""
        printf '%b\n' "These programs cannot be installed into the Python environment:"
        printf '%b\n' "the secret store is a GPG container shared with the bash, CLI and"
        printf '%b\n' "Android clients, so the same GPG binary format is required."
        exit 1
    fi
}

resolve_source() {
    local source_dir
    source_dir="$(cd "$(dirname "$0")" 2>/dev/null && pwd || true)"
    if [ -n "$source_dir" ] && [ -f "$source_dir/app.py" ] && [ -d "$source_dir/core" ]; then
        cd "$source_dir" || abort "Cannot enter $source_dir"
        info "Using local source: $source_dir"
        git rev-parse --short HEAD 2>/dev/null | sed 's/^/    revision: /'
    else
        step "Cloning repository"
        source_dir="$(mktemp -d)"
        if command -v git >/dev/null 2>&1; then
            git clone --depth 1 "$REPO_URL" "$source_dir" >/dev/null 2>&1 \
                || abort "git clone failed"
        else
            curl -fsSL "$REPO_URL/archive/refs/heads/master.tar.gz" \
                | tar -xz -C "$source_dir" --strip-components=1 \
                || abort "download failed"
        fi
        cd "$source_dir" || abort "Cannot enter $source_dir"
        info "Source prepared in $source_dir"
        TEMP_SOURCE="$source_dir"
    fi
}

cleanup_source() {
    if [ -n "${TEMP_SOURCE:-}" ] && [ -d "${TEMP_SOURCE:-}" ]; then
        rm -rf "$TEMP_SOURCE"
    fi
}

install_files() {
    step "Installing application files"
    rm -rf "$INSTALL_DIR"
    mkdir -p "$INSTALL_DIR"
    cp app.py "$INSTALL_DIR/"
    cp -r core "$INSTALL_DIR/"
    for name in README.md LICENSE DISCLAIMER.md requirements.txt; do
        [ -f "$name" ] && cp "$name" "$INSTALL_DIR/"
    done
    chmod 755 "$INSTALL_DIR"
    info "Installed to $INSTALL_DIR"
}

install_integration() {
    step "Generating icon and menu entry"
    ( cd "$INSTALL_DIR" && QT_QPA_PLATFORM=offscreen "$VENV_DIR/bin/python" \
        -m core.managers.install "$INSTALL_DIR" ) || warn "Desktop integration failed"
    if [ -f "$ICON_FILE" ]; then
        info "Icon: $ICON_FILE"
    else
        warn "Icon was not generated, the system theme icon will be used"
    fi
}

install_venv() {
    step "Creating virtual environment"
    python3 -m venv "$VENV_DIR" || abort "venv creation failed"
    "$VENV_DIR/bin/pip" install --quiet --upgrade pip
    "$VENV_DIR/bin/pip" install --quiet -r "$INSTALL_DIR/requirements.txt" \
        || abort "dependency installation failed"
    "$VENV_DIR/bin/python" -c "import PyQt5.QtWidgets" \
        || abort "PyQt5 is not importable inside the virtual environment"
    info "PyQt5 installed into $VENV_DIR"
}

install_launcher() {
    step "Creating launcher"
    mkdir -p "$BIN_DIR"
    cat > "$LAUNCHER" <<LAUNCHER_ENTRY
#!/bin/sh
cd "$INSTALL_DIR" || exit 1
exec "$VENV_DIR/bin/python" "$INSTALL_DIR/app.py" "\$@"
LAUNCHER_ENTRY
    chmod 755 "$LAUNCHER"
    info "Launcher: $LAUNCHER"
    case ":$PATH:" in
        *":$BIN_DIR:"*) info "$BIN_DIR is in PATH" ;;
        *) warn "$BIN_DIR is not in PATH, start the application with $LAUNCHER" ;;
    esac
}

install_menu_entry() {
    step "Registering application menu entry"
    mkdir -p "$APPS_DIR"
    cat > "$MENU_ENTRY" <<DESKTOP_ENTRY
[Desktop Entry]
X-Smart-2FA-Manager-Generated=true
Type=Application
Version=1.0
Name=$APP_NAME
Comment=Offline TOTP manager with a local encrypted store
Exec=$LAUNCHER
Icon=$ICON_FILE
Terminal=false
StartupNotify=true
Categories=Utility;Security;
Keywords=2fa;totp;otp;authenticator;security;
DESKTOP_ENTRY
    chmod 755 "$MENU_ENTRY"
    if command -v update-desktop-database >/dev/null 2>&1; then
        update-desktop-database "$APPS_DIR" >/dev/null 2>&1 || true
    fi
    info "Menu entry: $MENU_ENTRY"

    if [ "${SMART_2FA_CREATE_DESKTOP_SHORTCUT:-0}" = "1" ]; then
        local desktop_dir
        desktop_dir="$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")"
        if [ -d "$desktop_dir" ]; then
            cp "$MENU_ENTRY" "$desktop_dir/$APP_ID.desktop"
            chmod 755 "$desktop_dir/$APP_ID.desktop"
            info "Desktop shortcut: $desktop_dir/$APP_ID.desktop"
        fi
    fi
}

report() {
    printf '\n'
    printf '%b\n' "${BOLD}${GREEN}==========================================${NC}"
    printf '%b\n' "${BOLD}${GREEN}  Installation complete${NC}"
    printf '%b\n' "${BOLD}${GREEN}==========================================${NC}"
    printf '%s\n' ""
    printf '  Application:   %s\n' "$INSTALL_DIR"
    printf '  Virtual env:   %s\n' "$VENV_DIR"
    printf '  Launcher:      %s\n' "$LAUNCHER"
    printf '  Menu entry:    %s\n' "$MENU_ENTRY"
    printf '  Secret store:  %s\n' "$STORE_DIR"
    printf '%s\n' ""
    printf '  Start: %s\n' "$APP_ID"
    printf '  Or:    application menu -> "%s"\n' "$APP_NAME"
    printf '%s\n' ""
    printf '  Uninstall: %s/uninstall.sh\n' "$(pwd)"
    printf '  Remove user data as well: uninstall.sh --purge-data\n'
    printf '%s\n' ""
}

main() {
    TEMP_SOURCE=""
    trap cleanup_source EXIT
    banner
    check_python
    resolve_source
    check_runtime
    install_files
    install_venv
    install_launcher
    install_integration
    install_menu_entry
    report
}

main "$@"
