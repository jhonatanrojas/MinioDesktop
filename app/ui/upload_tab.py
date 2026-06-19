"""
upload_tab.py
Upload tab: browse source, pick bucket, choose upload mode, track progress.
Presentation only — business logic lives in core services.
"""
from __future__ import annotations

import os
from typing import Optional

import customtkinter as ctk
from tkinter import filedialog, messagebox

from app.core.config_manager import ConfigManager
from app.core.mc_runner import McRunner
from app.core.progress_parser import parse_progress
from app.ui.components.console_frame import ConsoleFrame
from app.ui.components.progress_widget import ProgressWidget
from app.utils.thread_dispatcher import ThreadDispatcher
from app.utils.validators import validate_not_empty, sanitize_prefix

_NO_ALIAS = "(sin alias)"
_NO_BUCKET = "(sin buckets)"

UPLOAD_MODES = {
    "📋  Copia  (mc cp --recursive)": "copy",
    "🔄  Espejo (mc mirror --overwrite)": "mirror",
}


class UploadTab(ctk.CTkFrame):
    """
    Handles file/folder uploads to MinIO via mc cp or mc mirror.
    Reads progress from mc stdout and updates the progress widget in real time.
    """

    def __init__(
        self,
        parent: ctk.CTkBaseClass,
        config_manager: ConfigManager,
        mc_runner: McRunner,
        dispatcher: ThreadDispatcher,
        **kwargs,
    ) -> None:
        super().__init__(parent, **kwargs)
        self._config = config_manager
        self._runner = mc_runner
        self._dispatcher = dispatcher
        self._is_uploading = False
        self._bucket_list: list[str] = []
        self._build()
        self.refresh_aliases()

    # ------------------------------------------------------------------ #
    #  Build UI                                                            #
    # ------------------------------------------------------------------ #

    def _build(self) -> None:
        self.grid_columnconfigure(1, weight=1)

        row = 0

        # Title
        ctk.CTkLabel(
            self,
            text="Subida de Archivos",
            font=ctk.CTkFont(size=18, weight="bold"),
        ).grid(row=row, column=0, columnspan=3, sticky="w", padx=16, pady=(16, 4))
        row += 1

        ctk.CTkLabel(
            self,
            text="Selecciona origen, destino y modo de subida.",
            text_color="gray",
        ).grid(row=row, column=0, columnspan=3, sticky="w", padx=16, pady=(0, 12))
        row += 1

        # ── Alias selector ───────────────────────────────────────────────
        ctk.CTkLabel(self, text="Alias activo:").grid(
            row=row, column=0, sticky="w", padx=16, pady=4
        )
        self._alias_combo = ctk.CTkComboBox(
            self,
            values=[_NO_ALIAS],
            command=self._on_alias_changed,
            state="readonly",
        )
        self._alias_combo.grid(row=row, column=1, sticky="ew", padx=8, pady=4)

        ctk.CTkButton(
            self, text="🔄", width=36, command=self._refresh_buckets, height=28
        ).grid(row=row, column=2, padx=(0, 16), pady=4)
        row += 1

        # ── Source ──────────────────────────────────────────────────────
        ctk.CTkLabel(self, text="Origen (archivo/carpeta):").grid(
            row=row, column=0, sticky="w", padx=16, pady=4
        )
        self._source_entry = ctk.CTkEntry(
            self, placeholder_text="Selecciona un archivo o carpeta..."
        )
        self._source_entry.grid(row=row, column=1, sticky="ew", padx=8, pady=4)

        ctk.CTkButton(
            self, text="📂", width=36, command=self._browse_source, height=28
        ).grid(row=row, column=2, padx=(0, 16), pady=4)
        row += 1

        # ── Bucket ──────────────────────────────────────────────────────
        ctk.CTkLabel(self, text="Bucket destino:").grid(
            row=row, column=0, sticky="w", padx=16, pady=4
        )
        self._bucket_combo = ctk.CTkComboBox(
            self, values=["(cargando...)"], state="readonly"
        )
        self._bucket_combo.grid(row=row, column=1, columnspan=2, sticky="ew", padx=(8, 16), pady=4)
        row += 1

        # ── Prefix ──────────────────────────────────────────────────────
        ctk.CTkLabel(self, text="Prefijo / Directorio:").grid(
            row=row, column=0, sticky="w", padx=16, pady=4
        )
        self._prefix_entry = ctk.CTkEntry(
            self, placeholder_text="ej: backups/2024/  (opcional)"
        )
        self._prefix_entry.grid(row=row, column=1, columnspan=2, sticky="ew", padx=(8, 16), pady=4)
        row += 1

        # ── Upload mode ──────────────────────────────────────────────────
        ctk.CTkLabel(self, text="Modo de subida:").grid(
            row=row, column=0, sticky="w", padx=16, pady=4
        )
        self._mode_var = ctk.StringVar(value=list(UPLOAD_MODES.keys())[0])
        self._mode_combo = ctk.CTkComboBox(
            self,
            variable=self._mode_var,
            values=list(UPLOAD_MODES.keys()),
            command=self._on_mode_changed,
            state="readonly",
        )
        self._mode_combo.grid(row=row, column=1, columnspan=2, sticky="ew", padx=(8, 16), pady=4)
        row += 1

        # ── Remove checkbox ──────────────────────────────────────────────
        self._remove_var = ctk.BooleanVar(value=False)
        self._remove_check = ctk.CTkCheckBox(
            self,
            text="Eliminar archivos en destino que no existan en origen  (--remove)",
            variable=self._remove_var,
            state="disabled",
            text_color="gray",
        )
        self._remove_check.grid(
            row=row, column=0, columnspan=3, sticky="w", padx=20, pady=(4, 8)
        )
        row += 1

        # ── Upload button ────────────────────────────────────────────────
        self._upload_btn = ctk.CTkButton(
            self,
            text="⬆  Subir",
            height=42,
            font=ctk.CTkFont(size=15, weight="bold"),
            command=self._start_upload,
        )
        self._upload_btn.grid(
            row=row, column=0, columnspan=3, sticky="ew", padx=16, pady=(4, 8)
        )
        row += 1

        # ── Progress ────────────────────────────────────────────────────
        self._progress = ProgressWidget(self, self._dispatcher)
        self._progress.grid(
            row=row, column=0, columnspan=3, sticky="ew", padx=16, pady=(0, 4)
        )
        row += 1

        # ── Console ─────────────────────────────────────────────────────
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
    #  Event handlers                                                      #
    # ------------------------------------------------------------------ #

    def _on_mode_changed(self, value: str) -> None:
        mode = UPLOAD_MODES.get(value, "copy")
        is_mirror = mode == "mirror"
        self._remove_check.configure(
            state="normal" if is_mirror else "disabled",
            text_color=("white" if is_mirror else "gray"),
        )
        if not is_mirror:
            self._remove_var.set(False)

    def _on_alias_changed(self, value: str) -> None:
        if value and value != _NO_ALIAS:
            self._config.set_active_alias(value)
            self._refresh_buckets()

    def _browse_source(self) -> None:
        choice = messagebox.askquestion(
            "Tipo de selección",
            "¿Deseas seleccionar una carpeta?\n\n'Sí' = carpeta   |   'No' = archivo",
            icon="question",
        )
        path = (
            filedialog.askdirectory(title="Selecciona una carpeta")
            if choice == "yes"
            else filedialog.askopenfilename(title="Selecciona un archivo")
        )
        if path:
            self._source_entry.delete(0, "end")
            self._source_entry.insert(0, path)

    # ------------------------------------------------------------------ #
    #  Bucket refresh                                                      #
    # ------------------------------------------------------------------ #

    def _refresh_buckets(self) -> None:
        alias = self._alias_combo.get()
        if not alias or alias == _NO_ALIAS:
            return
        self._bucket_list = []
        self._bucket_combo.configure(values=["Cargando..."])
        self._bucket_combo.set("Cargando...")
        self._runner.run(
            ["ls", alias],
            on_line=self._collect_bucket_line,
            on_done=self._on_buckets_done,
        )

    def _collect_bucket_line(self, line: str) -> None:
        parts = line.strip().split()
        if parts and parts[-1].endswith("/"):
            bucket = parts[-1].rstrip("/")
            self._bucket_list.append(bucket)

    def _on_buckets_done(self, _returncode: int) -> None:
        def update() -> None:
            if self._bucket_list:
                self._bucket_combo.configure(values=self._bucket_list)
                self._bucket_combo.set(self._bucket_list[0])
            else:
                self._bucket_combo.configure(values=[_NO_BUCKET])
                self._bucket_combo.set(_NO_BUCKET)

        self._dispatcher.dispatch(update)

    # ------------------------------------------------------------------ #
    #  Upload                                                              #
    # ------------------------------------------------------------------ #

    def _start_upload(self) -> None:
        if self._is_uploading:
            messagebox.showinfo("En progreso", "Ya hay una subida en curso.")
            return

        alias = self._alias_combo.get()
        source = self._source_entry.get().strip()
        bucket = self._bucket_combo.get()
        prefix = sanitize_prefix(self._prefix_entry.get())
        mode = UPLOAD_MODES.get(self._mode_var.get(), "copy")

        empty = validate_not_empty(
            {"Alias": alias, "Origen": source, "Bucket": bucket}
        )
        if empty or alias == _NO_ALIAS or bucket in (_NO_BUCKET, "Cargando..."):
            messagebox.showwarning("Campos incompletos", "Completa Alias, Origen y Bucket.")
            return

        if not os.path.exists(source):
            messagebox.showwarning("Ruta inválida", f"No se encontró:\n{source}")
            return

        destination = f"{alias}/{bucket}/{prefix}"
        args = self._build_mc_args(mode, source, destination)

        self._console.clear()
        self._console.append(f"[INFO] Iniciando subida en modo {'COPIA' if mode == 'copy' else 'ESPEJO'}...")
        self._console.append(f"[CMD]  mc {' '.join(args)}")
        self._progress.reset("Subiendo...")
        self._progress.set_indeterminate(True)
        self._set_uploading(True)

        self._runner.run(
            args,
            on_line=self._on_upload_line,
            on_done=self._on_upload_done,
        )

    def _build_mc_args(self, mode: str, source: str, destination: str) -> list[str]:
        if mode == "copy":
            return ["cp", "--recursive", source, destination]
        # mirror mode
        args = ["mirror", "--overwrite", source, destination]
        if self._remove_var.get():
            args.append("--remove")
        return args

    def _on_upload_line(self, line: str) -> None:
        self._console.append(line)
        progress = parse_progress(line)
        if progress is not None:
            self._progress.update_progress(progress, f"Subiendo... {int(progress * 100)}%")
            if progress >= 0.01:
                # Switch from indeterminate to determinate once we have data
                self._progress.set_indeterminate(False)

    def _on_upload_done(self, returncode: int) -> None:
        self._set_uploading(False)
        if returncode == 0:
            self._progress.update_progress(1.0, "✓ Subida completada")
            self._console.append("[OK] ✓ Subida completada exitosamente.")
            self._dispatcher.dispatch(
                lambda: messagebox.showinfo("Éxito", "¡Subida completada exitosamente!")
            )
        else:
            self._progress.reset("✗ Error en la subida")
            self._console.append(f"[ERROR] ✗ La subida falló (código {returncode}).")
            self._dispatcher.dispatch(
                lambda: messagebox.showerror("Error", f"La subida falló (código {returncode}).")
            )

    # ------------------------------------------------------------------ #
    #  State helpers                                                       #
    # ------------------------------------------------------------------ #

    def _set_uploading(self, uploading: bool) -> None:
        self._is_uploading = uploading
        self._dispatcher.dispatch(
            lambda u=uploading: self._upload_btn.configure(
                state="disabled" if u else "normal",
                text="⏳  Subiendo..." if u else "⬆  Subir",
            )
        )

    # ------------------------------------------------------------------ #
    #  Public refresh (called by App when aliases change)                  #
    # ------------------------------------------------------------------ #

    def refresh_aliases(self) -> None:
        """Rebuild the alias dropdown from config."""
        aliases = self._config.get_aliases()
        names = [a["alias"] for a in aliases]
        self._alias_combo.configure(values=names or [_NO_ALIAS])

        active = self._config.get_active_alias()
        if active and active in names:
            self._alias_combo.set(active)
            self._refresh_buckets()
        elif names:
            self._alias_combo.set(names[0])
            self._refresh_buckets()
        else:
            self._alias_combo.set(_NO_ALIAS)
