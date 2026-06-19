"""
file_tree.py
Dark-themed file/directory tree widget built on ttk.Treeview.
Supports search filtering, folder double-click callback, and
multi-selection tracking.
"""
from __future__ import annotations

from tkinter import ttk
from typing import Callable, Optional

import customtkinter as ctk


class FileTree(ctk.CTkFrame):
    """
    A directory browser widget using ``ttk.Treeview`` with dark styling.

    Features
    --------
    - Columns: Nombre, Tamaño, Fecha
    - Search / filter bar at the top
    - Callbacks for folder-open (double-click) and selection changes
    - Directories sorted before files, both alphabetically
    """

    def __init__(
        self,
        parent: ctk.CTkBaseClass,
        on_folder_open: Optional[Callable[[str], None]] = None,
        on_selection: Optional[Callable[[list[dict]], None]] = None,
        **kwargs,
    ) -> None:
        super().__init__(parent, **kwargs)
        self._on_folder_open = on_folder_open
        self._on_selection = on_selection

        self._all_items: list[dict] = []
        self._current_path = ""
        self._items_by_iid: dict[str, dict] = {}

        self._build()
        self._apply_dark_style()

    # ------------------------------------------------------------------
    #  Build
    # ------------------------------------------------------------------

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Row 0 – Search bar
        search_frame = ctk.CTkFrame(self, fg_color="transparent")
        search_frame.grid(row=0, column=0, sticky="ew", padx=4, pady=(4, 2))
        search_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(search_frame, text="\U0001f50d", font=("Segoe UI", 12)).grid(
            row=0, column=0, padx=(0, 4)
        )
        self._search_var = ctk.StringVar()
        self._search_entry = ctk.CTkEntry(
            search_frame,
            placeholder_text="Filtrar objetos...",
            textvariable=self._search_var,
        )
        self._search_entry.grid(row=0, column=1, sticky="ew")
        self._search_var.trace_add("write", self._on_search_changed)

        ctk.CTkButton(
            search_frame, text="\u2715", width=28, height=28,
            command=self._clear_search,
        ).grid(row=0, column=2, padx=(4, 0))

        # Row 1 – Current path label
        self._path_label = ctk.CTkLabel(
            self,
            text="/",
            anchor="w",
            font=ctk.CTkFont(size=11),
            text_color="#8899aa",
        )
        self._path_label.grid(row=1, column=0, sticky="ew", padx=8, pady=(2, 4))

        # Row 2 – Treeview + Scrollbar
        tree_frame = ctk.CTkFrame(self, fg_color="transparent")
        tree_frame.grid(row=2, column=0, sticky="nsew", padx=4, pady=2)
        tree_frame.grid_columnconfigure(0, weight=1)
        tree_frame.grid_rowconfigure(0, weight=1)

        self._tree = ttk.Treeview(
            tree_frame,
            columns=("size", "date"),
            show="tree",
            selectmode="extended",
            style="FileTree.Treeview",
        )
        self._tree.heading("#0", text="Nombre")
        self._tree.heading("size", text="Tamaño")
        self._tree.heading("date", text="Fecha")
        self._tree.column("#0", minwidth=200, stretch=True)
        self._tree.column("size", width=100, minwidth=80, stretch=False)
        self._tree.column("date", width=180, minwidth=120, stretch=False)

        vsb = ctk.CTkScrollbar(tree_frame, command=self._tree.yview)
        self._tree.configure(yscrollcommand=vsb.set)

        self._tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")

        self._tree.bind("<Double-1>", self._on_double_click)
        self._tree.bind("<<TreeviewSelect>>", self._on_selection_changed)

    def _apply_dark_style(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "FileTree.Treeview",
            background="#1e1e1e",
            foreground="#d4d4d4",
            fieldbackground="#1e1e1e",
            borderwidth=0,
            font=("Segoe UI", 10),
            rowheight=26,
        )
        style.configure(
            "FileTree.Treeview.Heading",
            background="#0d1117",
            foreground="#d4d4d4",
            relief="flat",
            font=("Segoe UI", 10, "bold"),
        )
        style.map(
            "FileTree.Treeview",
            background=[("selected", "#2b5b84")],
            foreground=[("selected", "#ffffff")],
        )
        style.map(
            "FileTree.Treeview.Heading",
            background=[("active", "#1a1a2e")],
        )

    # ------------------------------------------------------------------
    #  Public API  (intended to be called only from the main thread)
    # ------------------------------------------------------------------

    def populate(self, items: list[dict], path: str = "") -> None:
        """Replace all displayed items."""
        self._all_items = items
        self._current_path = path
        display = f"/{path}/" if path else "/"
        self._path_label.configure(text=display)
        self._rebuild()

    def get_selected(self) -> list[dict]:
        """Return the item data for every selected row."""
        selection = self._tree.selection()
        return [
            self._items_by_iid[iid]
            for iid in selection
            if iid in self._items_by_iid
        ]

    def clear(self) -> None:
        """Remove all items from the tree."""
        self._all_items.clear()
        self._items_by_iid.clear()
        self._tree.delete(*self._tree.get_children())

    def set_path(self, path: str) -> None:
        """Update the displayed path label without modifying items."""
        self._current_path = path
        display = f"/{path}/" if path else "/"
        self._path_label.configure(text=display)

    # ------------------------------------------------------------------
    #  Internal
    # ------------------------------------------------------------------

    def _rebuild(self) -> None:
        """Rebuild tree from ``_all_items`` applying the current filter."""
        query = self._search_var.get().lower()
        selected = set(self._tree.selection())

        self._tree.delete(*self._tree.get_children())
        self._items_by_iid.clear()

        sorted_items = sorted(
            self._all_items,
            key=lambda x: (not x["is_dir"], x["entry"].lower()),
        )

        for item in sorted_items:
            if query and query not in item["entry"].lower():
                continue

            iid = (
                f"{self._current_path}/{item['name']}"
                if self._current_path
                else item["name"]
            )
            tag = "folder" if item["is_dir"] else "file"
            prefix = "\U0001f4c1  " if item["is_dir"] else "\U0001f4c4  "
            display = prefix + item["entry"]

            self._tree.insert(
                "", "end",
                iid=iid,
                text=display,
                values=(item["size"], item["date"]),
                tags=(tag,),
            )
            self._items_by_iid[iid] = item

        restore = [iid for iid in selected if iid in self._items_by_iid]
        if restore:
            self._tree.selection_set(restore)

    def _on_search_changed(self, *_args) -> None:
        self._rebuild()

    def _clear_search(self) -> None:
        self._search_var.set("")

    def _on_double_click(self, event) -> None:
        iid = self._tree.identify_row(event.y)
        if not iid or iid not in self._items_by_iid:
            return
        item = self._items_by_iid[iid]
        if item["is_dir"] and self._on_folder_open:
            self._on_folder_open(item["name"])

    def _on_selection_changed(self, _event=None) -> None:
        if self._on_selection:
            self._on_selection(self.get_selected())
