"""
browser_tab.py
Browse, download, delete and inspect MinIO bucket contents.
Presentation only — all subprocess calls delegated to McRunner.
"""
from __future__ import annotations

import os
from tkinter import filedialog, messagebox
from typing import Optional

import customtkinter as ctk

from app.core.config_manager import ConfigManager
from app.core.mc_runner import McRunner
from app.core.object_parser import parse_ls_line, parse_bucket_line
from app.core.progress_parser import parse_progress
from app.ui.components.console_frame import ConsoleFrame
from app.ui.components.file_tree import FileTree
from app.ui.components.progress_widget import ProgressWidget
from app.utils.thread_dispatcher import ThreadDispatcher
from app.utils.validators import validate_not_empty

_NO_ALIAS = "(sin alias)"
_NO_BUCKET = "(sin buckets)"


class BrowserTab(ctk.CTkFrame):
    """
    Tab for exploring, downloading and managing MinIO buckets.

    Injects ``ConfigManager``, ``McRunner`` and ``ThreadDispatcher`` —
    no direct subprocess or file I/O.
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

        self._bucket_list: list[str] = []
        self._selected_items: list[dict] = []
        self._path_stack: list[str] = []
        self._current_prefix = ""

        self._build()
        self.refresh_aliases()

    # ------------------------------------------------------------------
    #  Build UI
    # ------------------------------------------------------------------

    def _build(self) -> None:
        self.grid_columnconfigure(1, weight=1)

        row = 0

        # Title
        ctk.CTkLabel(
            self,
            text="Explorador de Buckets",
            font=ctk.CTkFont(size=18, weight="bold"),
        ).grid(row=row, column=0, columnspan=4, sticky="w", padx=16, pady=(16, 4))
        row += 1

        ctk.CTkLabel(
            self,
            text="Navega, descarga y administra objetos en MinIO.",
            text_color="gray",
        ).grid(row=row, column=0, columnspan=4, sticky="w", padx=16, pady=(0, 12))
        row += 1

        # Alias
        ctk.CTkLabel(self, text="Alias activo:").grid(
            row=row, column=0, sticky="w", padx=16, pady=4
        )
        self._alias_combo = ctk.CTkComboBox(
            self, values=[_NO_ALIAS], command=self._on_alias_changed, state="readonly"
        )
        self._alias_combo.grid(row=row, column=1, sticky="ew", padx=8, pady=4)
        ctk.CTkButton(
            self, text="\U0001f504", width=36, command=self._load_buckets, height=28
        ).grid(row=row, column=2, padx=(0, 16), pady=4)
        row += 1

        # Bucket
        ctk.CTkLabel(self, text="Bucket:").grid(
            row=row, column=0, sticky="w", padx=16, pady=4
        )
        self._bucket_combo = ctk.CTkComboBox(
            self,
            values=[_NO_BUCKET],
            command=self._on_bucket_changed,
            state="readonly",
        )
        self._bucket_combo.grid(row=row, column=1, sticky="ew", padx=8, pady=4)
        ctk.CTkButton(
            self,
            text="\U00002795",
            width=36,
            command=self._create_bucket,
            height=28,
            fg_color="#1a5276",
            hover_color="#154360",
        ).grid(row=row, column=2, padx=(0, 16), pady=4)
        row += 1

        # Navigation bar
        nav_frame = ctk.CTkFrame(self, fg_color="transparent")
        nav_frame.grid(row=row, column=0, columnspan=4, sticky="ew", padx=16, pady=(4, 0))
        nav_frame.grid_columnconfigure(1, weight=1)

        self._back_btn = ctk.CTkButton(
            nav_frame, text="\u2190  Atr\u00e1s", width=80,
            command=self._go_back, state="disabled",
        )
        self._back_btn.grid(row=0, column=0, padx=(0, 8))

        self._root_btn = ctk.CTkButton(
            nav_frame, text="\U0001f3e0  Ra\u00edz", width=70,
            command=self._go_to_root, state="disabled",
        )
        self._root_btn.grid(row=0, column=1, sticky="w")
        row += 1

        # File tree  (row weight = 3)
        self._file_tree = FileTree(
            self,
            on_folder_open=self._on_folder_open,
            on_selection=self._on_selection,
        )
        self._file_tree.grid(
            row=row, column=0, columnspan=4, sticky="nsew", padx=12, pady=(4, 6)
        )
        self.grid_rowconfigure(row, weight=3)
        row += 1

        # Action buttons
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=row, column=0, columnspan=4, sticky="ew", padx=16, pady=(2, 4))
        btn_frame.grid_columnconfigure((0, 1, 2), weight=1)

        self._download_btn = ctk.CTkButton(
            btn_frame, text="\u2b07  Descargar",
            command=self._download_selected, state="disabled",
        )
        self._download_btn.grid(row=0, column=0, sticky="ew", padx=(0, 4))

        self._delete_btn = ctk.CTkButton(
            btn_frame, text="\U0001f5d1  Eliminar",
            command=self._delete_selected, state="disabled",
            fg_color="#922b21", hover_color="#7b241c",
        )
        self._delete_btn.grid(row=0, column=1, sticky="ew", padx=(4, 4))

        self._info_btn = ctk.CTkButton(
            btn_frame, text="\u2139  Info",
            command=self._show_info, state="disabled",
        )
        self._info_btn.grid(row=0, column=2, sticky="ew", padx=(4, 0))
        row += 1

        # Progress
        self._progress = ProgressWidget(self, self._dispatcher)
        self._progress.grid(row=row, column=0, columnspan=4, sticky="ew", padx=16, pady=(0, 4))
        row += 1

        # Console  (row weight = 1)
        ctk.CTkLabel(
            self, text="Salida de Consola:", text_color="gray"
        ).grid(row=row, column=0, columnspan=4, sticky="w", padx=16, pady=(8, 2))
        row += 1

        self._console = ConsoleFrame(self, self._dispatcher, height=120)
        self._console.grid(
            row=row, column=0, columnspan=4, sticky="nsew", padx=16, pady=(0, 16)
        )
        self.grid_rowconfigure(row, weight=1)

    # ------------------------------------------------------------------
    #  Event handlers
    # ------------------------------------------------------------------

    def _on_alias_changed(self, value: str) -> None:
        if value and value != _NO_ALIAS:
            self._config.set_active_alias(value)
            self._path_stack.clear()
            self._load_buckets()

    def _on_bucket_changed(self, value: str) -> None:
        if value and value not in (_NO_BUCKET, "Cargando..."):
            self._path_stack.clear()
            self._current_prefix = ""
            self._navigate_to("")

    def _on_folder_open(self, folder_name: str) -> None:
        """Navigate into a folder.  Fired by FileTree on double-click."""
        new_prefix = (
            f"{self._current_prefix}/{folder_name}"
            if self._current_prefix
            else folder_name
        )
        self._path_stack.append(self._current_prefix)
        self._navigate_to(new_prefix)

    def _on_selection(self, items: list[dict]) -> None:
        self._selected_items = items
        has = len(items) > 0
        single = len(items) == 1
        self._download_btn.configure(state="normal" if has else "disabled")
        self._delete_btn.configure(state="normal" if has else "disabled")
        self._info_btn.configure(state="normal" if single else "disabled")

    # ------------------------------------------------------------------
    #  Navigation
    # ------------------------------------------------------------------

    def _go_back(self) -> None:
        if self._path_stack:
            prev = self._path_stack.pop()
            self._navigate_to(prev)

    def _go_to_root(self) -> None:
        self._path_stack.clear()
        self._current_prefix = ""
        self._navigate_to("")

    def _load_buckets(self) -> None:
        alias = self._alias_combo.get()
        if not alias or alias == _NO_ALIAS:
            return

        self._bucket_list = []
        self._bucket_combo.configure(values=["Cargando..."])
        self._bucket_combo.set("Cargando...")
        self._file_tree.clear()

        collected: list[str] = []

        def on_line(line: str) -> None:
            name = parse_bucket_line(line)
            if name:
                collected.append(name)

        def on_done(rc: int) -> None:
            if rc == 0:
                self._bucket_list = collected

                def update() -> None:
                    if self._bucket_list:
                        self._bucket_combo.configure(values=self._bucket_list)
                        self._bucket_combo.set(self._bucket_list[0])
                        self._navigate_to("")
                    else:
                        self._bucket_combo.configure(values=[_NO_BUCKET])
                        self._bucket_combo.set(_NO_BUCKET)
                        self._file_tree.clear()

                self._dispatcher.dispatch(update)
                self._console.append(
                    f"[OK] {len(collected)} bucket(s) encontrados."
                )
            else:
                self._dispatcher.dispatch(
                    lambda: (
                        self._bucket_combo.configure(values=[_NO_BUCKET]),
                        self._bucket_combo.set(_NO_BUCKET),
                    )
                )
                self._console.append(
                    f"[ERROR] Fallo al listar buckets (c\u00f3digo {rc})."
                )

        self._console.append(
            f"[INFO] Cargando buckets via mc ls {alias} ..."
        )
        self._runner.run(["ls", alias], on_line=on_line, on_done=on_done)

    def _navigate_to(self, prefix: str) -> None:
        """Load and display the contents of *prefix* inside the current bucket."""
        alias = self._alias_combo.get()
        bucket = self._bucket_combo.get()

        if (
            not alias
            or alias == _NO_ALIAS
            or not bucket
            or bucket in (_NO_BUCKET, "Cargando...")
        ):
            return

        self._current_prefix = prefix

        full_path = f"{alias}/{bucket}/{prefix}/" if prefix else f"{alias}/{bucket}/"

        self._console.append(f"[INFO] Cargando: mc ls {full_path}")
        self._progress.reset("Cargando...")
        self._progress.set_indeterminate(True)

        collected: list[str] = []

        def on_line(line: str) -> None:
            collected.append(line)

        def on_done(rc: int) -> None:
            if rc == 0:
                items = []
                for line in collected:
                    parsed = parse_ls_line(line)
                    if parsed:
                        items.append(parsed)

                def update() -> None:
                    self._file_tree.populate(items, prefix)
                    self._back_btn.configure(state="normal")
                    self._root_btn.configure(
                        state="normal" if prefix else "disabled"
                    )
                    self._progress.reset(f"\u2713  {len(items)} objeto(s)")

                self._dispatcher.dispatch(update)
            else:
                self._dispatcher.dispatch(
                    lambda: (
                        self._file_tree.clear(),
                        self._progress.reset(
                            "\u2717  Error al cargar"
                        ),
                    )
                )
                self._console.append(
                    f"[ERROR] Fallo al cargar objeto(s) (c\u00f3digo {rc})."
                )
            self._progress.set_indeterminate(False)

        self._runner.run(["ls", full_path], on_line=on_line, on_done=on_done)

    # ------------------------------------------------------------------
    #  Download
    # ------------------------------------------------------------------

    def _download_selected(self) -> None:
        items = self._file_tree.get_selected()
        if not items:
            return

        dest_dir = filedialog.askdirectory(
            title="Selecciona destino para descarga"
        )
        if not dest_dir:
            return

        self._download_queue = items.copy()
        self._download_dest = dest_dir
        self._download_total = len(items)
        self._download_current = 0
        self._download_successes = 0
        self._download_failures = 0

        self._progress.reset("Preparando descargas...")
        self._console.clear()
        self._console.append(
            f"[INFO] Descargando {len(items)} elemento(s) a: {dest_dir}"
        )
        self._download_next()

    def _download_next(self) -> None:
        if self._download_current >= self._download_total:
            if self._download_failures == 0:
                self._progress.update_progress(1.0, "\u2713  Todas las descargas completadas")
                self._console.append("[OK] \u2713  Todas las descargas completadas.")
            else:
                ok = self._download_successes
                err = self._download_failures
                self._progress.reset(f"\u2717  {err} descarga(s) fallida(s)")
                self._console.append(
                    f"[ADVERTENCIA] {ok} exitosa(s), {err} fallida(s)."
                )
                self._dispatcher.dispatch(
                    lambda: messagebox.showwarning(
                        "Descargas incompletas",
                        f"{ok} descarga(s) exitosa(s), {err} fallida(s).",
                    )
                )
            return

        item = self._download_queue[self._download_current]
        alias = self._alias_combo.get()
        bucket = self._bucket_combo.get()

        prefix_path = f"{self._current_prefix}/" if self._current_prefix else ""
        source = f"{alias}/{bucket}/{prefix_path}{item['name']}"
        dest_item = os.path.join(self._download_dest, item["entry"])

        if item["is_dir"]:
            args = ["cp", "--recursive", source + "/", dest_item + "/"]
        else:
            args = ["cp", source, dest_item]

        self._console.append(f"[CMD]  mc {' '.join(args)}")
        pct = self._download_current / max(self._download_total, 1)
        self._progress.update_progress(
            pct, f"Descargando {item['entry']}..."
        )

        self._runner.run(
            args,
            on_line=lambda line, i=item: self._console.append(
                f"[{i['entry']}] {line}"
            ),
            on_done=lambda rc, i=item: self._on_download_item_done(rc, i),
        )

    def _on_download_item_done(self, rc: int, item: dict) -> None:
        if rc == 0:
            self._download_successes += 1
            self._console.append(f"[OK] \u2713  {item['entry']} descargado.")
        else:
            self._download_failures += 1
            self._console.append(
                f"[ERROR] \u2717  Fallo al descargar {item['entry']} "
                f"(c\u00f3digo {rc})."
            )
        self._download_current += 1
        self._download_next()

    # ------------------------------------------------------------------
    #  Delete
    # ------------------------------------------------------------------

    def _delete_selected(self) -> None:
        items = self._file_tree.get_selected()
        if not items:
            return

        names = "\n".join(
            f"  \u2022 {i['entry']}{'/' if i['is_dir'] else ''}" for i in items
        )
        if not messagebox.askyesno(
            "Confirmar eliminaci\u00f3n",
            f"\u00bfEliminar los siguientes elementos?\n{names}",
            icon="warning",
        ):
            return

        self._console.clear()
        self._delete_queue = items.copy()
        self._delete_current = 0
        self._delete_total = len(items)
        self._delete_next()

    def _delete_next(self) -> None:
        if self._delete_current >= self._delete_total:
            self._console.append(
                "[OK] \u2713  Eliminaci\u00f3n completada."
            )
            self._refresh_current_folder()
            return

        item = self._delete_queue[self._delete_current]
        alias = self._alias_combo.get()
        bucket = self._bucket_combo.get()

        prefix_path = f"{self._current_prefix}/" if self._current_prefix else ""
        path = f"{alias}/{bucket}/{prefix_path}{item['name']}"

        if item["is_dir"]:
            args = ["rm", "--recursive", "--force", path + "/"]
        else:
            args = ["rm", "--force", path]

        self._console.append(f"[CMD]  mc {' '.join(args)}")

        self._runner.run(
            args,
            on_line=self._console.append,
            on_done=lambda rc, i=item: self._on_delete_item_done(rc, i),
        )

    def _on_delete_item_done(self, rc: int, item: dict) -> None:
        if rc == 0:
            self._console.append(f"[OK] \u2713  {item['entry']} eliminado.")
        else:
            self._console.append(
                f"[ERROR] \u2717  Fallo al eliminar {item['entry']} "
                f"(c\u00f3digo {rc})."
            )
        self._delete_current += 1
        self._delete_next()

    # ------------------------------------------------------------------
    #  Info (mc stat)
    # ------------------------------------------------------------------

    def _show_info(self) -> None:
        items = self._file_tree.get_selected()
        if not items:
            return
        item = items[0]
        alias = self._alias_combo.get()
        bucket = self._bucket_combo.get()

        prefix_path = f"{self._current_prefix}/" if self._current_prefix else ""
        path = f"{alias}/{bucket}/{prefix_path}{item['name']}"
        if item["is_dir"]:
            path += "/"

        self._console.clear()
        self._console.append(f"[INFO] mc stat {path}")

        self._runner.run(
            ["stat", path],
            on_line=self._console.append,
            on_done=lambda rc: self._console.append(
                "[OK]  \u2713  Informaci\u00f3n obtenida."
                if rc == 0
                else f"[ERROR] Fallo al obtener info (c\u00f3digo {rc})."
            ),
        )

    # ------------------------------------------------------------------
    #  Create bucket
    # ------------------------------------------------------------------

    def _create_bucket(self) -> None:
        alias = self._alias_combo.get()
        if not alias or alias == _NO_ALIAS:
            messagebox.showwarning("Sin alias", "Selecciona un alias primero.")
            return

        dialog = ctk.CTkInputDialog(
            text="Nombre del nuevo bucket:",
            title="Crear Bucket",
        )
        bucket_name = dialog.get_input()
        if not bucket_name:
            return

        errs = validate_not_empty({"Nombre": bucket_name})
        if errs:
            return

        self._console.clear()
        self._console.append(f"[INFO] mc mb {alias}/{bucket_name}/")

        self._runner.run(
            ["mb", f"{alias}/{bucket_name}/"],
            on_line=self._console.append,
            on_done=lambda rc, name=bucket_name: self._on_create_bucket_done(
                rc, name
            ),
        )

    def _on_create_bucket_done(self, rc: int, bucket_name: str) -> None:
        if rc == 0:
            self._console.append(
                f"[OK] \u2713  Bucket '{bucket_name}' creado."
            )
            self._load_buckets()
        else:
            self._console.append(
                f"[ERROR] \u2717  Fallo al crear bucket (c\u00f3digo {rc})."
            )

    # ------------------------------------------------------------------
    #  Refresh helpers
    # ------------------------------------------------------------------

    def _refresh_current_folder(self) -> None:
        self._navigate_to(self._current_prefix)

    def refresh_aliases(self) -> None:
        """Rebuild the alias dropdown from config (called by App)."""
        aliases = self._config.get_aliases()
        names = [a["alias"] for a in aliases]
        self._alias_combo.configure(values=names or [_NO_ALIAS])

        active = self._config.get_active_alias()
        if active and active in names:
            self._alias_combo.set(active)
        elif names:
            self._alias_combo.set(names[0])
        else:
            self._alias_combo.set(_NO_ALIAS)
            self._file_tree.clear()
            self._bucket_combo.configure(values=[_NO_BUCKET])
            self._bucket_combo.set(_NO_BUCKET)
            return

        self._path_stack.clear()
        self._current_prefix = ""
        self._load_buckets()
