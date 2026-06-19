"""
app.py
Root CTk window and Dependency Injection container.
Instantiates all services and injects them into UI tabs.
"""
from __future__ import annotations

import platform
import sys
from pathlib import Path
from tkinter import messagebox, filedialog

import customtkinter as ctk

from app.core.config_manager import ConfigManager
from app.core.mc_runner import McRunner
from app.ui.browser_tab import BrowserTab
from app.ui.config_tab import ConfigTab
from app.ui.upload_tab import UploadTab
from app.utils.thread_dispatcher import ThreadDispatcher

# ── Icon resolution (works both in dev and PyInstaller --onefile) ─────────
def _get_assets_dir() -> Path:
    if hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / "assets"
    return Path(__file__).resolve().parent.parent.parent / "assets"


class App(ctk.CTk):
    """
    Main application window.

    Responsibilities:
    - Configure CustomTkinter appearance
    - Instantiate and wire all services (DI)
    - Build tab layout
    - Handle mc.exe discovery on startup
    """

    APP_TITLE = "MinIO Desktop"
    APP_GEOMETRY = "860x680"
    THEME = "dark"
    COLOR_THEME = "blue"

    def __init__(self) -> None:
        ctk.set_appearance_mode(self.THEME)
        ctk.set_default_color_theme(self.COLOR_THEME)

        super().__init__()
        self.title(self.APP_TITLE)
        self.geometry(self.APP_GEOMETRY)
        self.minsize(760, 580)

        self._set_window_icon()

        # ── Services (DI root) ───────────────────────────────────────────
        self._config = ConfigManager()
        self._runner = McRunner()
        self._dispatcher = ThreadDispatcher(self)

        # ── Layout ──────────────────────────────────────────────────────
        self._build_header()
        self._build_tabs()
        self._build_status_bar()

        # ── mc.exe check ────────────────────────────────────────────────
        self.after(100, self._check_mc)

    # ------------------------------------------------------------------ #
    #  Build                                                               #
    # ------------------------------------------------------------------ #

    def _build_header(self) -> None:
        header = ctk.CTkFrame(self, height=54, fg_color="#0a1628", corner_radius=0)
        header.pack(fill="x")
        header.pack_propagate(False)

        ctk.CTkLabel(
            header,
            text="⬆  MinIO Desktop",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color="#00b4d8",
        ).pack(side="left", padx=20, pady=10)

        self._mc_status_label = ctk.CTkLabel(
            header,
            text="",
            text_color="#888",
            font=ctk.CTkFont(size=11),
        )
        self._mc_status_label.pack(side="right", padx=16)

    def _build_tabs(self) -> None:
        self._tabview = ctk.CTkTabview(self)
        self._tabview.pack(fill="both", expand=True, padx=12, pady=(8, 0))

        self._tabview.add("⚙  Configuración")
        self._tabview.add("⬆  Carga")
        self._tabview.add("📁  Explorador")

        self._config_tab = ConfigTab(
            self._tabview.tab("⚙  Configuración"),
            config_manager=self._config,
            mc_runner=self._runner,
            dispatcher=self._dispatcher,
            on_aliases_changed=self._on_aliases_changed,
        )
        self._config_tab.pack(fill="both", expand=True)

        self._upload_tab = UploadTab(
            self._tabview.tab("⬆  Carga"),
            config_manager=self._config,
            mc_runner=self._runner,
            dispatcher=self._dispatcher,
        )
        self._upload_tab.pack(fill="both", expand=True)

        self._browser_tab = BrowserTab(
            self._tabview.tab("📁  Explorador"),
            config_manager=self._config,
            mc_runner=self._runner,
            dispatcher=self._dispatcher,
        )
        self._browser_tab.pack(fill="both", expand=True)

    def _build_status_bar(self) -> None:
        bar = ctk.CTkFrame(self, height=24, fg_color="#0a1628", corner_radius=0)
        bar.pack(fill="x", side="bottom")

        self._status_label = ctk.CTkLabel(
            bar,
            text="Listo",
            font=ctk.CTkFont(size=10),
            text_color="#556677",
        )
        self._status_label.pack(side="left", padx=12)

    # ------------------------------------------------------------------ #
    #  mc.exe discovery                                                    #
    # ------------------------------------------------------------------ #

    def _check_mc(self) -> None:
        if self._runner.is_available():
            self._mc_status_label.configure(
                text=f"mc: {self._runner.mc_path}", text_color="#2ecc71"
            )
        else:
            self._mc_status_label.configure(
                text="mc: no encontrado", text_color="#e74c3c"
            )
            answer = messagebox.askquestion(
                "mc no encontrado",
                "No se encontró el binario 'mc' en el PATH.\n\n"
                "¿Deseas seleccionar la ubicación manualmente?",
                icon="warning",
            )
            if answer == "yes":
                path = filedialog.askopenfilename(
                    title="Selecciona el binario mc",
                )
                if path:
                    self._runner.mc_path = path
                    self._mc_status_label.configure(
                        text=f"mc: {path}", text_color="#2ecc71"
                    )

    # ------------------------------------------------------------------ #
    #  Cross-tab coordination                                              #
    # ------------------------------------------------------------------ #

    def _on_aliases_changed(self) -> None:
        """Called by ConfigTab whenever the alias list changes."""
        self._upload_tab.refresh_aliases()
        self._browser_tab.refresh_aliases()

    # ------------------------------------------------------------------ #
    #  Icon  (cross-platform)                                              #
    # ------------------------------------------------------------------ #

    def _set_window_icon(self) -> None:
        """Set the window icon — ICO on Windows, PNG on Linux."""
        assets = _get_assets_dir()
        try:
            if platform.system() == "Windows":
                ico = assets / "icon.ico"
                if ico.exists():
                    self.iconbitmap(str(ico))
            else:
                png = assets / "icon_src.png"
                if png.exists():
                    from tkinter import PhotoImage  # noqa: PLC0415
                    photo = PhotoImage(file=str(png))
                    self.wm_iconphoto(True, photo)
        except Exception:
            pass  # Non-critical; continue without icon
