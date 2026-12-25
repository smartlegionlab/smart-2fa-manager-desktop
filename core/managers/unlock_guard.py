# ==============================================================
# Smart 2FA Manager (Gui)
# https://github.com/smartlegionlab/smart-2fa-manager-desktop
# Copyright (c) 2026, Alexander Suvorov. All rights reserved.
# License: BSD 3-Clause
# ==============================================================
import json
import os
import tempfile
import time
from pathlib import Path
from typing import Tuple

CONFIG_DIR = Path.home() / ".2fa"
ATTEMPTS_FILE = CONFIG_DIR / ".unlock_attempts"
MAX_FAILURES = 3
COOLDOWN_SECONDS = 60
STATE_FILE_MODE = 0o600


class UnlockGuard:

    def __init__(self, path: Path = ATTEMPTS_FILE,
                 max_failures: int = MAX_FAILURES,
                 cooldown_seconds: int = COOLDOWN_SECONDS) -> None:
        self._path = Path(path)
        self._max_failures = max_failures
        self._cooldown_seconds = cooldown_seconds
        self._session_failures = self._read()[0]

    def _read(self) -> Tuple[int, float]:
        try:
            payload = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return 0, 0.0
        if not isinstance(payload, dict):
            return 0, 0.0
        failures = payload.get("failures")
        last_failure = payload.get("last_failure")
        if not isinstance(failures, int) or isinstance(failures, bool) or failures < 0:
            return 0, 0.0
        if not isinstance(last_failure, (int, float)) or isinstance(last_failure, bool):
            return 0, 0.0
        return failures, float(last_failure)

    def _write(self, failures: int, last_failure: float) -> None:
        content = json.dumps({"failures": failures, "last_failure": last_failure})
        target = self._path
        try:
            target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            descriptor, temporary = tempfile.mkstemp(
                dir=str(target.parent), prefix=".unlock-", suffix=".tmp"
            )
            try:
                with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
                    handle.write(content)
                    handle.flush()
                    os.fsync(handle.fileno())
                os.chmod(temporary, STATE_FILE_MODE)
                os.replace(temporary, target)
            except OSError:
                Path(temporary).unlink(missing_ok=True)
                raise
        except OSError:
            pass

    def failures(self) -> int:
        persisted, _ = self._read()
        return max(persisted, self._session_failures)

    def remaining_cooldown(self) -> int:
        failures, last_failure = self._read()
        if failures < self._max_failures:
            return 0
        elapsed = time.time() - last_failure
        if elapsed < 0:
            return self._cooldown_seconds
        if elapsed >= self._cooldown_seconds:
            self.reset()
            return 0
        return max(1, int(round(self._cooldown_seconds - elapsed)))

    def record_failure(self) -> int:
        persisted, _ = self._read()
        self._session_failures = max(persisted, self._session_failures) + 1
        self._write(self._session_failures, time.time())
        return self._session_failures

    def reset(self) -> None:
        self._session_failures = 0
        try:
            self._path.unlink()
        except OSError:
            pass
