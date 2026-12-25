# ==============================================================
# Smart 2FA Manager (Gui)
# https://github.com/smartlegionlab/smart-2fa-manager-desktop
# Copyright (c) 2026, Alexander Suvorov. All rights reserved.
# License: BSD 3-Clause
# ==============================================================
import os
import subprocess
import tempfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

CONFIG_DIR = Path.home() / ".2fa"
SECRETS_ENC = CONFIG_DIR / "secrets.gpg"
BACKUP_DIR = CONFIG_DIR / "backups"

GPG_BINARY = "gpg"
OATH_BINARY = "oathtool"

GPG_COMMON_ARGS = (
    "--batch",
    "--yes",
    "--pinentry-mode",
    "loopback",
    "--passphrase-fd",
    "0",
    "--no-tty",
)

GPG_CIPHER_ARGS = ("--symmetric", "--cipher-algo", "AES256")

STORE_FILE_MODE = 0o600
STORE_DIR_MODE = 0o700

GPG_TIMEOUT_SECONDS = 30
PROCESS_TIMEOUT_SECONDS = 10

TOTP_PERIOD = 30


class TOTPError(RuntimeError):
    pass


@dataclass(frozen=True)
class BackupEntry:
    path: Path
    created_at: datetime
    size: int

    @property
    def short_name(self) -> str:
        return self.path.name

    @property
    def created_label(self) -> str:
        return self.created_at.strftime("%Y-%m-%d %H:%M:%S")

    @property
    def size_label(self) -> str:
        if self.size < 1024:
            return f"{self.size} B"
        return f"{self.size / 1024.0:.1f} KiB"


def dependency_state() -> Dict[str, bool]:
    state: Dict[str, bool] = {}
    for binary, name in ((GPG_BINARY, "gpg"), (OATH_BINARY, "oathtool")):
        found = False
        for directory in os.environ.get("PATH", "").split(os.pathsep):
            if not directory:
                continue
            candidate = Path(directory) / binary
            if candidate.is_file() and os.access(candidate, os.X_OK):
                found = True
                break
        state[name] = found
    return state


def _run_gpg(arguments: List[str], password: str,
             payload: Optional[str] = None) -> subprocess.CompletedProcess:
    command = [GPG_BINARY, *GPG_COMMON_ARGS, *arguments]
    try:
        return subprocess.run(
            command,
            input=(password + "\n" + (payload or "")),
            capture_output=True,
            text=True,
            timeout=GPG_TIMEOUT_SECONDS,
        )
    except FileNotFoundError as error:
        raise TOTPError("gpg is not installed") from error
    except subprocess.TimeoutExpired as error:
        raise TOTPError("gpg timed out") from error
    except OSError as error:
        raise TOTPError("gpg could not be started") from error


def _encrypt(text: str, password: str, target: Path) -> None:
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True, mode=STORE_DIR_MODE)
    descriptor, temporary = tempfile.mkstemp(
        dir=str(target.parent), prefix=".tmp-", suffix=".gpg"
    )
    os.close(descriptor)
    try:
        os.chmod(temporary, STORE_FILE_MODE)
        result = _run_gpg(
            [*GPG_CIPHER_ARGS, "--output", temporary],
            password,
            text,
        )
        if result.returncode != 0:
            message = (result.stderr or "").strip().splitlines()
            raise TOTPError(message[-1] if message else "encryption failed")
        os.chmod(temporary, STORE_FILE_MODE)
        os.replace(temporary, target)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def _decrypt(source: Path, password: str) -> Optional[str]:
    try:
        result = _run_gpg(["--decrypt", str(source)], password)
    except TOTPError:
        return None
    if result.returncode != 0:
        return None
    return result.stdout


