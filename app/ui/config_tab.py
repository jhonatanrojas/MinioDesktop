"""
config_tab.py
Configuration tab: manage multiple aliases (CRUD) and test connectivity.
Presentation only — all business logic delegated to core services.
"""
from __future__ import annotations

from typing import Callable, Optional

import customtkinter as ctk
from tkinter import messagebox

from app.core.config_manager import ConfigManager
from app.core.mc_runner import McRunner
from app.ui.components.console_frame import ConsoleFrame
from app.utils.thread_dispatcher import ThreadDispatcher
from app.utils.validators import validate_not_empty, validate_url

_PLACEHOLDER = "(ninguno)"


class ConfigTab(ctk.CTkFrame):
    """
    Allows the user to add, edit, delete and test MinIO aliases.
    Injects ConfigManager and McRunner — no direct subprocess or file I/O.
    """

    def __init__(
        self,
        parent: ctk.CTkBaseClass,
        config_manager: ConfigManager,
        mc_runner: McRunner,
        dispatcher: ThreadDispatcher,
        on_aliases_changed: Optional[Callable[[], None]] = None,
        **kwargs,
    ) -> None:
        super().__init__(parent, **kwargs)
        self._config = config_manager
        self._runner = mc_runner
        self._dispatcher = dispatcher
        self._on_aliases_changed = on_aliases_changed
        self._build()
        self._load_aliases()

    # ------------------------------------------------------------------ #
    #  Build UI                                                            #
    # ------------------------------------------------------------------ #

    def _build(self) -> None:
        self.grid_columnconfigure(1, weight=1)

        row = 0

        # Title
        ctk.CTkLabel(
            self,
            text="Gestión de Conexiones",
            font=ctk.CTkFont(size=18, weight="bold"),
        ).grid(row=row, column=0, columnspan=3, sticky="w", padx=16, pady=(16, 4))
        row += 1

        ctk.CTkLabel(
            self,
            text="Guarda y administra múltiples aliases de MinIO.",
            text_color="gray",
        ).grid(row=row, column=0, columnspan=3, sticky="w", padx=16, pady=(0, 12))
        row += 1

        # ── Alias selector ──────────────────────────────────────────────
        ctk.CTkLabel(self, text="Alias guardados:").grid(
            row=row, column=0, sticky="w", padx=16, pady=4
        )
        self._alias_selector = ctk.CTkComboBox(
            self,
            values=[_PLACEHOLDER],
            command=self._on_alias_selected,
            state="readonly",
            width=260,
        )
        self._alias_selector.grid(row=row, column=1, sticky="ew", padx=8, pady=4)

        ctk.CTkButton(
            self,
            text="🗑  Eliminar",
            width=110,
            fg_color="#922b21",
            hover_color="#7b241c",
            command=self._delete_alias,
        ).grid(row=row, column=2, padx=(0, 16), pady=4)
        row += 1

        # ── Divider ──────────────────────────────────────────────────────
        ctk.CTkLabel(self, text="─" * 80, text_color="#2c3e50").grid(
            row=row, column=0, columnspan=3, padx=16, pady=6
        )
        row += 1

        ctk.CTkLabel(
            self,
            text="Nuevo / Editar Alias",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=row, column=0, columnspan=3, sticky="w", padx=16, pady=(4, 8))
        row += 1

        # ── Form fields ──────────────────────────────────────────────────
        fields_def: list[tuple[str, str, str, bool]] = [
            ("Nombre del Alias:", "_alias_name", "ej: myminio", False),
            ("Endpoint URL:", "_url", "https://play.min.io:9000", False),
            ("Access Key:", "_access_key", "Access Key ID", False),
            ("Secret Key:", "_secret_key", "Secret Access Key", True),
        ]
        for label, attr, placeholder, secret in fields_def:
            ctk.CTkLabel(self, text=label).grid(
                row=row, column=0, sticky="w", padx=16, pady=4
            )
            entry = ctk.CTkEntry(
                self,
                placeholder_text=placeholder,
                show="•" if secret else "",
            )
            entry.grid(row=row, column=1, columnspan=2, sticky="ew", padx=(8, 16), pady=4)
            setattr(self, attr, entry)
            row += 1

        # ── Action buttons ───────────────────────────────────────────────
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=row, column=0, columnspan=3, sticky="ew", padx=16, pady=12)
        btn_frame.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkButton(
            btn_frame,
            text="💾  Guardar y Configurar",
            height=36,
            command=self._save_and_configure,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))

        ctk.CTkButton(
            btn_frame,
            text="🔌  Probar Conexión",
            height=36,
            fg_color="#1a5276",
            hover_color="#154360",
            command=self._test_connection,
        ).grid(row=0, column=1, sticky="ew", padx=(6, 0))
        row += 1

        # ── Console ──────────────────────────────────────────────────────
        ctk.CTkLabel(self, text="Salida de Consola:", text_color="gray").grid(
            row=row, column=0, columnspan=3, sticky="w", padx=16, pady=(8, 2)
        )
        row += 1

        self._console = ConsoleFrame(self, self._dispatcher, height=160)
        self._console.grid(
            row=row, column=0, columnspan=3, sticky="nsew", padx=16, pady=(0, 16)
        )
        self.grid_rowconfigure(row, weight=1)

    # ------------------------------------------------------------------ #
    #  Alias list management                                               #
    # ------------------------------------------------------------------ #

    def _load_aliases(self) -> None:
        aliases = self._config.get_aliases()
        names = [a["alias"] for a in aliases]
        self._alias_selector.configure(values=names or [_PLACEHOLDER])

        active = self._config.get_active_alias()
        if active and active in names:
            self._alias_selector.set(active)
            self._populate_fields(active)
        elif names:
            self._alias_selector.set(names[0])
            self._populate_fields(names[0])
        else:
            self._alias_selector.set(_PLACEHOLDER)

    def _on_alias_selected(self, value: str) -> None:
        if value and value != _PLACEHOLDER:
            self._populate_fields(value)
            self._config.set_active_alias(value)

    def _populate_fields(self, alias_name: str) -> None:
        alias = self._config.get_alias(alias_name)
        if not alias:
            return
        for attr, key in [
            ("_alias_name", "alias"),
            ("_url", "url"),
            ("_access_key", "access_key"),
            ("_secret_key", "secret_key"),
        ]:
            entry: ctk.CTkEntry = getattr(self, attr)
            entry.delete(0, "end")
            entry.insert(0, alias.get(key, ""))

    def _refresh_selector(self, active_alias: str) -> None:
        """Rebuild the dropdown and select the given alias."""
        aliases = self._config.get_aliases()
        names = [a["alias"] for a in aliases]
        self._alias_selector.configure(values=names or [_PLACEHOLDER])
        self._alias_selector.set(active_alias if active_alias in names else _PLACEHOLDER)
        if self._on_aliases_changed:
            self._on_aliases_changed()

    # ------------------------------------------------------------------ #
    #  Button handlers                                                     #
    # ------------------------------------------------------------------ #

    def _save_and_configure(self) -> None:
        fields = {
            "Nombre del Alias": self._alias_name.get(),
            "URL": self._url.get(),
            "Access Key": self._access_key.get(),
            "Secret Key": self._secret_key.get(),
        }
        empty = validate_not_empty(fields)
        if empty:
            messagebox.showwarning("Campos vacíos", f"Complete: {', '.join(empty)}")
            return

        if not validate_url(fields["URL"]):
            messagebox.showwarning(
                "URL inválida", "La URL debe comenzar con http:// o https://"
            )
            return

        alias = fields["Nombre del Alias"].strip()
        url = fields["URL"].strip()
        ak = fields["Access Key"].strip()
        sk = fields["Secret Key"].strip()

        self._config.save_alias({"alias": alias, "url": url, "access_key": ak, "secret_key": sk})
        self._config.set_active_alias(alias)

        self._console.clear()
        self._console.append(f"[INFO] mc alias set {alias} {url} ***")

        self._runner.run(
            ["alias", "set", alias, url, ak, sk],
            on_line=self._console.append,
            on_done=lambda rc: self._on_configure_done(rc, alias),
        )

    def _on_configure_done(self, returncode: int, alias: str) -> None:
        if returncode == 0:
            self._console.append(f"[OK] Alias '{alias}' configurado correctamente.")
            self._dispatcher.dispatch(lambda a=alias: self._refresh_selector(a))
        else:
            self._console.append(f"[ERROR] Fallo al configurar alias (código {returncode}).")

    def _test_connection(self) -> None:
        alias = self._alias_selector.get()
        if not alias or alias == _PLACEHOLDER:
            messagebox.showwarning("Sin alias", "Selecciona un alias primero.")
            return
        self._console.clear()
        self._console.append(f"[INFO] Probando conexión: mc ls {alias} ...")
        self._runner.run(
            ["ls", alias],
            on_line=self._console.append,
            on_done=lambda rc: self._console.append(
                "[OK] ✓ Conexión exitosa." if rc == 0
                else f"[ERROR] ✗ Conexión fallida (código {rc})."
            ),
        )

    def _delete_alias(self) -> None:
        alias = self._alias_selector.get()
        if not alias or alias == _PLACEHOLDER:
            return
        if messagebox.askyesno("Confirmar eliminación", f"¿Eliminar alias '{alias}'?"):
            self._config.delete_alias(alias)
            self._console.append(f"[INFO] Alias '{alias}' eliminado.")
            self._load_aliases()
            if self._on_aliases_changed:
                self._on_aliases_changed()

    # ------------------------------------------------------------------ #
    #  Public refresh (called by App when aliases change)                  #
    # ------------------------------------------------------------------ #

    def refresh(self) -> None:
        self._load_aliases()
