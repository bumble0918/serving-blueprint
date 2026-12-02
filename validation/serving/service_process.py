"""Lifecycle helper for a generated serving process."""

from __future__ import annotations

import os
import shlex
import signal
import socket
import subprocess
import time
from pathlib import Path

from .http_checks import request


class ServiceProcess:
    def __init__(
        self,
        command: list[str],
        *,
        cwd: Path,
        log_path: Path,
        host: str,
        port: int,
        env_script: Path | None = None,
    ) -> None:
        self.command = command
        self.cwd = cwd
        self.log_path = log_path
        self.host = host
        self.port = port
        self.env_script = env_script
        self.process: subprocess.Popen[bytes] | None = None
        self._log_handle = None
        self.forced_stop = False

    def _argv(self) -> list[str]:
        if self.env_script is None:
            return self.command
        shell_command = (
            f"source {shlex.quote(str(self.env_script))} && "
            f"exec {shlex.join(self.command)}"
        )
        return ["bash", "-c", shell_command]

    @property
    def base_url(self) -> str:
        host = self.probe_host
        return f"http://[{host}]:{self.port}" if ":" in host else f"http://{host}:{self.port}"

    @property
    def probe_host(self) -> str:
        return {"0.0.0.0": "127.0.0.1", "::": "::1"}.get(self.host, self.host)

    def port_open(self) -> bool:
        try:
            with socket.create_connection((self.probe_host, self.port), timeout=0.5):
                return True
        except OSError:
            return False

    def start(self) -> None:
        if self.port_open():
            raise ValueError(f"Serving validation port already in use: {self.base_url}")
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self._log_handle = self.log_path.open("wb")
        self.process = subprocess.Popen(
            self._argv(),
            cwd=self.cwd,
            stdout=self._log_handle,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )

    def wait_ready(self, health_path: str, timeout: float) -> bool:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if self.process is not None and self.process.poll() is not None:
                return False
            response = request(self.base_url, health_path, timeout=2)
            if response.status == 200:
                return True
            time.sleep(0.5)
        return False

    def stop(self, timeout: float) -> int | None:
        if self.process is None:
            if self._log_handle is not None:
                self._log_handle.close()
                self._log_handle = None
            return None
        deadline = time.monotonic() + timeout
        self._signal_group(signal.SIGTERM)
        try:
            self.process.wait(timeout=timeout)
            while self._signal_group(0) and time.monotonic() < deadline:
                time.sleep(0.05)
        except subprocess.TimeoutExpired:
            pass
        finally:
            self.forced_stop = self._signal_group(signal.SIGKILL)
            try:
                return_code = self.process.wait(timeout=timeout)
            finally:
                if self._log_handle is not None:
                    self._log_handle.close()
                    self._log_handle = None
        return return_code

    def _signal_group(self, sig: int) -> bool:
        try:
            os.killpg(self.process.pid, sig)
        except ProcessLookupError:
            return False
        return True