class TOTPManager:

    def __init__(self) -> None:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True, mode=STORE_DIR_MODE)
        BACKUP_DIR.mkdir(parents=True, exist_ok=True, mode=STORE_DIR_MODE)
        self._harden_permissions()
        self._password: Optional[str] = None

    @staticmethod
    def _harden_permissions() -> None:
        for directory in (CONFIG_DIR, BACKUP_DIR):
            try:
                os.chmod(directory, STORE_DIR_MODE)
            except OSError:
                pass
        files = [SECRETS_ENC]
        if BACKUP_DIR.exists():
            files.extend(BACKUP_DIR.glob("secrets.*.gpg"))
        for path in files:
            try:
                os.chmod(path, STORE_FILE_MODE)
            except OSError:
                pass
        for directory in (CONFIG_DIR, BACKUP_DIR):
            if not directory.exists():
                continue
            for stale in directory.glob(".tmp-*.gpg"):
                try:
                    stale.unlink(missing_ok=True)
                except OSError:
                    pass

    def set_password(self, password: str) -> None:
        self._password = password

    def clear_password(self) -> None:
        self._password = None

    def has_password(self) -> bool:
        return bool(self._password)

    def check_storage_exists(self) -> bool:
        return SECRETS_ENC.exists()

    def storage_path(self) -> Path:
        return SECRETS_ENC

    def load_secrets(self) -> Optional[Dict[str, str]]:
        if not SECRETS_ENC.exists():
            return None
        if not self._password:
            return None
        content = _decrypt(SECRETS_ENC, self._password)
        if content is None:
            return None
        return self.parse_content(content)

    @staticmethod
    def _serialize(secrets: Dict[str, str]) -> str:
        content = "\n".join(f"{key}:{value}" for key, value in sorted(secrets.items()))
        return content + "\n" if content else ""

    def save_secrets(self, secrets: Dict[str, str]) -> bool:
        if not self._password:
            return False
        try:
            _encrypt(self._serialize(secrets), self._password, SECRETS_ENC)
        except (TOTPError, OSError):
            return False
        return True

    def generate_totp(self, secret: str) -> Optional[str]:
        normalized = "".join(secret.split()).upper()
        if not normalized:
            return None
        try:
            result = subprocess.run(
                [OATH_BINARY, "--totp", "-b", "-"],
                input=f"{normalized}\n",
                capture_output=True,
                text=True,
                timeout=PROCESS_TIMEOUT_SECONDS,
            )
        except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
            return None
        if result.returncode != 0:
            return None
        code = result.stdout.strip()
        return code or None

    def generate_many(self, secrets: Dict[str, str]) -> Dict[str, Optional[str]]:
        return {service: self.generate_totp(secret) for service, secret in secrets.items()}

    def time_remaining(self) -> int:
        return self.time_remaining_at(int(datetime.now().timestamp()))

    @staticmethod
    def time_remaining_at(timestamp: int) -> int:
        return TOTP_PERIOD - (timestamp % TOTP_PERIOD)

    def create_backup(self) -> Optional[Path]:
        if not self._password:
            return None
        content = _decrypt(SECRETS_ENC, self._password) if SECRETS_ENC.exists() else ""
        if not content:
            return None
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        backup_file = BACKUP_DIR / f"secrets.{timestamp}.gpg"
        try:
            _encrypt(content, self._password, backup_file)
        except (TOTPError, OSError):
            return None
        return backup_file

    def list_backups(self) -> List[BackupEntry]:
        entries: List[BackupEntry] = []
        if not BACKUP_DIR.exists():
            return entries
        for path in BACKUP_DIR.glob("secrets.*.gpg"):
            try:
                stat = path.stat()
            except OSError:
                continue
            created_at = datetime.fromtimestamp(stat.st_mtime)
            entries.append(BackupEntry(path=path, created_at=created_at, size=stat.st_size))
        entries.sort(key=lambda item: item.created_at, reverse=True)
        return entries

    def delete_backup(self, entry: BackupEntry) -> bool:
        try:
            entry.path.unlink()
        except OSError:
            return False
        return True

    def restore_from_backup(self, backup_file: Path, new_password: str) -> bool:
        source = Path(backup_file)
        if not source.exists():
            return False
        content = _decrypt(source, new_password)
        if content is None or not content.strip():
            return False
        secrets = self.parse_content(content)
        if not secrets:
            return False
        try:
            _encrypt(self._serialize(secrets), new_password, SECRETS_ENC)
        except (TOTPError, OSError):
            return False
        self._password = new_password
        return True

    @staticmethod
    def parse_content(content: str) -> Dict[str, str]:
        secrets: Dict[str, str] = {}
        for line in content.strip().splitlines():
            if ":" not in line:
                continue
            service, secret = line.split(":", 1)
            if service.strip() and secret.strip():
                secrets[service.strip()] = secret.strip()
        return secrets

    def change_password(self, new_password: str) -> bool:
        if not self._password:
            return False
        secrets = self.load_secrets()
        if secrets is None:
            return False
        try:
            _encrypt(self._serialize(secrets), new_password, SECRETS_ENC)
        except (TOTPError, OSError):
            return False
        self._password = new_password
        return True

    def backup_count(self) -> int:
        return len(self.list_backups())
