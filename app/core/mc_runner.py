"""
mc_runner.py
Executes mc.exe commands in background threads.
Single Responsibility: subprocess lifecycle management.
No UI imports, no config knowledge.
"""
import shutil
import subprocess
import threading
from typing import Callable, Optional


class McRunner:
    """
    Wraps mc.exe invocations.

    Usage:
        runner = McRunner()
        runner.run(["ls", "myminio"], on_line=print, on_done=lambda rc: ...)
    """

    def __init__(self, mc_path: Optional[str] = None) -> None:
        self._mc_path: Optional[str] = mc_path or self.find_mc()

    # ------------------------------------------------------------------ #
    #  Public API                                                          #
    # ------------------------------------------------------------------ #

    @property
    def mc_path(self) -> Optional[str]:
        return self._mc_path

    @mc_path.setter
    def mc_path(self, value: str) -> None:
        self._mc_path = value

    def is_available(self) -> bool:
        """Return True if a valid mc executable path is set."""
        return self._mc_path is not None

    def run(
        self,
        args: list[str],
        on_line: Callable[[str], None],
        on_done: Callable[[int], None],
    ) -> threading.Thread:
        """
        Run mc.exe with the given arguments in a daemon thread.

        Args:
            args:    CLI arguments appended after the mc binary path.
            on_line: Called for every stdout/stderr line produced.
            on_done: Called once with the process return code when finished.

        Returns:
            The started Thread (already running).
        """
        if not self.is_available():
            on_line("[ERROR] mc.exe no encontrado. Configura la ruta en Ajustes.")
            on_done(-1)
            return threading.Thread()

        cmd = [self._mc_path] + args
        thread = threading.Thread(
            target=self._execute,
            args=(cmd, on_line, on_done),
            daemon=True,
            name=f"mc-{args[0] if args else 'run'}",
        )
        thread.start()
        return thread

    # ------------------------------------------------------------------ #
    #  Static helpers                                                      #
    # ------------------------------------------------------------------ #

    @staticmethod
    def find_mc() -> Optional[str]:
        """Search local directory, bundle directory, and PATH for mc/mc.exe."""
        import os
        import sys

        _BINARIES = ("mc.exe", "mc")

        # 1. Local working directory
        for name in _BINARIES:
            path = os.path.abspath(name)
            if os.path.exists(path):
                return path

        # 2. Same directory as the script or the built executable
        exe_dir = os.path.dirname(
            sys.executable if getattr(sys, "frozen", False) else os.path.abspath(sys.argv[0])
        )
        for name in _BINARIES:
            adjacent = os.path.join(exe_dir, name)
            if os.path.exists(adjacent):
                return adjacent

        # 3. System PATH
        return shutil.which("mc") or shutil.which("mc.exe")

    # ------------------------------------------------------------------ #
    #  Internal                                                            #
    # ------------------------------------------------------------------ #

    @staticmethod
    def _execute(
        cmd: list[str],
        on_line: Callable[[str], None],
        on_done: Callable[[int], None],
    ) -> None:
        try:
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
            )
            for line in iter(process.stdout.readline, ""):
                stripped = line.rstrip()
                if stripped:
                    on_line(stripped)
            process.stdout.close()
            process.wait()
            on_done(process.returncode)
        except FileNotFoundError:
            on_line(f"[ERROR] Ejecutable no encontrado: {cmd[0]}")
            on_done(-1)
        except Exception as exc:  # noqa: BLE001
            on_line(f"[ERROR] Excepción inesperada: {exc}")
            on_done(-1)
