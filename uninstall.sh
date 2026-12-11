#!/bin/bash
# ==============================================================
# Smart 2FA Manager (Desktop) uninstaller
# https://github.com/smartlegionlab/smart-2fa-manager-desktop
# ==============================================================
set -u

APP_ID="smart-2fa-manager"
APP_NAME="Smart 2FA Manager"
INSTALL_DIR="$HOME/.local/share/$APP_ID"
LAUNCHER="$HOME/.local/bin/$APP_ID"
APPS_DIR="$HOME/.local/share/applications"
MENU_ENTRY="$APPS_DIR/$APP_ID.desktop"
STORE_DIR="$HOME/.2fa"

PURGE_DATA=0
ASSUME_YES=0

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

usage() {
    cat <<USAGE
Usage: uninstall.sh [--purge-data] [--yes]

  --purge-data  remove the shared secret store in \$HOME/.2fa as well
  --yes         skip the interactive confirmation for --purge-data
USAGE
}

while [ "$#" -gt 0 ]; do
    case "$1" in
        --purge-data) PURGE_DATA=1 ;;
        --yes|-y)     ASSUME_YES=1 ;;
        -h|--help)    usage; exit 0 ;;
        *) error "Unknown option: $1"; usage; exit 2 ;;
    esac
    shift
done

desktop_dir() {
    xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop"
}

desktop_entry() {
    echo "$(desktop_dir)/$APP_ID.desktop"
}

banner() {
    printf '\n'
    printf '%b\n' "${BOLD}${RED}==========================================${NC}"
    printf '%b\n' "${BOLD}${RED}  $APP_NAME - Uninstaller${NC}"
    printf '%b\n' "${BOLD}${RED}==========================================${NC}"
    printf '\n'
}

remove_path() {
    local target="$1"
    if [ -e "$target" ]; then
        rm -rf "$target"
        info "Removed: $target"
    else
        warn "Not found: $target"
    fi
}

stop_instances() {
    step "Stopping running instances"
    pkill -f "$INSTALL_DIR/app.py" >/dev/null 2>&1 || true
    pkill -f "$LAUNCHER" >/dev/null 2>&1 || true
}

remove_application() {
    step "Removing application files"
    remove_path "$INSTALL_DIR"
}

remove_launcher() {
    step "Removing launcher"
    remove_path "$LAUNCHER"
}

remove_entries() {
    step "Removing desktop entries"
    remove_path "$MENU_ENTRY"
    remove_path "$(desktop_entry)"
    if command -v update-desktop-database >/dev/null 2>&1; then
        update-desktop-database "$APPS_DIR" >/dev/null 2>&1 || true
    fi
}

confirm_purge() {
    if [ "$ASSUME_YES" = "1" ]; then
        return 0
    fi
    printf '\n'
    warn "$STORE_DIR is shared with the bash, CLI and Android clients."
    warn "Removing it deletes every secret and every encrypted backup."
    printf 'Type DELETE to confirm: '
    local answer
    read -r answer
    [ "$answer" = "DELETE" ]
}

purge_data() {
    step "Removing user data"
    if [ ! -d "$STORE_DIR" ]; then
        warn "Not found: $STORE_DIR"
        return 0
    fi
    if confirm_purge; then
        remove_path "$STORE_DIR"
    else
        warn "User data was kept in $STORE_DIR"
    fi
}

report() {
    printf '\n'
    info "Uninstallation complete."
    if [ -d "$STORE_DIR" ]; then
        printf '  Secrets and backups remain in %s\n' "$STORE_DIR"
        printf '  Run this script with --purge-data to remove them.\n'
    fi
    printf '\n'
}

main() {
    banner
    printf 'Will remove:\n'
    printf '  Application:  %s\n' "$INSTALL_DIR"
    printf '  Launcher:     %s\n' "$LAUNCHER"
    printf '  Menu entry:   %s\n' "$MENU_ENTRY"
    printf '  Desktop:      %s\n' "$(desktop_entry)"
    printf '\n'
    if [ "$PURGE_DATA" = "1" ]; then
        printf '%b\n' "${RED}Secret store and backups will be removed: $STORE_DIR${NC}"
    else
        printf '%b\n' "${GREEN}Secret store is not touched: $STORE_DIR${NC}"
    fi
    printf '\n'
    stop_instances
    remove_application
    remove_launcher
    remove_entries
    if [ "$PURGE_DATA" = "1" ]; then
        purge_data
    fi
    report
}

main "$@"
